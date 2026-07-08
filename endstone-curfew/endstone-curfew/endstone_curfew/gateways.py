"""A narrow gateway over the Endstone operations the service layer needs.

The enforcement service shouldn't know about Endstone's ``Server`` and
``Player`` types directly — it should depend on the *operations* it needs. This
protocol is that seam (Interface Segregation + Dependency Inversion): the real
adapter wraps Endstone; a fake implements the same handful of methods for tests.
"""

from __future__ import annotations

from datetime import datetime
from typing import Iterable, Protocol, Tuple

BlockPos = Tuple[int, int, int]


class OnlinePlayer(Protocol):
    """The player attributes/operations the service touches."""

    @property
    def uuid(self) -> str: ...

    @property
    def name(self) -> str: ...

    def send(self, message: str) -> None: ...

    def kick(self, message: str) -> None: ...


class PlayerGateway(Protocol):
    """Server-level operations the service needs."""

    def online_players(self) -> Iterable[OnlinePlayer]:
        """All currently connected players."""
        ...

    def temp_ban(self, player: OnlinePlayer, until: datetime, reason: str) -> None:
        """Ban a player until ``until`` (a self-expiring ban)."""
        ...

    def lift_ban(self, player_name: str) -> None:
        """Remove any active ban for the given player name."""
        ...
