"""Read-only replay delivery. No live-city connectors or network publication routes."""

import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Request
from fastapi import Path as Param
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import __version__
from .domain import MAX_AGE, Corridor
from .journal import connect
from .replay import LAST, START, STEP, TITLES, casefile, frame_at, prepare
from .views import Brief, Case, Frame, Quality

Tick = Annotated[int, Param(ge=0, le=LAST)]
ASSETS = Path(__file__).parent / "assets"


class Scenario(BaseModel):
    id: Case
    title: str
    description: str
    entry_tick: int


class Catalog(BaseModel):
    scenarios: list[Scenario]
    max_tick: int
    step_s: int
    start_utc: int
    stale_after_s: int
    synthetic: bool


def create_app(root: Path | None = None) -> FastAPI:
    root = root or Path(os.getenv("RELAY_DATA_DIR", ".relay"))

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        prepare(root)
        yield

    app = FastAPI(
        title="Civic Relay • Traffic observatory",
        version=__version__,
        description="Immutable synthetic replays; no live data, commands or personal information.",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )

    @app.middleware("http")
    async def headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.get("/health/live", tags=["operations"])
    def live() -> dict[str, str]:
        return {"status": "alive"}

    @app.get("/health/ready", tags=["operations"])
    def ready():
        from fastapi.responses import JSONResponse

        ok = True
        try:
            for case in Case:
                with connect(casefile(root, case), readonly=True) as db:
                    if db.execute("SELECT 1 FROM frames WHERE tick=?", (LAST,)).fetchone() is None:
                        ok = False
        except sqlite3.Error:
            ok = False
        return JSONResponse({"ready": ok}, status_code=200 if ok else 503)

    @app.get("/api/v1/catalog", response_model=Catalog, tags=["replay"])
    def catalog():
        return Catalog(
            scenarios=[
                Scenario(id=k, title=v[0], description=v[1], entry_tick=v[2])
                for k, v in TITLES.items()
            ],
            max_tick=LAST,
            step_s=STEP,
            start_utc=START,
            stale_after_s=MAX_AGE,
            synthetic=True,
        )

    @app.get("/api/v1/replays/{case}/frames/{tick}", response_model=Frame, tags=["dispatcher"])
    def frame(case: Case, tick: Tick):
        return frame_at(root, case, tick)

    @app.get(
        "/api/v1/replays/{case}/frames/{tick}/corridors/{corridor}",
        response_model=Brief,
        tags=["responder"],
    )
    def corridor_brief(case: Case, tick: Tick, corridor: Corridor):
        return next(b for b in frame_at(root, case, tick).corridors if b.corridor == corridor)

    @app.get(
        "/api/v1/replays/{case}/frames/{tick}/quality",
        response_model=Quality,
        tags=["traffic operations"],
    )
    def quality(case: Case, tick: Tick):
        return frame_at(root, case, tick).quality

    @app.get("/metrics", response_class=PlainTextResponse, tags=["operations"])
    def metrics():
        lines = [
            "# HELP relay_replay_events Accepted events in the final synthetic frame.",
            "# TYPE relay_replay_events gauge",
        ]
        for c in Case:
            lines.append(
                f'relay_replay_events{{scenario="{c.value}"}} {frame_at(root, c, LAST).quality.accepted}'
            )
        return "\n".join(lines) + "\n"

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(ASSETS / "index.html")

    app.mount("/assets", StaticFiles(directory=ASSETS), name="assets")
    return app
