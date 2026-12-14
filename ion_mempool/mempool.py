"""Rung 5: the mempool as a physical queue.

An operation waits in line only if it declares itself in device terms
and the declaration survives a physics check.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from .topology import Topology

MEMPOOL_MAX_AGE = 3600.0


class MempoolError(ValueError):
    """The op is not allowed to wait in line."""


@dataclass(frozen=True)
class IonOp:
    op_id: str
    issuer: str
    kind: str
    zones: tuple[str, ...]
    declared_motion_us: float
    declared_readouts: int
    payload: str = ""
    fee_per_us: float = 0.0
    arrived_at: float = 0.0

    def digest(self) -> str:
        h = hashlib.sha256()
        h.update(self.op_id.encode())
        h.update(self.issuer.encode())
        h.update(self.kind.encode())
        h.update(",".join(self.zones).encode())
        h.update(f"{self.declared_motion_us:.3f}".encode())
        h.update(str(self.declared_readouts).encode())
        h.update(self.payload.encode())
        return h.hexdigest()


@dataclass
class _Entry:
    op: IonOp
    expires_at: float


@dataclass
class Mempool:
    topology: Topology
    now: float = 0.0
    max_age: float = MEMPOOL_MAX_AGE
    entries: dict[str, _Entry] = field(default_factory=dict)

    def admit(self, op: IonOp) -> None:
        if op.op_id in self.entries:
            raise MempoolError(f"duplicate op_id {op.op_id}")
        for zone in op.zones:
            if not self.topology.has_zone(zone):
                raise MempoolError(f"unknown zone {zone}: op touches hardware the trap does not have")
        distinct = set(op.zones)
        minimum = self.topology.minimum_motion_us(distinct)
        if op.declared_motion_us < minimum:
            raise MempoolError(
                f"declared motion {op.declared_motion_us:.0f}us below topology minimum "
                f"{minimum:.0f}us for zones {sorted(distinct)}: naked lie, refused on arrival"
            )
        if op.declared_motion_us < 0:
            raise MempoolError("negative motion")
        if op.declared_readouts < 0:
            raise MempoolError("negative readouts")
        if op.arrived_at > self.now:
            raise MempoolError("op claims to arrive in the future")
        self.entries[op.op_id] = _Entry(op=op, expires_at=op.arrived_at + self.max_age)

    def drop_expired(self) -> list[str]:
        dropped = [
            op_id
            for op_id, entry in self.entries.items()
            if entry.expires_at <= self.now
        ]
        for op_id in dropped:
            del self.entries[op_id]
        return dropped

    def size(self) -> int:
        return len(self.entries)

    def schedule(self, motion_budget_us: float, k: int = 10) -> list[IonOp]:
        """Highest fee-per-us first, total declared motion within budget."""
        self.drop_expired()
        ranked = sorted(
            self.entries.values(),
            key=lambda e: (-e.op.fee_per_us, e.op.arrived_at, e.op.op_id),
        )
        chosen: list[IonOp] = []
        spent = 0.0
        for entry in ranked:
            if len(chosen) >= k:
                break
            if spent + entry.op.declared_motion_us > motion_budget_us:
                continue
            chosen.append(entry.op)
            spent += entry.op.declared_motion_us
        return chosen

    def spent_motion(self, ops: list[IonOp]) -> float:
        return sum(op.declared_motion_us for op in ops)
