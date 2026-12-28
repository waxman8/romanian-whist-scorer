from __future__ import annotations

import pytest

from app.core.errors import InvalidSave, InvalidValue, RuleConflict
from app.games import Bid, NextDeal, Tricks, WhistGame
from app.games.rules import get_rules

NAMES = ["Anna", "Ben", "Cara", "Dan", "Eve", "Finn"]


def new_game(players: int = 4, first_dealer: int = 0) -> WhistGame:
    return WhistGame.create(NAMES[:players], first_dealer)


def play_deal(game: WhistGame) -> None:
    """Everyone bids 0, the dealer bids the first allowed number, and the first bidder takes every trick."""
    while game.phase == "bidding":
        game.apply(Bid(1 if game.forbidden_bid == 0 else 0))
    tricks = [0] * len(game.players)
    tricks[game.bid_order[0]] = game.cards
    game.apply(Tricks(tuple(tricks)))


def test_deal_sequence_matches_the_published_example():
    assert get_rules("standard").deals(4) == (
        1, 1, 1, 1, 2, 3, 4, 5, 6, 7, 8, 8, 8, 8, 7, 6, 5, 4, 3, 2, 1, 1, 1, 1,
    )


@pytest.mark.parametrize(("players", "deals"), [(3, 21), (4, 24), (5, 27), (6, 30)])
def test_every_player_count_plays_to_the_end(players, deals):
    game = new_game(players)
    for number in range(1, deals + 1):
        assert game.snapshot()["deal"] == number
        play_deal(game)
        if number < deals:
            game.apply(NextDeal())
    assert game.phase == "finished"
    assert "win" in game.snapshot()["headline"]
    with pytest.raises(RuleConflict):
        game.apply(NextDeal())


@pytest.mark.parametrize(
    ("players", "deck"), [(3, "24 cards: 9"), (4, "32 cards: 7"), (5, "40 cards: 5"), (6, "48 cards: 3")]
)
def test_deck_for_each_player_count(players, deck):
    assert new_game(players).snapshot()["deck"].startswith(deck)


@pytest.mark.parametrize(
    ("bid", "tricks", "points"), [(3, 3, 8), (0, 0, 5), (3, 2, -1), (3, 4, -1), (3, 1, -2), (3, 5, -2), (3, 0, -3), (3, 6, -3)]
)
def test_scoring_examples(bid, tricks, points):
    assert get_rules("standard").score(bid, tricks) == points


def test_only_eight_card_deals_have_no_trumps():
    rules = get_rules("standard")
    assert [cards for cards in range(1, 9) if not rules.has_trumps(cards)] == [8]


def test_bidding_starts_left_of_the_dealer_and_the_deal_rotates():
    game = new_game(first_dealer=3)
    assert game.bid_order == [0, 1, 2, 3]
    play_deal(game)
    game.apply(NextDeal())
    assert game.dealer == 0
    assert game.bid_order == [1, 2, 3, 0]


def test_dealer_may_not_make_the_bids_add_up():
    game = new_game(3)
    for value in (0, 0):
        assert game.forbidden_bid is None
        game.apply(Bid(value))
    assert game.forbidden_bid == 1
    with pytest.raises(RuleConflict):
        game.apply(Bid(1))
    game.apply(Bid(0))
    assert game.phase == "playing"


def test_dealer_is_free_when_the_bids_are_already_too_high():
    game = new_game(3)
    game.apply(Bid(1))
    game.apply(Bid(1))
    assert game.forbidden_bid is None


def test_invalid_bids_and_tricks():
    game = new_game(3)
    for value in (-1, 2):
        with pytest.raises(InvalidValue):
            game.apply(Bid(value))
    with pytest.raises(RuleConflict):
        game.apply(Tricks((1, 0, 0)))
    for _ in range(3):
        game.apply(Bid(0))
    with pytest.raises(RuleConflict):
        game.apply(Bid(0))
    with pytest.raises(InvalidValue):
        game.apply(Tricks((1, 0)))
    with pytest.raises(RuleConflict):
        game.apply(Tricks((1, 1, 0)))
    assert len(game.events) == 3


def test_scores_bids_and_ranks_follow_seating_order():
    game = new_game(3, first_dealer=0)
    for value in (1, 0, 1):  # Ben, Cara, then the dealer Anna
        game.apply(Bid(value))
    game.apply(Tricks((0, 1, 0)))
    state = game.snapshot()
    assert [p["bid"] for p in state["players"]] == [1, 1, 0]
    assert [p["score"] for p in state["players"]] == [-1, 6, 5]
    assert [p["rank"] for p in state["players"]] == [3, 1, 2]
    assert [p["bids_made"] for p in state["players"]] == [0, 1, 1]


def test_undo_steps_back_through_deals():
    game = new_game(3)
    before = game.snapshot()
    play_deal(game)
    game.apply(NextDeal())
    game.undo()
    assert game.phase == "scored"
    game.undo()
    assert game.phase == "playing"
    for _ in range(3):
        game.undo()
    assert game.snapshot() == before
    with pytest.raises(RuleConflict):
        game.undo()


def test_restore_rejects_events_that_break_the_rules():
    with pytest.raises(InvalidSave):
        WhistGame.restore("abc", NAMES[:3], 0, "standard", [Bid(5)])


@pytest.mark.parametrize(
    "names", [[], ["A", "B"], list("ABCDEFG"), ["A", "B", " "], ["Ann", "ann", "Bob"], ["A", "B", "C" * 21]]
)
def test_player_names_are_checked(names):
    with pytest.raises(InvalidValue):
        WhistGame.create(names)
