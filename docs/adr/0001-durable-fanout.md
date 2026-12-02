# ADR 001 · Retain an event once, consume it independently

**Status:** implemented for the standalone lab.

**Context.** The field brief and quality analyst both need the same observations, but a stopped quality reader must not permanently lose its input or prevent the next successful map batch.

**Alternatives.** Calling observers inline is a good small-process design but does not by itself survive restart. A single competing-consumer queue would assign a reading to only one worker rather than both logical readers. A managed broker can offer independently retained subscriptions, but it adds operational setup that a reviewer should not need to reproduce the experiment.

**Decision.** Use a retained SQLite journal and one named cursor per subscription. Commit a subscriber’s local result and cursor together. Registration is by subscriber name and implementation of `apply`, not a switch statement in the publisher. Keep all network effects outside projection transactions.

**Consequences.** Restart and independent replay are observable with two commands. SQLite serializes writers; an open batch still ties up the write lock. There is no automated poison-message quarantine: a failing subscriber must be repaired and retried, not silently advanced. Move to a partitioned broker and independent stores only after validating a capacity requirement, ownership boundaries and replay semantics.

**Evidence.** `tests/test_pipeline.py` injects a failure after the subscriber writes a result but before its cursor advances; both changes roll back. `scripts/verify_replay.py` rebuilds both projections with a different batch size.
