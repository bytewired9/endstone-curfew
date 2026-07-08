"""Pure time-window calculations for curfews.

Every function here is a pure function of its inputs (plus the current wall
clock, which is injected as a ``datetime`` so tests can pin it). No Endstone,
no persistence, no network. This is the single place that understands how a
``CurfewSchedule`` relates to "now".
"""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from endstone_curfew.models import CurfewSchedule


def parse_clock_time(value: str) -> int | None:
    """Parse a 24-hour time into minutes since midnight.

    Accepts ``HH`` or ``HHMM`` (and the intermediate ``HMM``), e.g. ``"22"``,
    ``"2230"``, ``"6"``, ``"0600"``. Returns minutes since midnight, or ``None``
    if the string isn't a valid time.
    """
    if not value.isdigit():
        return None
    if len(value) <= 2:
        hours, minutes = int(value), 0
    elif len(value) in (3, 4):
        hours, minutes = int(value[:-2]), int(value[-2:])
    else:
        return None
    if not (0 <= hours <= 23 and 0 <= minutes <= 59):
        return None
    return hours * 60 + minutes


def now_in_zone(timezone: str) -> datetime:
    """Current timezone-aware ``datetime`` in the given IANA zone."""
    return datetime.now(ZoneInfo(timezone))


def is_within_window(minutes_now: float, start_minute: int, end_minute: int) -> bool:
    """Is ``minutes_now`` inside the half-open window ``[start, end)``?

    Correctly handles windows that cross midnight (``start > end``). A
    zero-length window (``start == end``) is treated as always-off.
    """
    if start_minute == end_minute:
        return False
    if start_minute < end_minute:
        return start_minute <= minutes_now < end_minute
    # Crosses midnight, e.g. 22:00 (1320) -> 06:00 (360).
    return minutes_now >= start_minute or minutes_now < end_minute


def _minutes_of_day(moment: datetime) -> float:
    return moment.hour * 60 + moment.minute + moment.second / 60.0


def seconds_until_curfew(schedule: CurfewSchedule, moment: datetime | None = None) -> float:
    """Seconds until the schedule's next *start*.

    Returns ``0.0`` when ``moment`` is already inside the curfew window (i.e.
    curfew is active right now). ``moment`` defaults to the current time in the
    schedule's timezone; pass an explicit value in tests.
    """
    now = moment or now_in_zone(schedule.timezone)
    minutes_now = _minutes_of_day(now)

    if is_within_window(minutes_now, schedule.start_minute, schedule.end_minute):
        return 0.0

    next_start = now.replace(
        hour=schedule.start_minute // 60,
        minute=schedule.start_minute % 60,
        second=0,
        microsecond=0,
    )
    if next_start <= now:
        next_start += timedelta(days=1)
    return (next_start - now).total_seconds()


def curfew_end_datetime(schedule: CurfewSchedule, moment: datetime | None = None) -> datetime:
    """The ``datetime`` at which the current/next curfew window ends.

    Used as the expiry for a temporary ban so the player can rejoin
    automatically. Always returns a moment in the future relative to ``moment``.
    """
    now = moment or now_in_zone(schedule.timezone)
    end_dt = now.replace(
        hour=schedule.end_minute // 60,
        minute=schedule.end_minute % 60,
        second=0,
        microsecond=0,
    )
    if end_dt <= now:
        end_dt += timedelta(days=1)
    return end_dt
