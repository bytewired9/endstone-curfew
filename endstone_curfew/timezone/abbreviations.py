"""Pure lookups between timezone abbreviations (CST, CET, JST, ...) and IANA
zones.

No network, no state beyond a memoized table built from the installed tzdata.
An abbreviation alone is ambiguous (``CST`` is US Central, China Standard and
Cuba Standard at once), so callers combine these helpers with geolocation to
pick the right zone — see :mod:`endstone_curfew.timezone.resolver`.
"""

from __future__ import annotations

from datetime import datetime
from functools import lru_cache
from zoneinfo import ZoneInfo, available_timezones

# Representative IANA zone for each common abbreviation, used as a fallback when
# geolocation is unavailable. Each carries correct DST rules for its region.
FALLBACK_ZONE: dict[str, str] = {
    # North America
    "EST": "America/New_York", "EDT": "America/New_York",
    "CST": "America/Chicago", "CDT": "America/Chicago",
    "MST": "America/Denver", "MDT": "America/Denver",
    "PST": "America/Los_Angeles", "PDT": "America/Los_Angeles",
    "AKST": "America/Anchorage", "AKDT": "America/Anchorage",
    "HST": "Pacific/Honolulu",
    "AST": "America/Halifax", "ADT": "America/Halifax",
    "NST": "America/St_Johns", "NDT": "America/St_Johns",
    # Europe
    "GMT": "Etc/GMT", "UTC": "Etc/UTC", "BST": "Europe/London",
    "WET": "Europe/Lisbon", "WEST": "Europe/Lisbon",
    "CET": "Europe/Paris", "CEST": "Europe/Paris",
    "EET": "Europe/Athens", "EEST": "Europe/Athens",
    "IST": "Europe/Dublin",  # also India/Israel — geolocation disambiguates
    # Asia / Pacific
    "JST": "Asia/Tokyo", "KST": "Asia/Seoul",
    "SGT": "Asia/Singapore", "HKT": "Asia/Hong_Kong",
    "AEST": "Australia/Sydney", "AEDT": "Australia/Sydney",
    "AWST": "Australia/Perth",
    "NZST": "Pacific/Auckland", "NZDT": "Pacific/Auckland",
}

# Two probe dates (winter + summer) capture both standard and daylight names.
_PROBE_DATES = (datetime(2025, 1, 15, 12), datetime(2025, 7, 15, 12))


@lru_cache(maxsize=1)
def abbreviation_to_zones() -> dict[str, frozenset[str]]:
    """Map every abbreviation to the set of IANA zones that report it.

    Built once from the installed tzdata (memoized), so it reflects whatever
    tz database ships with the server rather than a hard-coded snapshot.
    """
    table: dict[str, set[str]] = {}
    for zone_name in available_timezones():
        try:
            tz = ZoneInfo(zone_name)
        except Exception:
            continue
        for probe in _PROBE_DATES:
            abbr = probe.replace(tzinfo=tz).tzname()
            if abbr and abbr.isalpha() and 2 <= len(abbr) <= 5:
                table.setdefault(abbr.upper(), set()).add(zone_name)
    return {code: frozenset(zones) for code, zones in table.items()}


def zone_uses_abbreviation(zone: str, code: str) -> bool:
    """True if ``zone`` reports ``code`` as its abbreviation in winter or summer."""
    try:
        tz = ZoneInfo(zone)
    except Exception:
        return False
    code = code.upper()
    for probe in _PROBE_DATES:
        name = probe.replace(tzinfo=tz).tzname()
        if name and name.upper() == code:
            return True
    return False


def is_known_abbreviation(code: str) -> bool:
    """True if ``code`` is a recognized abbreviation (curated or in tzdata)."""
    code = code.upper()
    return code in FALLBACK_ZONE or code in abbreviation_to_zones()


def zones_for_abbreviation(code: str) -> frozenset[str]:
    """All IANA zones that use ``code`` (may be empty)."""
    return abbreviation_to_zones().get(code.upper(), frozenset())


def fallback_zone(code: str) -> str | None:
    """Curated representative zone for ``code``, or ``None`` if not curated."""
    return FALLBACK_ZONE.get(code.upper())
