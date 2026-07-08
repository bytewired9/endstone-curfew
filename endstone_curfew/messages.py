"""All player-facing text in one place.

Centralizing strings keeps wording consistent and makes the service/command
layers read as intent ("send the curfew-set message") rather than string
soup. Chat messages use Bedrock ``§`` colour codes; the kick screen message is
deliberately plain text (no colour codes).
"""

from __future__ import annotations

from endstone_curfew.models import CurfewSchedule

# Prefix shown on in-chat curfew messages.
_TAG = "§6[Curfew]§r"


def curfew_set(schedule: CurfewSchedule) -> str:
    """Confirmation shown after a curfew is successfully set.

    Shows the plain IANA timezone name with no conversion/arrow notice.
    """
    overnight = " §7(overnight)§r" if schedule.crosses_midnight() else ""
    return (
        f"{_TAG} §fCurfew set: §e{schedule.start_hhmm()}§f–§e{schedule.end_hhmm()} "
        f"§b{schedule.timezone}§r{overnight}§f. "
        f"Recurring daily. Reminders at 15m, 5m, and 10s."
    )


def curfew_cleared() -> str:
    return f"{_TAG} §fYour curfew has been cleared."


def curfew_none_set() -> str:
    return f"{_TAG} §fYou didn't have a curfew set."


def reminder(label: str) -> str:
    return (
        f"§c[Curfew]§r §fYour curfew begins in §e{label}§f. "
        f"Use §b/afk§f only if you'll be away from keyboard."
    )


def afk_enabled() -> str:
    return "§a[Curfew]§r §fAFK bypass active. Your curfew is paused until you move."


def afk_ended() -> str:
    return "§e[Curfew]§r §fAFK bypass ended — you moved."


def kick_message(end_label: str) -> str:
    """Message shown on the kick/ban screen. Plain text, no colour codes."""
    return (
        "Curfew in effect.\n"
        f"You can rejoin after {end_label}.\n"
        "Sleep well! (recurring daily)"
    )


def ban_reason(end_label: str) -> str:
    return f"Curfew in effect until {end_label}."


# ---- error / usage strings ------------------------------------------------

def players_only(action: str) -> str:
    return f"§cOnly a player can {action}."


def usage_curfew() -> str:
    return (
        "§cUsage: §f/curfew <start24> <end24> <tzcode>  "
        "e.g. /curfew 2200 0600 CST   — or   /curfew end"
    )


def invalid_start(value: str) -> str:
    return f"§cInvalid start time '{value}'. Use 24h like 22 or 2200."


def invalid_end(value: str) -> str:
    return f"§cInvalid end time '{value}'. Use 24h like 6 or 0600."


def same_start_end() -> str:
    return "§cStart and end can't be the same time."


def unknown_code(code: str) -> str:
    return (
        f"§c'{code}' isn't a timezone code I recognize. "
        "Try CST, EST, PST, GMT, CET, JST, AEST…"
    )


def location_mismatch(code: str, located_zone: str) -> str:
    return (
        f"§cYou typed {code}, but your connection looks like it's in "
        f"{located_zone}, which doesn't use {code}. Double-check the code."
    )
