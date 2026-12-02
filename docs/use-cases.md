# Emergency traffic information · Use-case catalog

![Emergency traffic information system with exactly four external actors and five use cases.](figures/emergency-use-cases.svg)

[Editable PlantUML](figures/emergency-use-cases.puml) · [Publication SVG](figures/emergency-use-cases.svg). The exact SVG used in the dashboard is also included under `civicrelay/assets/`. Solid associations mean participation, **not** flow direction. Both emergency views point to the mandatory shared check with `«include»`. The gateway is an external machine actor. The journal and projections are internal collaborators, not extra actors.

| Actor | Goal / trigger | Successful result | Alternate result / evidence |
|---|---|---|---|
| Sensor Gateway | **Submit traffic reading** when a normalized sample is ready | Trusted CLI reports a journal sequence after commit | Duplicate returns the original sequence; conflicting content is rejected. `test_idempotency_conflict_and_receipt`. |
| Emergency Dispatcher | **Compare corridors** when reviewing conditions during an incident | Network view gives condition and freshness for all six fictional corridors at the same replay clock | An unobserved or stale corridor is unverified, not free-flowing. `test_unknown_is_not_stale`. |
| Field Responder | **Read corridor brief** for a selected corridor | Brief gives the last observation, unit-bearing values and age | A stale value is explicitly historical; never-seen values are null. `test_api_alignment_and_health`, browser acceptance. |
| Traffic Operations Analyst | **Inspect feed quality** when updates seem delayed | Analyst sees receipt/observation times, late arrivals and independent offsets | A paused reader can have backlog even while the map updates. `test_quality_consumer_catches_up`. |

**Shared use case: Check data freshness.** Input: last observation time (if any) and evaluation clock. Output: `current` at 0–30 seconds, `stale` above 30, `unknown` when no observation exists. It is mandatory, including on failure. No actor gets a navigational instruction from the result.

**Important deployment distinction:** actor associations are not authorization decisions. The public demo is read-only, synthetic, and unauthenticated. A real deployment would need identity, purpose-limited role/incident scopes and audited access before opening a feed.
