"""Machine topology: which zones exist, what motion between them costs.

Declared constants, pre-hardware. Nothing here is a measurement.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Topology:
    zones: frozenset[str]
    shuttle_cost_us: float = 100.0

    def has_zone(self, zone: str) -> bool:
        return zone in self.zones

    def minimum_motion_us(self, zones: set[str]) -> float:
        """Cheapest honest motion to serve an op touching these zones.

        One distinct zone: load/shuttle in. Two or more: at least one
        shuttle between zones per distinct zone beyond the first.
        """
        n = len(zones)
        if n == 0:
            return 0.0
        return float(n) * self.shuttle_cost_us
