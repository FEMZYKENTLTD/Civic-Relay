"""Independent consumers. Neither queries the other's tables."""

import sqlite3

from .journal import Envelope

DDL = """
CREATE TABLE IF NOT EXISTS corridor_latest(corridor TEXT PRIMARY KEY, observed_at INTEGER NOT NULL, event_id TEXT NOT NULL, speed_kmh INTEGER NOT NULL, occupancy_pct INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS quality_samples(seq INTEGER PRIMARY KEY,corridor TEXT NOT NULL,observed_at INTEGER NOT NULL,transit_s INTEGER NOT NULL,late INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS quality_event_time ON quality_samples(corridor,observed_at);
"""


class CorridorProjection:
    name = "corridor.v1"

    def apply(self, db: sqlite3.Connection, event: Envelope) -> None:
        e = event.reading
        db.execute(
            """INSERT INTO corridor_latest VALUES(?,?,?,?,?) ON CONFLICT(corridor) DO UPDATE SET
        observed_at=excluded.observed_at,event_id=excluded.event_id,speed_kmh=excluded.speed_kmh,occupancy_pct=excluded.occupancy_pct
        WHERE (excluded.observed_at,excluded.event_id)>(corridor_latest.observed_at,corridor_latest.event_id)""",
            (e.corridor, e.observed_at, e.event_id, e.speed_kmh, e.occupancy_pct),
        )


class QualityProjection:
    name = "quality.v1"

    def apply(self, db: sqlite3.Connection, event: Envelope) -> None:
        e = event.reading
        prior = db.execute(
            "SELECT MAX(observed_at) FROM quality_samples WHERE corridor=?", (e.corridor,)
        ).fetchone()[0]
        db.execute(
            "INSERT INTO quality_samples VALUES(?,?,?,?,?)",
            (
                event.seq,
                e.corridor,
                e.observed_at,
                event.received_at - e.observed_at,
                int(prior is not None and e.observed_at < prior),
            ),
        )
