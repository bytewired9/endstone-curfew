"""Tracks which pre-curfew reminders have already been sent to each player.

Keeps the "have I already warned them at 15m?" bookkeeping out of the watcher
loop. Pure and unit-testable.
"""

from __future__ import annotations

from typing import Dict, List, Set, Tuple

# Reminder checkpoints before curfew: (seconds_before, human_label).
# Longest lead time first.
DEFAULT_REMINDERS: Tuple[Tuple[int, str], ...] = (
    (15 * 60, "15 minutes"),
    (5 * 60, "5 minutes"),
    (10, "10 seconds"),
)


class ReminderTracker:
    """Decides which reminder labels are newly due for a player.

    For each player we remember the checkpoint marks already fired this cycle,
    so each reminder is sent exactly once as curfew approaches. Call
    :meth:`reset` when a cycle completes (curfew hit) or the schedule changes.
    """

    def __init__(self, reminders: Tuple[Tuple[int, str], ...] = DEFAULT_REMINDERS) -> None:
        self._reminders = reminders
        self._sent: Dict[str, Set[int]] = {}

    def due_labels(self, player_uuid: str, seconds_until: float) -> List[str]:
        """Return labels whose checkpoint we've crossed but not yet sent.

        Marks them as sent as a side effect, so a second call with the same
        ``seconds_until`` returns nothing.
        """
        already = self._sent.setdefault(player_uuid, set())
        due: List[str] = []
        for mark, label in self._reminders:
            if seconds_until <= mark and mark not in already:
                already.add(mark)
                due.append(label)
        return due

    def reset(self, player_uuid: str) -> None:
        """Clear reminder history so the next approach re-arms all checkpoints."""
        self._sent.pop(player_uuid, None)
