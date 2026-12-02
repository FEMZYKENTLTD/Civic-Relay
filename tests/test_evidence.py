import pytest

from civicrelay.replay import Case, casefile
from scripts.verify_replay import verify


@pytest.mark.parametrize("case", list(Case))
def test_rebuilt_projections_match_digests(catalog, tmp_path, case):
    result = verify(casefile(catalog, case), tmp_path / "rebuild.sqlite")
    assert result["equal"]
    assert len(result["source_sha256"]) == 64
