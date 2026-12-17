"""Per-image pipeline (port of the Rust main.rs::process), end to end.

decode → segment → resolve → stats → scene → decide → apply → result.
A `Pipeline` is built once per run (configs + resident segmenter + decider) and reused
across the batch so the model load cost is paid once.
"""

from __future__ import annotations

import hashlib
import os
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from functools import wraps
from inspect import signature
from itertools import chain

import numpy as np

from . import (backdrop as backdrop_mod, hide as hide_mod, reveal as reveal_mod, compose, consistency, emit, geometry, instructions, intent as intent_mod, light as light_mod, looks as looks_mod,
               lut as lut_mod, neutral as neutral_mod, night, palette as palette_mod, policies, rules as rules_mod, scene as scene_mod, stats as stats_mod)
from .concepts import load_concepts, load_sam3_thresholds, meta_for
from .contract import AUTO_MAX_STRENGTH, Adjustment, HiddenRegion, Result, RunConfig
from .decide import DecisionContext, make_decider
from .decide.base import FALLBACK_REASONS, Decider
from .edit import style_target
from .edit.mask import snap_to_edges
from .edit import apply_image, banding, build_alpha, gates, ops, par, reference as ref_match, linear_alpha
from .imageio import Image, is_raw, analysis_opts, downscale_long_edge, load_image, luma, raw_opts_from, resize_to
from .notes import build_notes
from . import quality
from .segment import ResolvedRegions, make_segmenter, resolve
from . import segment as segment_mod
from .segment import MASK_CACHE_DIR, DiskMaskCache
from .segment.base import Segmenter, parse_mark
from .segment import refine as refine_masks
from .segment.resolve import landscape_regions
from .styles import AutoPhoto, Style, combine_brief, load_auto, load_styles, style_for

def _retry_auto_faults(render):
    """Re-fit unsafe photos, keeping the original decision and only publishing the accepted attempt."""
    parameters = signature(render)

    @wraps(render)
    def checked(self, *args, **kwargs):
        if not self._may_fit_landscape() or self.cfg.intensity <= 0:
            return render(self, *args, **kwargs)
        options = parameters.bind(self, *args, **kwargs).arguments
        options.pop("self")
        if not options.get("do_apply", True):
            return render(self, **options)
        options["_retry_inputs"] = {}
        requested = options.get("auto_strength")
        if requested is None:
            requested = self.cfg.intensity

        # Cheap structural events can wait until we know which attempt's masks, geometry
        # and adjustment plan to show. Stage/step observers consume full-size intermediate
        # pictures: reproduce the accepted attempt once instead of retaining those buffers.
        observers = {k: options.pop(k) for k in ("on_stage", "on_step", "on_plan", "on_resolved", "on_geometry")
                     if options.get(k) is not None}
        show_stages = "on_stage" in observers or "on_step" in observers
        events = []
        def remember(name):
            def record(*values):
                if name == "on_plan":
                    adjs, plan, before, settings = values
                    # Policies later in the pipeline may still alter the settings dictionaries.
                    values = (adjs, plan, before, {k: dict(v) for k, v in settings.items()})
                events.append((name, values))
            return record
        if show_stages:
            # Asking for per-op steps selects the traced apply path on every attempt.
            options.update({name: (lambda *values: None) for name in ("on_stage", "on_step") if name in observers})
        else:
            options.update({name: remember(name) for name in observers})

        rgb, result = render(self, **options)
        audit = result.audit.get("auto", {})
        faults = audit.get("fault_check", {}).get("failures", [])
        attempts = []
        if faults:
            kept = options["_retry_inputs"]
            first = {"strength": audit["strength"], "failures": faults}
            first_check, caller = kept["check"], options.get("auto_strength")
            again = []      # strengths to try, in order
            if requested:
                factors = sorted(set(self.style_safety["remediation_factors"]) | {0.0}, reverse=True)
                again = [requested * f for f in factors if f < 1]
                # Render Simple once, then judge the first render again against it: only the
                # faults Auto adds count.
                del rgb
                events.clear()
                options["auto_strength"] = 0.0
                rgb, result = render(self, **options)
                audit = result.audit["auto"]
                faults = quality.added_faults(*first_check, kept["simple"])[0]
                if not faults:
                    again.insert(0, caller)     # only inherited faults: the requested strength stands
            if faults or not requested:
                attempts.append({**first, "failures": faults or first["failures"]})
            for strength in again:
                del rgb
                events.clear()
                options["auto_strength"] = strength
                rgb, result = render(self, **options)
                audit = result.audit["auto"]
                faults = audit["fault_check"]["failures"]
                if faults or attempts:
                    attempts.append({"strength": audit["strength"], "failures": faults})
                if not faults:
                    break
        if show_stages:
            del rgb
            rgb, result = render(self, **{**options, **observers})
            audit = result.audit["auto"]
            if audit.get("fault_check", {}).get("failures", []) != faults:
                raise ValueError("Auto safety verdict changed while replaying the accepted edit")
        else:
            for name, values in events:
                observers[name](*values)
        if attempts:
            audit["safety_attempts"] = attempts
            reason = ", ".join(attempts[0]["failures"])
            result.notes.append(f"Auto strength reduced to {audit['strength']:.0%} after the photo failed: {reason}.")
            if faults:
                result.needs_review = True
                reason = "Simple also needs review: " + ", ".join(faults)
                result.review_reason = "; ".join(filter(None, (result.review_reason, reason)))
                result.notes.append(reason)
        return rgb, result
    return checked


def _pull_back(source: np.ndarray, output: np.ndarray, masks: dict, limits: dict,
               held: str | None = None, bw: bool = False) -> tuple[np.ndarray, dict]:
    """F132: judge the full-size render against the decoded source; blend a failing one toward it.

    The blend and its factors are those of quality_runner.render_safe. `held` names a reason not to
    pull back ("hand"): the faults are reported only. A full black and white (`bw`) is blended toward
    the source's luma, so it stays neutral; it is still judged against the source.
    """
    first = quality.assess_pixels(source, output, masks, limits)
    audit = {"failures": list(first["failures"]), "strength": 1.0, "attempts": [], "held": None}
    prepared = None
    if first["passed"]:
        return output, audit
    if any(name.startswith("source_") for name in first["failures"]):
        audit["held"] = "source"      # the original itself cannot be read: nothing to judge against
        return output, audit
    if held:
        audit["held"] = held
        return output, audit
    base = np.repeat(luma(source)[..., None], 3, axis=-1) if bw else source
    for factor in sorted(set(limits["remediation_factors"]) | {0.0}, reverse=True):
        if factor >= 1.0:
            continue
        candidate = base.copy() if factor == 0 else base * np.float32(1.0 - factor) + output * np.float32(factor)
        if prepared is None:          # the source's statistics, once: each blend is judged against them
            prepared = quality.prepare_quality_source(source, masks, limits)
        check = quality.assess_pixels(source, candidate, masks, limits, prepared=prepared)
        audit["attempts"].append({"strength": factor, "failures": list(check["failures"])})
        if check["passed"]:
            audit["strength"] = factor
            return candidate.astype(np.float32, copy=False), audit
    audit["held"] = "unresolved"      # only a black and white can get here: factor 0 of a colour photo is the source
    return output, audit


def _config_digest(cfg: RunConfig) -> str:
    """A short hash of the config files a run reads, so a re-render can tell that they changed."""
    h = hashlib.blake2b(digest_size=8)
    for name in sorted(n for n in RunConfig.model_fields if n.endswith("_path")):
        try:
            with open(getattr(cfg, name), "rb") as fh:
                h.update(fh.read())
        except (OSError, TypeError):
            h.update(b"missing")
    return h.hexdigest()


# Run settings that switch on an opt-in rule set of the same name in rules.toml.
_OPT_IN_RULES = ("levels", "denoise", "night_sky", "highlight_detail", "measured_noise", "knee_follows_lift")
_TRANSLATIONS = instructions._TRANSLATIONS   # the process cache of translated clauses lives next to its helper

# Never written into a sidecar: local paths and the secret. `adjust` takes the config paths from
# the current environment and asks for the two input files again.
_NOT_STORED = {name for name in RunConfig.model_fields if name.endswith("_path")} | {
    "api_key", "reference", "recipe_model", "workers", "threads", "lut", "history", "profile_dir"}

# High-risk global ops the skin-safe guard holds off protected (skin/face) regions when no
# [guard] block is present in rules.toml. Exposure/tone/contrast are intentionally NOT guarded —
# faces should still get global brightness/tonal correction, just not the aggressive look.
_DEFAULT_GUARD_OPS = {
    "clarity", "saturation", "vibrance", "hsl_skin_sat",
    "grade_shadows_temp", "grade_shadows_tint", "grade_highlights_temp", "grade_highlights_tint",
}
# Default oversaturation gate: a pixel's chroma may grow by at most +30% over the source.
_DEFAULT_CHROMA_MAX = 0.30
# Prompt words that mean "I want it dark" — they opt the photo out of the darkness-regression
# gate (rules.toml [quality_gate].preserve_terms overrides this list).
_DEFAULT_PRESERVE_TERMS = ("moody", "dark", "night", "low key", "low-key", "silhouette",
                          "preserve exposure", "keep exposure")


# Tuning values read from rules.toml by Pipeline.build (F143); the defaults are the values these were before.
_REMEDY_DEFAULTS = {"fail_strength": 0.35, "reduce_strength": 0.55, "reduce_score_cap": 0.80,
                    "fail_score_cap": 0.70, "metric_long_edge": 1280}
_REMEDY_RANGES = {"fail_strength": (0.0, 1.0), "reduce_strength": (0.0, 1.0), "reduce_score_cap": (0.0, 1.0),
                  "fail_score_cap": (0.0, 1.0), "metric_long_edge": (64, 8192)}
_GUARD_VALUES = {"neutral_allowance": 0.02, "palette_neutral_allowance": 0.10}
_REFERENCE_DEFAULTS = {"max_finish_strength": 0.72, "band_top": 0.48, "band_peak": 0.70, "band_bottom": 0.93}
_REFERENCE_RANGES = {k: (0.0, 1.0) for k in _REFERENCE_DEFAULTS}


def _vertical_band_alpha(full_hw: tuple[int, int], top: float, peak: float, bottom: float) -> np.ndarray:
    h, w = full_hw
    y = np.linspace(0.0, 1.0, h, dtype=np.float32)
    up = np.clip((y - top) / max(peak - top, 1e-6), 0.0, 1.0)
    down = np.clip((bottom - y) / max(bottom - peak, 1e-6), 0.0, 1.0)
    a = np.minimum(up, down)
    a = a * a * (3.0 - 2.0 * a)
    return np.repeat(a[:, None], w, axis=1).astype(np.float32)


