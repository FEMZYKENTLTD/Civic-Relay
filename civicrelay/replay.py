"""Build real journals, run the two consumers, capture reproducible time slices."""

import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from .domain import Corridor, TrafficReading
from .journal import Journal, connect
from .projections import DDL, CorridorProjection, QualityProjection
from .views import Case, Frame, briefs, measure, tail

START = 1768466400  # replay clock, not wall time
STEP = 5
LAST = 24
EDITION = "r1"
TITLES = {
    Case.SURGE: ("Morning surge", "A demand wave crosses Lantern Row.", 12),
    Case.OUTAGE: ("Silent gateway", "Harbor Arc stops reporting; North Exchange starts late.", 12),
    Case.RECOVERY: (
        "Delivery disorder",
        "A retry, a late event and a paused quality subscriber.",
        10,
    ),
}


def casefile(root: Path, case: Case) -> Path:
    return root / f"{case.value}-{EDITION}.sqlite"


def setup(path: Path) -> Journal:
    journal = Journal(path)
    with connect(path) as db:
        db.executescript(DDL)
    return journal


def readings(case: Case, tick: int) -> list[TrafficReading]:
    now = START + STEP * tick
    data = []
    for i, c in enumerate(Corridor):
        if case == Case.OUTAGE and (
            (c == Corridor.C04 and tick > 3) or (c == Corridor.C06 and tick < 16)
        ):
            continue
        base = [47, 36, 43, 41, 39, 51][i]
        wave = max(0, 1 - abs(tick - 12) / 12)
        speed = max(5, round(base + 4 * math.sin(tick / 2 + i) - wave * [6, 4, 32, 12, 19, 7][i]))
        occ = min(98, max(8, round(101 - speed * 1.35 + 3 * math.cos(tick + i))))
        data.append(
            TrafficReading(
                schema_version="traffic.reading.v1",
                event_id=f"{case.value}-{tick:02d}-{c}",
                corridor=c,
                observed_at=now - (tick + i) % 3,
                speed_kmh=speed,
                occupancy_pct=occ,
            )
        )
    if case == Case.RECOVERY:
        if tick == 8:
            data.append(data[0])
        if tick == 10:
            data.append(
                TrafficReading(
                    schema_version="traffic.reading.v1",
                    event_id="delayed-C02",
                    corridor=Corridor.C02,
                    observed_at=now - 40,
                    speed_kmh=3,
                    occupancy_pct=98,
                )
            )
    return data


def build(path: Path, case: Case) -> None:
    journal = setup(path)
    corridor = CorridorProjection()
    quality = QualityProjection()
    traces: dict[Corridor, list[int | None]] = {c: [] for c in Corridor}
    with connect(path) as db:
        db.execute("CREATE TABLE frames(tick INTEGER PRIMARY KEY, document TEXT NOT NULL)")
        for tick in range(LAST + 1):
            clock = START + STEP * tick
            for e in readings(case, tick):
                journal.publish(e, clock)
            journal.drain(corridor)
            if not (case == Case.RECOVERY and 8 <= tick <= 13):
                journal.drain(quality)
            live = briefs(db, clock)
            for b in live:
                traces[b.corridor].append(b.last_speed_kmh if b.freshness == "current" else None)
                b.trend = traces[b.corridor][-12:]
            frame = Frame(
                case=case,
                tick=tick,
                clock=clock,
                corridors=live,
                quality=measure(db),
                arrivals=tail(db),
            )
            db.execute("INSERT INTO frames VALUES(?,?)", (tick, frame.model_dump_json()))
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        db.execute("PRAGMA journal_mode=DELETE")


def prepare(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for case in Case:
        path = casefile(root, case)
        if path.is_file():
            continue
        with TemporaryDirectory(dir=root) as tmp:
            pending = Path(tmp) / "pending.sqlite"
            build(pending, case)
            os.replace(pending, path)


def frame_at(root: Path, case: Case, tick: int) -> Frame:
    with connect(casefile(root, case), readonly=True) as db:
        row = db.execute("SELECT document FROM frames WHERE tick=?", (tick,)).fetchone()
    if not row:
        raise LookupError("No frame at this tick")
    return Frame.model_validate_json(row[0])
