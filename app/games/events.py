"""The events that make up a game. The saved game is simply a list of these."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Bid:
    """The next player in turn bids this many tricks."""

    value: int

    def to_dict(self) -> dict:
        return {"type": "bid", "value": self.value}


@dataclass(frozen=True)
class Tricks:
    """The tricks each player took in the deal, in seating order."""

    values: tuple[int, ...]

    def to_dict(self) -> dict:
        return {"type": "tricks", "values": list(self.values)}


@dataclass(frozen=True)
class NextDeal:
    """Move on from the result of one deal to the bidding of the next."""

    def to_dict(self) -> dict:
        return {"type": "next"}


Event = Bid | Tricks | NextDeal
