"""One game of Romanian Whist.

The game is event-sourced. Undo drops the last event and replays the rest, and
the browser saves the same list of events so that a paused game can be resumed.
"""

from __future__ import annotations

import random
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal
from uuid import uuid4

from app.core.errors import GameError, InvalidSave, InvalidValue, RuleConflict
from app.games.events import Bid, Event, NextDeal, Tricks
from app.games.rules import get_rules

MAX_NAME_LENGTH = 20
Phase = Literal["bidding", "playing", "scored", "finished"]


@dataclass(frozen=True)
class DealResult:
    """A completed deal. Every tuple is in seating order."""

    bids: tuple[int, ...]
    tricks: tuple[int, ...]
    points: tuple[int, ...]
    totals: tuple[int, ...]


class WhistGame:
    def __init__(
        self, game_id: str, players: list[str], first_dealer: int, rules_id: str = "standard"
    ) -> None:
        self.rules_id = rules_id
        self.rules = get_rules(rules_id)
        self.players = self._clean_names(players)
        if not 0 <= first_dealer < len(self.players):
            raise InvalidValue("The first dealer must be one of the players")
        self.id = game_id
        self.first_dealer = first_dealer
        self.deals = self.rules.deals(len(self.players))
        self.events: list[Event] = []
        self._reset()

    @classmethod
    def create(cls, players: list[str], first_dealer: int | None = None) -> WhistGame:
        """Start a new game. Without a first dealer, one is drawn at random."""
        if first_dealer is None:
            first_dealer = random.randrange(len(players)) if players else 0
        return cls(uuid4().hex[:8], players, first_dealer)

    @classmethod
    def restore(
        cls, game_id: str, players: list[str], first_dealer: int, rules_id: str, events: Iterable[Event]
    ) -> WhistGame:
        """Rebuild a saved game by playing its events again."""
        try:
            game = cls(game_id, players, first_dealer, rules_id)
            for event in events:
                game.apply(event)
        except GameError as error:
            raise InvalidSave(f"This saved game cannot be opened: {error}") from error
        return game

    def to_save(self) -> dict:
        return {
            "id": self.id,
            "rules": self.rules_id,
            "players": list(self.players),
            "first_dealer": self.first_dealer,
            "events": [event.to_dict() for event in self.events],
        }

    # ------------------------------------------------------------------ actions
    def apply(self, event: Event) -> None:
        if isinstance(event, Bid):
            self._bid(event.value)
        elif isinstance(event, Tricks):
            self._score_deal(event.values)
        elif isinstance(event, NextDeal):
            self._next_deal()
        self.events.append(event)

    def undo(self) -> None:
        if not self.events:
            raise RuleConflict("There is nothing to undo")
        remaining = self.events[:-1]
        self.events = []
        self._reset()
        for event in remaining:
            self.apply(event)

    def _bid(self, value: int) -> None:
        if self.phase != "bidding":
            raise RuleConflict("Bidding is closed for this deal")
        if not 0 <= value <= self.cards:
            raise InvalidValue(f"A bid must be between 0 and {self.cards}")
        if value == self.forbidden_bid:
            raise RuleConflict(f"The dealer may not bid {value}, because the bids would add up to {self.cards}")
        self._bids.append(value)
        if len(self._bids) == len(self.players):
            self.phase = "playing"

    def _score_deal(self, tricks: tuple[int, ...]) -> None:
        if self.phase != "playing":
            raise RuleConflict("Tricks can only be entered after the bidding")
        if len(tricks) != len(self.players) or any(not 0 <= t <= self.cards for t in tricks):
            raise InvalidValue(f"Every player needs a number of tricks between 0 and {self.cards}")
        if sum(tricks) != self.cards:
            raise RuleConflict(f"The tricks must add up to {self.cards}, but they add up to {sum(tricks)}")
        bids = tuple(self._bid_of(i) for i in range(len(self.players)))
        points = tuple(self.rules.score(bid, took) for bid, took in zip(bids, tricks))
        totals = tuple(total + gained for total, gained in zip(self.totals, points))
        self.results.append(DealResult(bids, tuple(tricks), points, totals))
        self.phase = "finished" if len(self.results) == len(self.deals) else "scored"

    def _next_deal(self) -> None:
        if self.phase != "scored":
            raise RuleConflict("The current deal is not finished")
        self._deal += 1
        self._bids = []
        self.phase = "bidding"

    # ------------------------------------------------------------------ state
    def _reset(self) -> None:
        self.phase: Phase = "bidding"
        self.results: list[DealResult] = []
        self._deal = 0
        self._bids: list[int] = []  # in bidding order, not seating order

    @property
    def cards(self) -> int:
        return self.deals[self._deal]

    @property
    def dealer(self) -> int:
        return self._dealer_of(self._deal)

    @property
    def bid_order(self) -> list[int]:
        """Seats in bidding order: the player to the dealer's left first, the dealer last."""
        count = len(self.players)
        return [(self.dealer + step) % count for step in range(1, count + 1)]

    @property
    def turn(self) -> int | None:
        return self.bid_order[len(self._bids)] if self.phase == "bidding" else None

    @property
    def forbidden_bid(self) -> int | None:
        """The one bid the dealer may not make, or None when every bid is open."""
        if self.phase != "bidding" or self.turn != self.dealer:
            return None
        value = self.cards - sum(self._bids)
        return value if value >= 0 else None

    @property
    def totals(self) -> tuple[int, ...]:
        return self.results[-1].totals if self.results else (0,) * len(self.players)

    def _dealer_of(self, deal: int) -> int:
        return (self.first_dealer + deal) % len(self.players)

    def _bid_of(self, player: int) -> int | None:
        position = self.bid_order.index(player)
        return self._bids[position] if position < len(self._bids) else None

    def _headline(self) -> str:
        leader = self.players[self.bid_order[0]]
        if self.phase == "bidding":
            return f"{self.players[self.turn]} to bid"
        if self.phase == "playing":
            return f"{leader} leads the first card"
        if self.phase == "scored":
            return f"Deal {self._deal + 1} result"
        best = max(self.totals)
        winners = [name for name, total in zip(self.players, self.totals) if total == best]
        verb = "wins" if len(winners) == 1 else "share the win"
        return f"{' and '.join(winners)} {verb} with {best} points"

    def snapshot(self) -> dict:
        """Everything a screen needs to draw the game."""
        current = self.results[-1] if self.phase in ("scored", "finished") else None
        return {
            "id": self.id,
            "phase": self.phase,
            "headline": self._headline(),
            "deck": self.rules.deck(len(self.players)),
            "deal": self._deal + 1,
            "cards": self.cards,
            "trumps": self.rules.has_trumps(self.cards),
            "sequence": list(self.deals),
            "dealer": self.dealer,
            "bid_order": self.bid_order,
            "turn": self.turn,
            "forbidden_bid": self.forbidden_bid,
            "bid_total": sum(self._bids),
            "can_undo": bool(self.events),
            "players": [
                {
                    "name": name,
                    "score": self.totals[i],
                    "rank": 1 + sum(total > self.totals[i] for total in self.totals),
                    "bid": self._bid_of(i),
                    "tricks": current.tricks[i] if current else None,
                    "points": current.points[i] if current else None,
                    "bids_made": sum(r.bids[i] == r.tricks[i] for r in self.results),
                }
                for i, name in enumerate(self.players)
            ],
            "history": [
                {
                    "cards": self.deals[number],
                    "dealer": self._dealer_of(number),
                    "bids": list(result.bids),
                    "tricks": list(result.tricks),
                    "points": list(result.points),
                    "totals": list(result.totals),
                }
                for number, result in enumerate(self.results)
            ],
        }

    def _clean_names(self, players: list[str]) -> tuple[str, ...]:
        names = tuple(" ".join(name.split()) for name in players)
        low, high = self.rules.min_players, self.rules.max_players
        if not low <= len(names) <= high:
            raise InvalidValue(f"Romanian Whist needs {low} to {high} players")
        if any(not name for name in names):
            raise InvalidValue("Player names cannot be empty")
        if any(len(name) > MAX_NAME_LENGTH for name in names):
            raise InvalidValue(f"Player names can have at most {MAX_NAME_LENGTH} characters")
        if len({name.casefold() for name in names}) != len(names):
            raise InvalidValue("Every player needs a different name")
        return names
