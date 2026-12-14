"""Decider protocol + the context bundle both deciders consume."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

import numpy as np

from ..contract import GlobalStatsModel, RegionStatsModel, Settings
from ..looks import LookSet
from ..rules import RuleSet

# Why the rules' edit was returned when cloud refine was asked for (F143). A decider writes one of
# these keys to `DecisionContext.fallback`; the pipeline copies it to the sidecar (`decider: "rules"`,
# one note, `audit.llm_fallback`) and the run's summary counts it. The value is the note's wording,
# in the words of the app's settings. A key is a fixed word: the text of an error never goes here,
# because it can hold what was sent.
FALLBACK_REASONS = {
    "no_consent": "sending to the cloud was not allowed",
    "no_key": "there is no working key for the cloud model",
    "no_library": "the anthropic package is not installed",
    "call_cap": "the run's limit of cloud calls was reached",
    "budget": "the run's spending limit was reached",
    "network": "the cloud model could not be reached",
    "refused": "the cloud model declined",
    "unreadable": "the cloud model's answer could not be read",
    "error": "the request failed",
}


@dataclass
class DecisionContext:
    scene: str
    gstats: GlobalStatsModel
    region_stats: dict[str, RegionStatsModel]
    region_rule: dict[str, str]  # concept -> rule-block name
    intensity: float
    rules: RuleSet
    looks: LookSet
    look: str = "natural"
    brief: str | None = None  # style brief + user --prompt, for the LLM path
    thumb: np.ndarray | None = None  # small RGB proxy for the LLM path
    extra: dict = field(default_factory=dict)
    # Set by the decider: a key of FALLBACK_REASONS when cloud refine was asked for and the rules'
    # edit was returned instead (F143).
    fallback: str = ""


class Decider(Protocol):
    name: str

    def decide(self, ctx: DecisionContext) -> tuple[Settings, dict[str, Settings]]:
        """Return (global_settings, {concept_name: settings}). When cloud refine was asked for and the
        rules' edit is returned instead, the decider says why in `ctx.fallback` (a key of
        FALLBACK_REASONS)."""
        ...
