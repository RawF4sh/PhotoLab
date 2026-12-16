"""Named local development styles and their optional statistical targets."""

from __future__ import annotations

import math
import re
import tomllib
from dataclasses import dataclass, field, replace

# A Style saved from the user's own edits (F70) is two tables of a profile: [NAME] in styles.toml
# and its goals in targets.toml. A profile file can come from someone else, so every key and value
# of a saved Style is checked and an unknown one refuses the file, as a look file does (F28). The
# limits are constants here, not a config file a profile could loosen.
SAVED_NAME = re.compile(r"[a-z0-9_]{1,40}")
SAVED_KEYS = ("label", "targets", "aim")
RESERVED = ("auto", "natural", "standard", "simple")
GOAL_SCENES = ("landscape", "sunset", "twilight", "daylight", "mist")    # the scenes Auto has goals for
MAX_LABEL = 40
MAX_AIM = 0.5       # an aim lies between a range's near edge (0) and its middle


@dataclass
class Style:
    name: str
    look: str = "natural"
    concepts: list[str] = field(default_factory=list)
    brief: str = ""
    label: str = ""
    target: str = ""
    targets: dict[str, str] = field(default_factory=dict)
    fallback: dict[str, str] = field(default_factory=dict)   # a saved Style (F70): Auto's goals, for the scenes it has none for
    own_aim: float = 0.0     # a saved Style (F70): the aim of its own goals; `aim` stays Auto's, for the goals it borrows
    pull: float = 0.0
    aim: float = 0.0
    limits: dict = field(default_factory=dict)
    intent: tuple = ()
    tested: bool = False
    available: bool = True
    run: dict = field(default_factory=dict)
    moves: dict = field(default_factory=dict)


def _number(value, low, high, key):
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{key} must be between {low} and {high}")
    return float(value)


def load_styles(path: str) -> dict[str, Style]:
    try:
        return _load_styles(path)
    except (TypeError, AttributeError):     # a value of the wrong kind, such as limits = 5 or concepts = 1
        raise ValueError("styles.toml: a value has the wrong type") from None


def _load_styles(path: str) -> dict[str, Style]:
    from .edit.ops import OP_BOUNDS             # here, not at the top: importing this module stays light
    from .edit.style_target import CONTROLS

    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    out = {}
    for name, body in data.items():
        if not isinstance(body, dict):
            raise ValueError(f"{str(name)[:40]!r}: a style must be a table")
        targets = body.get("targets", {})
        if (not isinstance(targets, dict) or (name == "auto" and targets and "landscape" not in targets)
                or any(not isinstance(v, str) or not v for v in targets.values())):
            raise ValueError(f"{str(name)[:40]!r}: expected target names indexed by scene")
        if targets and name != "auto":
            _check_saved(name, body)
        limits = dict(body.get("limits", {}))
        bounds = {"exposure": 3, "shadows_ev": 2, "chroma": .90, "lights_ev": 3}
        for control in CONTROLS.values():
            low, high = OP_BOUNDS[control]
            bounds.setdefault(control, max(abs(low), abs(high)))
        if limits.keys() - bounds.keys():
            raise ValueError(f"{name}: unsupported style limit")
        limits = {key: _number(val, 0, bounds[key], key) for key, val in limits.items()}
        intent = tuple(body.get("intent", ()))
        if set(intent) - {"richer", "darker"}:
            raise ValueError(f"{name}: unsupported style intent")
        if intent and (not body.get("target") or name in ("natural", "standard")):
            raise ValueError(f"{name}: intent requires an explicitly chosen specialist target")
        if name in ("natural", "standard") and any(body.get(key) for key in ("target", "moves", "run")):
            # Standard is what a default run renders: it changes by a blind vote, never by a target.
            raise ValueError(f"{name}: the standard style takes no target, moves or run settings")
        run = body.get("run", {})
        if set(run) - {"denoise", "palette", "palette_strength"}:
            raise ValueError(f"{name}: unsupported style run options")
        if "denoise" in run and not isinstance(run["denoise"], bool):
            raise ValueError(f"{name}: denoise must be true or false")
        if "palette_strength" in run:
            _number(run["palette_strength"], 0, 1, "palette_strength")
        for flag in ("available", "tested"):
            if flag in body and not isinstance(body[flag], bool):
                raise ValueError(f"{name}: {flag} must be true or false")
        out[name] = Style(
            name=name, look=str(body.get("look", "natural")), concepts=list(body.get("concepts", [])),
            brief=str(body.get("brief", "")), label=str(body.get("label", "")), target=str(body.get("target", "")),
            targets=dict(targets), pull=_number(body.get("pull", 0), 0, 1, "pull"), aim=_number(body.get("aim", 0), 0, MAX_AIM, "aim"), limits=limits, intent=intent,
            tested=body.get("tested", False), available=body.get("available", True),
            run=run, moves=body.get("moves", {}),
        )
    return out


