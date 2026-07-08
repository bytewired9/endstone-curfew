"""Resolve a timezone abbreviation to a concrete IANA zone.

This ties together two collaborators — an abbreviation table (pure) and a
:class:`GeoLocator` (injected) — to turn something ambiguous like ``"CST"`` into
a single IANA zone, using the player's IP to disambiguate. It returns a
structured :class:`ResolveResult`; turning that into player-facing text is the
job of :mod:`endstone_curfew.messages`, not this module (Single Responsibility).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional

from endstone_curfew.timezone import abbreviations
from endstone_curfew.timezone.geolocation import GeoLocator


class ResolveStatus(Enum):
    """Why a resolution succeeded or failed."""

    OK_FROM_LOCATION = auto()   # geolocated and the code matches the location
    OK_FROM_FALLBACK = auto()   # geo unavailable; used curated default zone
    OK_AMBIGUOUS = auto()       # geo unavailable and no curated default; guessed
    UNKNOWN_CODE = auto()       # not a recognized abbreviation at all
    LOCATION_MISMATCH = auto()  # geolocated, but the code doesn't fit that place


@dataclass(frozen=True)
class ResolveResult:
    """Outcome of resolving an abbreviation.

    ``zone`` is the resolved IANA zone, or ``None`` on failure. ``status``
    explains the outcome and ``detail`` carries any extra context (e.g. the
    geolocated zone that caused a mismatch) for message construction.
    """

    status: ResolveStatus
    zone: Optional[str] = None
    detail: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.zone is not None


class TimezoneResolver:
    """Resolves abbreviations to IANA zones using an injected geolocator."""

    def __init__(self, geolocator: GeoLocator) -> None:
        self._geo = geolocator

    def resolve(self, code: str, ip: str) -> ResolveResult:
        """Resolve ``code`` for a player connecting from ``ip``."""
        code = code.upper()

        if not abbreviations.is_known_abbreviation(code):
            return ResolveResult(ResolveStatus.UNKNOWN_CODE)

        geo_zone = self._geo.locate_timezone(ip)

        if geo_zone:
            # Best path: the player's location actually uses this code.
            if abbreviations.zone_uses_abbreviation(geo_zone, code):
                return ResolveResult(ResolveStatus.OK_FROM_LOCATION, geo_zone)
            # Or the code maps to their exact zone even if the current season's
            # abbreviation differs.
            if geo_zone in abbreviations.zones_for_abbreviation(code):
                return ResolveResult(ResolveStatus.OK_FROM_LOCATION, geo_zone)
            # Located, but the code doesn't belong there — likely a mistake.
            return ResolveResult(ResolveStatus.LOCATION_MISMATCH, None, detail=geo_zone)

        # No geolocation: fall back to a curated representative zone.
        fallback = abbreviations.fallback_zone(code)
        if fallback:
            return ResolveResult(ResolveStatus.OK_FROM_FALLBACK, fallback)

        # Known to tzdata but uncurated and no geo — pick a deterministic guess.
        candidates = sorted(abbreviations.zones_for_abbreviation(code))
        if candidates:
            return ResolveResult(ResolveStatus.OK_AMBIGUOUS, candidates[0])

        return ResolveResult(ResolveStatus.UNKNOWN_CODE)
