"""Export stable, sorted contract artifacts; CI rejects unapproved drift."""

import argparse
import json
from pathlib import Path

from civicrelay.api import create_app
from civicrelay.domain import TrafficReading


def main(check: bool) -> int:
    base = Path(__file__).resolve().parents[1] / "contracts"
    specs = {
        "openapi.json": create_app().openapi(),
        "traffic.reading.v1.schema.json": TrafficReading.model_json_schema(),
    }
    for name, obj in specs.items():
        text = json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
        path = base / name
        if check:
            if not path.exists() or path.read_text() != text:
                print("Contract drift:", name)
                return 1
        else:
            path.write_text(text)
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    raise SystemExit(main(parser.parse_args().check))
