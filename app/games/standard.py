"""The basic game from https://www.pagat.com/exact/romwhist.html."""

from __future__ import annotations

from app.games.rules import HAND_SIZE, RuleSet, register_rules

MADE_BID_POINTS = 5


@register_rules
class StandardRules(RuleSet):
    rules_id = "standard"

    def deals(self, players: int) -> tuple[int, ...]:
        # Everyone deals one card once, then up to 8, everyone deals 8 once, then back down.
        ones = (1,) * players
        rising = tuple(range(2, HAND_SIZE))
        return ones + rising + (HAND_SIZE,) * players + rising[::-1] + ones

    def score(self, bid: int, tricks: int) -> int:
        return MADE_BID_POINTS + tricks if bid == tricks else -abs(bid - tricks)
