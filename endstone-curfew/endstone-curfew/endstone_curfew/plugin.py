"""Plugin entry point and composition root.

This class is deliberately thin: it declares Endstone metadata, wires the
concrete implementations together at startup (the *only* place that decides
which implementations to use), and forwards Endstone's command callback to the
command handler. All behaviour lives in the service, trackers, resolver, and
pure helpers.
"""

from __future__ import annotations

from typing import ClassVar, Optional

from endstone.command import Command, CommandSender
from endstone.plugin import Plugin

from endstone_curfew.afk_tracker import AfkTracker
from endstone_curfew.commands import CurfewCommands
from endstone_curfew.curfew_service import CurfewService
from endstone_curfew.endstone_adapters import EndstonePlayerGateway
from endstone_curfew.listeners import CurfewListeners
from endstone_curfew.reminder_tracker import ReminderTracker
from endstone_curfew.schedule_repository import ConfigScheduleRepository
from endstone_curfew.timezone import (
    DEFAULT_GEO_ENDPOINT,
    IpApiGeoLocator,
    TimezoneResolver,
)

# The watcher runs every second (20 ticks). That's fine resolution for a 10s
# reminder and for triggering the ban at curfew start.
_CHECK_PERIOD_TICKS = 20


class CurfewPlugin(Plugin):
    api_version: ClassVar[str] = "0.6"
    name: ClassVar[str] = "curfew"
    version: ClassVar[str] = "1.0.0"
    authors: ClassVar[list[str]] = ["Jake"]
    description: ClassVar[str] = (
        "Per-player real-world recurring curfew with reminders, AFK bypass, and temp-bans."
    )

    commands: ClassVar[dict] = {
        "curfew": {
            "description": "Set or clear your recurring real-world curfew.",
            "usages": [
                "/curfew <start: int> <end: int> <tzcode: string>",
                "/curfew end",
            ],
            "permissions": ["curfew.command.curfew"],
        },
        "afk": {
            "description": "Bypass your curfew until you move.",
            "usages": ["/afk"],
            "permissions": ["curfew.command.afk"],
        },
    }

    permissions: ClassVar[dict] = {
        "curfew.command.curfew": {"description": "Set/clear your curfew.", "default": True},
        "curfew.command.afk": {"description": "Toggle AFK curfew bypass.", "default": True},
    }

    def __init__(self) -> None:
        super().__init__()
        self._commands: Optional[CurfewCommands] = None

    # ---- lifecycle: compose the object graph -------------------------------

    def on_enable(self) -> None:
        self.save_default_config()

        endpoint = self.config.get("geo_ip_endpoint") or DEFAULT_GEO_ENDPOINT

        repository = ConfigScheduleRepository(
            load=lambda: self.config.get("curfews", {}),
            save=self._save_curfews,
        )
        gateway = EndstonePlayerGateway(self.server, self.logger)
        afk_tracker = AfkTracker()
        reminder_tracker = ReminderTracker()
        resolver = TimezoneResolver(IpApiGeoLocator(endpoint=endpoint))

        service = CurfewService(repository, gateway, afk_tracker, reminder_tracker)
        self._commands = CurfewCommands(service, resolver, afk_tracker)

        self.register_events(CurfewListeners(service, afk_tracker))
        self.server.scheduler.run_task(
            self, service.tick, delay=_CHECK_PERIOD_TICKS, period=_CHECK_PERIOD_TICKS
        )
        self.logger.info(f"Curfew enabled. {len(repository)} curfew(s) loaded.")

    def _save_curfews(self, mapping: dict) -> None:
        self.config["curfews"] = mapping
        self.save_config()

    # ---- command forwarding ------------------------------------------------

    def on_command(self, sender: CommandSender, command: Command, args: list[str]) -> bool:
        if self._commands is None:
            return False
        return self._commands.handle(sender, command.name, args)
