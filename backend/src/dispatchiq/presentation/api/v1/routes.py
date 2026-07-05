"""T198: Routes HTTP API (POST /v1/routes/optimize, GET /v1/routes, POST /v1/routes/{id}/revert)."""
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from dispatchiq.application.ports.audit_log import AuditEvent
from dispatchiq.application.use_cases.optimize_route import OptimizeRoute
from dispatchiq.application.use_cases.trigger_replan import (
    DisruptionType,
    TriggerReplan,
)
from dispatchiq.infrastructure.auth.jwt import (
    Principal,
    UserRole,
    get_principal,
    require_role,
)
from dispatchiq.infrastructure.persistence.sqlalchemy.models import (
    Assignment,
    Route,
    SessionLocal,
    tenant_session,
)
from dispatchiq.infrastructure.persistence.sqlalchemy.audit_log import SQLAlchemyAuditLog
from sqlalchemy import update
from datetime import datetime, timezone


router = APIRouter(prefix="/v1/routes", tags=["Routes"])


class OptimizeRequest(BaseModel):
    technician_id: UUID
    shift_date: str | None = None  # informational; MVP uses current date


class OptimizeResponse(BaseModel):
    route_id: UUID
    ordered_job_ids: list[UUID]
    optimality_gap_pct: float
    total_distance_meters: int


@router.post("/optimize", response_model=OptimizeResponse)
def optimize_route(
    body: OptimizeRequest,
    principal: Annotated[Principal, Depends(get_principal)],
) -> OptimizeResponse:
    s = SessionLocal()
    s.info["tenant_id"] = principal.tenant_id
    try:
        audit = SQLAlchemyAuditLog(s)
        from dispatchiq.infrastructure.persistence.sqlalchemy.repositories import (
            SQLAlchemyJobRepository,
            SQLAlchemyTechnicianRepository,
        )

        jobs_repo = SQLAlchemyJobRepository(s)
        techs_repo = SQLAlchemyTechnicianRepository(s)
        # OptimizeRoute is async, but the use case is sync-friendly here; we run inline.
        import asyncio

        use_case = OptimizeRoute(jobs_repo, techs_repo, audit, s)
        result = asyncio.run(
            use_case.execute(
                OptimizeRouteCommand=__import__(
                    "dispatchiq.application.use_cases.optimize_route", fromlist=["OptimizeRouteCommand"]
                ).OptimizeRouteCommand(
                    tenant_id=principal.tenant_id,
                    technician_id=body.technician_id,
                    actor_id=principal.user_id,
                )
            )
        )
        s.commit()
        return OptimizeResponse(
            route_id=result.route_id,
            ordered_job_ids=result.ordered_job_ids,
            optimality_gap_pct=result.optimality_gap_pct,
            total_distance_meters=result.total_distance_meters,
        )
    except Exception as e:
        s.rollback()
        raise HTTPException(status_code=400, detail=str(e)) from e
    finally:
        s.close()


@router.get("")
def list_routes(principal: Annotated[Principal, Depends(get_principal)]) -> list[dict]:
    s = SessionLocal()
    s.info["tenant_id"] = principal.tenant_id
    try:
        rows = s.execute(select(Route).order_by(Route.created_at.desc()).limit(100)).scalars().all()
        return [
            {
                "id": str(r.id),
                "technician_id": str(r.technician_id),
                "shift_date": r.shift_date.isoformat(),
                "status": r.status.value,
                "total_distance_meters": r.total_distance_meters,
                "optimality_gap_pct": r.optimality_gap_pct,
            }
            for r in rows
        ]
    finally:
        s.close()


@router.post("/{route_id}/revert")
def revert_route(
    route_id: UUID,
    principal: Annotated[Principal, Depends(get_principal)],
) -> dict:
    """Reverts a route in pending_revert back to draft. Available only during the 2-min window."""
    s = SessionLocal()
    s.info["tenant_id"] = principal.tenant_id
    try:
        r = s.get(Route, route_id)
        if r is None or r.tenant_id != principal.tenant_id:
            raise HTTPException(status_code=404, detail="Route not found")
        if r.status.value != "pending_revert":
            raise HTTPException(
                status_code=409,
                detail=f"Route is in status {r.status.value}, not pending_revert",
            )
        if r.revert_window_expires_at is not None and r.revert_window_expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=409, detail="Revert window expired")
        s.execute(
            update(Route)
            .where(Route.tenant_id == principal.tenant_id, Route.id == route_id)
            .values(status="draft", revert_window_expires_at=None)
        )
        s.commit()
        return {"status": "reverted", "route_id": str(route_id)}
    finally:
        s.close()
