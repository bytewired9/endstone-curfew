"""Persistence for curfew schedules, behind an interface.

The rest of the plugin depends on the :class:`ScheduleRepository` protocol, not
on Endstone's config object. That keeps the storage mechanism swappable (config
file today, a database tomorrow) and makes the service layer unit-testable with
an in-memory fake.
"""

from __future__ import annotations

from typing import Dict, Iterator, Optional, Protocol

from endstone_curfew.models import CurfewSchedule


class ScheduleRepository(Protocol):
    """Stores and retrieves per-player curfew schedules, keyed by player UUID."""

    def get(self, player_uuid: str) -> Optional[CurfewSchedule]:
        """Return the player's schedule, or ``None`` if they have none."""
        ...

    def set(self, player_uuid: str, schedule: CurfewSchedule) -> None:
        """Create or replace the player's schedule and persist."""
        ...

    def remove(self, player_uuid: str) -> bool:
        """Delete the player's schedule. Returns True if one existed."""
        ...

    def items(self) -> Iterator[tuple[str, CurfewSchedule]]:
        """Iterate over all ``(uuid, schedule)`` pairs."""
        ...

    def __len__(self) -> int:
        ...


class InMemoryScheduleRepository:
    """A non-persistent repository — useful for tests."""

    def __init__(self) -> None:
        self._data: Dict[str, CurfewSchedule] = {}

    def get(self, player_uuid: str) -> Optional[CurfewSchedule]:
        return self._data.get(player_uuid)

    def set(self, player_uuid: str, schedule: CurfewSchedule) -> None:
        self._data[player_uuid] = schedule

    def remove(self, player_uuid: str) -> bool:
        return self._data.pop(player_uuid, None) is not None

    def items(self) -> Iterator[tuple[str, CurfewSchedule]]:
        yield from self._data.items()

    def __len__(self) -> int:
        return len(self._data)


class ConfigScheduleRepository:
    """A :class:`ScheduleRepository` backed by an Endstone plugin config.

    ``load()`` and ``save()`` are injected callables so this class never imports
    Endstone directly:

    * ``load()`` returns the persisted ``{uuid: {...}}`` mapping (or empty).
    * ``save(mapping)`` writes it back.

    Schedules are cached in memory and mirrored to config on every mutation, so
    reads are cheap and writes are durable.
    """

    def __init__(self, load, save) -> None:
        self._load = load
        self._save = save
        self._cache: Dict[str, CurfewSchedule] = {}
        self._hydrate()

    def _hydrate(self) -> None:
        raw = self._load() or {}
        if not isinstance(raw, dict):
            return
        for uuid, data in raw.items():
            try:
                self._cache[str(uuid)] = CurfewSchedule.from_dict(data)
            except (KeyError, TypeError, ValueError):
                continue  # skip corrupt entries rather than crash on enable

    def _flush(self) -> None:
        self._save({uuid: sched.to_dict() for uuid, sched in self._cache.items()})

    def get(self, player_uuid: str) -> Optional[CurfewSchedule]:
        return self._cache.get(player_uuid)

    def set(self, player_uuid: str, schedule: CurfewSchedule) -> None:
        self._cache[player_uuid] = schedule
        self._flush()

    def remove(self, player_uuid: str) -> bool:
        existed = self._cache.pop(player_uuid, None) is not None
        if existed:
            self._flush()
        return existed

    def items(self) -> Iterator[tuple[str, CurfewSchedule]]:
        yield from self._cache.items()

    def __len__(self) -> int:
        return len(self._cache)
