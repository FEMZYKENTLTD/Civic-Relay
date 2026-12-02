"""Read models shared by the API, CLI and deterministic replay builder."""

from __future__ import annotations

import sqlite3
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel

from .domain import NAMES, Corridor, TrafficReading, condition, freshness


class Case(StrEnum):
    SURGE = "surge"
    OUTAGE = "outage"
    RECOVERY = "recovery"


class Brief(BaseModel):
    corridor: Corridor
    name: str
    observed_at: int | None
    age_s: int | None
    freshness: Literal["current", "stale", "unknown"]
    condition: Literal["flowing", "slow", "congested", "unverified"]
    last_speed_kmh: int | None
    last_occupancy_pct: int | None
    trend: list[int | None]


class Checkpoint(BaseModel):
    subscriber: str
    offset: int
    lag: int


class Quality(BaseModel):
    accepted: int
    duplicates: int
    conflicts: int
    analyzed: int
    late: int
    max_transit_s: int | None
    checkpoints: list[Checkpoint]


class Arrival(BaseModel):
    seq: int
    event_id: str
    corridor: Corridor
    observed_at: int
    received_at: int


class Frame(BaseModel):
    case: Case
    tick: int
    clock: int
    corridors: list[Brief]
    quality: Quality
    arrivals: list[Arrival]


def briefs(db: sqlite3.Connection, now: int) -> list[Brief]:
    stored = {row["corridor"]: row for row in db.execute("SELECT * FROM corridor_latest")}
    result = []
    for code, name in NAMES.items():
        r = stored.get(code)
        age = now - r["observed_at"] if r else None
        fresh = freshness(age)
        result.append(
            Brief(
                corridor=code,
                name=name,
                observed_at=r["observed_at"] if r else None,
                age_s=age,
                freshness=fresh,
                condition=condition(r["speed_kmh"], r["occupancy_pct"])
                if fresh == "current"
                else "unverified",
                last_speed_kmh=r["speed_kmh"] if r else None,
                last_occupancy_pct=r["occupancy_pct"] if r else None,
                trend=[],
            )
        )
    return result


def measure(db: sqlite3.Connection) -> Quality:
    tip = db.execute("SELECT COALESCE(MAX(seq),0) FROM event_log").fetchone()[0]
    counts = dict(db.execute("SELECT outcome,total FROM intake"))
    sample = db.execute(
        "SELECT COUNT(*),COALESCE(SUM(late),0),MAX(transit_s) FROM quality_samples"
    ).fetchone()
    offsets = [
        Checkpoint(subscriber=s, offset=n, lag=tip - n)
        for s, n in db.execute("SELECT subscriber,seq FROM offsets ORDER BY subscriber")
    ]
    return Quality(
        accepted=counts.get("accepted", 0),
        duplicates=counts.get("duplicate", 0),
        conflicts=counts.get("conflict", 0),
        analyzed=sample[0],
        late=sample[1],
        max_transit_s=sample[2],
        checkpoints=offsets,
    )


def tail(db: sqlite3.Connection) -> list[Arrival]:
    data = []
    for row in db.execute("SELECT * FROM event_log ORDER BY seq DESC LIMIT 8"):
        e = TrafficReading.model_validate_json(row["body"])
        data.append(
            Arrival(
                seq=row["seq"],
                event_id=e.event_id,
                corridor=e.corridor,
                observed_at=e.observed_at,
                received_at=row["received_at"],
            )
        )
    return data
