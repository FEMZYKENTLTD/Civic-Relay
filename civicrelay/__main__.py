"""Command-line operations for local trusted input and read-only demonstration."""

import argparse
import json
import sys
from pathlib import Path

from .domain import TrafficReading
from .journal import connect
from .projections import CorridorProjection, QualityProjection
from .replay import prepare, setup
from .views import briefs, measure


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m civicrelay")
    commands = p.add_subparsers(dest="cmd", required=True)
    web = commands.add_parser("serve")
    web.add_argument("--host", default="127.0.0.1")
    web.add_argument("--port", type=int, default=8000)
    s = commands.add_parser("seed")
    s.add_argument("--dir", type=Path, default=Path(".relay"))
    for n in ("ingest", "project", "inspect"):
        cmd = commands.add_parser(n)
        cmd.add_argument("--db", type=Path, required=True)
        if n == "inspect":
            cmd.add_argument(
                "--at",
                type=int,
                required=True,
                help="UTC epoch; not earlier than the latest observation",
            )
        if n == "project":
            cmd.add_argument("--only", choices=["corridor", "quality", "all"], default="all")
    a = p.parse_args(argv)
    if a.cmd == "serve":
        import uvicorn

        uvicorn.run("civicrelay.api:create_app", factory=True, host=a.host, port=a.port)
        return 0
    if a.cmd == "seed":
        prepare(a.dir)
        return 0
    if a.cmd != "ingest" and not a.db.is_file():
        p.error("Journal does not exist; ingest events first")
    j = setup(a.db)
    if a.cmd == "ingest":
        for no, line in enumerate(sys.stdin, 1):
            try:
                obj = json.loads(line)
                received = obj.pop("received_at")
                if type(received) is not int:
                    raise ValueError("received_at must be integer epoch seconds")
                seq, status = j.publish(TrafficReading.model_validate(obj), received)
                print(json.dumps({"seq": seq, "outcome": status}))
            except (ValueError, TypeError, AttributeError, KeyError) as error:
                print(f"Line {no}: {error}", file=sys.stderr)
                return 2
    elif a.cmd == "project":
        for name, sub in [("corridor", CorridorProjection()), ("quality", QualityProjection())]:
            if a.only in ("all", name):
                while j.drain(sub):
                    pass
    else:
        with connect(a.db, readonly=True) as db:
            db.execute("BEGIN")
            print(
                json.dumps(
                    {
                        "corridors": [b.model_dump() for b in briefs(db, a.at)],
                        "quality": measure(db).model_dump(),
                    },
                    indent=2,
                )
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
