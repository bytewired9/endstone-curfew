"""Curfew enforcement orchestration.

This is the application service that ties the pieces together: for each online
player it consults their schedule, decides whether to remind, bypass, or ban,
and drives those actions through the :class:`PlayerGateway`. It depends only on
abstractions (repository, gateway, trackers, resolver) and pure helpers, so it
can be exercised without a running server.
"""

from __future__ import annotations

from zoneinfo import ZoneInfoNotFoundError

from endstone_curfew import messages, time_window
from endstone_curfew.afk_tracker import AfkTracker
from endstone_curfew.gateways import OnlinePlayer, PlayerGateway
from endstone_curfew.models import CurfewSchedule
from endstone_curfew.reminder_tracker import ReminderTracker
from endstone_curfew.schedule_repository import ScheduleRepository


class CurfewService:
    """Coordinates curfew reminders and enforcement.

    Responsibilities:
      * On each tick, evaluate every online player against their schedule.
      * Send approaching-curfew reminders (via the reminder tracker).
      * Skip enforcement for players who are AFK-bypassing.
      * Temp-ban + kick players whose curfew is active.
    """

    def __init__(
        self,
        repository: ScheduleRepository,
        gateway: PlayerGateway,
        afk_tracker: AfkTracker,
        reminder_tracker: ReminderTracker,
    ) -> None:
        self._repo = repository
        self._gateway = gateway
        self._afk = afk_tracker
        self._reminders = reminder_tracker

    # ---- per-tick evaluation ----------------------------------------------

    def tick(self) -> None:
        """Evaluate all online players once. Call on a repeating scheduler task."""
        for player in self._gateway.online_players():
            schedule = self._repo.get(player.uuid)
            if schedule is not None:
                self._evaluate(player, schedule)

    def _evaluate(self, player: OnlinePlayer, schedule: CurfewSchedule) -> None:
        try:
            seconds_until = time_window.seconds_until_curfew(schedule)
        except ZoneInfoNotFoundError:
            return  # unusable timezone somehow persisted; skip quietly

        if seconds_until <= 0:
            self._enforce(player, schedule)
        else:
            self._remind(player, seconds_until)

    def _remind(self, player: OnlinePlayer, seconds_until: float) -> None:
        for label in self._reminders.due_labels(player.uuid, seconds_until):
            player.send(messages.reminder(label))

    def _enforce(self, player: OnlinePlayer, schedule: CurfewSchedule) -> None:
        if self._afk.is_afk(player.uuid):
            return  # AFK bypass active

        end_dt = time_window.curfew_end_datetime(schedule)
        end_label = f"{schedule.end_hhmm()} {schedule.timezone}"

        self._gateway.temp_ban(player, end_dt, messages.ban_reason(end_label))
        player.kick(messages.kick_message(end_label))
        self._reminders.reset(player.uuid)

    # ---- lifecycle events on individual players ----------------------------

    def on_player_disconnect(self, player_uuid: str) -> None:
        """Clean up per-player transient state when someone leaves."""
        self._afk.clear(player_uuid)
        self._reminders.reset(player_uuid)

    def clear_schedule(self, player_uuid: str, player_name: str) -> bool:
        """Remove a player's schedule and lift any active curfew ban.

        Returns ``True`` if a schedule existed.
        """
        existed = self._repo.remove(player_uuid)
        self._reminders.reset(player_uuid)
        self._gateway.lift_ban(player_name)
        return existed

    def set_schedule(self, player_uuid: str, schedule: CurfewSchedule) -> None:
        """Persist a new schedule and re-arm reminders for the player."""
        self._repo.set(player_uuid, schedule)
        self._reminders.reset(player_uuid)
