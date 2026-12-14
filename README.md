# ion-mempool

Rung 5 of the QCCD-native chain.

In a classical chain the mempool is a waiting room for abstract transactions.
Here the machine is an ion trap: an operation that is waiting to be included
is an operation an ion will physically have to perform. So this mempool does
not accept abstractions. An operation may wait in line only if it declares
itself in device terms — which zones it touches, how much motion it needs —
and the declaration survives a physics check.

## The rule

An op enters the mempool only if:

1. **Every zone it names exists** in the machine topology. An op that touches
   a zone the trap does not have is not "pending" — it is fiction.
2. **Its declared motion is at least the topology minimum.** Reaching across
   zones costs shuttles. An op claiming zero motion between two distinct
   zones is lying, and is rejected on arrival (the deep audit of the
   declaration belongs to `motion-fees`' SettlementFault; the mempool only
   refuses the naked lie).
3. **It pays by device time.** Priority is fee-per-microsecond of declared
   motion, not "gas" — the scarce resource is the ion's time.
4. **It is alive.** Ions rethermalize and decay. An op expires after its
   max age and is dropped, never silently re-ordered back in.
5. **It is not already in line.** Duplicate op ids are refused.

## What a block builder gets

`Mempool.schedule(motion_budget_us, k)` returns the highest-paying ops whose
total declared motion fits the block's motion budget (the same physics-hard
budget `motion-fees` admits on). The mempool never invents motion.

## Honesty flags

- `UNMEASURED`-style honesty from rung 1 carries over as a rule here: the
  mempool accepts ops that carry a `readouts` count of 0 (pure memory/shuttle
  ops) without pretending they were read.
- No op is ever "estimated" into the schedule. Only declared motion counts.

## Five Machines scoreboard

| # | Machine | Status |
|---|---------|--------|
| 1 | Polyglot Router | N/A — stdlib Python only, nothing to route |
| 2 | Elm | N/A — no UI surface in this rung |
| 3 | Bend/Dafny/property tests | ✅ property tests: ordering by fee-per-µs, expiry, budget fit, min-motion |
| 4 | TLA+ | N/A — single-queue admission; liveness covered by expiry tests |
| 5 | Playwright + SOL gate | N/A — no browser surface |

## Demo

```
python -m ion_mempool
```

Walks a queue filling up, refuses a zero-motion cheat, and schedules a block
under a motion budget.

## Status

**Pre-hardware.** Topology numbers are declared constants, not measurements.
Nothing here claims a real ion did anything.
