"""The default decider: rule baseline + look/intensity shaping. Deterministic, offline, free."""

from __future__ import annotations

from ..contract import Settings
from ..looks import Look, shape
from ..rules import apply as rules_apply
from .base import DecisionContext


class RulesDecider:
    name = "rules"

    def __init__(self, fallback: str = ""):
        # Why the rules stand in for a decider that was asked for (a key of base.FALLBACK_REASONS);
        # "" when the rules themselves were asked for.
        self.fallback = fallback

    def decide(self, ctx: DecisionContext) -> tuple[Settings, dict[str, Settings]]:
        if self.fallback:
            ctx.fallback = self.fallback
        g, regions = rules_apply(
            ctx.rules, ctx.scene, ctx.gstats, ctx.region_stats, ctx.region_rule, ctx.intensity
        )
        look = ctx.looks.get(ctx.look, Look())
        shape(g, look, ctx.intensity, is_global=True)
        for s in regions.values():
            shape(s, look, ctx.intensity)
        return g, regions
