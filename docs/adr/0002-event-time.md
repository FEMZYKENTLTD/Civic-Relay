# ADR 002 · Freshness is about observation time

**Status:** implemented as version-one demonstration policy.

**Decision.** Define `age_s = evaluation_clock − observed_at`, in seconds. Use `received_at` for transit measurement, never to renew a reading’s freshness. Reject a future observation rather than presenting a negative age. At an equal observation time choose the lexicographically larger event ID for deterministic replay, not because a larger ID is more trustworthy.

**Rejected alternative.** Last-arrival-wins is simpler but a delayed packet could overwrite a newer speed. Keeping the last traffic class indefinitely would also turn sensor silence into apparent evidence.

**Failure behavior.** Never seen → unknown, no values. Older than 30 s → stale, last known values remain visible, **current condition unverified**. A timely zero speed is distinct from either. Reassess the 30 s threshold, the hypothetical congestion cutoffs and the strict clock-skew rule with transport domain specialists before any pilot.

**Evidence.** The Silent gateway fixture demonstrates both missing states in the same frame. Delivery disorder preserves a delayed packet for analysis without rewinding the corridor view.
