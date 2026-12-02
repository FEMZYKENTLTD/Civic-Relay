"""Wire contract and pure policy. No database, transport or subscriber dependencies."""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Corridor(StrEnum):
    C01 = "C01"
    C02 = "C02"
    C03 = "C03"
    C04 = "C04"
    C05 = "C05"
    C06 = "C06"


NAMES = dict(
    zip(
        Corridor,
        (
            "Foundry Loop",
            "Orchard Link",
            "Lantern Row",
            "Harbor Arc",
            "Glasshouse Way",
            "North Exchange",
        ),
        strict=True,
    )
)
MAX_AGE = 30


class TrafficReading(BaseModel):
    """One aggregate observation for a fictional corridor. Epoch seconds, UTC."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    schema_version: Literal["traffic.reading.v1"]
    event_id: str = Field(min_length=1, max_length=96, pattern=r"^[a-zA-Z0-9._:-]+$")
    corridor: Corridor
    observed_at: int = Field(strict=True, ge=0, le=4102444800)
    speed_kmh: int = Field(strict=True, ge=0, le=160)
    occupancy_pct: int = Field(strict=True, ge=0, le=100)


def condition(speed: int, occupancy: int) -> str:
    if speed < 18 or occupancy >= 85:
        return "congested"
    return "slow" if speed < 32 or occupancy >= 72 else "flowing"


def freshness(age: int | None) -> str:
    if age is None:
        return "unknown"
    if age < 0:
        raise ValueError("Observation is later than the evaluation clock")
    return "current" if age <= MAX_AGE else "stale"
