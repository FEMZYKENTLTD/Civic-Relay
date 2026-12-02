"""Single-reader microbenchmark, NOT a live feed or browser latency measurement."""

import argparse
import json
import math
import platform
import sqlite3
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from civicrelay.replay import LAST, Case, frame_at, prepare


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--reads", type=int, default=600)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    if not 100 <= a.reads <= 100000:
        p.error("Use 100–100000 reads")
    with TemporaryDirectory() as d:
        path = Path(d)
        prepare(path)
        cases = list(Case)
        for n in range(75):
            frame_at(path, cases[n % 3], n % (LAST + 1))
        samples = []
        for n in range(a.reads):
            start = time.perf_counter_ns()
            frame_at(path, cases[n % 3], n % (LAST + 1))
            samples.append((time.perf_counter_ns() - start) / 1e6)
    samples.sort()
    result = {
        "scope": "warm local SQLite frame lookup + Pydantic parse; no HTTP, browser, network or ingest",
        "python": platform.python_version(),
        "sqlite": sqlite3.sqlite_version,
        "platform": platform.system() + " " + platform.machine(),
        "concurrency": 1,
        "warmup_reads": 75,
        "frames": 75,
        "samples": a.reads,
        "latency_ms": {
            f"p{k}": round(samples[math.ceil(k / 100 * len(samples)) - 1], 4) for k in (50, 95, 99)
        },
    }
    text = json.dumps(result, indent=2) + "\n"
    print(text, end="")
    if a.output:
        a.output.write_text(text)


if __name__ == "__main__":
    main()
