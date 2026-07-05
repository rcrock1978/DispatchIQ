"""T205: Dispatch HTTP API (POST /v1/dispatch/overrides, POST /v1/dispatch/replan)."""
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from dispatchiq.application.use_cases.apply_override import ApplyOverride, ApplyOverrideCommand
from dispatchiq.application.use_cases.optimize_route import OptimizeRoute
from dispatchiq.application.use_cases.trigger_replan import (
    DisruptionType,
    TriggerReplan,
    TriggerReplanCommand,
)
from dispatchiq.infrastructure.auth.jwt import (
    Principal,
    UserRole,
    get_principal,
    require_role,
)
from dispatchiq.infrastructure.persistence.sqlalchemy.audit_log import SQLAlchemyAuditLog
from dispatchiq.infrastructure.persistence.sqlalchemy.models import SessionLocal
from dispatchiq.infrastructure.persistence.sqlalchemy.repositories import (
    SQLAlchemyJobRepository,
    SQLAlchemyTechnicianRepository,
)


router = APIRouter(prefix="/v1/dispatch", tags=["Dispatch"])


class OverrideRequest(BaseModel):
    target_type: str  # "assignment" | "route" | "capacity" | "overtime" | "job"
    target_id: UUID
    reason: str
    after_state: dict = {}


class ReplanRequest(BaseModel):
    trigger: str  # "job_cancelled" | "urgent_job_received" | "technician_delayed" | "traffic_change" | "manual"
    affected_technician_id: UUID
    reason: str | None = None


@router.post("/overrides")
def apply_override(
    body: OverrideRequest,
    principal: Annotated[Principal, Depends(require_role(UserRole.MANAGER, UserRole.TENANT_ADMIN))],
) -> dict:
    s = SessionLocal()
    s.info["tenant_id"] = principal.tenant_id
    try:
        audit = SQLAlchemyAuditLog(s)
        use_case = ApplyOverride(audit, s)
        import asyncio

        oid = asyncio.run(
            use_case.execute(
                ApplyOverrideCommand(
                    tenant_id=principal.tenant_id,
                    actor_id=principal.user_id,
                    target_type=body.target_type,
                    target_id=body.target_id,
                    reason=body.reason,
                    after_state=body.after_state,
                )
            )
        )
        s.commit()
        return {"override_id": str(oid), "status": "applied"}
    except Exception as e:
        s.rollback()
        raise HTTPException(status_code=400, detail=str(e)) from e
    finally:
        s.close()


@router.post("/replan")
def trigger_replan(
    body: ReplanRequest,
    principal: Annotated[Principal, Depends(get_principal)],
) -> dict:
    s = SessionLocal()
    s.info["tenant_id"] = principal.tenant_id
    try:
        audit = SQLAlchemyAuditLog(s)
        jobs_repo = SQLAlchemyJobRepository(s)
        techs_repo = SQLAlchemyTechnicianRepository(s)
        optimize_use_case = OptimizeRoute(jobs_repo, techs_repo, audit, s)
        use_case = TriggerReplan(jobs_repo, techs_repo, optimize_use_case, s)
        import asyncio

        route_id = asyncio.run(
            use_case.execute(
                TriggerReplanCommand(
                    tenant_id=principal.tenant_id,
                    trigger=DisruptionType(body.trigger),
                    affected_technician_id=body.affected_technician_id,
                    reason=body.reason,
                    actor_id=principal.user_id,
                )
            )
        )
        s.commit()
        return {"route_id": str(route_id), "status": "pending_revert"}
    except Exception as e:
        s.rollback()
        raise HTTPException(status_code=400, detail=str(e)) from e
    finally:
        s.close()
