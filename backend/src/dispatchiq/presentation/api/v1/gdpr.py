"""T201: GDPR data-subject rights endpoints.

Implements access (data export), rectification, erasure, and portability per
FR-011. Erasure schedules a 30-day grace period; a separate worker hard-deletes
PII after the grace expires.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import update
from sqlalchemy.orm import Session

from dispatchiq.infrastructure.auth.jwt import Principal, get_principal
from dispatchiq.infrastructure.persistence.sqlalchemy.models import (
    Customer,
    PIIAccessLog,
)


router = APIRouter(prefix="/v1/gdpr", tags=["GDPR"])


class RectificationRequest(BaseModel):
    name: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None


def _session_dep(principal: Annotated[Principal, Depends(get_principal)]) -> Session:  # type: ignore[no-untyped-def]
    from dispatchiq.infrastructure.persistence.sqlalchemy.models import (
        SessionLocal,
    )

    s = SessionLocal()
    s.info["tenant_id"] = principal.tenant_id
    try:
        yield s
    finally:
        s.close()


@router.get("/customers/{customer_id}/export")
def export_customer(
    customer_id: UUID,
    principal: Annotated[Principal, Depends(get_principal)],
) -> dict:
    """FR-011 portability: machine-readable JSON of all customer data."""
    with next(_session_dep(principal)) if False else _ctx(principal) as s:  # type: ignore[arg-type]
        c = s.get(Customer, customer_id)
        if c is None or c.tenant_id != principal.tenant_id:
            raise HTTPException(status_code=404, detail="Customer not found")
        # Log the PII access (NFR-003).
        s.add(
            PIIAccessLog(
                tenant_id=principal.tenant_id,
                actor_id=principal.user_id,
                customer_id=customer_id,
                fields_accessed=["name", "phone", "email", "address", "consent_sms", "consent_email"],
                purpose="gdpr_data_export",
            )
        )
        s.commit()
        return {
            "id": str(c.id),
            "tenant_id": str(c.tenant_id),
            "name": c.name,
            "phone": c.phone,
            "email": c.email,
            "address": c.address,
            "consent_sms": c.consent_sms,
            "consent_email": c.consent_email,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        }


@router.post("/customers/{customer_id}/rectify")
def rectify_customer(
    customer_id: UUID,
    body: RectificationRequest,
    principal: Annotated[Principal, Depends(get_principal)],
) -> dict:
    """FR-011 rectification: customer (or admin) corrects PII fields."""
    from dispatchiq.infrastructure.persistence.sqlalchemy.models import SessionLocal

    s = SessionLocal()
    s.info["tenant_id"] = principal.tenant_id
    try:
        c = s.get(Customer, customer_id)
        if c is None or c.tenant_id != principal.tenant_id:
            raise HTTPException(status_code=404, detail="Customer not found")
        if body.name is not None:
            c.name = body.name
        if body.phone is not None:
            c.phone = body.phone
        if body.email is not None:
            c.email = body.email
        if body.address is not None:
            c.address = body.address
        s.commit()
        return {"status": "rectified", "customer_id": str(c.id)}
    finally:
        s.close()


@router.post("/customers/{customer_id}/erase")
def request_erasure(
    customer_id: UUID,
    principal: Annotated[Principal, Depends(get_principal)],
) -> dict:
    """FR-011 erasure: schedule a 30-day grace period; hard-delete on expiry."""
    from dispatchiq.infrastructure.persistence.sqlalchemy.models import SessionLocal

    s = SessionLocal()
    s.info["tenant_id"] = principal.tenant_id
    try:
        c = s.get(Customer, customer_id)
        if c is None or c.tenant_id != principal.tenant_id:
            raise HTTPException(status_code=404, detail="Customer not found")
        c.gdpr_erasure_requested_at = datetime.now(timezone.utc)
        s.commit()
        return {
            "status": "erasure_scheduled",
            "customer_id": str(c.id),
            "effective_at": c.gdpr_erasure_requested_at.isoformat(),
        }
    finally:
        s.close()


def _ctx(principal: Principal):
    """Simple context manager wrapper around tenant-scoped session."""
    from contextlib import contextmanager
    from dispatchiq.infrastructure.persistence.sqlalchemy.models import SessionLocal

    @contextmanager
    def _cm():
        s = SessionLocal()
        s.info["tenant_id"] = principal.tenant_id
        try:
            yield s
        finally:
            s.close()

    return _cm()
