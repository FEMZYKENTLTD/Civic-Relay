import pytest
from fastapi.testclient import TestClient

from civicrelay.api import create_app
from civicrelay.replay import frame_at, prepare
from civicrelay.views import Case


@pytest.fixture
def client(catalog):
    with TestClient(create_app(catalog)) as c:
        yield c


def test_unknown_is_not_stale(catalog):
    f = frame_at(catalog, Case.OUTAGE, 12)
    by = {b.corridor: b for b in f.corridors}
    assert by["C04"].freshness == "stale" and by["C04"].last_speed_kmh is not None
    assert by["C06"].freshness == "unknown" and by["C06"].last_speed_kmh is None
    assert by["C06"].condition == by["C04"].condition == "unverified"


def test_quality_consumer_catches_up(catalog):
    paused = frame_at(catalog, Case.RECOVERY, 10)
    caught = frame_at(catalog, Case.RECOVERY, 14)
    assert max(c.lag for c in paused.quality.checkpoints) > 0
    assert paused.quality.checkpoints[0].lag == 0
    assert caught.quality.duplicates == 1
    assert caught.quality.late == 1
    assert max(c.lag for c in caught.quality.checkpoints) == 0
    assert paused.corridors[1].last_speed_kmh != 3


def test_reproducible_frames(tmp_path, catalog):
    prepare(tmp_path)
    for c in Case:
        for t in [0, 8, 10, 14, 24]:
            assert frame_at(tmp_path, c, t) == frame_at(catalog, c, t)
    with pytest.raises(LookupError):
        frame_at(tmp_path, Case.SURGE, 99)


def test_api_alignment_and_health(client):
    assert client.get("/health/live").json()["status"] == "alive"
    assert client.get("/health/ready").json() == {"ready": True}
    assert client.get("/api/v1/catalog").json()["synthetic"] is True
    base = "/api/v1/replays/outage/frames/12"
    f = client.get(base).json()
    assert client.get(base + "/quality").json() == f["quality"]
    assert client.get(base + "/corridors/C04").json() == f["corridors"][3]
    assert 'scenario="surge"' in client.get("/metrics").text
    assert "Corridor observatory" in client.get("/").text
    assert client.get("/openapi.json").status_code == 200


@pytest.mark.parametrize(
    "suffix",
    [
        "/unknown/frames/1",
        "/surge/frames/-1",
        "/recovery/frames/25",
        "/surge/frames/4/corridors/C99",
    ],
)
def test_invalid_parameters(client, suffix):
    assert client.get("/api/v1/replays" + suffix).status_code == 422


def test_no_http_intake(client):
    assert client.post("/api/v1/catalog", json={}).status_code == 405


def test_readiness_checks_final_frames(tmp_path):
    from civicrelay.journal import connect
    from civicrelay.replay import casefile

    with TestClient(create_app(tmp_path)) as client:
        with connect(casefile(tmp_path, Case.SURGE)) as db:
            db.execute("DELETE FROM frames WHERE tick=24")
        assert client.get("/health/ready").status_code == 503
        casefile(tmp_path, Case.OUTAGE).unlink()
        assert client.get("/health/ready").json() == {"ready": False}
