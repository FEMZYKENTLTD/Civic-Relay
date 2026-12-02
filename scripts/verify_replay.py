"""Rebuild projections from only the accepted journal and compare canonical digests."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from civicrelay.domain import TrafficReading
from civicrelay.journal import connect
from civicrelay.projections import CorridorProjection, QualityProjection
from civicrelay.replay import Case, casefile, prepare, setup


def digest(path: Path) -> str:
    with connect(path, readonly=True) as db:
        state = [
            [list(r) for r in db.execute(sql)]
            for sql in (
                "SELECT * FROM corridor_latest ORDER BY corridor",
                "SELECT * FROM quality_samples ORDER BY seq",
                "SELECT * FROM offsets ORDER BY subscriber",
            )
        ]
    return hashlib.sha256(json.dumps(state, separators=(",", ":")).encode()).hexdigest()


def verify(source: Path, target: Path) -> dict:
    if target.exists():
        raise ValueError("Rebuild target must not exist")
    j = setup(target)
    with connect(source, readonly=True) as db:
        for r in db.execute("SELECT * FROM event_log ORDER BY seq"):
            j.publish(TrafficReading.model_validate_json(r["body"]), r["received_at"])
    for sub in (QualityProjection(), CorridorProjection()):
        while j.drain(sub, 11):
            pass
    original = digest(source)
    rebuilt = digest(target)
    return {"source_sha256": original, "rebuilt_sha256": rebuilt, "equal": original == rebuilt}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as d:
        root = Path(d)
        prepare(root)
        report = {
            c.value: verify(casefile(root, c), root / (c.value + ".rebuilt.db")) for c in Case
        }
    text = json.dumps(report, indent=2, sort_keys=True) + "\n"
    print(text, end="")
    if args.output:
        args.output.write_text(text)
    return 0 if all(v["equal"] for v in report.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
