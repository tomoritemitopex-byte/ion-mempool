"""Walk the physical queue: fill it, refuse the zero-motion cheat,
schedule a block under a motion budget, watch an op die of age."""
from __future__ import annotations

from ion_mempool import IonOp, Mempool, MempoolError, Topology


def main() -> None:
    topo = Topology(zones=frozenset({"load", "memory", "readout", "logic"}))
    pool = Mempool(topology=topo, now=0.0)

    ops = [
        IonOp("op-a", "alice", "transfer", ("load", "readout"), 250.0, 1, "a->b 5", 0.010, 0.0),
        IonOp("op-b", "bob", "mint", ("readout",), 100.0, 1, "mint 3", 0.050, 0.0),
        IonOp("op-c", "carol", "vote", ("logic", "memory"), 220.0, 0, "vote yes", 0.020, 0.0),
    ]
    for op in ops:
        pool.admit(op)
    print(f"queue: {pool.size()} ops, all declared in device terms")

    try:
        pool.admit(
            IonOp("op-lie", "eve", "transfer", ("load", "readout"), 0.0, 1, "free lunch", 0.999, 0.0)
        )
    except MempoolError as e:
        print(f"zero-motion cheat: REFUSED ({e})")

    try:
        pool.admit(
            IonOp("op-ghost", "eve", "transfer", ("atlantis",), 100.0, 0, "touches nothing", 0.5, 0.0)
        )
    except MempoolError as e:
        print(f"fictional zone:   REFUSED ({e})")

    block = pool.schedule(motion_budget_us=500.0)
    print(f"block under 500us budget: {[op.op_id for op in block]} "
          f"({pool.spent_motion(block):.0f}us declared motion)")

    pool.now = 3601.0
    dropped = pool.drop_expired()
    print(f"t=3601: {dropped} died of age (ions rethermalize, ops do not wait forever)")
    print(f"queue: {pool.size()}")


if __name__ == "__main__":
    main()
