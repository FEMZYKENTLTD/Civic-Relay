import io
import json
import sys
from pathlib import Path

import pytest

from civicrelay.__main__ import main


def test_ingest_project_inspect(tmp_path, reading, monkeypatch, capsys):
    db = str(tmp_path / "events.db")
    e = dict(reading().model_dump(), received_at=105)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(e) + "\n" + json.dumps(e)))
    assert main(["ingest", "--db", db]) == 0
    assert "duplicate" in capsys.readouterr().out
    assert main(["project", "--db", db, "--only", "corridor"]) == 0
    assert main(["project", "--db", db]) == 0
    assert main(["inspect", "--db", db, "--at", "131"]) == 0
    state = json.loads(capsys.readouterr().out)
    assert state["corridors"][0]["freshness"] == "stale"
    assert state["quality"]["analyzed"] == 1


def test_cli_failure_is_nonzero(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO('{"received_at":true}'))
    assert main(["ingest", "--db", str(tmp_path / "j.db")]) == 2
    with pytest.raises(SystemExit):
        main(["project", "--db", str(tmp_path / "missing.db")])


def test_cli_seed(tmp_path):
    assert main(["seed", "--dir", str(tmp_path)]) == 0
    assert len(list(Path(tmp_path).glob("*.sqlite"))) == 3
