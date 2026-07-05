"""FastAPI HTTP routes for jobs (US1)."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from dispatchiq.application.use_cases import (
    CreateJob,
    CreateJobCommand,
    GetJob,
    ListJobs,
    ListJobsQuery,
    MatchJobsToTechnicians,
)
from dispatchiq.domain.exceptions import EntityNotFound
from dispatchiq.domain.job_management.value_objects import (
    GeoPoint,
    JobLifecycleState,
    Priority,
    TimeWindow,
)
from dispatchiq.presentation.schemas.jobs import (
    GeoPointSchema,
    JobCreateRequest,
    JobPage,
    JobResponse,
    JobStateChangeRequest,
    TenantContext,
    TimeWindowSchema,
    get_container,
    get_tenant_context,
)
from typing import Annotated

router = APIRouter(prefix="/v1/jobs", tags=["Jobs"])


def _to_response(job) -> JobResponse:  # type: ignore[no-untyped-def]
    return JobResponse(
        id=job.id,
        tenant_id=job.tenant_id,
        customer_id=job.customer_id,
        required_skills=job.required_skills,
        required_parts=job.required_parts,
        location=GeoPointSchema(lat=job.location.lat, lon=job.location.lon),
        address=job.address,
        priority=job.priority,
        lifecycle_state=job.lifecycle_state,
        time_window=(
            TimeWindowSchema(start=job.time_window.start, end=job.time_window.end)
            if job.time_window
            else None
        ),
        external_ref=job.external_ref,
        created_at=job.created_at,
        updated_at=job.updated_at,
        assigned_technician_id=job.assigned_technician_id,
    )


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    body: JobCreateRequest,
    ctx: Annotated[TenantContext, Depends(get_tenant_context)],
) -> JobResponse:
    container = get_container()
    use_case = CreateJob(container.jobs)
    cmd = CreateJobCommand(
        tenant_id=ctx.tenant_id,
        customer_id=body.customer_id,
        required_skills=body.required_skills,
        required_parts=body.required_parts,
        location=GeoPoint(lat=body.location.lat, lon=body.location.lon),
        address=body.address,
        priority=body.priority,
        time_window=(
            TimeWindow(start=body.time_window.start, end=body.time_window.end)
            if body.time_window
            else None
        ),
        external_ref=body.external_ref,
        created_by=ctx.user_id,
    )
    job = await use_case.execute(cmd)
    return _to_response(job)


@router.get("", response_model=JobPage)
async def list_jobs(
    ctx: Annotated[TenantContext, Depends(get_tenant_context)],
    state: JobLifecycleState | None = None,
    limit: int = 50,
    offset: int = 0,
) -> JobPage:
    container = get_container()
    use_case = ListJobs(container.jobs)
    items, total = await use_case.execute(
        ListJobsQuery(tenant_id=ctx.tenant_id, state=state, limit=limit, offset=offset)
    )
    return JobPage(
        items=[_to_response(j) for j in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: UUID,
    ctx: Annotated[TenantContext, Depends(get_tenant_context)],
) -> JobResponse:
    container = get_container()
    use_case = GetJob(container.jobs)
    try:
        job = await use_case.execute(ctx.tenant_id, job_id)
    except EntityNotFound as e:
        # 404 (not 403) to avoid leaking existence across tenants
        raise HTTPException(status_code=404, detail=str(e)) from e
    return _to_response(job)


@router.patch("/{job_id}/state", response_model=JobResponse)
async def transition_job_state(
    job_id: UUID,
    body: JobStateChangeRequest,
    ctx: Annotated[TenantContext, Depends(get_tenant_context)],
) -> JobResponse:
    container = get_container()
    try:
        job = await GetJob(container.jobs).execute(ctx.tenant_id, job_id)
        job.transition_to(body.to_state)
        await container.jobs.update(job)
    except EntityNotFound as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except Exception as e:  # InvalidStateTransition, DomainError, etc.
        raise HTTPException(status_code=409, detail=str(e)) from e
    return _to_response(job)


@router.post("/_match", tags=["Jobs"])
async def match_jobs(
    ctx: Annotated[TenantContext, Depends(get_tenant_context)],
) -> dict:
    """US1 / FR-001: trigger skill+parts matching for all open jobs in the tenant."""
    container = get_container()
    use_case = MatchJobsToTechnicians(container.jobs, container.technicians, container.parts)
    results = await use_case.execute(ctx.tenant_id)
    return {
        "matched": sum(1 for r in results if r.technician_id is not None),
        "unassignable": sum(1 for r in results if r.technician_id is None),
        "results": [
            {
                "job_id": str(r.job_id),
                "technician_id": str(r.technician_id) if r.technician_id else None,
                "reason": r.unassignable_reason,
            }
            for r in results
        ],
    }
