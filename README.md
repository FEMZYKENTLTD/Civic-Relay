# Civic Relay

**An event-time traffic observatory for a fictional city.** A silent sensor is not a clear road. Civic Relay preserves that distinction all the way from a durable event journal to the dispatcher’s screen.

A portfolio project by **Olufemi Keripe** · Python 3.13 · FastAPI · SQLite · browser-native SVG/JavaScript.

![Civic Relay rendering the morning surge scenario. Six selectable corridors sit alongside a timestamped condition brief and a replay timeline.](docs/figures/observatory.png)

## Run the observatory

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m civicrelay serve
```

Open **http://127.0.0.1:8000**. On Windows, activate with `.venv\Scripts\activate`. No account, API key, map service, cloud bill, or Node build is required. The first start builds three local journals and 75 replay frames in `.relay/`. The browser never sends a write request. To run the supplied container configuration instead, use `docker compose up --build`; the host port is loopback-only by default.

### A two-minute portfolio walkthrough

| Try this | What to look for | Why it matters |
|---|---|---|
| **Morning surge**, frame 12 | Select Lantern Row on the map or in the keyboard-accessible register. | The brief shows the underlying speed, occupancy and age; the line color alone is not the evidence. |
| **Silent gateway**, frame 12 | Compare Harbor Arc with North Exchange. | One has an old measurement, the other has no measurement. Neither is shown as clear. |
| **Delivery disorder**, frames 10 → 14 | Open **Feed quality**. At frame 10 the quality reader is 19 events behind while the corridor reader is caught up. At 14 both are caught up. | A repeated delivery is suppressed and a late reading is retained without rewinding the map. |

The address bar preserves the scenario, selected corridor, frame and tab. Playback moves through **simulation time**; it does not follow live traffic.

## What is actually implemented

- **Durable publish–subscribe.** A producer appends one immutable, versioned reading. Named subscribers consume independently. Each batch commits its local projection and cursor together; a failure rolls both back.
- **Defined identity and ordering.** Same ID + same validated payload = one accepted event. Same ID + different payload = conflict. Newer observation time wins; equal times use event ID as a documented, deterministic tie-breaker.
- **Two real projections.** The corridor reader chooses the newest observation; the quality reader identifies late arrivals and transit delay. Neither imports or reads the other’s implementation. The UI is built from their outputs, not random numbers generated in the browser.
- **Explicit time semantics.** An observation is current at age 30 s and stale at 31 s. Stale and never-seen corridors have `condition: unverified`. Historical values retain their units and time.
- **Rebuild evidence.** A verifier replays the accepted journal into an empty database, runs consumers in a different order and batch size, and checks SHA-256 digests of the resulting projections and checkpoints.

## Review the design

| Artifact | What it answers |
|---|---|
| [Architecture and sequence diagram](docs/architecture.md) | Which operations share a transaction? Where can progress diverge? |
| [Four-actor UML and use-case catalog](docs/use-cases.md) | Who contributes observations, consumes them or investigates quality? |
| [ADR 01: durable fan-out](docs/adr/0001-durable-fanout.md) · [ADR 02: event time](docs/adr/0002-event-time.md) | Why a log and not inline observers? Why not use receipt time? |
| [Event JSON Schema](contracts/traffic.reading.v1.schema.json) · [OpenAPI](contracts/openapi.json) | Which fields and responses form the public contract? |
| [Verification evidence](docs/verification.md) · [Runbook](docs/runbook.md) | How can a reviewer reproduce the claims and recover derived state? |
| [Publishing](docs/publishing.md) · [Security boundary](SECURITY.md) | How do I publish the project, and what must change before a real deployment? |

## Work with the event pipeline, not just the UI

Use a **new** working database; the web replay archives are sealed fixtures. These commands ingest three deliveries, including a late observation and an identical retry:

```bash
python -m civicrelay ingest --db sample.db < examples/intake.ndjson
python -m civicrelay project --db sample.db --only corridor
python -m civicrelay project --db sample.db --only quality
python -m civicrelay inspect --db sample.db --at 151
```

Expected: **2 accepted, 1 duplicate, 1 late**. Orchard Link’s last speed is **36 km/h** (not the late 8 km/h reading). At evaluation time 151 its age is 31 s, so its current condition is **unverified**. Use `--at 150` to see the boundary at 30 s. The inspect command evaluates the *current projection* at the given clock; it is not an arbitrary historical query.

## Run the checks

```bash
python -m pip install -r requirements-dev.lock
python -m pytest -q --cov=civicrelay
python -m ruff check . && python -m ruff format --check .
python -m scripts.contracts --check
python -m scripts.verify_replay
python -m scripts.benchmark --reads 600
```

For browser acceptance tests, install `requirements-ui.lock`, run `python -m playwright install --with-deps chromium --only-shell`, then `python -m scripts.browser_smoke`. The test starts and stops its own temporary server. CI is configured to run lint, contract drift, coverage, deterministic replay, browser acceptance and a container build. No hosted CI run or deployment is implied by this repository.

**Scope:** An enterprise-style reference implementation, **not a certified emergency system**. There is no signal control, vehicle tracking, routing, identity provider or live-city connector. See the [deployment gates](docs/runbook.md#before-a-real-pilot). The student paper is deliberately outside the repository. No public reuse license has been selected.
