"""Request models. A saved game arrives from the browser, so it is checked in full."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.games import Bid, Event, NextDeal, Tricks, WhistGame

MAX_EVENTS = 1000


class BidModel(BaseModel):
    type: Literal["bid"]
    value: int

    def to_event(self) -> Event:
        return Bid(self.value)


class TricksModel(BaseModel):
    type: Literal["tricks"]
    values: list[int] = Field(max_length=10)

    def to_event(self) -> Event:
        return Tricks(tuple(self.values))


class NextDealModel(BaseModel):
    type: Literal["next"]

    def to_event(self) -> Event:
        return NextDeal()


class UndoModel(BaseModel):
    type: Literal["undo"]


EventModel = Annotated[BidModel | TricksModel | NextDealModel, Field(discriminator="type")]
CommandModel = Annotated[BidModel | TricksModel | NextDealModel | UndoModel, Field(discriminator="type")]


class CreateGameRequest(BaseModel):
    players: list[str] = Field(max_length=10)
    first_dealer: int | None = None


class SavedGame(BaseModel):
    id: str = Field(pattern=r"^[0-9a-f]{8}$")
    rules: str
    players: list[str] = Field(max_length=10)
    first_dealer: int
    events: list[EventModel] = Field(max_length=MAX_EVENTS)

    def to_game(self) -> WhistGame:
        events = [event.to_event() for event in self.events]
        return WhistGame.restore(self.id, self.players, self.first_dealer, self.rules, events)


class OpenGameRequest(BaseModel):
    save: SavedGame


class CommandRequest(BaseModel):
    save: SavedGame
    command: CommandModel
