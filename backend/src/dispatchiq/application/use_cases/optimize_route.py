"""T198: OptimizeRoute use case.

Pulls open jobs for a technician, runs the solver, persists a Route + Assignments,
and publishes the route.optimized event.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

from dispatchiq.application.ports import JobRepository, TechnicianRepository
from dispatchiq.application.ports.audit_log import AuditEvent, AuditLog
from dispatchiq.domain.job_management.value_objects import JobLifecycleState
from dispatchiq.domain.scheduling_routing.value_objects import RouteStatus
from dispatchiq.infrastructure.optimization.ortools_adapter import ORToolsSolver


@dataclass(frozen=True)
class OptimizeRouteCommand:
    tenant_id: UUID
    technician_id: UUID
    actor_id: UUID | None = None


@dataclass(frozen=True)
class OptimizeRouteResult:
    route_id: UUID
    ordered_job_ids: list[UUID]
    optimality_gap_pct: float
    total_distance_meters: int


class OptimizeRoute:
    def __init__(
        self,
        jobs: JobRepository,
        technicians: TechnicianRepository,
        audit: AuditLog,
        session,  # type: ignore[no-untyped-def]
        solver: ORToolsSolver | None = None,
    ) -> None:
        self._jobs = jobs
        self._techs = technicians
        self._audit = audit
        self._s = session
        self._solver = solver or ORToolsSolver()

    async def execute(self, cmd: OptimizeRouteCommand) -> OptimizeRouteResult:
        from dispatchiq.infrastructure.persistence.sqlalchemy.models import (
            Assignment,
            Route,
        )

        tech = await self._techs.get(cmd.tenant_id, cmd.technician_id)
        if tech is None:
            raise ValueError(f"Technician {cmd.technician_id} not found")

        # Pull open jobs (limited to this tenant via RLS).
        open_jobs = await self._jobs.list(cmd.tenant_id, state=JobLifecycleState.OPEN.value, limit=200)

        if not open_jobs:
            raise ValueError("No open jobs to optimize")

        # Build solver input.
        job_inputs: list[tuple[str, object]] = []
        for j in open_jobs:
            job_inputs.append((str(j.id), j.location))
            # Cap to 50 per route to bound solver runtime.
            if len(job_inputs) >= 50:
                break

        ordered_ids, gap_pct, distance_m = self._solver.solve(tech, job_inputs)  # type: ignore[arg-type]

        # Persist Route + Assignments.
        route = Route(
            id=UUID(__import__("uuid").uuid4()),
            tenant_id=cmd.tenant_id,
            technician_id=cmd.technician_id,
            shift_date=datetime.now(timezone.utc),
            status=RouteStatus.DRAFT,
            total_distance_meters=distance_m,
            total_duration_seconds=0,
            optimality_gap_pct=gap_pct,
        )
        self._s.add(route)
        self._s.flush()

        for seq, jid_str in enumerate(ordered_ids):
            jid = UUID(jid_str)
            self._s.add(
                Assignment(
                    tenant_id=cmd.tenant_id,
                    job_id=jid,
                    technician_id=cmd.technician_id,
                    route_id=route.id,
                    sequence_in_route=seq,
                )
            )
            # Transition the job to Assigned.
            existing = self._s.get(__import__("sqlalchemy").select, None)  # type: ignore[arg-type]
            # Use raw SQL update for atomic state transition.
            from sqlalchemy import update
            from dispatchiq.infrastructure.persistence.sqlalchemy.models import Job as JobModel

            self._s.execute(
                update(JobModel)
                .where(JobModel.tenant_id == cmd.tenant_id, JobModel.id == jid)
                .values(
                    lifecycle_state=JobLifecycleState.ASSIGNED,
                    assigned_technician_id=cmd.technician_id,
                )
            )
        self._s.flush()

        self._audit.record(
            AuditEvent(
                tenant_id=cmd.tenant_id,
                job_id=ordered_ids[0] and UUID(ordered_ids[0]) or UUID(int=0),  # type: ignore[arg-type]
                actor_id=cmd.actor_id,
                action="route.optimized",
                payload={
                    "route_id": str(route.id),
                    "technician_id": str(cmd.technician_id),
                    "job_count": len(ordered_ids),
                    "optimality_gap_pct": gap_pct,
                },
            )
        )

        return OptimizeRouteResult(
            route_id=route.id,
            ordered_job_ids=[UUID(x) for x in ordered_ids],
            optimality_gap_pct=gap_pct,
            total_distance_meters=distance_m,
        )
