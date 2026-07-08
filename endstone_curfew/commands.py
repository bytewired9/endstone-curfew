"""Command handlers for ``/curfew`` and ``/afk``.

Parses arguments, invokes the timezone resolver and curfew service, and maps
outcomes to user messages. Validation lives in :mod:`time_window` and the
resolver; this layer just wires input to those and reports results.
"""

from __future__ import annotations

from endstone.command import CommandSender

from endstone_curfew import messages, time_window
from endstone_curfew.afk_tracker import AfkTracker
from endstone_curfew.curfew_service import CurfewService
from endstone_curfew.models import CurfewSchedule
from endstone_curfew.timezone.resolver import ResolveStatus, TimezoneResolver


def _is_player(sender: CommandSender) -> bool:
    return hasattr(sender, "unique_id")


class CurfewCommands:
    """Dispatches the plugin's commands to the service layer."""

    def __init__(
        self,
        service: CurfewService,
        resolver: TimezoneResolver,
        afk_tracker: AfkTracker,
    ) -> None:
        self._service = service
        self._resolver = resolver
        self._afk = afk_tracker

    # ---- entry point -------------------------------------------------------

    def handle(self, sender: CommandSender, command_name: str, args: list[str]) -> bool:
        if command_name == "afk":
            return self._handle_afk(sender)
        if command_name == "curfew":
            return self._handle_curfew(sender, args)
        return False

    # ---- /afk --------------------------------------------------------------

    def _handle_afk(self, sender: CommandSender) -> bool:
        if not _is_player(sender):
            sender.send_error_message(messages.players_only("use /afk"))
            return True
        loc = sender.location
        self._afk.begin(str(sender.unique_id), (loc.block_x, loc.block_y, loc.block_z))
        sender.send_message(messages.afk_enabled())
        return True

    # ---- /curfew -----------------------------------------------------------

    def _handle_curfew(self, sender: CommandSender, args: list[str]) -> bool:
        if not _is_player(sender):
            sender.send_error_message(messages.players_only("set a curfew"))
            return True

        uuid = str(sender.unique_id)

        if len(args) == 1 and args[0].lower() == "end":
            existed = self._service.clear_schedule(uuid, sender.name)
            sender.send_message(messages.curfew_cleared() if existed else messages.curfew_none_set())
            return True

        if len(args) != 3:
            sender.send_error_message(messages.usage_curfew())
            return True

        start = time_window.parse_clock_time(args[0])
        end = time_window.parse_clock_time(args[1])
        code = args[2].upper()

        if start is None:
            sender.send_error_message(messages.invalid_start(args[0]))
            return True
        if end is None:
            sender.send_error_message(messages.invalid_end(args[1]))
            return True
        if start == end:
            sender.send_error_message(messages.same_start_end())
            return True

        zone = self._resolve_zone(sender, code)
        if zone is None:
            return True  # error already sent

        schedule = CurfewSchedule(start_minute=start, end_minute=end, timezone=zone)
        self._service.set_schedule(uuid, schedule)
        sender.send_message(messages.curfew_set(schedule))
        return True

    def _resolve_zone(self, sender: CommandSender, code: str):
        """Resolve a tz code to an IANA zone, sending an error and returning
        ``None`` on failure."""
        ip = ""
        try:
            ip = sender.address.hostname
        except Exception:
            pass

        result = self._resolver.resolve(code, ip)
        if result.ok:
            return result.zone

        if result.status == ResolveStatus.LOCATION_MISMATCH:
            sender.send_error_message(messages.location_mismatch(code, result.detail or "elsewhere"))
        else:
            sender.send_error_message(messages.unknown_code(code))
        return None
