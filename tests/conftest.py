import pytest

from civicrelay.domain import TrafficReading
from civicrelay.replay import prepare, setup


@pytest.fixture
def journal(tmp_path):
    return setup(tmp_path / "working.db")


@pytest.fixture
def reading():
    def make(eid="a", at=100, **overrides):
        raw = dict(
            schema_version="traffic.reading.v1",
            event_id=eid,
            corridor="C01",
            observed_at=at,
            speed_kmh=45,
            occupancy_pct=44,
        )
        raw.update(overrides)
        return TrafficReading.model_validate(raw)

    return make


@pytest.fixture(scope="session")
def catalog(tmp_path_factory):
    root = tmp_path_factory.mktemp("catalog")
    prepare(root)
    return root