def _check_saved(name, body):
    """A saved Style holds a label, its goals and, if it likes, an aim: limits, strength and checks are Auto's."""
    shown = repr(str(name)[:40])
    if not isinstance(name, str) or not SAVED_NAME.fullmatch(name) or name in RESERVED:
        raise ValueError(f"saved style {shown}: use 1 to 40 lowercase letters, digits and underscores, "
                         f"and none of {', '.join(RESERVED)}")
    unknown = [key for key in body if key not in SAVED_KEYS]
    if unknown:
        raise ValueError(f"saved style {shown}: unknown key {str(unknown[0])[:40]!r}; a saved style holds "
                         f"{', '.join(SAVED_KEYS)} only")
    label = body.get("label")
    if not (isinstance(label, str) and label.strip() and len(label) <= MAX_LABEL and label.isprintable()):
        raise ValueError(f"saved style {shown}: label must be one line of text, at most {MAX_LABEL} characters")
    for scene, table in body["targets"].items():
        if scene not in GOAL_SCENES or table != f"{name}_{scene}":
            raise ValueError(f"saved style {shown}: a goal belongs to one of {', '.join(GOAL_SCENES)} "
                             f"and its table is named {name}_SCENE")


def style_for(name: str | None, styles: dict[str, Style]) -> Style:
    if name == "standard":
        name = "natural"   # same processing, including a user's existing natural style overrides
    style = styles.get(name) if name else None
    if style is not None and style.targets:
        simple = styles.get("natural", Style("natural"))
        if name != "auto":
            # A saved Style (F70) is Auto with goals of its own: limits, strength and checks stay Auto's.
            auto = styles.get("auto")
            if auto is None or not auto.targets:
                raise ValueError(f"{name}: a saved style needs Auto, and this styles.toml has no [auto] goals")
            # Its own goals aim at the near edge of a range unless its table says otherwise: a photo short
            # of where the user's edits end is brought there, and no further.
            style = replace(auto, name=name, label=style.label, targets=style.targets, fallback=auto.targets,
                            own_aim=style.aim)
        return replace(style, brief=simple.brief, look=simple.look, concepts=simple.concepts)
    if style is not None:
        return style
    # No name, or one no table holds, such as a saved Style deleted since (F70): the photo is edited
    # as Simple, which Photo editor shows for it.
    return styles.get("natural", Style("natural"))


def offered_styles(styles):
    """The styles of the normal lists. A specialist (it has a label or a target) joins them only
    once it is tested; until then it runs when named explicitly."""
    return {s.name: s for s in styles.values() if s.available and (s.targets or s.tested or not (s.label or s.target))}


def local_catalog(styles, candidates=False):
    """`saved`: a Style saved from the user's edits (F70). The page gives it Auto's strength range and lists it for deleting."""
    rows = [{"id": "standard", "label": "Simple", "tested": True}]
    rows.extend({"id": s.name, "label": s.label, "tested": s.tested, **({"saved": True} if s.targets and s.name != "auto" else {})}
                for s in styles.values() if s.label and s.available and (s.targets or s.tested or candidates))
    return rows


def combine_brief(style_brief: str, prompt: str | None) -> str | None:
    """Merge the style's baked brief with the user's free-text prompt."""
    parts = [p.strip() for p in (style_brief, prompt) if p and p.strip()]
    return ". ".join(parts) if parts else None


