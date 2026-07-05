"""T200: CalculateETA use case.

Simple ETA based on the remaining route distance and a configurable average
speed. Real implementation would consume the Mapbox Directions API for traffic-
adjusted ETAs; this stub is sufficient for the MVP and unit tests.
"""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from dispatchiq.application.ports import JobRepository
from dispatchiq.infrastructure.config import get_settings
from sqlalchemy import select
from dispatchiq.infrastructure.persistence.sqlalchemy.models import (
    Assignment,
    Job,
    Route,
)


@dataclass(frozen=True)
class CalculateETACommand:
    tenant_id: UUID
    job_id: UUID


@dataclass(frozen=True)
class ETAResult:
    job_id: UUID
    new_eta_seconds: int
    old_eta_seconds: int | None
    threshold_exceeded: bool


class CalculateETA:
    def __init__(self, session, jobs: JobRepository) -> None:  # type: ignore[no-untyped-def]
        self._s = session
        self._jobs = jobs

    async def execute(self, cmd: CalculateETACommand) -> ETAResult:
        s = get_settings()
        avg_speed_kmh = 30.0
        # Look up the assignment + route to get remaining distance.
        a = self._s.execute(
            select(Assignment).where(
                Assignment.tenant_id == cmd.tenant_id,
                Assignment.job_id == cmd.job_id,
            )
        ).scalar_one_or_none()
        if a is None:
            raise ValueError(f"No assignment for job {cmd.job_id}")
        r = self._s.get(Route, a.route_id)
        remaining_m = r.total_distance_meters if r else 0
        eta_seconds = int(remaining_m / 1000.0 / avg_speed_kmh * 3600)
        # Threshold: 15 minutes per spec edge case definition.
        threshold_seconds = 15 * 60
        # No old_eta state in the MVP; report whether the ETA exceeds the threshold.
        return ETAResult(
            job_id=cmd.job_id,
            new_eta_seconds=eta_seconds,
            old_eta_seconds=None,
            threshold_exceeded=eta_seconds > threshold_seconds,
        )
