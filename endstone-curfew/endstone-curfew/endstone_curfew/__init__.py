"""Endstone Curfew — per-player, real-world, recurring curfew.

Public entry point is :class:`CurfewPlugin`. The package is organized so that
Endstone-specific code lives only at the edges (``plugin``, ``listeners``,
``commands``, ``endstone_adapters``) while the domain logic (``models``,
``time_window``, ``curfew_service``, trackers, ``timezone``) is framework-free
and unit-testable.
"""

from endstone_curfew.plugin import CurfewPlugin

__all__ = ["CurfewPlugin"]
