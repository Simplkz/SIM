# M2 mixed full/delta concurrency contract — synthetic only

**Status:** proposed contract for the local in-memory M2 simulator. It does not establish source-specific 1C behavior, close the M2 runtime evidence gate, or authorize an adapter.

## Scope and assumptions

A single `SyntheticSyncEngine` serializes calls with its per-engine lock. For two calls started concurrently, the execution order is the order in which each call enters that critical section; thread start time is not an ordering guarantee. Tests must force each order with events/barriers instead of relying on scheduler timing.

Delta sync reads the current opaque cursor only after it owns the lock. If no committed full snapshot exists at that point, it fails with `full_sync_required`, leaves records/checkpoint/last-success unchanged, and retains one failure diagnostic.

A successful operation publishes its staged records and checkpoint together. A failed operation publishes neither and leaves the previously committed state intact.

## Checkpoint rules

- Cursors and snapshot IDs are opaque. Production code must not compare them lexically or infer ordering from their string values.
- A completed full snapshot commits its snapshot ID together with the exact `checkpoint_after` returned for that snapshot.
- Replaying the same already-committed `snapshot_id` is idempotent. If a delta has advanced the cursor since that snapshot was first committed, replaying the same snapshot must preserve the current delta cursor; the replay must not rewind the cursor to the snapshot's original `checkpoint_after`.
- A full snapshot with a different ID establishes a new snapshot/cursor pair only after full validation completes. Since the IDs/cursors are opaque, this synthetic core cannot determine whether a different snapshot is newer or older. Such ordering requires a source-defined contract and remains unresolved for any real adapter.
- Delta consumes the exact cursor present when its serialized turn begins and commits the exact next cursor returned by its successful pages. Failed delta attempts cannot change the cursor.

This intentionally defines a narrow no-rewind guarantee for replay of the same snapshot identity. It does not claim monotonic ordering across distinct opaque snapshot IDs.

## Deterministic mixed-call cases

Use the current synthetic fixture's lineage: full snapshot `synthetic-snapshot-001` establishes `synthetic-delta-cursor-001`; its delta advances to `synthetic-delta-cursor-002`. Run a full replay and delta concurrently after a baseline full, forcing both legal serialized orders:

1. **Full then delta:** the same-snapshot replay keeps cursor 001; delta reads 001 and commits 002.
2. **Delta then full:** delta reads 001 and commits 002; replay of the same snapshot ID must preserve 002 instead of restoring 001.

Both orders end with the same snapshot/cursor pair, six distinct logical record revisions (five baseline plus one delta revision), exactly one added delta version, and three retained run diagnostics (baseline plus both successful concurrent operations). Each concurrent operation has its own run ID. No result depends on comparing cursor text.

Test synchronization must block the first operation inside simulator fetch until the second thread is ready to call the engine, then release it. This proves both orders while still exercising concurrent callers.

## Non-goals

Synthetic in-memory tests only. No 1C connection, source-object assumptions, real data, runtime adapter, persistence/schema/migrations, new API, roles, permissions, CP-007 write access, or deployment. Full G0 remains **NOT PASSED**.