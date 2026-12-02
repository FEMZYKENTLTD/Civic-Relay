# Verification evidence

These are locally executed checks for the delivered source, not externally certified test results or a hosted CI badge.

| Evidence | Reproduce | Interpretation |
|---|---|---|
| [Test and coverage summary](evidence/test-summary.json) | `python -m pytest -q --cov=civicrelay` | Functional, negative, boundary, concurrency, CLI, API and replay tests. Combined coverage includes Python statements and branches, **not** the browser UI. |
| [Rebuild digests](evidence/rebuild.json) | `python -m scripts.verify_replay` | Each final projection and cursor set is rebuilt from the accepted log; all three digests must match. |
| [Browser acceptance](evidence/browser.json) | `python -m scripts.browser_smoke` after installing UI requirements and Chromium | Keyboard activation; stale vs unknown; independent offsets and catch-up; play/pause; deep-link reload; mobile widths; unplanned network hosts and page errors. |
| [Local microbenchmark](evidence/benchmark.json) | `python -m scripts.benchmark --reads 600` | One warm reader across 75 sealed frames. Includes local SQLite open, read and model validation. Excludes ingestion, networking, rendering, concurrency and service-level overhead. |
| [Contract snapshots](../contracts/) | `python -m scripts.contracts --check` | Detects schema/API changes. An intentional change needs versioning and a migration decision—not just refreshed snapshots. |

## Three tests worth reading first

1. **`test_atomic_projection_rollback_and_independent_resume`** deliberately raises an error after a quality write but before its cursor advances. Reopen the journal; the pending message must be processed once, and the corridor reader must be able to advance independently.
2. **`test_concurrent_retries`** submits the same identity from multiple workers. All retries return the original sequence and one event is accepted. The related content-conflict case verifies that reusing an ID with different values cannot rewrite the history.
3. **`test_unknown_is_not_stale`** checks a frame containing both absence of data and loss of freshness. A stale brief can show historical speed, while a never-seen corridor has no numerical speed. Both remain unverified.

SQLite serializes local writers; test coverage and a fast warm read do not establish production throughput, high availability or emergency safety. The HTTP demo is intentionally public and synthetic. The Docker/hosted CI path is supplied for the owner to execute; those jobs were not run on a hosted CI runner in preparing this handoff.
