# Operator runbook

## Lab operating model

The CLI writes a local **working journal**. The web server serves three independently built **sealed replay archives**. Ingesting into `sample.db` does not change the web fixtures. Each archive is a reproducible two-minute scenario with 25 frames, one frame per five simulated seconds. The observing clock is an injected integer UTC timestamp, not the browser’s clock. A paused replay does not age with wall time.

| Probe | Meaning | What it does not mean |
|---|---|---|
| `GET /health/live` | The HTTP process can respond | Frames are readable or observations are current |
| `GET /health/ready` | Each archive can be opened read-only and contains its final frame | An external feed is healthy; none are connected |
| `GET /metrics` | Prometheus-style fixture event counts for the final frame in each scenario | Production request latency or live traffic metrics |
| `GET /api/v1/replays/recovery/frames/10/quality` | Actual checkpoints/lag and analyzed quality samples at that step | The delayed quality reader has already analyzed the entire backlog |

## Triage by symptom

**Old corridor, zero reader lag.** Inspect `observed_at` and the last arrivals for that corridor. Zero lag says all *received* events were processed; it says nothing about an upstream sensor that stopped publishing. Never reset the clock to make the observation look fresh.

**Only the quality reader is behind.** Compare offsets. In Delivery disorder, `quality.v1` holds at offset 48 for frames 8–13. It catches up at frame 14 and reports the delayed C02 sample. In a working journal, fix the failed handler and rerun `python -m civicrelay project --db sample.db --only quality`. Do not advance the cursor by hand.

**Conflicting event ID.** Intake exits nonzero and preserves the first payload. Inspect the producer namespace and schema offline. Correct the producing adapter; do not overwrite the first fact to make the warnings disappear. NDJSON intake commits one line at a time: a rejected line leaves earlier accepted lines durable.

**Readiness failure.** For generated replay data, stop the server, move the suspect replay directory aside, then seed a *new* directory and point `RELAY_DATA_DIR` at it. Do not do this to a working journal that contains irreplaceable input. Protect working databases using SQLite’s supported backup mechanism, including concurrent WAL state; copying a live `.db` file alone is not a backup plan.

## Recovery rehearsal

`python -m scripts.verify_replay` copies canonical accepted messages into fresh databases, changes subscriber order and drains in batches of 11. It compares stable hashes of latest observations, quality samples and consumer cursors. A mismatch exits nonzero. This is a **projection recovery check**, not an assertion that the whole database can be backed up from the accepted messages.

## Before a real pilot

- Validate units, aggregation, observation clocks, per-device identity, quality thresholds, multi-source conflicts and retention with domain owners. Decide how to handle clock skew and gateway restarts.
- Replace public fixture routes with authenticated, authorized services. Separate gateway write permissions, incident-scoped human access, audited administration and operational metrics. Protect transport, backups and credentials. Do not add plates, people, responder positions or patient identifiers without a separate review.
- Choose replication/retention and backup policies; rehearse restoration against agreed recovery objectives. Limit reader batch size and retries; define a reviewed quarantine/reprocessing path. Measure storage growth and broker backlog.
- **Proposed**, not measured: at 100 accepted readings/s, target p95 accepted-to-screen latency ≤2 s for healthy feeds; measure at both boundaries and count failures, not just successful requests. Exercise burst load, a disconnected gateway, a stopped consumer and recovery. Measure clock age separately. The bundled benchmark cannot certify this target.
- Review dependency provenance, pin a base-image digest for release, test the actual container, accessibility and device compatibility, and obtain municipal/operational sign-off. This design never issues traffic-light or emergency-dispatch commands.
