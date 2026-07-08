"""Endstone event listeners.

Thin translation layer: turn Endstone events into calls on the AFK tracker and
curfew service. No business logic lives here — that's in the service and the
pure trackers.

Note: this module intentionally does NOT use ``from __future__ import
annotations``. Endstone inspects the real annotation classes on event handlers
at registration time; stringized annotations would make registration fail.
"""

from endstone.event import PlayerMoveEvent, PlayerQuitEvent, event_handler

from endstone_curfew import messages
from endstone_curfew.afk_tracker import AfkTracker
from endstone_curfew.curfew_service import CurfewService


class CurfewListeners:
    """Holds references to the collaborators the handlers need."""

    def __init__(self, service: CurfewService, afk_tracker: AfkTracker) -> None:
        self._service = service
        self._afk = afk_tracker

    @event_handler
    def on_player_move(self, event: PlayerMoveEvent) -> None:
        player = event.player
        uuid = str(player.unique_id)
        if not self._afk.is_afk(uuid):
            return
        to = event.to_location
        ended = self._afk.note_position(uuid, (to.block_x, to.block_y, to.block_z))
        if ended:
            player.send_message(messages.afk_ended())

    @event_handler
    def on_player_quit(self, event: PlayerQuitEvent) -> None:
        self._service.on_player_disconnect(str(event.player.unique_id))
