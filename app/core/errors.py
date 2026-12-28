"""Domain errors. Every message is safe to show to the user."""

from __future__ import annotations


class GameError(Exception):
    """Base for everything that can go wrong in a game."""


class InvalidValue(GameError):
    """A value that can never be right, such as a bid of 9."""


class RuleConflict(GameError):
    """A valid value that the rules do not allow at this moment."""


class InvalidSave(GameError):
    """A saved game that cannot be replayed."""
