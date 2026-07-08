"""Tracks which players are AFK-bypassing their curfew.

AFK state is a distinct responsibility from curfew enforcement, so it lives in
its own small, fully unit-testable unit. It knows nothing about Endstone types;
callers pass in plain block coordinates.
"""

from __future__ import annotations

from typing import Dict, Tuple

BlockPos = Tuple[int, int, int]


class AfkTracker:
    """Records AFK bypass state and the block position each player was at.

    A player stays AFK until they move to a *different block*; small in-place
    camera movement (same block) does not end the bypass.
    """

    def __init__(self) -> None:
        self._anchor: Dict[str, BlockPos] = {}

    def begin(self, player_uuid: str, position: BlockPos) -> None:
        """Mark a player AFK, anchored at their current block position."""
        self._anchor[player_uuid] = position

    def is_afk(self, player_uuid: str) -> bool:
        """Is this player currently AFK-bypassing?"""
        return player_uuid in self._anchor

    def note_position(self, player_uuid: str, position: BlockPos) -> bool:
        """Report a player's current block position.

        Returns ``True`` if this movement *ends* the AFK bypass (they changed
        block), ``False`` otherwise. A no-op for players who aren't AFK.
        """
        anchor = self._anchor.get(player_uuid)
        if anchor is None:
            return False
        if position != anchor:
            del self._anchor[player_uuid]
            return True
        return False

    def clear(self, player_uuid: str) -> None:
        """Forget any AFK state for a player (e.g. on disconnect)."""
        self._anchor.pop(player_uuid, None)
