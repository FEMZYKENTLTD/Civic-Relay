# Architecture: one fact, two clocks, independent readers

## Decision boundary

The design pattern is **Publisher–Subscriber**. The concrete intermediary is a retained SQLite log, not a network broker. Logical independence does not mean these functions already run on separate machines. There is one address space in the demonstration and a write-serialization point in SQLite.

```mermaid
flowchart LR
 G[Sensor gateway / trusted CLI] -->|validated traffic.reading.v1| J[(Accepted event journal)]
 J -->|own cursor| C[Corridor subscriber]
 J -->|own cursor| Q[Quality subscriber]
 C --> L[(Latest observations)]
 Q --> A[(Quality samples)]
 L --> F[Frame builder + replay clock]
 A --> F
 F --> R[(Immutable replay frames)]
 R --> API[Read-only query API]
 API --> D[Dispatcher comparison]
 API --> B[Responder brief]
 API --> O[Operations analysis]
```

1. **Intake.** `domain.py` owns schema and policy. `Journal.publish` takes a validated immutable `TrafficReading` and a separate, trusted receive time. Unknown fields or schema versions fail validation; a future observation is rejected. A transaction serializes ID checking and append. A conflict changes the intake counter, never the prior event.
2. **Delivery.** `journal.py` depends on a `Subscriber` protocol (`name`, `apply`) and not on concrete projections. Each named subscriber reads `seq > checkpoint` in bounded batches. New names start at offset zero. They are not competing consumers that divide events among themselves.
3. **Projection.** `projections.py` uses two independent tables. The newest observation is selected by `(observed_at, event_id)`; quality counts event-time regressions *per corridor*. Transit delay and lateness are distinct: a delayed first-ever observation can have high transit delay but no earlier arrival to be out of order against.
4. **Presentation.** `replay.py` advances a supplied logical clock, drains eligible subscribers and archives a frame at each step. `/api/v1/replays/{case}/frames/{tick}` reads that immutable frame. The browser never opens the journal or computes a substitute traffic classification. Speed trend gaps represent missing current evidence; the chart is contextual, not a forecast.

```mermaid
sequenceDiagram
 participant G as Gateway
 participant J as Journal
 participant C as Corridor subscriber
 participant Q as Quality subscriber
 G->>J: Publish reading E at receipt time T
 J-->>G: Committed sequence or existing sequence
 C->>J: Read after corridor cursor
 Note over C,J: One transaction: update latest if newer + advance cursor
 Q->>J: Read after quality cursor
 Note over Q,J: One transaction: store quality samples + advance cursor
 Note over Q: If the batch fails, roll back both changes and retry
```

## Invariants and limits

- Event IDs are unique per journal. If separate gateways lack a coordinated ID scheme, namespace at intake before using this design across a city.
- Only accepted events are replayed. A clean rebuild restores final corridor and quality projections and their cursors; duplicate-attempt counters and archived playback frames are **not** recoverable from the accepted log alone.
- The transaction covers **local database writes**. An external SMS, command or HTTP call cannot be included in that atomicity guarantee. No such side effects exist in the subscribers.
- Subscribers make independent progress **between bounded transactions**. A slow handler holding the SQLite write lock delays other writers. Growing the number of web replicas does not remove that lock.
- Fixed fixture catalogs are built into private temporary directories, closed, and atomically renamed. Readers open SQLite in read-only mode. Changing event semantics or scenario fixtures requires a new catalog edition.

## Source map

| Path | Owns | Must not own |
|---|---|---|
| `domain.py` | Wire contract, units, freshness, condition thresholds | HTTP, storage or external providers |
| `journal.py` | Identity, append and transactional delivery | Traffic interpretation or concrete subscribers |
| `projections.py` | Latest corridor / quality measurements | Gateway shape or user interface |
| `views.py`, `replay.py` | Consistent fixture construction and query shapes | Actuation or live routing |
| `api.py`, `assets/` | Read-only delivery and disclosure of age | Raw ingestion or credentials |

## Design references

- [Microsoft, Publisher–Subscriber pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/publisher-subscriber): the messaging relationship and its operational trade-offs. The lab substitutes a retained local log; it does not depend on Azure.
- [Lara Letaw, *Handbook of Software Engineering Methods*](https://open.oregonstate.education/setextbook/): separating a useful component boundary from an independent deployment decision.
- [Object Management Group, UML 2.5.1](https://www.omg.org/spec/UML/2.5.1/): notation and direction of mandatory included behavior in use-case modeling.
- [QuiCap, Coupling vs Cohesion Explained](https://www.youtube.com/watch?v=TCMGU7-Ir_k): differentiating the focus of an individual component from its dependencies. Freshness thresholds and scenario values are original lab assumptions, not standards from these sources.