@dataclass
class Pipeline:
    cfg: RunConfig
    rules: dict
    looks: dict
    presets: dict
    meta: dict
    styles: dict
    compose_moves: list
    segmenter: Segmenter
    decider: Decider
    guard_ops: set
    chroma_max: float | None
    intents: dict
    palettes: dict
    auto_palette: dict  # [auto.<palette>] thresholds/caps from palettes.toml (rules-as-data)
    banding: dict
    quality_gate: dict | None = None  # post-edit gate thresholds from rules.toml (None → defaults)
    style_target: dict = field(default_factory=dict)
    style_safety: dict = field(default_factory=dict)
    auto_cfg: dict = field(default_factory=dict)
    auto_targets: dict = field(default_factory=dict)
    auto_population: dict = field(default_factory=dict)
    ref_feats: dict | None = None    # cached per-concept reference look (M5); computed once per run
    ref_proxy: Image | None = None   # cached decoded reference proxy — one decode per run, not per photo
    instr: instructions.Vocab | None = None  # instructions.toml vocabulary (F2)
    adjustments: list = field(default_factory=list)      # parsed from cfg.edit, once per run
    adjust_problems: list = field(default_factory=list)  # clauses of cfg.edit that were not understood
    config_digest: str = ""   # hash of the config files, stored in the sidecar for `adjust`
    highlight_hold: tuple[float, float] | None = None  # (start, full) of the F6 hold; None → off
    light_cfg: dict = field(default_factory=dict)  # compose.toml [light]: thresholds of the light finder (F18)
    place_light_cfg: dict = field(default_factory=dict)  # the same, loaded on the first instruction that asks for a light
    lut: lut_mod.Lut | None = None  # the .cube file of cfg.lut (F25), read once per run
    habits: dict = field(default_factory=dict)  # scene -> the look's habit as adjustments of scope "look" (F27)
    geometry_cfg: dict = field(default_factory=dict)  # [geometry] of rules.toml; {} when neither straighten nor a crop is on (F32)
    neutral_cfg: dict = field(default_factory=lambda: dict(neutral_mod.DEFAULTS))  # [neutral] of rules.toml, checked (F34)
    backdrop_cfg: dict | None = None  # [backdrop] of rules.toml, checked; None when the clean backdrop is off (F34)
    reveal: "reveal_mod.Config | None" = None  # the list of things the reveal check looks for; None when the check is off (F21)
    after_dark_cfg: dict = field(default_factory=dict)
    night_cfg: dict = field(default_factory=dict)  # [night_sky] of rules.toml, checked (F31)
    remedy_cfg: dict = field(default_factory=lambda: dict(_REMEDY_DEFAULTS))  # [banding.remedy] of rules.toml, checked (F143)
    guard_cfg: dict = field(default_factory=lambda: dict(_GUARD_VALUES))  # the neutral allowances of [guard], checked (F143)
    reference_cfg: dict = field(default_factory=lambda: dict(_REFERENCE_DEFAULTS))  # [reference] of rules.toml, checked (F143)
    lift_cap: float = 2.0  # [auto] lift_cap of auto.toml: the most EV a JPEG, an 8-bit picture or an undenoised RAW is lifted (F143)

    @classmethod
    def build(cls, cfg: RunConfig) -> "Pipeline":
        par.set_threads(cfg.threads)
        lut = lut_mod.read_cube(cfg.lut) if cfg.lut else None   # a broken file stops the run here (F25)
        if cfg.backend == "auto":
            cfg = cfg.model_copy(update={"backend": segment_mod.resolve_backend(cfg.backend)})
        styles = load_styles(cfg.styles_path)
        style = style_for(cfg.style, styles)
        if style.fallback:
            # A saved Style (F70) takes Auto's strength: 1 unless someone chose one, and 1.5 at most.
            # RunConfig does this for "auto" by name; which other names hold goals is known only here.
            if "intensity" not in cfg.model_fields_set:
                cfg = cfg.model_copy(update={"intensity": 1.0})
            elif cfg.intensity > AUTO_MAX_STRENGTH:
                raise ValueError(f"{style.label}: a saved style takes Auto's strength, between 0 and {AUTO_MAX_STRENGTH:g}")
        defaults = {k: v for k, v in style.run.items() if k not in cfg.model_fields_set}
        if defaults:
            cfg = cfg.model_copy(update=defaults)
        presets, meta = load_concepts(cfg.concepts_path)
        moves = compose.load_compose(cfg.compose_path, cfg, style.moves) if cfg.compose else []
        if not cfg.vignette:  # vignette is a toggleable subset of the compositional moves
            moves = [m for m in moves if "vignette" not in m.name]
        # Opt-in rule sets ([opt_in.<name>] in rules.toml) join the rules only when their run
        # setting is on; a default run never sees them.
        rules = rules_mod.load(cfg.rules_path, enable=[n for n in _OPT_IN_RULES if getattr(cfg, n, False)],
                               require=[*cfg.rule_sets, *(["lights"] if "lights" in style.concepts else [])])
        # which global ops the skin-safe guard holds off protected regions (rules-as-data; the
        # [guard] block in rules.toml, with a sane default so older config files still work).
        guard_ops = set(rules.get("guard", {}).get("ops", []) or _DEFAULT_GUARD_OPS)
        # oversaturation gate: cap each pixel's chroma increase vs the source (None disables).
        cm = rules.get("guard", {}).get("max_chroma_increase", _DEFAULT_CHROMA_MAX)
        chroma_max = None if cm in (None, "", "off") else float(cm)
        if "richer" in style.intent:
            # A richer specialist still uses its declared ceiling when a profile disables the general guard.
            chroma_max = min(0.90, max(chroma_max or 0.0, style.limits.get("chroma", _DEFAULT_CHROMA_MAX)))
        from .quality import load_quality_config
        hh = None
        if cfg.highlight_hold:
            blk = rules.get("highlight_hold", {})
            hh = (float(blk.get("start", 0.80)), float(blk.get("full", 0.985)))
        vocab = None
        adjustments, problems = [], []
        if cfg.edit and cfg.edit.strip():
            vocab = instructions.load_vocab(cfg.instructions_path)
            known = set(meta) | {c for cs in presets.values() for c in cs}
            adjustments, problems = instructions.parse(cfg.edit, vocab, known)
        decider = make_decider(cfg)
        if vocab is not None:   # clauses the word list missed or guessed at go to a model (F17, F20)
            adjustments, problems = instructions.translate_problems(
                problems, vocab, known, decider=decider, cfg=cfg, adjustments=adjustments)
        look_name = cfg.look or style_for(cfg.style, styles).look
        habit = looks_mod.load_habits(cfg.looks_path).get(look_name)
        habits = instructions.habit_adjustments(
            habit, look_name, vocab or instructions.load_vocab(cfg.instructions_path)) if habit else {}
        pipe_reveal = reveal_mod.load(cfg.reveal_path) if (cfg.reveal_check or cfg.hide) else None   # asking to hide runs the check
        if cfg.hide:
            reveal_mod.check_hide(pipe_reveal, cfg.hide)
        target = style_target.load(cfg.targets_path, style.target) if style.target else {}
        style_target.check_limits(style.name, target, style.limits)
        auto_cfg = load_auto(cfg.auto_path, style) if style.targets else {}
        own = set(style.targets.values()) if style.fallback else set()     # a saved Style's own goals (F70)
        auto_targets = {key: style_target.load(cfg.targets_path, key, saved=key in own)
                        for key in {*style.targets.values(), *style.fallback.values()}}
        for name, key in (*style.fallback.items(), *style.targets.items()):
            limits = {**auto_cfg["limits"]["landscape"], **auto_cfg["limits"].get(name, {})}
            style_target.check_limits(key, auto_targets[key], limits)
        return cls(
            cfg=cfg,
            rules=rules,
            looks=looks_mod.load(cfg.looks_path),
            presets=presets,
            meta=meta,
            styles=styles,
            style_target=target,
            style_safety=load_quality_config(), auto_cfg=auto_cfg, auto_targets=auto_targets,
            auto_population=style_target.population(cfg.targets_path, auto_targets) if auto_targets else {},
            compose_moves=moves,
            light_cfg=compose.load_light_config(cfg.compose_path) if any(m.at == "light" for m in moves) else {},
            segmenter=make_segmenter(cfg.backend, cfg.device, **load_sam3_thresholds(cfg.concepts_path)),
            decider=decider,
            guard_ops=guard_ops,
            chroma_max=chroma_max,
            highlight_hold=hh,
            intents=intent_mod.load_intents(cfg.intents_path),
            palettes=palette_mod.load_palettes(cfg.palettes_path),
            auto_palette=palette_mod.load_auto_palette_config(cfg.palettes_path),
            banding={k: float(v) for k, v in (rules.get("banding", {}) or {}).items()
                     if isinstance(v, (int, float))},
            quality_gate={k: float(v) for k, v in (rules.get("quality_gate", {}) or {}).items()
                          if isinstance(v, (int, float))} or None,
            instr=vocab,
            adjustments=adjustments,
            config_digest=_config_digest(cfg),
            adjust_problems=problems,
            lut=lut,
            habits=habits,
            geometry_cfg=geometry.config(rules) if (cfg.straighten or cfg.out_aspect) else {},
            neutral_cfg=rules_mod.block(rules, "neutral", neutral_mod.DEFAULTS, neutral_mod.RANGES),
            backdrop_cfg=(rules_mod.block(rules, "backdrop", backdrop_mod.DEFAULTS, backdrop_mod.RANGES)
                          if cfg.backdrop else None),
            after_dark_cfg=rules_mod.block(rules, "after_dark", night.AFTER_DARK_DEFAULTS, night.AFTER_DARK_RANGES),
            night_cfg=rules_mod.block(rules, "night_sky", night.DEFAULTS, night.RANGES),
            remedy_cfg=rules_mod.block({"banding.remedy": (rules.get("banding") or {}).get("remedy")}, "banding.remedy",
                                        _REMEDY_DEFAULTS, _REMEDY_RANGES),
            guard_cfg=rules_mod.block(rules, "guard", _GUARD_VALUES, {k: (0.0, 1.0) for k in _GUARD_VALUES}),
            reference_cfg=rules_mod.block(rules, "reference", _REFERENCE_DEFAULTS, _REFERENCE_RANGES),
            lift_cap=float(auto_cfg["auto"].get("lift_cap", 2.0)) if auto_cfg else 2.0,
            reveal=pipe_reveal,
        )

    def _midground_band(self, hw: tuple[int, int]) -> np.ndarray:
        """Where the reference's midground lift applies: [reference] band_top, band_peak, band_bottom."""
        c = self.reference_cfg
        return _vertical_band_alpha(hw, top=c["band_top"], peak=c["band_peak"], bottom=c["band_bottom"])

    def vocab(self) -> instructions.Vocab:
        """The instructions vocabulary, loaded on first use (a run without --edit never reads it)."""
        if self.instr is None:
            self.instr = instructions.load_vocab(self.cfg.instructions_path)
        return self.instr

    def known_concepts(self) -> set[str]:
        """Concept names the configs define; the instruction parser maps plurals onto them."""
        return set(self.meta) | {c for cs in self.presets.values() for c in cs}

    def use_mask_cache(self, out_dir: str) -> None:
        """Keep raw masks under `out_dir` so `autoedit adjust` and later runs skip segmentation.
        Not for the stub: its masks are instant and deterministic."""
        if (self.cfg.mask_cache and self.cfg.backend != "stub"
                and not isinstance(self.segmenter, DiskMaskCache)):
            self.segmenter = DiskMaskCache(
                self.segmenter, os.path.join(out_dir, MASK_CACHE_DIR, self.cfg.backend))

    def presegment(self, path: str) -> None:
        """Decode and segment one photo, nothing else: fills the mask cache for a render worker."""
        concepts = list(dict.fromkeys([*self.concepts_for(style_for(self.cfg.style, self.styles)),
                                      *self.cfg.selected_regions, *self.cfg.mask_refinements,
                                      *(a.target for a in self.adjustments if a.resolved_only)]))
        words = self._segment_words(concepts, self.adjustments + self._all_habits(),
                                    self._wants_guard(self.adjustments))
        if words:
            img = load_image(path, decode=analysis_opts(self.cfg, path) or raw_opts_from(self.cfg))
            self.segmenter.segment(downscale_long_edge(img, self.cfg.analysis_long_edge), words)
        if self.cfg.reference:
            # the reference's masks too, once per run: a render worker reads them from the cache
            self._reference_concept_features(concepts)

    def _wants_guard(self, adjs: list) -> bool:
        """A thing mark is in `adjs` and the segmenter can find named things (F37): the guard words are asked for."""
        return getattr(self.segmenter, "open_vocabulary", False) and any(
            (parse_mark(a.target) or ("",))[0] == "thing" for a in adjs)

    def _segment_words(self, concepts: list[str], adjs: list, guard: bool = False) -> list[str]:
        """Every word to segment for a photo; `presegment` and `process_one` both use it, so a render
        worker's cache has the reveal words too (F21)."""
        extra = self._with_light_concept(instructions.extra_concepts(adjs, concepts), concepts)
        if guard:
            # A thing mark keeps the limits of skin and snow inside it, also where the run found none (F37).
            extra += [n for n, cm in self.meta.items() if cm.guard_global and n not in concepts and n not in extra]
        extra = self._with_geometry_concepts(extra, concepts)
        # Sky weather is measured even while a scene awaits release. Keep the
        # diagnostic cloud mask outside Simple's resolved edits.
        if self.auto_cfg and "sky" in concepts:
            extra += [word for word in ("cloud", "mist") if word not in concepts and word not in extra]
        if self._may_fit_landscape() and "lights" not in concepts and "lights" not in extra:
            extra.append("lights")
        words = concepts + extra
        words = list(dict.fromkeys([*words, *(w for name in concepts for w in meta_for(name, self.meta).words)]))
        if self.reveal is not None and getattr(self.segmenter, "open_vocabulary", False):
            words += [w for w in reveal_mod.words(self.reveal) if w not in words]
        return words

    def _may_fit_landscape(self):
        # `auto_cfg` under another name than "auto" is a saved Style (F70): it brings goals of its own.
        return self.auto_cfg and (self.cfg.style != "auto" or self.cfg.auto_unreleased
                                  or any(s["released"] for s in self.auto_cfg["scene"].values()))

    def _segment(self, image, concepts, words):
        raw = self.segmenter.segment(image, words)
        for name in concepts:
            meta = meta_for(name, self.meta)
            if not meta.words:
                continue
            group = [r for r in raw if r.name in (name, *meta.words) and r.score >= meta.min_score]
            if group:
                merged = np.logical_or.reduce([r.mask for r in group])
                raw = [r for r in raw if r.name != name]
                raw.append(replace(group[0], name=name, mask=merged, score=max(r.score for r in group),
                                   coverage=float(merged.mean())))
        return raw

    def _all_habits(self) -> list[Adjustment]:
        """The look's habits of every scene: what to segment for before the scene is known."""
        return [a for scene in self.habits.values() for a in scene]

    def _with_light_concept(self, extra: list[str], concepts: list[str]) -> list[str]:
        """A move placed on the light (`at = "light"`) makes SAM look for the concept `sun` too."""
        if (self.light_cfg or self.auto_cfg) and "sun" not in extra and "sun" not in concepts:
            return extra + ["sun"]
        return extra

    def _with_geometry_concepts(self, extra: list[str], concepts: list[str]) -> list[str]:
        """Straighten reads the water and the sky, a crop is placed on the subject: the segmenter looks for
        them too (F32). They never become regions. The stub's masks are brightness guesses: none is asked for."""
        if not self.geometry_cfg or self.cfg.backend == "stub":
            return extra
        want = (geometry.LEVEL if self.cfg.straighten else ()) + (self.geometry_cfg["subject"] if self.cfg.out_aspect else ())
        return extra + [n for n in want if n not in concepts and n not in extra]

    def _find_light(self, proxy_rgb: np.ndarray, raw: list, union: dict,
                    asked: bool = False) -> light_mod.Light | None:
        """The main light of the frame for the moves placed on it, or None (also when no move
        wants one). `asked`: an instruction wants the light ("add a glow"), whether or not the
        automatic glow is on. The `sun` mask joins the finder's input but not the regions."""
        if asked and not (self.light_cfg or self.place_light_cfg):
            self.place_light_cfg = compose.load_light_config(self.cfg.compose_path)
        light_cfg = self.light_cfg or self.place_light_cfg
        if not light_cfg:
            return None
        sun = next((r for r in raw if r.name == "sun" and r.mask.any()
                    and r.score >= meta_for("sun", self.meta).min_score), None)
        return light_mod.find_light(proxy_rgb, {**union, **({"sun": sun.mask} if sun else {})}, light_cfg)

    def concepts_for(self, style: Style) -> list[str]:
        """Resolution: explicit --concepts > --preset > the style's set > the generic preset."""
        if self.cfg.concepts is not None:
            return list(self.cfg.concepts)
        if self.cfg.preset:
            return self.presets.get(self.cfg.preset) or []
        if style.concepts:
            return list(style.concepts)
        return self.presets.get("generic") or ["subject", "sky", "skin"]

    @_retry_auto_faults
    def process_one(self, path: str, do_apply: bool = True,
                    image: Image | None = None, exposure_bias: float = 0.0,
                    batch_group: str = "",
                    wb_bias: tuple[float, float] = (0.0, 0.0),
                    on_resolved: Callable[[ResolvedRegions], None] | None = None,
                    on_stage=None,
                    adjustments: list[Adjustment] | None = None,
                    on_plan=None,
                    proxy: Image | None = None,
                    on_step=None,
                    on_geometry=None, *,
                    auto_strength: float | None = None,
                    auto_shoot: dict | None = None,
                    _retry_inputs=None,
                    ) -> tuple[np.ndarray | None, Result]:
        t0 = time.perf_counter()
        cfg = self.cfg
        requested_strength = cfg.intensity
        if self.auto_cfg:
            # Simple is the anchor. Its normal exposure, intent and composition stay at their
            # usual strength; the Auto slider changes only the distance from that anchor.
            cfg = cfg.model_copy(update={"intensity": RunConfig.model_fields["intensity"].default})
        stage_timings = {}
        stage_started = time.perf_counter()

        style = style_for(cfg.style, self.styles)
        look = cfg.look or style.look
        brief = combine_brief(style.brief, cfg.prompt)

        # `image` lets callers (e.g. the UI preview) pass a pre-downscaled proxy so the full-res
        # apply stays fast; the batch/export path passes nothing → full resolution.
        # F51: a RAW file's analysis picture is its half-size development. With nothing to apply that is
        # the whole decode; otherwise the full development is decoded as well, and the edit applied to it.
        if _retry_inputs is not None and "images" in _retry_inputs:
            img, proxy, given_proxy = _retry_inputs["images"]
        else:
            fast = analysis_opts(cfg, path) if image is None and proxy is None else None
            fast_img = load_image(path, decode=fast) if fast is not None else None
            if fast_img is not None and not fast_img.decode_info.get("half_size"):
                fast = None   # LibRaw returned the full size (linear DNG)
            img = image if image is not None else (
                fast_img if fast_img is not None and (fast is None or not do_apply) else load_image(path, decode=raw_opts_from(cfg)))
            given_proxy = proxy is not None
            if fast is not None and do_apply:
                proxy, given_proxy = downscale_long_edge(fast_img, cfg.analysis_long_edge), True
            if proxy is None:
                proxy = downscale_long_edge(img, cfg.analysis_long_edge)
            if _retry_inputs is not None:
                _retry_inputs["images"] = img, proxy, given_proxy
        decoded = img
        # F140: the source's own noise, read on the picture at its decoded size (a downscale averages
        # it away). A picture handed in, or a RAW file's half-size development, is not measured: 0.
        source_noise = (stats_mod.source_noise(img.rgb)
                        if image is None and not img.decode_info.get("half_size") else 0.0)
        if on_stage is not None:
            on_stage("candidate_decode", img.rgb)
        adjs = [a.model_copy() for a in (*self.adjustments, *(adjustments or []))]
        concepts = list(dict.fromkeys([*self.concepts_for(style), *cfg.selected_regions, *cfg.mask_refinements,
                                      *(a.target for a in adjs if a.resolved_only)]))
        words = self._segment_words(concepts, adjs + self._all_habits(), self._wants_guard(adjs))
        stage_timings["decode_proxy"] = (time.perf_counter() - stage_started) * 1000

        stage_started = time.perf_counter()
        if _retry_inputs is not None and "raw" in _retry_inputs:
            raw = _retry_inputs["raw"]
        else:
            raw = self._segment(proxy, concepts, words) if words else []
            if _retry_inputs is not None:
                _retry_inputs["raw"] = raw
        px = self._snap_px()
        if px:   # once, at the root: regions, instruction cells and marks all see the same masks. New arrays: cached masks are shared and never written into.
            snap = set(concepts) | set(instructions.extra_concepts(adjs + self._all_habits(), concepts))
            raw = [replace(rm, mask=snap_to_edges(rm.mask, px)) if rm.name in snap else rm for rm in raw]
        # Ignoring a mistaken editing region must never remove a reveal or hide candidate.
        unedited_masks = raw
        raw, refinement_notes = refine_masks.apply(raw, cfg.mask_refinements, self.meta, proxy.rgb.shape[:2])
        stage_timings["segment"] = (time.perf_counter() - stage_started) * 1000
        stage_started = time.perf_counter()
        resolved = resolve(raw, concepts, self.meta, proxy.rgb.shape[:2])
        candidate_regions = None
        if self._may_fit_landscape() and cfg.concepts is None and not cfg.preset and "sky" in concepts:
            band = int((self.rules.get("masks") or {}).get("snap_edge_px", 12))
            # Auto's own regions always reach the frame edge, and so do the region masks its fault check
            # reads; `raw` (Simple, scene measures, the trusted sun and lights masks) is untouched.
            fit_raw = [replace(rm, mask=snap_to_edges(rm.mask, band)) for rm in raw] if not px and band > 0 else raw
            candidate_regions = landscape_regions(fit_raw, concepts, self.meta, proxy.rgb.shape[:2])
        stage_timings["resolve"] = (time.perf_counter() - stage_started) * 1000
        # Optional read-only observer for diagnostics such as preview mask overlays. Reuse the
        # exact arbitration used by apply; arrays stay out of the serializable sidecar.

        resolved_coverages = {r.name: float(r.coverage) for r in resolved.regions}
        stage_started = time.perf_counter()
        gstats, region_stats = stats_mod.compute(proxy, resolved.union, resolved_coverages)
        baseline_stats, baseline_regions = gstats, region_stats
        candidate_stats = None
        if candidate_regions is not None:
            coverage = {r.name: float(r.coverage) for r in candidate_regions.regions}
            candidate_stats = stats_mod.compute(proxy, candidate_regions.union, coverage)
        for g in (gstats, *(candidate_stats[:1] if candidate_stats is not None else ())):
            g.noise_levels, g.decode_ev = source_noise, float(proxy.decode_ev)
        stage_timings["stats"] = (time.perf_counter() - stage_started) * 1000
        present = set(region_stats) - resolved.guessed
        stage_started = time.perf_counter()
        # Night sky (F31): with the run setting on, a night frame takes the scene "night", whose rules
        # are the [opt_in.night_sky.night.*] blocks; any other frame keeps the usual scene.
        night_frame = cfg.night_sky and night.is_night(gstats, self.night_cfg)
        if cfg.gentle_nights and not night_frame and night.is_after_dark(gstats, proxy.exif, self.after_dark_cfg):
            gstats.after_dark = 1.0
            if candidate_stats is not None:
                candidate_stats[0].after_dark = 1.0
        sc = scene_mod.classify(gstats, present, region_stats, override=cfg.scene or ("night" if night_frame else None))
        detected_light = None
        auto_scene = ""
        auto_active = False
        auto_audit = {}
        target, safety = self.style_target, self.style_safety
        limits = dict(style.limits)
        strength = min(1.0, style.pull * cfg.intensity)
        chroma_max = self.chroma_max
        if self.auto_cfg:
            thresholds = self.auto_cfg["scenes"]
            sky = resolved.union.get("sky")
            cloud = next((r.mask for r in raw if r.name == "cloud" and
                          r.score >= meta_for("cloud", self.meta).min_score), None)
            fog = next((float(r.mask.mean()) for r in raw if r.name == "mist" and
                        r.score >= meta_for("mist", self.meta).min_score), 0.0)
            sky_warmth, warm_share, rose_share, warm_side = scene_mod.sky_colour(proxy.rgb, sky, thresholds)
            detected_light = self._find_light(proxy.rgb, raw, resolved.union, asked=True)
            detected = scene_mod.classify(gstats, present, region_stats, cfg.scene, thresholds=thresholds,
                                          sky_warmth=sky_warmth, warm_share=warm_share, rose_share=rose_share,
                                          capture_ev=(proxy.exif or {}).get("capture_ev100"), light=detected_light,
                                          night=night.is_night(gstats, self.night_cfg),
                                          clouds=scene_mod.cloud_cover(proxy.rgb, sky, thresholds, cloud), fog=fog,
                                          warm_side=warm_side, rendered=not is_raw(path))
            choice = AutoPhoto.select(detected, style, self.auto_cfg, requested_strength, cfg.auto_unreleased,
                                      auto_strength, None if cfg.scene else auto_shoot)
            auto_scene, strength = choice.scene, choice.strength
            auto_audit = choice.audit()
            auto_active = bool(choice.target)
            if auto_active:
                target = self.auto_targets[choice.target]
                auto_audit["photos"] = self.auto_population[choice.target]
                if candidate_regions is not None:
                    resolved, resolved_coverages = candidate_regions, coverage
                    gstats, region_stats = candidate_stats
                    present = set(region_stats) - resolved.guessed
                    concepts = [c.name for c in resolved.detected]
                limits = {**self.auto_cfg["limits"]["landscape"], **self.auto_cfg["limits"].get(auto_scene, {})}
                limits.pop("neighbour_ev", None)    # F138: a setting of the fit's end, not a control limit
                options = self.auto_cfg["scene"][auto_scene]
                safety = {**safety, **{k: options[k] for k in ("clip_budget", "shadow_clip_budget")}}
                style = replace(style, target=choice.target, limits=limits, intent=("richer", "darker"),
                                tested=choice.released, aim=style.own_aim if choice.own else style.aim)
                chroma_max = max(chroma_max or 0.0, limits.get("chroma", 0.0))
        stage_timings["scene"] = (time.perf_counter() - stage_started) * 1000
        if on_resolved is not None:
            on_resolved(resolved)
        reveal_rep = None
        to_hide: list = []
        if self.reveal is not None:   # beside stats and scene: a reveal mask is never a region, so nothing is edited by it (F21)
            stage_started = time.perf_counter()
            ignored = {n for n, marks in cfg.mask_refinements.items() if marks and marks[-1]["mode"] == "ignore"}
            check_masks = raw + [m for m in unedited_masks if m.name in ignored] if ignored else raw
            reveal_rep = reveal_mod.report(check_masks, self.reveal, sc.name, getattr(self.segmenter, "open_vocabulary", False),
                                    path, cfg.metadata, cfg.out_format)
            stage_timings["reveal"] = (time.perf_counter() - stage_started) * 1000
            if cfg.hide:
                if reveal_rep.picture == "checked":
                    to_hide = reveal_mod.hide_candidates(check_masks, self.reveal, sc.name, cfg.hide)
                    if not to_hide:
                        reveal_rep.hide_note = f"hide asked for {', '.join(cfg.hide)}: none was found, nothing was hidden"
                else:
                    reveal_rep.hide_note = (f"hide asked for {', '.join(cfg.hide)}: nothing was hidden, "
                                            "the picture part of the check did not run (it needs SAM 3)")
        region_rule = {name: meta_for(name, self.meta).region() for name in baseline_regions}
        adjs = [a.model_copy() for a in self.habits.get(sc.name, [])] + adjs   # the look first, typed changes add to it

        thumb = None
        if cfg.decider == "llm":
            thumb = downscale_long_edge(proxy, cfg.llm_thumb_px).rgb

        ctx = DecisionContext(
            scene=sc.name,
            gstats=baseline_stats,
            region_stats=baseline_regions,
            region_rule=region_rule,
            intensity=cfg.intensity,
            rules=self.rules,
            looks=self.looks,
            look=look,
            brief=brief,
            thumb=thumb,
        )
        stage_started = time.perf_counter()
        if _retry_inputs is not None:
            # Never ask a provider to decide again during a fault retry. The dictionaries are
            # copied before the normal pipeline applies rules, fits and editorial adjustments.
            if "decision" not in _retry_inputs:
                _retry_inputs["decision"] = self.decider.decide(ctx)
                _retry_inputs["fallback"] = ctx.fallback
            ctx.fallback = _retry_inputs["fallback"]    # a retry keeps the first answer, and why it was the rules'
            baseline_global, baseline_regions = _retry_inputs["decision"]
            global_settings = dict(baseline_global)
            region_settings = {name: dict(settings) for name, settings in baseline_regions.items()}
        else:
            global_settings, region_settings = self.decider.decide(ctx)
        stage_timings["decide"] = (time.perf_counter() - stage_started) * 1000

        if not cfg.sharpen:  # strip the sharpen op when output sharpening is disabled
            global_settings.pop("sharpen", None)
            global_settings.pop("sharpen_stars", None)
            for s in region_settings.values():
                s.pop("sharpen", None)
                s.pop("sharpen_stars", None)
        if not cfg.levels:  # black and white point is opt-in until it has passed a blind vote (F5)
            for s in (global_settings, *region_settings.values()):
                s.pop("black_point", None)
                s.pop("white_point", None)
        if not cfg.denoise:  # noise reduction is opt-in until it has passed a blind vote (F7)
            for s in (global_settings, *region_settings.values()):
                s.pop("denoise", None)
                s.pop("denoise_stars", None)
        if not cfg.highlight_detail:  # the detail-keeping knee is opt-in (F50): no rule set, look or genre turns it on alone
            for s in (global_settings, *region_settings.values()):
                s.pop("highlight_detail", None)
        if not night_frame:  # the night tools are opt-in (F31), and only a night frame takes them, whoever proposed them
            for s in (global_settings, *region_settings.values()):
                for k in night.OPS:
                    s.pop(k, None)
        # Grain (F23) is asked for by the run setting, the look or an instruction, never by a
        # decider. Here it is a value in the global settings and no pixel: emit adds it to the
        # picture it writes, after the checks below and after the export resize.
        for s in (global_settings, *region_settings.values()):
            s.pop("grain", None)
        grain = cfg.grain if cfg.grain is not None else self.looks.get(look, looks_mod.Look()).grain * cfg.intensity
        if grain > 0.0:
            global_settings["grain"] = grain
        # Black and white (F24) comes from the look, an instruction or --set, never from a decider.
        # It is taken as written, not scaled by intensity: a black and white look is black and
        # white at every strength.
        for s in (global_settings, *region_settings.values()):
            for k in ops.BW_KEYS:
                s.pop(k, None)
        bw_look = self.looks.get(look, looks_mod.Look())
        if bw_look.bw > 0.0:
            global_settings.update({k: getattr(bw_look, k) for k in ops.BW_KEYS if getattr(bw_look, k)})
        # A LUT (F25) is asked for by the run setting, never by a decider or a look. Here it is a
        # value in the global settings and no pixel: it is laid over the finished picture below.
        for s in (global_settings, *region_settings.values()):
            s.pop("lut", None)
        if self.lut is not None and cfg.lut_amount > 0.0:
            global_settings["lut"] = cfg.lut_amount

        # A neutral pick (F34) replaces the white balance of the baseline: the spot the user says is grey or white is
        # measured on the analysis picture, and the temp and tint that make it neutral become the global ones. Regions
        # lose theirs: one white balance for the photo. What the user types or sets afterwards still adds to it.
        pick, pick_notes = None, []
        if cfg.neutral is not None:
            pick, why = neutral_mod.measure(proxy.rgb, cfg.neutral, self.neutral_cfg)
            if pick is None:
                pick_notes.append(f"neutral pick at {cfg.neutral[0]:.3f}, {cfg.neutral[1]:.3f}: not used, {why}")
        if pick is None and cfg.wb is not None:
            pick = neutral_mod.Pick(float(cfg.wb[0]), float(cfg.wb[1]))
        if pick is not None:
            was = (global_settings.get("temp", 0.0), global_settings.get("tint", 0.0))
            for name, s in region_settings.items():
                gone = [k for k in ("temp", "tint") if s.pop(k, None)]
                if gone:
                    pick_notes.append(f"neutral pick: {' and '.join(gone)} of {name} dropped, the pick sets the white balance")
            global_settings["temp"], global_settings["tint"] = pick.temp, pick.tint

        # Free-text look intent (e.g. "warm sunset, moody") → bounded GLOBAL nudges on top of the
        # rule baseline, so typing what you want works fully offline. Scaled by intensity; the
        # oversaturation gate + skin-safe guard still backstop. Skipped under the LLM decider, which
        # already consumes the prompt via the brief (avoids double-applying the same intent).
        intent_note = None
        if cfg.prompt and self.decider.name != "llm":
            nudge, terms = intent_mod.parse(cfg.prompt, self.intents)
            if nudge:
                for k, v in nudge.items():
                    global_settings[k] = global_settings.get(k, 0.0) + v * cfg.intensity
                intent_note = "look intent: " + ", ".join(terms)

        # Regional palette grade (the universal "make it blue/sunset" colour layer). Explicit
        # cfg.palette wins; "none"/"off" disables; cue words in the prompt win next; otherwise
        # an image-stats auto picker chooses a conservative colour story and strength.
        palette_scale = 1.0
        palette_auto_reason = ""
        if cfg.palette and cfg.palette.lower() not in ("auto", ""):
            pal_name = None if cfg.palette.lower() in ("none", "off") else cfg.palette
        else:
            pal_name = palette_mod.palette_for_prompt(cfg.prompt, self.palettes)
            if pal_name is None and cfg.reference:
                # A reference image is already a color story. Do not stack the generic auto
                # cool/warm palette on top of it, or reference-matched landscapes can come out
                # too dark/cool compared with the chosen hero edit.
                pal_name = None
            if pal_name is None and not cfg.reference:
                pal_name, palette_scale, palette_auto_reason = palette_mod.auto_palette_for_image(
                    sc.name, gstats, present, self.palettes, self.auto_palette)
        palette_obj = self.palettes.get(pal_name) if pal_name else None
        palette_strength = cfg.palette_strength * cfg.intensity * palette_scale
        if palette_auto_reason:
            # `palette_scale` is an absolute restraint cap, not merely a multiplier. Intensity may
            # make an explicit/requested palette stronger, but must never push an inferred grade
            # past the auto picker's ceiling.
            palette_strength = min(palette_scale, palette_strength)
        palette_arg = ((palette_obj, palette_strength) if palette_obj is not None else None)
        chroma_neutral_allowance = (
            self.guard_cfg["neutral_allowance"]
            + self.guard_cfg["palette_neutral_allowance"] * min(1.0, max(0.0, palette_arg[1]))
            if palette_arg is not None else self.guard_cfg["neutral_allowance"]
        )
        if palette_obj is not None and palette_auto_reason:
            palette_note = f"palette: auto {pal_name} ({palette_arg[1]:.0%}) — {palette_auto_reason}"
        else:
            palette_note = (f"palette: {pal_name} ({cfg.palette_strength:.0%})"
                            if palette_obj is not None else None)

        # Region-aware reference matching (M5): push each source region toward the SAME concept's
        # look in the reference (sky→sky, water→water, mountain→mountain), dimension-independent so
        # an arbitrary alpine reference works. Bounded; merged into region_settings BEFORE policies
        # clamp them. The global color_transfer below still finishes the overall palette.
        region_ref_note = None
        if cfg.reference:
            ref_feats = self._reference_concept_features(concepts)
            if ref_feats:
                src_feats = ref_match.extract_concept_features(proxy.rgb, resolved.union)
                region_settings, rep = ref_match.region_settings_from_features(
                    region_settings, src_feats, ref_feats, cfg.reference_strength)
                if rep:
                    region_ref_note = "reference match (region): " + ", ".join(r["name"] for r in rep)

        # A name no table holds, such as a saved Style deleted since (F70), is edited as Simple: say so.
        style_notes = [] if not cfg.style or cfg.style == "standard" or cfg.style in self.styles else [
            f"No style is named {cfg.style!r}. Used Simple."]
        if auto_audit:
            whose = style.label if choice.own else "Auto"
            style_notes = [f"Auto scene: {auto_scene} ({auto_audit['reason']}).", *filter(None, [choice.note]),
                           auto_audit["fallback"] or f"{whose} goal: {style.target}, strength {strength:.0%}."]
        style_cap = None    # the style's lift budget in EV, when one applies to this photo
        measures = []       # F63: each goal measure of Auto's fit, and why its control stopped
        if target:
            if not is_raw(path) or img.source_bits <= 8 or not cfg.denoise:
                limits["exposure"] = min(self.lift_cap, limits.get("exposure", self.lift_cap))
            held_regions = [(build_alpha(r.mask, proxy.rgb.shape[:2], meta_for(r.name, self.meta).feather_px),
                             region_settings.get(r.name, {})) for r in resolved.regions
                            if target.get(r.name, {}).get("hold")]
            before_ev = global_settings.get("exposure", 0.0)
            base_global = global_settings.copy()
            base_regions = {k: dict(v) for k, v in region_settings.items()}
            rows = [] if auto_active else None
            whites = {"white_hold": self.auto_cfg["auto"]["white_hold"]} if auto_active else {}
            if auto_active and not choice.own:      # F138: Auto's own goals; never a saved Style's (F70)
                whites.update(self.auto_cfg.get("fit", {}))
            global_settings, moves = style_target.fit(proxy.rgb, global_settings,
                target.get("global", {}), strength, limits, safety, held_regions=held_regions,
                aim=style.aim, auto=auto_active, record=rows, **whites)
            measures += [{"region": "global", "table": "global", **row} for row in rows or ()]
            if moves:
                style_notes.append(f"{style.label}, frame: " + ", ".join(moves))
            elif target.get("global"):
                style_notes.append(f"{style.label}: retained frame settings after checking target ranges and clipping")
            for region in resolved.regions:
                # Land goals apply only inside resolved terrestrial regions. Protected skin,
                # snow, water and unassigned pixels keep their own treatment.
                land = target.get("land", {}) if region.name in style_target.LAND_REGIONS else {}
                ranges = target.get(region.name, target.get("sky", {}) if region.name == "cloud" else land)
                current = region_settings.get(region.name, {})
                if ranges.get("hold"):
                    held = style_target.held_settings(current, global_settings.get("exposure", 0.0),
                                                       before_ev, limits.get("lights_ev"))
                    if held != current:
                        region_settings[region.name] = held
                        reduction = current.get("exposure", 0.0) - held["exposure"]
                        style_notes.append(f"{style.label}: held {region.name} back from the frame lift by {reduction:.2f} EV")
                    continue
                rails = meta_for(region.name, self.meta)
                rows = [] if auto_active else None
                fitted, changes = style_target.fit(proxy.rgb, current, ranges, strength, limits, safety,
                                                   mask=region.mask, global_after=global_settings,
                                                   caps=rails.max_ops, forbidden=rails.forbidden_ops, aim=style.aim,
                                                   auto=auto_active, record=rows, **whites)
                table = region.name if region.name in target else "sky" if region.name == "cloud" else "land"
                measures += [{"region": region.name, "table": table, **row} for row in rows or ()]
                if changes:
                    region_settings[region.name] = fitted
                    style_notes.append(f"{style.label}, {region.name}: " + ", ".join(changes))
            # One budget for the whole lift (F59: a JPEG or 8-bit preview is capped at 2 EV).
            style_cap = limits.get("exposure")
            held_names = [n for n, ranges in target.items() if ranges.get("hold")]
            for name, (ev, allowed) in style_target.over_budget(
                    region_settings, global_settings.get("exposure", 0.0), before_ev, style_cap, held_names).items():
                region_settings[name] = {**region_settings[name], "exposure": allowed}
                style_notes.append(f"{style.label}: {name} lift reduced by {ev - allowed:.2f} EV, "
                                   f"frame and region together stay within {style_cap:g} EV")

        if auto_active:
            style_target.bound_fit(global_settings, region_settings, base_global, base_regions, limits)
            ev = self.auto_cfg["limits"]["landscape"].get("neighbour_ev")
            if ev is not None and not choice.own and resolved.regions:
                # F138: regions that touch are not left further apart in exposure than `ev` stops
                pairs = style_target.touching([(r.name, r.mask) for r in resolved.regions], style_target.NEIGHBOUR_TOUCH)
                gaps = style_target.exposure_gaps(region_settings, pairs)
                style_target.limit_neighbours(region_settings, base_regions, pairs, ev)
                base_gaps = style_target.exposure_gaps(base_regions, pairs)
                final_gaps = style_target.exposure_gaps(region_settings, pairs)
                auto_audit["neighbours"] = [{"pair": list(p), "touch": pairs[p], "base_gap": base_gaps[p],
                                             "fit_gap": gaps[p], "gap": final_gaps[p]} for p in pairs]
            fitted = {"global": global_settings, **region_settings}
            auto_audit["fit"] = {name: {k: value for k, value in settings.items() if k in limits}
                                 for name, settings in fitted.items()}
            if auto_shoot and auto_shoot.get("median"):
                amount = self.auto_cfg["auto"]["shoot_pull"]
                # During a safety retry the shoot must back off with the individual fit.
                if auto_strength is not None and requested_strength > 0:
                    amount *= auto_strength / requested_strength
                global_settings, region_settings = consistency.pull_fit(
                    global_settings, region_settings, auto_shoot["median"], amount, limits)
                style_target.bound_fit(global_settings, region_settings, base_global, base_regions, limits)
                style_notes.append(f"Auto shoot: pulled fitted settings {amount:.0%} toward the group's median.")
            def changed(before, after):
                return {key: value for key, value in after.items() if value != before.get(key, 0.0)}
            changes = {"global": changed(base_global, global_settings)}
            changes.update({name: changed(base_regions.get(name, {}), vals) for name, vals in region_settings.items()})
            auto_audit["controls"] = {name: vals for name, vals in changes.items() if vals}
            auto_audit["measures"] = measures
            for name, vals in auto_audit["controls"].items():
                style_notes.append(f"Auto fitted {name}: " + ", ".join(f"{k} {v:+.3g}" for k, v in vals.items()))

        for r in resolved.regions:      # the stub's oval and its skin colours. The user's own changes to them still apply.
            if r.guessed and not (r.name == "skin" and cfg.scene == "people"):   # the user says it is people
                region_settings.pop(r.name, None)

        # Region policies: hard rails enforced on whatever the rules/LLM proposed (drop forbidden
        # ops, clamp magnitudes) so a region can't be over-driven into an unnatural colour.
        apply_regions, owners, adj_plan = resolved.regions, None, None
        wants_light = any(a.target == instructions.LIGHT_TARGET for a in adjs)
        if self.auto_cfg:
            light = detected_light if auto_active or self.light_cfg or wants_light else None
        else:
            light = self._find_light(proxy.rgb, raw, resolved.union, asked=wants_light)
        if adjs:
            adj_plan = instructions.plan(adjs, self.vocab(), raw, concepts, resolved,
                                         region_settings, global_settings, self.meta, light=light)
            apply_regions, region_settings, owners = adj_plan.cells, adj_plan.settings, adj_plan.owners
        policy_notes = refinement_notes + policies.enforce(region_settings, self.meta, owners=owners)
        if adj_plan is not None:
            policy_notes += self._hold_layers(adj_plan, resolved, light)
            policy_notes += instructions.report(adjs, adj_plan, region_settings, local_model=cfg.local_model)
            if on_plan is not None:
                on_plan(adjs, adj_plan, adj_plan.before, region_settings)
        policy_notes += [f"instruction {p}" for p in self.adjust_problems]
        for rs in region_settings.values():     # stuck pixels and the sky's gradient are the whole photo's (F31)
            rs.pop("hot_pixels", None)
            rs.pop("sky_gradient", None)
        # The grain that is added: the base above plus what instructions asked for, inside 0..100.
        grain = min(max(global_settings.pop("grain", 0.0), 0.0), ops.OP_BOUNDS["grain"][1])
        for rs in region_settings.values():     # grain is for the whole photo: a stored region value is dropped
            rs.pop("grain", None)
        if grain > 0.0:
            global_settings["grain"] = grain
        # Black and white (F24): the look's amount plus what instructions asked for, inside 0..100.
        # At 100 the photo ends neutral, so no palette grade is laid over it.
        bw_amount = min(max(global_settings.pop("bw", 0.0), 0.0), ops.OP_BOUNDS["bw"][1])
        bw_full = bw_amount >= ops.OP_BOUNDS["bw"][1]
        if bw_amount > 0.0:
            global_settings["bw"] = bw_amount
            weights = ", ".join(f"{k[3:]} {global_settings[k]:+g}" for k in ops.BW_KEYS[1:] if global_settings.get(k))
            policy_notes.append(f"black and white: {bw_amount:g} of 100" + (f" ({weights})" if weights else ""))
        else:   # the colour weights act only inside black and white: alone they are dropped, and said so
            idle = [k for k in ops.BW_KEYS[1:] if global_settings.pop(k, None)]
            if idle:
                policy_notes.append(f"black and white: {', '.join(idle)} dropped, they act only with bw above 0")
        if bw_full and palette_arg is not None:
            palette_arg, palette_note = None, "palette: none, the photo is black and white"

        # The LUT amount (F25): the run setting plus what this photo's own --set asked for, inside
        # 0..100. A LUT is for the whole photo, and without a LUT file there is nothing to blend.
        lut_amount = min(max(global_settings.pop("lut", 0.0), 0.0), ops.OP_BOUNDS["lut"][1])
        for rs in region_settings.values():
            rs.pop("lut", None)
        if lut_amount > 0.0 and self.lut is None:
            policy_notes.append("lut: this run has no LUT file, the amount is ignored")
        elif lut_amount > 0.0:
            global_settings["lut"] = lut_amount
            policy_notes.append(
                f"lut: {self.lut.name} ({self.lut.points} points, digest {self.lut.digest}), {lut_amount:g} of 100, "
                "laid over the finished picture after the oversaturation gate; the review check reads the result")

        # Geometry (F32): how the finished picture is turned and cut on its way out. Decided here,
        # from the masks; no pixel moves in this function. emit.py and the preview do it, after
        # every check below, so the gates and the stats compare two pictures of the source's shape.
        geo = None
        if cfg.photo_geometry is not None:
            geo, geo_notes = geometry.manual(cfg.photo_geometry, (img.height, img.width))
            policy_notes += geo_notes
            if on_geometry is not None:
                on_geometry(geo)
        elif self.geometry_cfg:
            stub = cfg.backend == "stub"
            wanted = set(geometry.LEVEL) | set(self.geometry_cfg["subject"])
            geo_masks = {} if stub else {r.name: r.mask for r in raw if r.name in wanted and r.mask.any()
                                         and r.score >= meta_for(r.name, self.meta).min_score}
            geo, geo_notes = geometry.decide(geo_masks, (img.height, img.width), cfg.straighten and not stub,
                                             cfg.out_aspect, self.geometry_cfg)
            if stub and cfg.straighten:
                geo_notes.insert(0, "straighten: not done, the stub backend cannot find water or sky (use --backend sam3)")
            policy_notes += geo_notes
            if on_geometry is not None:      # the preview turns every picture it shows the same way (F32)
                on_geometry(geo)

        # Shoot-consistency: a bounded exposure nudge toward this image's batch group target,
        # so a folder doesn't drift in brightness photo-to-photo (batch normalization, F5).
        if exposure_bias:
            base = global_settings.get("exposure", 0.0)
            top = 3.0
            if style_cap is not None and exposure_bias > 0:     # the style's lift budget binds this nudge too
                most = max((s.get("exposure", 0.0) for s in region_settings.values()), default=0.0)
                top = max(base, style_cap - max(0.0, most))
            moved = float(np.clip(base + exposure_bias, -3.0, top))
            global_settings["exposure"] = moved
            if top < 3.0 and moved - base < exposure_bias - 1e-9:
                policy_notes.append(
                    f"batch normalize: {moved - base:+.2f} EV of {exposure_bias:+.2f} EV toward group "
                    f"{batch_group or '?'}, limited by the style's lift budget")
            else:
                policy_notes.append(
                    f"batch normalize: {exposure_bias:+.2f} EV toward group {batch_group or '?'}")

        if pick is not None and (wb_bias[0] or wb_bias[1]):
            wb_bias = (0.0, 0.0)
            policy_notes.append("batch normalize: white balance not moved, the neutral pick sets it")
        if wb_bias[0] or wb_bias[1]:
            global_settings["temp"] = global_settings.get("temp", 0.0) + wb_bias[0]
            global_settings["tint"] = global_settings.get("tint", 0.0) + wb_bias[1]
            policy_notes.append(f"batch normalize: white balance {wb_bias[0]:+.1f} temp, "
                                f"{wb_bias[1]:+.1f} tint toward group {batch_group or '?'}")

        if auto_active and (exposure_bias or wb_bias[0] or wb_bias[1]):
            # The group's final normalization consumes the same combined budget as the fit.
            style_target.bound_fit(global_settings, region_settings, base_global, base_regions, limits)
        notes_extra: list[str] = list(policy_notes) + pick_notes + style_notes
        if cfg.night_sky:
            notes_extra.append(
                f"night sky: {'a' if night_frame else 'not a'} night frame (median {gstats.lum_p50:.2f}, ISO "
                f"{gstats.iso:.0f}): {'the night rules' if night_frame else 'the usual rules'}")

        # Reference feedback: before touching full-res pixels, learn a bounded set of ordinary
        # edit-slider nudges from the reference look. This captures "make this image feel like
        # that one" as reusable settings rather than a one-off color-transfer result.
        ref_feedback_note = None
        ref_proxy = None
        reference_comp_settings: dict[str, dict[str, float]] = {}
        if cfg.reference:
            try:
                from .edit.ops import apply_ops
                from .edit.reference import (
                    bottom_gradient_to_reference,
                    midground_lift_to_reference,
                    mountain_highlight_to_reference,
                    top_gradient_to_reference,
                    tune_regions_to_reference,
                    tune_settings_to_reference,
                )

                ref_proxy = self._get_ref_proxy()
                globally_rendered = apply_ops(proxy.rgb, global_settings)
                tuned, feedback = tune_settings_to_reference(
                    proxy.rgb, ref_proxy.rgb, global_settings,
                    strength=cfg.reference_strength, passes=5,
                )
                global_settings = tuned
                globally_rendered = apply_ops(proxy.rgb, global_settings)
                moves = feedback.get("moves", [])
                before_loss = float(feedback.get("before_loss", 0.0))
                after_loss = float(feedback.get("after_loss", before_loss))
                if moves and after_loss < before_loss:
                    preview = ", ".join(str(m) for m in moves[:5])
                    if len(moves) > 5:
                        preview += ", ..."
                    ref_feedback_note = (
                        f"reference feedback → {os.path.basename(cfg.reference)} "
                        f"({before_loss:.3f}→{after_loss:.3f}; {preview})")
                else:
                    ref_feedback_note = (
                        f"reference feedback → {os.path.basename(cfg.reference)} "
                        f"({before_loss:.3f}→{after_loss:.3f}; no slider change needed)")
                region_settings, region_feedback = tune_regions_to_reference(
                    globally_rendered, ref_proxy.rgb, region_settings, resolved.union,
                    strength=cfg.reference_strength, passes=3,
                )
                # Re-enforce region policies: the tuner can re-introduce ops the rails already
                # dropped (e.g. temp on snow). Hard rails must win over reference matching.
                notes_extra.extend(policies.enforce(region_settings, self.meta, owners=owners))
                if region_feedback:
                    parts = []
                    for item in region_feedback[:3]:
                        moves = ", ".join(str(m) for m in item.get("moves", [])[:3])
                        parts.append(f"{item.get('name')} {item.get('before_loss', 0):.3f}→"
                                     f"{item.get('after_loss', 0):.3f} ({moves})")
                    if len(region_feedback) > 3:
                        parts.append("...")
                    notes_extra.append("reference regional feedback: " + "; ".join(parts))
                if "sky" in resolved.union:
                    top_settings, top_report = top_gradient_to_reference(
                        globally_rendered, ref_proxy.rgb, strength=cfg.reference_strength)
                    if top_settings:
                        reference_comp_settings["reference_sky_grad"] = top_settings
                        moves = ", ".join(f"{k} {fmt:+.1f}" for k, fmt in top_settings.items())
                        notes_extra.append(
                            "reference sky gradient: "
                            f"top luminance {top_report['before_top']:.2f}→"
                            f"{top_report['reference_top']:.2f} ({moves})")
                bottom_settings, bottom_report = bottom_gradient_to_reference(
                    globally_rendered, ref_proxy.rgb, strength=cfg.reference_strength)
                if bottom_settings:
                    reference_comp_settings["reference_foreground_lift"] = bottom_settings
                    moves = ", ".join(f"{k} {fmt:+.1f}" for k, fmt in bottom_settings.items())
                    notes_extra.append(
                        "reference foreground lift: "
                        f"lower luminance {bottom_report['before_bottom']:.2f}→"
                        f"{bottom_report['reference_bottom']:.2f} ({moves})")
                mid_settings, mid_report = midground_lift_to_reference(
                    globally_rendered, ref_proxy.rgb, strength=cfg.reference_strength)
                if mid_settings:
                    reference_comp_settings["reference_midground_lift"] = mid_settings
                    moves = ", ".join(f"{k} {fmt:+.1f}" for k, fmt in mid_settings.items())
                    notes_extra.append(
                        "reference midground lift: "
                        f"mid luminance {mid_report['before_mid']:.2f}→"
                        f"{mid_report['reference_mid']:.2f} ({moves})")
                mountain_settings, mountain_report = mountain_highlight_to_reference(
                    globally_rendered, ref_proxy.rgb, strength=cfg.reference_strength)
                if mountain_settings:
                    reference_comp_settings["reference_mountain_highlight"] = mountain_settings
                    moves = ", ".join(f"{k} {fmt:+.1f}" for k, fmt in mountain_settings.items())
                    notes_extra.append(
                        "reference mountain highlight: "
                        f"snow p90 {mountain_report['before_p90']:.2f}→"
                        f"{mountain_report['reference_p90']:.2f} ({moves})")
            except Exception as e:
                ref_feedback_note = f"reference feedback skipped ({e})"

        full_hw = (img.height, img.width)
        if self.light_cfg:
            notes_extra.append(
                f"sun glow: light at {light.cx:.2f}, {light.cy:.2f} from the {light.source}" if light
                else "sun glow: no light source found, none added")
        moves_for_photo = self.compose_moves
        if auto_active and cfg.compose:
            owned_masks = {r.name: r.mask for r in resolved.regions}
            shaped = compose.goal_moves(proxy.rgb, owned_masks, target, auto_scene,
                                        self.auto_cfg.get("moves", {}), strength, limits, global_settings, region_settings)
            # The ordinary sky gradient should follow the ridge too when Auto deepens the sky.
            moves_for_photo = [replace(m, within=("sky", "cloud")) if m.name == "sky_grad" and not m.within
                               else m for m in self.compose_moves]
            moves_for_photo.extend(m for m in shaped if cfg.vignette or m.name != "auto_frame_vignette")
        line = waterline = None
        if cfg.backend != "stub" and any(move.at == "horizon" for move in moves_for_photo):
            line = geometry.horizon_position(resolved.union, geometry.config(self.rules))
        if cfg.backend != "stub" and any(move.at == "waterline" for move in moves_for_photo):
            waterline = geometry.horizon_position(resolved.union, geometry.config(self.rules), only="waterline")
        shape_masks = {r.name: r.mask for r in resolved.regions} if any(m.within for m in moves_for_photo) else None
        comp_settings = compose.settings_for(moves_for_photo, resolved.union, cfg.intensity, light, line, shape_masks,
                                             waterline)
        if auto_active:
            for move in moves_for_photo:
                if move.goal_scaled and move.name in comp_settings:
                    settings = ", ".join(f"{k} {v:+.3g}" for k, v in comp_settings[move.name].items())
                    notes_extra.append(f"Auto shaped light ({move.name}): {settings}.")
        comp_settings.update(reference_comp_settings)
        if adj_plan is not None:    # a place the user named is a layer of its own, like a vignette (F18)
            comp_settings.update({instructions.LAYER + name: delta for name, delta in adj_plan.layers.items()})
            comp_settings.update({instructions.LAYER + name + "/guarded": g[0] for name, g in adj_plan.guarded.items()})

        if cfg.control_locks:
            global_settings.update(cfg.control_locks)
            notes_extra.append("Held controls: " + ", ".join(
                f"{op} {value:+g}" for op, value in cfg.control_locks.items()))
        selected_masks = []
        if cfg.mask_layers:
            from .segment import selections
            selected_masks, mask_notes = selections.plan(cfg.mask_layers, path, cfg.profile_dir, resolved.regions,
                                                         self.meta, proxy.rgb.shape[:2])
            notes_extra.extend(mask_notes)
            comp_settings.update({name: settings for name, _, settings in selected_masks})

        out_rgb = None
        gate_src = None   # the oversaturation gate's reference, when it is not the plain source
        guard_note = None
        # Banding-gate state, threaded from the remediation decision (inside `if do_apply:`) to
        # the final post-reference-match reassessment (outside it) — must exist even when
        # do_apply is False, since that final block runs unconditionally on this path.
        band_smooth = None
        band_s_small = None
        band_remediated = False
        band_pre_score = 0.0
        band_reduce_factor = None
        residual_banding: tuple[float, str, bool] | None = None
        stage_started = time.perf_counter()
        if do_apply:
            # Night sky (F31): stuck pixels and the sky's gradient are corrections of the capture. They
            # are made once, to the decoded photo, before every region, the global pass and the checks.
            if global_settings.get("hot_pixels") or global_settings.get("sky_gradient"):
                img, night_notes = night.correct(img, proxy, resolved.regions, global_settings, self.night_cfg, self.meta)
                notes_extra += night_notes
            guide = luma(img.rgb)  # full-res structure reference for edge-aware mask feathering
            adaptive = self._adaptive()   # F136: None with the setting off
            feather_kw = {"adaptive": adaptive} if adaptive else {}   # handed on only when on: calls with the setting off are as before
            regions_apply = []
            if adj_plan is not None:
                for group, concept, touched in zip(adj_plan.groups, adj_plan.feather, adj_plan.touched):
                    cells = [(fmask, region_settings.get(cell.name) or {}) for cell, fmask in group]
                    if not touched:
                        cells = [(fmask, s) for fmask, s in cells if s]
                        if not cells:
                            continue
                    feather_px = meta_for(concept, self.meta).feather_px
                    entry = [(build_alpha(fmask, full_hw, feather_px, guide=guide, **feather_kw), s) for fmask, s in cells]
                    regions_apply.append(entry if touched else entry[0])
            else:
                for r in apply_regions:  # priority-descending
                    s = region_settings.get(r.name)
                    if not s:
                        continue
                    cm = meta_for(r.name, self.meta)
                    alpha = build_alpha(r.mask, full_hw, cm.feather_px, guide=guide, **feather_kw)
                    regions_apply.append((alpha, s))
            comp = compose.plan(moves_for_photo, resolved.union, full_hw, cfg.intensity, light, line,
                                {name: cm.feather_px for name, cm in self.meta.items()}, guide, shape_masks, waterline)
            guard_mask, guard_pct, held = self._build_guard(
                resolved.union, full_hw, global_settings, guide,
                always=bool(adj_plan is not None and adj_plan.guarded) or "richer" in style.intent)
            chroma_mask = guard_mask if held or "richer" in style.intent else None
            if adj_plan is not None:
                for name, delta in adj_plan.layers.items():
                    alpha = instructions.place_alpha(instructions.layer_spec(name, self.vocab()), full_hw, light,
                                                     adj_plan.sizes.get(name, 1.0))
                    if name in adj_plan.guarded and guard_mask is not None:   # the guarded part holds the limits
                        comp += [(instructions.LAYER + name, alpha * (1.0 - guard_mask), delta),
                                 (instructions.LAYER + name + "/guarded", alpha * guard_mask, adj_plan.guarded[name][0])]
                    else:
                        comp.append((instructions.LAYER + name, alpha, delta))
            if not held:        # the mask was made only for the layers: the global pass gets none
                guard_mask = None
            if "reference_sky_grad" in reference_comp_settings:
                comp.append((
                    "reference_sky_grad",
                    linear_alpha(full_hw, frm="top", coverage=0.58),
                    reference_comp_settings["reference_sky_grad"],
                ))
            if "reference_foreground_lift" in reference_comp_settings:
                comp.append((
                    "reference_foreground_lift",
                    linear_alpha(full_hw, frm="bottom", coverage=0.62),
                    reference_comp_settings["reference_foreground_lift"],
                ))
            if "reference_midground_lift" in reference_comp_settings:
                comp.append((
                    "reference_midground_lift",
                    self._midground_band(full_hw),
                    reference_comp_settings["reference_midground_lift"],
                ))
            if "reference_mountain_highlight" in reference_comp_settings:
                comp.append((
                    "reference_mountain_highlight",
                    _vertical_band_alpha(full_hw, top=0.30, peak=0.47, bottom=0.66),
                    reference_comp_settings["reference_mountain_highlight"],
                ))
            gate_report: dict = {}
            # What the oversaturation gate compares against. With noise reduction on, that is the
            # denoised source (see apply_image). It is the same for every render of this photo
            # (the banding re-render, the gate after a reference match), so it is made once.
            gate_src = None
            if chroma_max is not None and global_settings.get("denoise", 0.0):
                gate_src = ops.denoise(img.rgb.astype(np.float32), global_settings["denoise"],
                                       global_settings.get("denoise_stars", 0.0))
            if chroma_max is not None and pick is not None:
                # The gate compares with the source AS THE PICK SHOWS IT: against the plain source it would take
                # the correction back on every colour the cast had made grey (up to 15 of 255).
                gate_src = ops.light(gate_src if gate_src is not None else img.rgb.astype(np.float32),
                                     pick.temp, pick.tint)
            out_rgb = apply_image(
                img.rgb, regions_apply, global_settings,
                compositional=[(a, s) for _n, a, s in comp],
                guard_mask=guard_mask, guard_ops=self.guard_ops,
                chroma_max_increase=chroma_max,
                chroma_neutral_allowance=chroma_neutral_allowance,
                protect_chroma=chroma_mask,
                palette=palette_arg, report=gate_report,
                on_stage=on_stage, highlight_hold=self.highlight_hold,
                chroma_reference=gate_src, on_step=on_step,
            )
            if guard_mask is not None:
                guard_note = f"skin-safe guard: held {'/'.join(held)} off {guard_pct * 100:.0f}% of frame"
            if global_settings.get("highlight_detail", 0.0) and global_settings.get("highlight_rolloff", 0.0):
                notes_extra.append("highlight detail: the roll-off held the brightest tones by the level around them, "
                                   "so faint cloud and snow texture keep their contrast")
            held_white = gate_report.get("highlight_held", 0.0)
            if held_white > 0.005:
                # Two numbers: what was blown, and how much of the frame the soft shoulder below
                # it eased back. The second is much larger on a bright frame.
                blown = gate_report.get("highlight_blown", 0.0)
                what = (f"{blown * 100:.0f}% of the frame is blown in the source and stays white"
                        if blown >= 0.005 else "nothing in the frame is blown in the source")
                notes_extra.append(
                    f"highlight hold: {what}; {held_white * 100:.0f}% of the frame was eased back toward its "
                    "source brightness")
            limited = gate_report.get("chroma_limited", 0.0)
            if limited > 0.005:
                notes_extra.append(f"oversaturation gate: pulled chroma back on {limited * 100:.0f}% of frame")

            # Banding gate (spec Phase 1): detect posterization in smooth regions of the EDITED
            # output; if present, reduce every luma-stretch op and re-apply ONCE. The remediation
            # decision must happen HERE (before any reference-match finishing runs, since it needs
            # to re-render with damped settings) — but the FINAL verdict is deferred until after
            # reference matching (below), which is the last thing to touch out_rgb and can
            # reintroduce banding in the same smooth regions just remediated (mirrors why
            # chroma_guard is re-run post-reference-match, see that block's comment). Measured on
            # downscaled copies so it's cheap; the source smoothness mask is computed once and
            # reused across every assess() call this photo (it depends only on the unchanged
            # source), never recomputed per candidate.
            if self.banding:
                band_s_small = downscale_long_edge(Image(rgb=img.rgb), self.remedy_cfg["metric_long_edge"]).rgb
                band_smooth = banding.smooth_region_mask(luma(band_s_small))
                e_small = downscale_long_edge(Image(rgb=out_rgb), self.remedy_cfg["metric_long_edge"]).rgb
                bscore, baction, _cov = banding.assess(
                    band_s_small, e_small, self.banding, smooth=band_smooth)
                if baction in ("reduce", "fail"):
                    red = self.remedy_cfg["fail_strength"] if baction == "fail" else self.remedy_cfg["reduce_strength"]

                    gs2 = banding.damp_settings(global_settings, red)
                    gs2.update(cfg.control_locks)
                    regions2 = [[(a, banding.damp_settings(s, red)) for a, s in e]
                                if isinstance(e, list) else (e[0], banding.damp_settings(e[1], red))
                                for e in regions_apply]
                    out_rgb = apply_image(
                        img.rgb, regions2, gs2,
                        compositional=[(a, s) for _n, a, s in comp],
                        guard_mask=guard_mask, guard_ops=self.guard_ops,
                        chroma_max_increase=chroma_max,
                        chroma_neutral_allowance=chroma_neutral_allowance,
                        protect_chroma=chroma_mask,
                        palette=palette_arg, report={},
                        on_stage=on_stage, highlight_hold=self.highlight_hold,
                        chroma_reference=gate_src, on_step=on_step,
                    )
                    # The sidecar must report the settings that actually rendered the pixels —
                    # swap in the damped values so the JSON matches the output, not the plan.
                    global_settings = gs2
                    region_settings = {
                        k: banding.damp_settings(s, red) for k, s in region_settings.items()
                    }
                    band_remediated = True
                    band_pre_score = bscore
                    band_reduce_factor = red
                elif baction == "warn" and not (selected_masks or cfg.reference or global_settings.get("lut")):
                    # No remediation to attempt and nothing left that could still change out_rgb
                    # (no reference match queued) — this IS the final verdict; report it now. When
                    # cfg.reference IS set, defer: reference matching could still change the final
                    # banding state, so let the post-reference reassessment below decide.
                    notes_extra.append(f"banding watch: smooth-region banding {bscore:.2f} (dither applied)")
                    residual_banding = (bscore, baction, False)

            if selected_masks:
                # A bright selection can trip banding remediation or move global contrast.
                # Freeze the baseline first. Re-render with manual masks claiming pixels
                # before the regular regions, then keep only the explicitly touched area.
                affected = np.zeros(full_hw, bool)
                manual = selections.composite(selected_masks, full_hw, affected)
                named = regions2 if band_remediated else regions_apply
                selected = apply_image(
                    img.rgb, chain(manual, named), global_settings,
                    compositional=[(a, s) for _n, a, s in comp],
                    guard_mask=guard_mask, guard_ops=self.guard_ops,
                    chroma_max_increase=chroma_max,
                    chroma_neutral_allowance=chroma_neutral_allowance,
                    protect_chroma=chroma_mask, palette=palette_arg,
                    on_stage=on_stage, highlight_hold=self.highlight_hold,
                    chroma_reference=gate_src, on_step=on_step,
                )
                np.copyto(selected, out_rgb, where=~affected[..., None])
                out_rgb = selected
                del affected, manual, selected
                notes_extra.append("Manual masks take priority over named regions inside the selection.")

        # Optional finishing grade: match the look of a reference photo (degrades safely).
        ref_note = None
        if do_apply and out_rgb is not None and cfg.reference:
            try:
                from .edit.ops import apply_ops
                from .edit.reference import (
                    bottom_gradient_to_reference,
                    color_transfer,
                    midground_lift_to_reference,
                    mountain_highlight_to_reference,
                )

                if ref_proxy is None:
                    ref_proxy = self._get_ref_proxy()
                finish_strength = min(float(cfg.reference_strength), self.reference_cfg["max_finish_strength"])
                out_rgb = color_transfer(out_rgb, ref_proxy.rgb, finish_strength)
                ref_note = (f"reference match → {os.path.basename(cfg.reference)} "
                            f"(strength {finish_strength:.2f})")
                edit_proxy = downscale_long_edge(Image(rgb=out_rgb), ref_proxy.long_edge)
                post_lift, post_lift_report = bottom_gradient_to_reference(
                    edit_proxy.rgb, ref_proxy.rgb, strength=cfg.reference_strength * 0.85)
                if post_lift:
                    alpha = linear_alpha(out_rgb.shape[:2], frm="bottom", coverage=0.62)
                    lifted = apply_ops(out_rgb, post_lift)
                    out_rgb = out_rgb * (1.0 - alpha[..., None]) + lifted * alpha[..., None]
                    moves = ", ".join(f"{k} {v:+.1f}" for k, v in post_lift.items())
                    notes_extra.append(
                        "post-reference foreground lift: "
                        f"lower luminance {post_lift_report['before_bottom']:.2f}→"
                        f"{post_lift_report['reference_bottom']:.2f} ({moves})")
                post_mid, post_mid_report = midground_lift_to_reference(
                    edit_proxy.rgb, ref_proxy.rgb, strength=cfg.reference_strength * 0.85)
                if post_mid:
                    alpha = self._midground_band(out_rgb.shape[:2])
                    lifted = apply_ops(out_rgb, post_mid)
                    out_rgb = out_rgb * (1.0 - alpha[..., None]) + lifted * alpha[..., None]
                    moves = ", ".join(f"{k} {v:+.1f}" for k, v in post_mid.items())
                    notes_extra.append(
                        "post-reference midground lift: "
                        f"mid luminance {post_mid_report['before_mid']:.2f}→"
                        f"{post_mid_report['reference_mid']:.2f} ({moves})")
                post_mountain, post_mountain_report = mountain_highlight_to_reference(
                    edit_proxy.rgb, ref_proxy.rgb, strength=cfg.reference_strength * 0.85)
                if post_mountain:
                    alpha = _vertical_band_alpha(out_rgb.shape[:2], top=0.30, peak=0.47, bottom=0.66)
                    lifted = apply_ops(out_rgb, post_mountain)
                    out_rgb = out_rgb * (1.0 - alpha[..., None]) + lifted * alpha[..., None]
                    moves = ", ".join(f"{k} {v:+.1f}" for k, v in post_mountain.items())
                    notes_extra.append(
                        "post-reference mountain highlight: "
                        f"snow p90 {post_mountain_report['before_p90']:.2f}→"
                        f"{post_mountain_report['reference_p90']:.2f} ({moves})")
                # Reference transfer runs AFTER apply, so re-run the safety gates over it — a
                # match can re-introduce oversaturation/cast that the first gate already cleared.
                if self.highlight_hold is not None:   # the match can grey the held whites again
                    out_rgb, _ = gates.highlight_hold(img.rgb.astype(np.float32), out_rgb, *self.highlight_hold)
                if chroma_max is not None:
                    out_rgb, rlim = gates.chroma_guard(
                        gate_src if gate_src is not None else img.rgb.astype(np.float32), out_rgb,
                        max_increase=chroma_max, protect=chroma_mask)
                    out_rgb = np.clip(out_rgb, 0.0, 1.0)
                    if rlim > 0.005:
                        notes_extra.append(
                            f"post-reference gate: pulled chroma back on {rlim * 100:.0f}% of frame")
            except Exception as e:
                ref_note = f"reference match skipped ({e})"

        # A full black and white ends neutral (F24). Two steps after the global pass work against
        # the colour source and can hand a little of its colour back: the highlight hold and a
        # reference match. Every pixel is set to its own luma, so the tone they made stays.
        if bw_full and out_rgb is not None:
            out_rgb = np.repeat(luma(out_rgb)[..., None], 3, axis=-1)

        # Clean backdrop (F34): the light background of the finished picture is evened out and taken to the set white,
        # after the gates and a reference match, before a LUT. Outside the soft edge of the backdrop no pixel changes.
        # The review check below reads the result; the banding verdict does not (it reads a flat backdrop as a plateau).
        backdrop_report = None
        if do_apply and out_rgb is not None and self.backdrop_cfg is not None:
            small = downscale_long_edge(Image(rgb=out_rgb), cfg.analysis_long_edge)
            if given_proxy:
                small = resize_to(small, *proxy.rgb.shape[:2])
            keep = None
            if cfg.backend != "stub" and small.rgb.shape[:2] == resolved.shape:
                # What a model found is never backdrop. The stub's subject is an oval in the middle of every frame.
                found = [resolved.union[n] for n in self.backdrop_cfg["keep"] if n in resolved.union]
                keep = np.logical_or.reduce(found) if found else None
            out_rgb, backdrop_report, _weight = backdrop_mod.even(out_rgb, self.backdrop_cfg, keep=keep, small=small.rgb)
            if backdrop_report["applied"]:
                lo, hi = backdrop_report["level"]
                glo, ghi = backdrop_report["gain"]
                notes_extra.append(
                    f"backdrop: {backdrop_report['coverage'] * 100:.0f}% of the frame evened out and taken to "
                    f"{backdrop_report['white'] * 255:.0f} of 255; it was {lo * 255:.0f} to {hi * 255:.0f} "
                    f"(gain {glo:.2f} to {ghi:.2f})"
                    + ("; where it needed more than the limit it stays darker" if backdrop_report["limited"] else ""))
            else:
                notes_extra.append(f"backdrop: nothing changed, {backdrop_report['why']}")

        # A LUT file (F25) is laid over the finished picture: after the gates and after a reference
        # match, which judged and shaped the edit, not the LUT. The banding verdict and the review
        # check below read the result.
        if do_apply and out_rgb is not None and global_settings.get("lut", 0.0):
            shift = self.lut.shift      # made on first use, here and not in a strip thread
            out_rgb = par.rows(lambda a: ops.lut_map(a, shift, global_settings["lut"], self.lut.lo, self.lut.hi),
                               out_rgb)

        # Final banding verdict — deliberately AFTER reference matching (if any), on whatever
        # out_rgb actually is now. Runs whenever the gate is on and either remediation touched
        # the pixels or a reference match could have (cfg.reference): those are the only ways
        # out_rgb can differ from what the FIRST assess() already judged, so a "pass"-and-untouched
        # photo doesn't pay for a second identical assessment. Reuses band_smooth/band_s_small
        # (the source doesn't change) — never recomputes the smoothness mask.
        if self.banding and band_smooth is not None and (band_remediated or selected_masks or cfg.reference or global_settings.get("lut")):
            e_final_small = downscale_long_edge(Image(rgb=out_rgb), self.remedy_cfg["metric_long_edge"]).rgb
            final_score, final_action, _ = banding.assess(
                band_s_small, e_final_small, self.banding, smooth=band_smooth)
            if band_remediated:
                notes_extra.append(
                    f"banding gate: smooth-region banding {band_pre_score:.2f}→{final_score:.2f}; "
                    f"reduced luma-stretch ops {int((1 - band_reduce_factor) * 100)}% and re-applied")
            elif final_action == "warn":
                notes_extra.append(
                    f"banding watch: smooth-region banding {final_score:.2f} (dither applied)")
            if final_action != "pass":
                residual_banding = (final_score, final_action, band_remediated)

        # F132: Simple checks what it ships. The full-size render is judged against the decoded source;
        # a failing one is blended back toward it, as quality_runner.render_safe does. Before the hide
        # step, so a hidden area stays hidden. Auto's own renders have their own check.
        preserve_terms = (self.rules.get("quality_gate", {}) or {}).get(
            "preserve_terms", _DEFAULT_PRESERVE_TERMS)
        preserve = (bool(cfg.prompt) and any(t in cfg.prompt.lower() for t in preserve_terms)) or \
            self.looks.get(look, looks_mod.Look()).preserve_exposure
        fault_audit = None
        if cfg.fault_check and do_apply and out_rgb is not None and not auto_active \
                and out_rgb.shape == decoded.rgb.shape:
            fault_started = time.perf_counter()
            hand = bool(self.adjustments or adjustments or cfg.control_locks or cfg.mask_layers
                        or cfg.neutral is not None or cfg.wb is not None)
            fault_limits = {**self.style_safety, "preserve_exposure": preserve or "darker" in style.intent,
                            "richer": "richer" in style.intent}
            out_rgb, fault_audit = _pull_back(decoded.rgb, out_rgb, self._fault_masks(resolved, raw),
                                              fault_limits, "hand" if hand else None, bw_full)
            stage_timings["fault_check"] = (time.perf_counter() - fault_started) * 1000
            names = ", ".join(fault_audit["failures"])
            if fault_audit["held"] == "hand":
                notes_extra.append(f"fault check: the photo fails {names}; not pulled back, it carries your own edits")
            elif fault_audit["held"] == "source":
                notes_extra.append(f"fault check: not judged, the original fails {names}")
            elif fault_audit["held"]:
                notes_extra.append(f"fault check: the photo fails {names} at every strength; exported as edited")
            elif fault_audit["strength"] < 1.0:
                notes_extra.append(f"fault check: the photo failed {names}; {fault_audit['strength']:.0%} of the edit "
                                   "was kept, blended with the original")

        # Hide on request (F22): the last pixel step of apply, on the full-size picture, only for the kinds the user
        # named. Every hidden region goes into the sidecar. Nothing here generates content.
        if do_apply and out_rgb is not None and to_hide:
            method = cfg.hide_method or self.reveal.hide.method
            out_rgb, boxes = hide_mod.apply(out_rgb, [m for _f, m in to_hide], self.reveal.hide, method)
            reveal_rep.hidden = [HiddenRegion(kind=f.kind, label=f.label, box=list(b), method=method, trace=hide_mod.TRACE[method])
                                 for (f, _m), b in zip(to_hide, boxes)]
            what = ", ".join(f"{n} {k}" for k, n in Counter((f.label or f.kind) for f, _m in to_hide).items())
            notes_extra.append(f"hidden on request: {what}, by {method}"
                               + ("; it keeps a trace of what was there" if hide_mod.TRACE[method] else "; nothing under it is copied into the fill")
                               + ". The area is the finding grown by a margin; nothing is generated, and the source is unchanged")
        if reveal_rep is not None and cfg.hide and not do_apply and to_hide:   # a dry run has no picture to hide in
            reveal_rep.hide_note = (f"hide asked for {', '.join(cfg.hide)}: {len(to_hide)} found, nothing was hidden "
                                    "because this was a dry run (no picture was made)")
        if reveal_rep is not None and reveal_rep.hide_note:
            notes_extra.append(reveal_rep.hide_note)
        stage_timings["apply_finish"] = (time.perf_counter() - stage_started) * 1000
        if on_stage is not None and out_rgb is not None:
            on_stage("final_float", out_rgb)
        stage_started = time.perf_counter()
        # Post-edit safety assessment — measured on the EDITED output, not the source. Drives
        # the review queue + quality score (Codex review: review gate must read edited output).
        post_stats = None
        post_regions: dict = {}
        quality_score, needs_review, review_reason, warnings = 1.0, False, "", []
        ridge = None
        if do_apply and out_rgb is not None:
            post_proxy = downscale_long_edge(Image(rgb=out_rgb), cfg.analysis_long_edge)
            if given_proxy:
                post_proxy = resize_to(post_proxy, *proxy.rgb.shape[:2])
            # Same masks as the source stats, so the sidecar shows per-region pre→post luma
            # (the diagnostics the dark-RAW investigation lacked). Masks are proxy-res; the
            # post proxy has the proxy's shape by construction — guard anyway.
            same_shape = post_proxy.rgb.shape[:2] == proxy.rgb.shape[:2]
            post_stats, post_regions = stats_mod.compute(
                post_proxy, resolved.union if same_shape else {},
                resolved_coverages if same_shape else None)
            thresholds = self.quality_gate
            if auto_active:
                thresholds = {**(thresholds or {}), **{k: safety[k] for k in ("clip_budget", "shadow_clip_budget")}}
            quality_score, needs_review, review_reason, warnings = gates.assess(
                gstats, post_stats, gate_report.get("chroma_limited", 0.0), thr=thresholds,
                preserve_exposure=preserve or "darker" in style.intent, richer="richer" in style.intent)
            check_auto = bool(auto_active or (self.auto_cfg and auto_strength == 0))
            if same_shape and (check_auto or {"sky", "cloud"} & resolved.union.keys()):
                # Compare the same decode and resize on both sides. The RAW analysis proxy may
                # differ slightly from the full development along an otherwise untouched ridge.
                reference = resize_to(downscale_long_edge(decoded, cfg.analysis_long_edge),
                                      *post_proxy.rgb.shape[:2]) if given_proxy else proxy
                if check_auto:
                    masks = self._fault_masks(resolved, raw)
                    limits = {**safety, "preserve_exposure": auto_active, "richer": auto_active,
                              "auto_checks": auto_active}
                    check = quality.assess_pixels(reference.rgb, post_proxy.rgb, masks, limits)
                    ridge = check["metrics"].get("sky_edge_halo")
                    kept = _retry_inputs if _retry_inputs is not None else {}
                    if not auto_active:
                        kept["simple"] = post_proxy.rgb     # strength 0 is the Simple render
                    kept["check"] = (reference.rgb, post_proxy.rgb, masks, limits)
                    added, inherited = quality.added_faults(*kept["check"], kept.get("simple"), first=check)
                    auto_audit["fault_check"] = {"failures": added, "inherited": inherited,
                                                 "sky_edge_halo": ridge}
                    if inherited:
                        notes_extra.append(f"Auto fault check: the Simple edit already fails "
                                           f"{', '.join(inherited)}; not counted against Auto.")
                else:
                    ridge = quality.sky_edge_halo(luma(reference.rgb), luma(post_proxy.rgb),
                                                  resolved.union, self.style_safety)
                if ridge is not None and ridge > self.style_safety["ridge_delta"]:
                    warning = f"light halo along sky edge ({ridge:.3f})"
                    warnings = [*warnings, warning]
                    review_reason = "; ".join(filter(None, (review_reason, warning)))
                    needs_review = True
            if fault_audit is not None and fault_audit["held"] in ("hand", "unresolved"):
                reason = "fault check: " + ", ".join(fault_audit["failures"])
                needs_review = True
                review_reason = "; ".join(filter(None, (review_reason, reason)))
        subject_colour = None
        if cfg.colour_report and post_stats is not None and same_shape:     # F34: the colour report reads this
            subject_colour = consistency.subject_colour(
                post_proxy.rgb, resolved.union, (self.rules.get("consistency") or {}).get("colour_of", ["subject", "person"]))
        neutral_audit = None
        if pick is not None:       # what the pick did, and where the spot ended (F34)
            neutral_audit = {"temp": round(pick.temp, 3), "tint": round(pick.tint, 3),
                             "rules": [round(was[0], 3), round(was[1], 3)]}
            said = (f"white balance temp {pick.temp:+.1f}, tint {pick.tint:+.1f} "
                    f"(the rules: {was[0]:+.1f}, {was[1]:+.1f})")
            if pick.xy is None:
                notes_extra.append(f"neutral pick: {said}, given for the run")
            else:
                neutral_audit.update(x=round(pick.xy[0], 4), y=round(pick.xy[1], 4), source=list(pick.source))
                line = f"neutral pick at {pick.xy[0]:.3f}, {pick.xy[1]:.3f}: {said}; the spot was " + \
                       ", ".join(f"{v:.0f}" for v in pick.source) + " of 255"
                if post_stats is not None and same_shape:
                    after = [round(float(v) * 255.0, 1)
                             for v in neutral_mod.spot_mean(post_proxy.rgb, pick.xy, self.neutral_cfg["patch"])]
                    off = round(max(after) - min(after), 1)
                    neutral_audit.update(result=after, off=off)
                    line += " and is " + ", ".join(f"{v:.0f}" for v in after)
                    if off > 1:
                        line += f", {off:.1f} from neutral: something after the white balance adds colour there"
                notes_extra.append(line)
        if residual_banding is not None:
            bscore, baction, was_remediated = residual_banding
            warnings = list(warnings) + [f"smooth-region banding {bscore:.2f} ({baction})"]
            if baction in ("reduce", "fail"):
                cap = self.remedy_cfg["reduce_score_cap"] if baction == "reduce" else self.remedy_cfg["fail_score_cap"]
                quality_score = min(quality_score, cap)
                needs_review = True
                band_reason = f"residual smooth-region banding {bscore:.2f}"
                review_reason = f"{review_reason}; {band_reason}" if review_reason else band_reason
            elif baction == "warn" and was_remediated:
                # The gate already damped+reapplied once and STILL lands in "warn" — it worked
                # hard, same as gates.py's "oversaturation gate worked hard" pattern, which also
                # applies a small penalty rather than failing hard. A first-pass "warn" (no
                # remediation attempted) stays a pure heads-up with no score impact.
                quality_score = max(0.0, quality_score - 0.05)

        notes = build_notes(gstats, region_stats, resolved.detected)
        if cfg.genre:
            notes.append(f"genre: {cfg.genre}")
        if img.decode_ev:
            notes.append(f"raw develop: {cfg.raw_mode} {img.decode_ev:+.2f} EV at decode")
        if proxy.decode_info.get("half_size"):
            notes.append("fast analysis: the edit was decided on the half-size development of the RAW file")
        lens_rep = (img.decode_info or {}).get("lens")
        if lens_rep:
            parts = [f"{c} {r['corner_px']:+.1f} px" + ("" if r["applied"] else " (left, below 0.3 px)")
                     for c, r in lens_rep.items()]
            notes.append("lens: colour fringe at the frame corner " + ", ".join(parts))
        di = img.decode_info or {}
        vg = di.get("vignette")
        if vg:
            if vg["applied"]:
                b = vg["bucket"]
                notes.append(f"lens: corners brightened +{vg['corner_ev']:.2f} EV (profile of {vg['frames']} photos, "
                             f"{b[0]:.0f}-{b[1]:.0f} mm f/{b[2]:.1f}-{b[3]:.0f})")
            else:
                notes.append(f"lens: vignette left as decoded ({vg['reason']})")
        if di.get("highlight") == "recover":
            notes.append(f"raw recover: {di['recover_clipped'] * 100:.1f}% of the frame had a clipped channel; "
                         f"rebuilt from LibRaw's blend decode, {di['recover_top']:.2f} times the old white "
                         "mapped to white")
        elif di.get("recover_skipped"):
            notes.append(f"raw recover: not applied, {di['recover_skipped']}")
        for name, pre_r in region_stats.items():  # where did the brightness actually move?
            post_r = post_regions.get(name)
            if post_r is not None:
                notes.append(f"{name}: luma {pre_r.lum:.2f} → {post_r.lum:.2f}")
        if intent_note:
            notes.append(intent_note)
        if region_ref_note:
            notes.append(region_ref_note)
        if palette_note:
            notes.append(palette_note)
        if guard_note:
            notes.append(guard_note)
        if ref_feedback_note:
            notes.append(ref_feedback_note)
        notes.extend(notes_extra)
        if ref_note:
            notes.append(ref_note)
        warnings = list(warnings)
        if needs_review:
            notes.append(f"⚠ needs review: {review_reason}")
        # arbitrated coverage + segmenter confidence per region, for the sidecar audit trail
        region_meta = {r.name: (float(r.coverage), float(r.score)) for r in apply_regions}
        result = emit.build_result(
            image_name=os.path.basename(path),
            scene=auto_scene or sc.finer or sc.name,
            confidence=auto_audit.get("confidence", sc.confidence),
            style=cfg.style,
            brief=brief,
            detected=resolved.detected + (adj_plan.detected if adj_plan else []),
            gstats=gstats,
            region_stats=region_stats,
            global_settings=global_settings,
            region_settings=region_settings,
            compositional=comp_settings,
            notes=notes,
            region_meta=region_meta,
            post_edit_stats=post_stats,
            quality_score=quality_score,
            needs_review=needs_review,
            review_reason=review_reason,
            warnings=warnings,
            batch_group=batch_group,
            post_region_stats=list(post_regions.values()),
            decode_ev=float(img.decode_ev),
            reveal=reveal_rep,
            decider="rules" if ctx.fallback else self.decider.name,
            model=cfg.llm_model if cfg.decider == "llm" and not ctx.fallback else None,
            timing_ms=(time.perf_counter() - t0) * 1000.0,
        )
        stage_timings["assess_result"] = (time.perf_counter() - stage_started) * 1000
        if ctx.fallback:    # cloud refine was asked for and the rules decided this photo (F143)
            # Only a word of the fixed list reaches the sidecar, whatever a decider wrote.
            why = ctx.fallback if ctx.fallback in FALLBACK_REASONS else "error"
            # First: it says who decided, and the app shows the first notes of a sidecar.
            result.notes.insert(0, f"cloud refine: not used, {FALLBACK_REASONS[why]}; the rules decided this photo")
            result.audit["llm_fallback"] = why
        result.adjustments = adjs
        result.geometry = geo
        result.stage_timings_ms.update(stage_timings)
        if fault_audit is not None:
            result.audit["fault_check"] = fault_audit
        result.audit.update(decode_info=getattr(img, "decode_info", {}),
                            source_format=os.path.splitext(path)[1].lower().lstrip("."),
                            decode_injected=image is not None)
        if ridge is not None:
            result.audit["sky_edge_halo"] = ridge
        if style.target:
            result.audit["local_style"] = {"name": style.name, "target": style.target, "pull": style.pull,
                                           "intent": list(style.intent), "tested": style.tested}
        if auto_audit:
            if auto_shoot:
                auto_audit["shoot"] = auto_shoot
            result.audit["auto"] = auto_audit
            if auto_active:
                result.audit["local_style"].update(clip_budget=safety["clip_budget"],
                                                  shadow_clip_budget=safety["shadow_clip_budget"])
        if neutral_audit is not None:
            result.audit["neutral"] = neutral_audit
        if backdrop_report is not None:
            result.audit["backdrop"] = backdrop_report
        if subject_colour is not None:
            result.audit["subject_colour"] = subject_colour
        result.exposure_bias = float(exposure_bias)
        result.wb_bias = [float(wb_bias[0]), float(wb_bias[1])]
        result.audit.update(
            run_config=self.cfg.model_dump(mode="json", exclude=_NOT_STORED),
            run_inputs={k: (os.path.basename(v) if v else None)
                        for k, v in (("reference", cfg.reference),
                                     ("recipe_model", cfg.recipe_model if cfg.decider == "learned" else None))},
            config_digest=self.config_digest)
        if self.lut is not None:   # the file's name and digest, never its folder; `adjust` asks for the file again
            result.audit["run_inputs"]["lut"] = self.lut.name
            result.audit["lut"] = {"name": self.lut.name, "digest": self.lut.digest, "points": self.lut.points}
        return out_rgb, result

    def _fault_masks(self, resolved: ResolvedRegions, raw: list) -> dict:
        """The masks the pixel check reads: the resolved regions, and the sun and lights found with trust."""
        masks = dict(resolved.union)
        for name in ("sun", "lights"):
            trusted = [r.mask for r in raw if r.name == name and r.mask.any()
                       and r.score >= meta_for(name, self.meta).min_score]
            if trusted:
                masks[name] = np.logical_or.reduce(trusted)
        return masks

    def _adaptive(self) -> dict | None:
        """The [masks] keys of the adaptive feather (F136), or None with the setting off."""
        if not self.cfg.adaptive_feather:
            return None
        m = self.rules.get("masks") or {}
        keys = ("wide", "edge_lo", "edge_hi", "near", "blend")
        missing = ["adaptive_" + k for k in keys if "adaptive_" + k not in m]
        if missing:   # the setting is on: say so rather than feather as before without a word
            raise ValueError(f"adaptive_feather is on but [masks] has no {', '.join(missing)}")
        return {k: float(m["adaptive_" + k]) for k in keys}

    def _snap_px(self) -> int:
        return int((self.rules.get("masks") or {}).get("snap_edge_px", 12)) if self.cfg.snap_edges else 0

    def _get_ref_proxy(self) -> Image | None:
        """Decode the reference image ONCE per run (downscaled to analysis size) and cache it.
        Reference-matched batches previously reloaded the same file 2-3x per photo."""
        if not self.cfg.reference:
            return None
        if self.ref_proxy is None:
            self.ref_proxy = downscale_long_edge(
                load_image(self.cfg.reference), self.cfg.analysis_long_edge)
        return self.ref_proxy

    def _reference_concept_features(self, concepts: list[str]) -> dict:
        """Per-concept look of the reference image (M5), segmented + measured ONCE per run and
        cached. Empty dict when no reference / segmentation fails (degrades to global transfer)."""
        if self.ref_feats is not None:
            return self.ref_feats
        self.ref_feats = {}
        if not self.cfg.reference:
            return self.ref_feats
        try:
            ref = self._get_ref_proxy()
            words = list(dict.fromkeys([*concepts, *(w for name in concepts for w in meta_for(name, self.meta).words)]))
            raw = self._segment(ref, concepts, words)
            rr = resolve(raw, concepts, self.meta, ref.rgb.shape[:2])
            self.ref_feats = ref_match.extract_concept_features(ref.rgb, rr.union)
        except Exception:
            self.ref_feats = {}
        return self.ref_feats

    def _hold_layers(self, adj_plan, resolved: ResolvedRegions, light) -> list[str]:
        """The part of every instruction layer (an area mark or a named place) that lies on a guarded
        region the run found (skin, snow) gets the change after that region's policy (F37). Fills
        `adj_plan.guarded`; returns the policy notes. A layer the policies leave alone stays one layer."""
        vocab, notes = self.vocab(), []
        names = [n for n, m in resolved.union.items() if meta_for(n, self.meta).guard_global and m.any()]
        if not vocab.shape_guard or not names:
            return notes
        for name, delta in adj_plan.layers.items():
            alpha = instructions.place_alpha(instructions.layer_spec(name, vocab), resolved.shape, light,
                                             adj_plan.sizes.get(name, 1.0))
            # Only the regions the layer reaches: a face keeps the skin limits, not those of snow elsewhere.
            # A weight of 1e-4 is what apply_image treats as nothing for a whole layer; the same floor is used
            # here per region, so the far tail of a glow does not count as reaching it.
            under = [n for n in names if alpha[resolved.union[n]].max() > 1e-4]
            if not under:
                continue
            held, key = dict(delta), instructions.LAYER + name + "/guarded"
            enforced = policies.enforce({key: held}, self.meta, owners={key: under})
            if enforced:
                on_guarded = np.logical_or.reduce([resolved.union[n] for n in under])
                adj_plan.guarded[name] = (held, float(alpha[on_guarded].sum() / alpha.sum()), under)
                notes += enforced
        return notes

    def _build_guard(self, union: dict, full_hw: tuple[int, int], global_settings: dict,
                     guide: np.ndarray | None = None, always: bool = False):
        """Feathered alpha over the union of guard concepts (skin/face), upsampled to full res.
        Returns (mask | None, coverage_fraction, held_op_names). None when nothing to guard —
        no guard concept present, or the global pass touches none of the guarded ops (`always`:
        the mask is returned anyway, with no held ops, for the guarded part of a layer)."""
        held = sorted(self.guard_ops & set(global_settings))
        if not held and not always:
            return None, 0.0, []
        mask = None
        for name, m in union.items():
            if not meta_for(name, self.meta).guard_global or m is None or not m.any():
                continue
            alpha = build_alpha(m, full_hw, meta_for(name, self.meta).feather_px, guide=guide)
            mask = alpha if mask is None else np.maximum(mask, alpha)
        if mask is None:
            return None, 0.0, []
        return mask, float(mask.mean()), held
