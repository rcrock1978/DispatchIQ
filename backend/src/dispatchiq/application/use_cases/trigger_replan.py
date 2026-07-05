"""T199: ReplanEvent entity and use case.

When a disruption event arrives (cancellation, urgent, delay), this use case
re-runs optimization for the affected technician and creates a Route in
`pending_revert` state with a 120-second revert window.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

from dispatchiq.application.ports import JobRepository, TechnicianRepository
from dispatchiq.application.use_cases.optimize_route import OptimizeRoute, OptimizeRouteCommand
from dispatchiq.domain.scheduling_routing.value_objects import RouteStatus
from dispatchiq.infrastructure.config import get_settings
from sqlalchemy import update
from dispatchiq.infrastructure.persistence.sqlalchemy.models import (
    ReplanEvent as ReplanEventModel,
    Route as RouteModel,
)


class DisruptionType(str, enum.Enum):
    JOB_CANCELLED = "job_cancelled"
    URGENT_JOB_RECEIVED = "urgent_job_received"
    TECHNICIAN_DELAYED = "technician_delayed"
    TRAFFIC_CHANGE = "traffic_change"
    MANUAL = "manual"


@dataclass(frozen=True)
class TriggerReplanCommand:
    tenant_id: UUID
    trigger: DisruptionType
    affected_technician_id: UUID
    reason: str | None = None
    actor_id: UUID | None = None


class TriggerReplan:
    def __init__(
        self,
        jobs: JobRepository,
        technicians: TechnicianRepository,
        optimize: OptimizeRoute,
        session,  # type: ignore[no-untyped-def]
    ) -> None:
        self._jobs = jobs
        self._techs = technicians
        self._optimize = optimize
        self._s = session

    async def execute(self, cmd: TriggerReplanCommand) -> UUID:
        s = get_settings()
        result = await self._optimize.execute(
            OptimizeRouteCommand(
                tenant_id=cmd.tenant_id,
                technician_id=cmd.affected_technician_id,
                actor_id=cmd.actor_id,
            )
        )
        # Flip the new route into pending_revert with the 120s window.
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=s.reverter_window_seconds)
        self._s.execute(
            update(RouteModel)
            .where(
                RouteModel.tenant_id == cmd.tenant_id,
                RouteModel.id == result.route_id,
            )
            .values(status=RouteStatus.PENDING_REVERT, revert_window_expires_at=expires_at)
        )
        self._s.add(
            ReplanEventModel(
                tenant_id=cmd.tenant_id,
                trigger=cmd.trigger.value,
                affected_route_ids=[result.route_id],
                solve_duration_ms=0,
                optimality_gap_pct=result.optimality_gap_pct,
                committed_at=None,
                dispatcher_reverted=False,
            )
        )
        self._s.flush()
        return result.route_id
