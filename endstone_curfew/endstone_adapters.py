"""Endstone-specific adapters.

These are the *only* modules (besides the plugin entry point, listeners, and
commands) that touch Endstone's ``Server``/``Player`` API. They implement the
service layer's protocols, keeping all framework coupling at the edges.
"""

from __future__ import annotations

from datetime import datetime
from typing import Iterable

from endstone_curfew.gateways import OnlinePlayer, PlayerGateway


class EndstonePlayer(OnlinePlayer):
    """Wraps an Endstone ``Player`` as the service's :class:`OnlinePlayer`."""

    def __init__(self, player) -> None:
        self._p = player

    @property
    def raw(self):
        """The underlying Endstone player (for adapters that need it)."""
        return self._p

    @property
    def uuid(self) -> str:
        return str(self._p.unique_id)

    @property
    def name(self) -> str:
        return self._p.name

    def send(self, message: str) -> None:
        self._p.send_message(message)

    def kick(self, message: str) -> None:
        self._p.kick(message)


class EndstonePlayerGateway(PlayerGateway):
    """Implements :class:`PlayerGateway` against an Endstone ``Server``."""

    def __init__(self, server, logger) -> None:
        self._server = server
        self._logger = logger

    def online_players(self) -> Iterable[OnlinePlayer]:
        return [EndstonePlayer(p) for p in self._server.online_players]

    def temp_ban(self, player: OnlinePlayer, until: datetime, reason: str) -> None:
        raw = getattr(player, "raw", None)
        try:
            self._server.ban_list.add_ban(
                name=player.name,
                uuid=raw.unique_id if raw is not None else None,
                xuid=(raw.xuid or None) if raw is not None else None,
                reason=reason,
                expires=until,
                source="curfew",
            )
        except Exception as exc:  # a failed ban shouldn't crash the tick
            self._logger.warning(f"Failed to ban {player.name} for curfew: {exc}")

    def lift_ban(self, player_name: str) -> None:
        try:
            if self._server.ban_list.is_banned(player_name):
                self._server.ban_list.remove_ban(player_name)
        except Exception:
            pass