def load_auto(path, style):
    """Validate every scene before starting a run, including scenes it may never encounter."""
    from .edit.ops import OP_BOUNDS
    from .scene import LANDSCAPES
    with open(path, "rb") as fh:
        cfg = tomllib.load(fh)
    for key in ("fallback_strength", "shoot_pull", "white_hold"):
        _number(cfg["auto"].get(key), 0, 1, key)     # an older file without the key says which one
    if "lift_cap" in cfg["auto"]:       # optional: a file frozen before it means 2.0
        _number(cfg["auto"]["lift_cap"], 0, 4, "lift_cap")
    shoot = cfg.get("shoot")
    if not isinstance(shoot, dict):
        raise ValueError("auto: the [shoot] table is missing")
    _number(shoot.get("window_min"), 1, 120, "window_min")
    if type(shoot.get("min_frames")) is not int or shoot["min_frames"] < 1:
        raise ValueError("auto: min_frames must be a whole number of 1 or more")
    _number(shoot.get("min_share"), 0.5, 1, "min_share")
    for key, value in cfg["scenes"].items():
        if key.endswith("_ev"):
            if type(value) not in (float, int) or not math.isfinite(value):
                raise ValueError(f"{key} must be a finite exposure value")
        else:
            _number(value, -1 if key == "cool_sky" else 0, 1, key)
    for name in ("landscape", *LANDSCAPES):
        options = cfg["scene"][name]
        if type(options.get("released")) is not bool:
            raise ValueError(f"auto: {name}.released must be true or false")
        for key in ("clip_budget", "shadow_clip_budget"):
            _number(options[key], 0, 1, key)
        for key, value in cfg["limits"].get(name, {}).items():
            if key == "neighbour_ev":       # F138: a setting of the fit's end, only under [limits.landscape]
                if name != "landscape":
                    raise ValueError("auto: neighbour_ev belongs to [limits.landscape]")
                if not (type(value) in (int, float) and 0 < value <= 6):
                    raise ValueError("auto: neighbour_ev must be a number above 0 and at most 6")
                continue
            if key == "chroma":
                bound = 0.90
            elif key in OP_BOUNDS:
                bound = max(abs(v) for v in OP_BOUNDS[key])
            else:
                raise ValueError(f"auto: unknown limit {key!r}")
            _number(value, 0, bound, key)
    fit = cfg.get("fit", {})        # F138: optional, a file without it means today's fit
    if not isinstance(fit, dict):
        raise ValueError("auto: fit must be a table")
    for key, allowed in (("hold", ("start", "range")), ("loss", ("plain", "width"))):
        if fit.get(key, allowed[0]) not in allowed or type(fit.get(key, allowed[0])) is not str:
            raise ValueError(f"auto: fit.{key} must be one of {allowed}")
    if set(fit) - {"hold", "loss"}:
        raise ValueError(f"auto: unknown key in [fit]: {sorted(set(fit) - {'hold', 'loss'})}")
    if set(style.targets) - set(cfg["scene"]):
        raise ValueError("Auto names an unknown scene in its targets")
    return cfg


@dataclass
class AutoPhoto:
    scene: str
    reason: str
    confidence: float
    released: bool
    target: str
    requested_strength: float
    strength: float
    fallback: str
    direct: bool = False
    own: bool = False       # the goal is a saved Style's own (F70)
    note: str = ""          # a saved Style without a goal of its own for this scene says so

    @classmethod
    def select(cls, detected, style, cfg, requested, preview, retry=None, shoot=None):
        scene = detected.finer or detected.name
        reason = detected.reason or f"detected {detected.name} subjects"
        from .scene import LANDSCAPES
        if detected.name == "landscape" and shoot and shoot.get("scene") in (*LANDSCAPES, "landscape") and shoot["scene"] != scene:
            scene = shoot["scene"]
            reason += f"; shoot agrees on {scene}"
        options = cfg["scene"].get(scene) if detected.name == "landscape" else None
        # A saved Style (F70) uses its own goal without a release: the user chose it. For every
        # other scene it is Auto, released or not.
        own = bool(options) and bool(style.fallback) and scene in style.targets
        note = f"{style.label} has no goal of its own for {scene}." if style.fallback and not own else ""
        released = bool(options and options["released"])
        strength = requested if retry is None else min(requested, retry)
        if scene == "landscape":
            strength *= cfg["auto"]["fallback_strength"]
        fallback = ""
        target = ""
        if not options or not (own or released or preview):
            fallback = f"Auto is not ready for {scene}. Used Simple."
        elif strength <= 0:
            fallback = "Auto at zero strength uses Simple."
        else:
            goals = style.targets if own or not style.fallback else style.fallback
            target = goals[scene] if scene in goals else goals["landscape"]
        return cls(scene, reason, detected.confidence, released, target, requested,
                   strength if target else 0.0, fallback, detected.direct, own, note)

    def audit(self):
        return {"scene": self.scene, "reason": self.reason, "confidence": self.confidence,
                "released": self.released, "target": self.target or None,
                "requested_strength": self.requested_strength, "strength": self.strength,
                "fallback": self.fallback, "direct": self.direct,
                # a saved Style's two keys (F70), written only when they say something: Auto's record keeps its keys
                **({"own": True} if self.own else {}), **({"note": self.note} if self.note else {})}
