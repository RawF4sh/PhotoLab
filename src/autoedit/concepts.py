"""Load concepts.toml — presets (concept sets) + per-concept metadata."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field


@dataclass
class ConceptMeta:
    name: str
    priority: int = 50
    min_score: float = 0.45
    min_coverage: float = 0.02
    feather_px: float = 0.004  # fraction of long edge
    rule_region: str = ""  # which [scene.region] block applies; defaults to name
    guard_global: bool = False  # protect this region from aggressive global ops (skin-safe guard)
    # Region policy — hard safety rails enforced AFTER the planner (rules OR llm), before apply:
    forbidden_ops: tuple[str, ...] = ()  # ops dropped entirely on this region (e.g. snow: temp)
    max_ops: dict[str, float] = field(default_factory=dict)  # per-op magnitude caps (abs value)

    words: tuple[str, ...] = ()  # additional segmentation prompts for the same object

    def region(self) -> str:
        return self.rule_region or self.name


def default_meta(name: str) -> ConceptMeta:
    return ConceptMeta(name=name, rule_region=name)


def load_concepts(path: str) -> tuple[dict[str, list[str]], dict[str, ConceptMeta]]:
    """Return (presets: name -> [concepts], meta: concept -> ConceptMeta)."""
    with open(path, "rb") as fh:
        data = tomllib.load(fh)

    presets: dict[str, list[str]] = {}
    for name, body in data.get("preset", {}).items():
        presets[name] = list(body.get("concepts", []))

    meta: dict[str, ConceptMeta] = {}
    for name, body in data.get("concept", {}).items():
        meta[name] = ConceptMeta(
            name=name,
            words=tuple(body.get("words", ())),
            priority=int(body.get("priority", 50)),
            min_score=float(body.get("min_score", 0.45)),
            min_coverage=float(body.get("min_coverage", 0.02)),
            # a FRACTION of the long edge despite the name (see ConceptMeta). Clamped: a user
            # writing pixels here (e.g. 12) would otherwise request a frame-sized feather blur.
            feather_px=min(max(float(body.get("feather_px", 0.004)), 0.0), 0.05),
            rule_region=str(body.get("rule_region", name)),
            guard_global=bool(body.get("guard_global", False)),
            forbidden_ops=tuple(body.get("forbidden", [])),
            max_ops={k: float(v) for k, v in body.get("max", {}).items()},
        )
    return presets, meta


# SAM 3's tuning values: what a file without the [segmenter.sam3] table (or a key) gives.
SAM3_DEFAULTS = {"score_threshold": 0.4, "mask_threshold": 0.5, "side_share": 0.25}


def load_sam3_thresholds(path: str) -> dict[str, float]:
    """[segmenter.sam3] of concepts.toml: score_threshold, mask_threshold, side_share."""
    with open(path, "rb") as fh:
        body = tomllib.load(fh).get("segmenter", {}).get("sam3", {})
    return {k: float(body.get(k, v)) for k, v in SAM3_DEFAULTS.items()}


def meta_for(name: str, meta: dict[str, ConceptMeta]) -> ConceptMeta:
    return meta.get(name, default_meta(name))
