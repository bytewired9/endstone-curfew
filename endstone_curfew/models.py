"""Domain models for the curfew plugin.

This module holds plain, framework-independent value objects. Nothing here
touches Endstone, the network, or the filesystem — it can be imported and unit
tested in isolation.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CurfewSchedule:
    """A single player's recurring daily curfew.

    Attributes:
        start_minute: Curfew start as minutes since local midnight (0..1439).
        end_minute: Curfew end as minutes since local midnight (0..1439).
        timezone: IANA timezone name the times are expressed in (e.g.
            ``"America/Chicago"``). Storing the IANA zone — rather than a raw
            offset — is what keeps daylight-saving handling automatic.

    The window is interpreted as ``[start, end)`` and may cross midnight
    (``start_minute > end_minute``), e.g. 22:00 -> 06:00.
    """

    start_minute: int
    end_minute: int
    timezone: str

    def start_hhmm(self) -> str:
        """Start time formatted as ``HH:MM``."""
        return f"{self.start_minute // 60:02d}:{self.start_minute % 60:02d}"

    def end_hhmm(self) -> str:
        """End time formatted as ``HH:MM``."""
        return f"{self.end_minute // 60:02d}:{self.end_minute % 60:02d}"

    def crosses_midnight(self) -> bool:
        """True if the window wraps past midnight (start later than end)."""
        return self.start_minute > self.end_minute

    def to_dict(self) -> dict:
        """Serialize to a plain dict for persistence."""
        return {
            "start": self.start_minute,
            "end": self.end_minute,
            "tz": self.timezone,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CurfewSchedule":
        """Rehydrate from a persisted dict. Raises KeyError/TypeError on bad data."""
        return cls(
            start_minute=int(data["start"]),
            end_minute=int(data["end"]),
            timezone=str(data["tz"]),
        )
