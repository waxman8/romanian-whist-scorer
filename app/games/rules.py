"""Base class and registry for rule sets.

A variant only has to say which deals are played and how a deal is scored. The
rest of the game stays the same.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

from app.core.errors import InvalidValue

HAND_SIZE = 8
RANKS = ("2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A")
SUITS = 4


class RuleSet(ABC):
    rules_id: ClassVar[str]
    min_players: ClassVar[int] = 3
    max_players: ClassVar[int] = 6

    @abstractmethod
    def deals(self, players: int) -> tuple[int, ...]:
        """The number of cards each player gets in every deal of the game."""

    @abstractmethod
    def score(self, bid: int, tricks: int) -> int:
        """The points a player gains or loses in one deal."""

    def has_trumps(self, cards: int) -> bool:
        # A full hand uses the whole pack, so no card is left to turn up.
        return cards < HAND_SIZE

    def deck(self, players: int) -> str:
        size = players * HAND_SIZE
        lowest = RANKS[len(RANKS) - size // SUITS]
        return f"{size} cards: {lowest} up to Ace in each suit"


_REGISTRY: dict[str, RuleSet] = {}


def register_rules(cls: type[RuleSet]) -> type[RuleSet]:
    if cls.rules_id in _REGISTRY:
        raise ValueError(f"Rules {cls.rules_id!r} are already registered")
    _REGISTRY[cls.rules_id] = cls()
    return cls


def get_rules(rules_id: str) -> RuleSet:
    try:
        return _REGISTRY[rules_id]
    except KeyError:
        raise InvalidValue(f"Unknown rules {rules_id!r}") from None
