from concurrent.futures import ThreadPoolExecutor

import pytest
from pydantic import ValidationError

from civicrelay.domain import condition, freshness
from civicrelay.journal import IdentityConflict, Journal, connect
from civicrelay.projections import CorridorProjection, QualityProjection
from civicrelay.views import briefs, measure


@pytest.mark.parametrize(
    "changes",
    [
        {"speed_kmh": -1},
        {"speed_kmh": 1.5},
        {"speed_kmh": True},
        {"occupancy_pct": 101},
        {"schema_version": "v2"},
        {"corridor": "OTHER"},
        {"plate_number": "not-permitted"},
        {"event_id": "bad id"},
        {"observed_at": -1},
    ],
)
def test_closed_contract(reading, changes):
    with pytest.raises(ValidationError):
        reading(**changes)


@pytest.mark.parametrize(
    ("age", "expected"), [(None, "unknown"), (0, "current"), (30, "current"), (31, "stale")]
)
def test_freshness_boundary(age, expected):
    assert freshness(age) == expected


def test_future_rejected(journal, reading):
    with pytest.raises(ValueError):
        journal.publish(reading(), 99)
    with pytest.raises(ValueError):
        freshness(-1)


@pytest.mark.parametrize(
    ("speed", "occ", "state"),
    [
        (17, 70, "congested"),
        (18, 70, "slow"),
        (32, 71, "flowing"),
        (32, 72, "slow"),
        (70, 85, "congested"),
    ],
)
def test_traffic_thresholds(speed, occ, state):
    assert condition(speed, occ) == state


def test_idempotency_conflict_and_receipt(journal, reading):
    assert journal.publish(reading(), 110) == (1, "accepted")
    assert journal.publish(reading(), 140) == (1, "duplicate")
    with pytest.raises(IdentityConflict):
        journal.publish(reading(speed_kmh=9), 141)
    with connect(journal.path) as db:
        assert db.execute("SELECT received_at FROM event_log").fetchone()[0] == 110
        q = measure(db)
        assert (q.accepted, q.duplicates, q.conflicts) == (1, 1, 1)


def test_concurrent_retries(journal, reading):
    e = reading()
    with ThreadPoolExecutor(max_workers=5) as pool:
        returns = list(pool.map(lambda n: journal.publish(e, 100 + n), range(16)))
    assert returns.count((1, "accepted")) == 1
    assert returns.count((1, "duplicate")) == 15


def test_event_time_and_ties(journal, reading):
    for e in [
        reading("m", 103, speed_kmh=40),
        reading("older", 83, speed_kmh=1),
        reading("z", 103, speed_kmh=42),
        reading("a", 103, speed_kmh=5),
    ]:
        journal.publish(e, 110)
    journal.drain(QualityProjection())
    journal.drain(CorridorProjection())
    with connect(journal.path) as db:
        assert briefs(db, 110)[0].last_speed_kmh == 42
        assert measure(db).late == 1
        assert measure(db).max_transit_s == 27
        assert briefs(db, 134)[0].condition == "unverified"
        assert briefs(db, 134)[1].last_speed_kmh is None


def test_atomic_projection_rollback_and_independent_resume(journal, reading):
    journal.publish(reading(), 100)
    journal.drain(QualityProjection())
    journal.publish(reading("next", 101), 102)

    class Fail(QualityProjection):
        def apply(self, db, event):
            super().apply(db, event)
            raise RuntimeError("injected after result, before checkpoint")

    with pytest.raises(RuntimeError):
        journal.drain(Fail())
    assert journal.drain(CorridorProjection()) == 2
    with connect(journal.path) as db:
        q = measure(db)
        assert q.analyzed == 1
        assert {c.subscriber: c.lag for c in q.checkpoints} == {"corridor.v1": 0, "quality.v1": 1}
    restarted = Journal(journal.path)
    assert restarted.drain(QualityProjection()) == 1
    assert restarted.drain(QualityProjection()) == 0


def test_add_subscriber_replays_without_publisher_changes(journal, reading):
    journal.publish(reading(), 100)
    journal.publish(reading("b", 101), 103)
    with connect(journal.path) as db:
        db.execute("CREATE TABLE custom_history(seq INTEGER PRIMARY KEY)")

    class History:
        name = "history.v1"

        def apply(self, db, event):
            db.execute("INSERT INTO custom_history VALUES(?)", (event.seq,))

    assert journal.drain(History(), 1) == 1
    assert journal.drain(History(), 1) == 1
    with pytest.raises(ValueError):
        journal.drain(History(), 0)


def test_two_workers_share_one_checkpoint(journal, reading):
    for i in range(8):
        journal.publish(reading(str(i), 100 + i), 111)
    with ThreadPoolExecutor(max_workers=2) as pool:
        counts = list(pool.map(lambda _: journal.drain(QualityProjection(), 5), range(2)))
    assert sorted(counts) == [3, 5]


@pytest.mark.parametrize("receipt", [None, True, 1.25, -1, 4102444801])
def test_explicit_receipt_time_contract(journal, reading, receipt):
    with pytest.raises(ValueError):
        journal.publish(reading(), receipt)
