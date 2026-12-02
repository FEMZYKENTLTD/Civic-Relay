"""Durable fan-out: a cursor per subscription, no calls to concrete consumers."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .domain import TrafficReading

DDL = """
CREATE TABLE IF NOT EXISTS event_log(seq INTEGER PRIMARY KEY, event_id TEXT NOT NULL UNIQUE, body TEXT NOT NULL, received_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS offsets(subscriber TEXT PRIMARY KEY, seq INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS intake(outcome TEXT PRIMARY KEY, total INTEGER NOT NULL);
"""


class IdentityConflict(ValueError):
    """The same identifier was used for different immutable content."""


@dataclass(frozen=True)
class Envelope:
    seq: int
    reading: TrafficReading
    received_at: int


class Subscriber(Protocol):
    name: str

    def apply(self, db: sqlite3.Connection, event: Envelope) -> None: ...


@contextmanager
def connect(path: Path, *, readonly: bool = False) -> Iterator[sqlite3.Connection]:
    uri = path.resolve().as_uri() + ("?mode=ro" if readonly else "?mode=rwc")
    db = sqlite3.connect(uri, uri=True, timeout=5, isolation_level=None)
    db.row_factory = sqlite3.Row
    try:
        yield db
    finally:
        db.close()


@contextmanager
def write(db: sqlite3.Connection) -> Iterator[None]:
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


class Journal:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with connect(path) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript(DDL)

    def publish(self, reading: TrafficReading, received_at: int) -> tuple[int, str]:
        if type(received_at) is not int or not 0 <= received_at <= 4102444800:
            raise ValueError("Intake time must be supported integer UTC epoch seconds")
        if received_at < reading.observed_at:
            raise ValueError("Reading is from the future relative to intake time")
        body = reading.model_dump_json()
        with connect(self.path) as db, write(db):
            old = db.execute(
                "SELECT seq,body FROM event_log WHERE event_id=?", (reading.event_id,)
            ).fetchone()
            if old:
                seq = old["seq"]
                outcome = "duplicate" if old["body"] == body else "conflict"
            else:
                seq = db.execute(
                    "INSERT INTO event_log(event_id,body,received_at) VALUES(?,?,?)",
                    (reading.event_id, body, received_at),
                ).lastrowid
                outcome = "accepted"
            db.execute(
                "INSERT INTO intake VALUES(?,1) ON CONFLICT(outcome) DO UPDATE SET total=total+1",
                (outcome,),
            )
        if outcome == "conflict":
            raise IdentityConflict("Event ID already belongs to different content")
        return int(seq), outcome

    def drain(self, sub: Subscriber, limit: int = 256) -> int:
        if not 1 <= limit <= 4096:
            raise ValueError("Batch size must be 1–4096")
        with connect(self.path) as db, write(db):
            db.execute("INSERT OR IGNORE INTO offsets VALUES(?,0)", (sub.name,))
            last = db.execute("SELECT seq FROM offsets WHERE subscriber=?", (sub.name,)).fetchone()[
                0
            ]
            batch = db.execute(
                "SELECT * FROM event_log WHERE seq>? ORDER BY seq LIMIT ?", (last, limit)
            ).fetchall()
            for row in batch:
                sub.apply(
                    db,
                    Envelope(
                        row["seq"],
                        TrafficReading.model_validate_json(row["body"]),
                        row["received_at"],
                    ),
                )
            if batch:
                db.execute(
                    "UPDATE offsets SET seq=? WHERE subscriber=?", (batch[-1]["seq"], sub.name)
                )
            return len(batch)
