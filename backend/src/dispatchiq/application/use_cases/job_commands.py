"""Use cases for User Story 1: Job Dispatch with Skill/Parts Matching."""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from dispatchiq.application.ports import (
    CustomerRepository,
    JobRepository,
    PartsClient,
    TechnicianRepository,
)
from dispatchiq.domain.exceptions import EntityNotFound, UnassignableJob
from dispatchiq.domain.job_management.entities import Job
from dispatchiq.domain.job_management.services import nearest_qualified_technician
from dispatchiq.domain.job_management.value_objects import (
    GeoPoint,
    JobLifecycleState,
    Priority,
    TimeWindow,
)
from dispatchiq.domain.scheduling_routing.entities import Technician


@dataclass(frozen=True)
class CreateJobCommand:
    tenant_id: UUID
    customer_id: UUID
    required_skills: list[str]
    required_parts: list[str]
    location: GeoPoint
    address: str
    priority: Priority
    time_window: TimeWindow | None = None
    external_ref: str | None = None
    created_by: UUID | None = None


class CreateJob:
    def __init__(self, jobs: JobRepository) -> None:
        self._jobs = jobs

    async def execute(self, cmd: CreateJobCommand) -> Job:
        job = Job.create(
            tenant_id=cmd.tenant_id,
            customer_id=cmd.customer_id,
            required_skills=cmd.required_skills,
            required_parts=cmd.required_parts,
            location=cmd.location,
            address=cmd.address,
            priority=cmd.priority,
            time_window=cmd.time_window,
            external_ref=cmd.external_ref,
            created_by=cmd.created_by,
        )
        await self._jobs.add(job)
        return job


@dataclass(frozen=True)
class ListJobsQuery:
    tenant_id: UUID
    state: JobLifecycleState | None = None
    limit: int = 50
    offset: int = 0


class ListJobs:
    def __init__(self, jobs: JobRepository) -> None:
        self._jobs = jobs

    async def execute(self, q: ListJobsQuery) -> tuple[list[Job], int]:
        items = await self._jobs.list(
            q.tenant_id,
            state=q.state.value if q.state else None,
            limit=q.limit,
            offset=q.offset,
        )
        total = await self._jobs.count(q.tenant_id, state=q.state.value if q.state else None)
        return items, total


class GetJob:
    def __init__(self, jobs: JobRepository) -> None:
        self._jobs = jobs

    async def execute(self, tenant_id: UUID, job_id: UUID) -> Job:
        job = await self._jobs.get(tenant_id, job_id)
        if job is None:
            raise EntityNotFound("Job", str(job_id))
        return job


@dataclass(frozen=True)
class MatchResult:
    job_id: UUID
    technician_id: UUID | None
    unassignable_reason: str | None


class MatchJobsToTechnicians:
    """FR-001 / US1.

    For each open job in the tenant, assign the nearest qualified technician with
    capacity and parts. Unassignable jobs are reported with a documented reason
    (FR-001 acceptance scenario 2).
    """

    def __init__(
        self,
        jobs: JobRepository,
        technicians: TechnicianRepository,
        parts: PartsClient,
    ) -> None:
        self._jobs = jobs
        self._techs = technicians
        self._parts = parts

    async def execute(self, tenant_id: UUID) -> list[MatchResult]:
        open_jobs = await self._jobs.list(tenant_id, state=JobLifecycleState.OPEN.value, limit=10_000)
        candidates = await self._techs.list_available(tenant_id)
        results: list[MatchResult] = []

        for job in open_jobs:
            parts = await self._parts.available_parts(tenant_id, job.required_parts)
            chosen = nearest_qualified_technician(job, candidates, parts)
            if chosen is None:
                results.append(
                    MatchResult(
                        job_id=job.id,
                        technician_id=None,
                        unassignable_reason=self._reason(job, candidates, parts),
                    )
                )
                continue
            job.assign_to(chosen.id)
            await self._jobs.update(job)
            results.append(MatchResult(job_id=job.id, technician_id=chosen.id, unassignable_reason=None))

        return results

    def _reason(
        self,
        job: Job,
        candidates: list[Technician],
        parts_available: set[str],
    ) -> str:
        if not candidates:
            return "no_available_technicians"
        missing_skills = sorted(
            set(job.required_skills) - set(s for t in candidates for s in t.skills)
        )
        if missing_skills:
            return f"missing_skills: {','.join(missing_skills)}"
        missing_parts = sorted(set(job.required_parts) - parts_available)
        if missing_parts:
            return f"missing_parts: {','.join(missing_parts)}"
        # All matched but exhausted capacity — return the first technician's reason
        for t in candidates:
            if not t.has_capacity_for(job):
                return "technician_at_capacity"
        return "unknown"
