"""Property tests: the physical queue refuses fiction and pays by ion time."""
from __future__ import annotations

import unittest

from ion_mempool import IonOp, Mempool, MempoolError, Topology

TOPO = Topology(zones=frozenset({"load", "memory", "readout", "logic"}), shuttle_cost_us=100.0)


def op(op_id="op", zones=("readout",), motion=100.0, fee=0.01, arrived=0.0, readouts=1):
    return IonOp(op_id, "issuer", "transfer", zones, motion, readouts, "p", fee, arrived)


class TestAdmission(unittest.TestCase):
    def test_honest_op_admitted(self):
        pool = Mempool(topology=TOPO)
        pool.admit(op())
        self.assertEqual(pool.size(), 1)

    def test_unknown_zone_refused(self):
        pool = Mempool(topology=TOPO)
        with self.assertRaises(MempoolError):
            pool.admit(op(zones=("atlantis",)))

    def test_zero_motion_between_distinct_zones_refused(self):
        pool = Mempool(topology=TOPO)
        with self.assertRaises(MempoolError):
            pool.admit(op(zones=("load", "readout"), motion=0.0))

    def test_motion_below_minimum_refused(self):
        pool = Mempool(topology=TOPO)
        with self.assertRaises(MempoolError):
            pool.admit(op(zones=("load", "memory", "readout"), motion=150.0))

    def test_negative_declared_refused(self):
        pool = Mempool(topology=TOPO)
        with self.assertRaises(MempoolError):
            pool.admit(op(motion=-1.0))
        with self.assertRaises(MempoolError):
            pool.admit(op(readouts=-1))

    def test_duplicate_op_id_refused(self):
        pool = Mempool(topology=TOPO)
        pool.admit(op(op_id="dup"))
        with self.assertRaises(MempoolError):
            pool.admit(op(op_id="dup"))

    def test_future_arrival_refused(self):
        pool = Mempool(topology=TOPO, now=10.0)
        with self.assertRaises(MempoolError):
            pool.admit(op(arrived=20.0))

    def test_zero_readouts_is_legal_pure_motion_op(self):
        pool = Mempool(topology=TOPO)
        pool.admit(op(readouts=0, motion=100.0))
        self.assertEqual(pool.size(), 1)


class TestScheduling(unittest.TestCase):
    def test_priority_is_fee_per_us_not_arrival(self):
        pool = Mempool(topology=TOPO, now=10.0)
        pool.admit(op(op_id="early-cheap", fee=0.001, arrived=0.0))
        pool.admit(op(op_id="late-rich", fee=0.900, arrived=1.0))
        chosen = pool.schedule(10000.0)
        self.assertEqual([o.op_id for o in chosen], ["late-rich", "early-cheap"])

    def test_budget_is_respected(self):
        pool = Mempool(topology=TOPO)
        pool.admit(op(op_id="a", motion=300.0, fee=0.5))
        pool.admit(op(op_id="b", motion=300.0, fee=0.4))
        pool.admit(op(op_id="c", motion=300.0, fee=0.3))
        chosen = pool.schedule(motion_budget_us=600.0)
        self.assertEqual(sorted(o.op_id for o in chosen), ["a", "b"])
        self.assertLessEqual(pool.spent_motion(chosen), 600.0)

    def test_budget_skips_rich_op_that_does_not_fit(self):
        pool = Mempool(topology=TOPO)
        pool.admit(op(op_id="huge-rich", motion=900.0, fee=0.9))
        pool.admit(op(op_id="small-poor", motion=100.0, fee=0.1))
        chosen = pool.schedule(motion_budget_us=200.0)
        self.assertEqual([o.op_id for o in chosen], ["small-poor"])

    def test_k_cap(self):
        pool = Mempool(topology=TOPO)
        for i in range(5):
            pool.admit(op(op_id=f"o{i}", motion=100.0, fee=0.1 * (5 - i)))
        self.assertEqual(len(pool.schedule(100000.0, k=3)), 3)


class TestExpiry(unittest.TestCase):
    def test_expired_ops_die(self):
        pool = Mempool(topology=TOPO, max_age=100.0)
        pool.admit(op(op_id="old", arrived=0.0))
        pool.now = 101.0
        self.assertEqual(pool.drop_expired(), ["old"])
        self.assertEqual(pool.size(), 0)

    def test_expired_ops_never_scheduled(self):
        pool = Mempool(topology=TOPO, max_age=100.0)
        pool.admit(op(op_id="old", arrived=0.0, fee=9.9))
        pool.now = 200.0
        self.assertEqual(pool.schedule(10000.0), [])

    def test_ties_broken_by_arrival_then_id(self):
        pool = Mempool(topology=TOPO, now=10.0)
        pool.admit(op(op_id="same-2", arrived=1.0))
        pool.admit(op(op_id="same-1", arrived=1.0))
        chosen = pool.schedule(10000.0)
        self.assertEqual([o.op_id for o in chosen], ["same-1", "same-2"])


if __name__ == "__main__":
    unittest.main()
