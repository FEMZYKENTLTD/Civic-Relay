# Security and scope

Civic Relay reads **fictional aggregate telemetry**. The public HTTP interface has no ingest, dispatch, signal-control or administrative write endpoint. CLI publication assumes a trusted local operator. There is no authentication implementation, incident-level authorization, production audit, retention enforcement, replication, or availability commitment. The four UML actors describe functionality, not four authenticated identities.

The schema rejects unexpected fields and constrains ranges, IDs and fictional corridor codes. SQLite commands bind data values. The web interface uses same-origin assets and requests. The optional container runs as a non-root user; the Compose configuration uses a read-only root filesystem, a temporary data volume, reduced capabilities and a local-only host port. These controls do not constitute a security audit.

Do not connect an actual transport or emergency feed to this lab. A real pilot requires the reviews in `docs/runbook.md`, including privacy, operations and access control. Report a concern privately to the repository owner through the host’s private reporting facility, if enabled. Never publish credentials, personal records or real incident data in an issue.
