"""Presentation schemas (Pydantic) and FastAPI dependencies.

Schemas are Pydantic models used at the HTTP boundary only (Constitution II).
"""
from __future__ import annotations

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header
from pydantic import BaseModel, ConfigDict, Field

from dispatchiq.domain.job_management.value_objects import (
    JobLifecycleState,
    Priority,
)
from dispatchiq.infrastructure.persistence.in_memory import (
    InMemoryCustomerRepository,
    InMemoryJobRepository,
    InMemoryTechnicianRepository,
    StaticPartsClient,
)


# ---- Pydantic schemas ----

class GeoPointSchema(BaseModel):
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)


class TimeWindowSchema(BaseModel):
    start: datetime | None = None
    end: datetime | None = None


class JobCreateRequest(BaseModel):
    customer_id: UUID
    required_skills: list[str] = Field(..., min_length=1)
    required_parts: list[str] = Field(default_factory=list)
    location: GeoPointSchema
    address: str = Field(..., min_length=1)
    priority: Priority = Priority.NORMAL
    time_window: TimeWindowSchema | None = None
    external_ref: str | None = None


class JobStateChangeRequest(BaseModel):
    to_state: JobLifecycleState
    reason: str | None = None


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    customer_id: UUID
    required_skills: list[str]
    required_parts: list[str]
    location: GeoPointSchema
    address: str
    priority: Priority
    lifecycle_state: JobLifecycleState
    time_window: TimeWindowSchema | None = None
    external_ref: str | None = None
    created_at: datetime
    updated_at: datetime
    assigned_technician_id: UUID | None = None


class JobPage(BaseModel):
    items: list[JobResponse]
    total: int
    limit: int
    offset: int


class ErrorResponse(BaseModel):
    code: str
    message: str
    correlation_id: str | None = None


# ---- Tenant context (simplified for MVP) ----

class TenantContext:
    """MVP: header-based tenant context. Production: JWT with tenant claim
    (Constitution V) and RLS session setting in middleware.
    """

    def __init__(self, tenant_id: UUID, user_id: UUID, role: str = "Dispatcher") -> None:
        self.tenant_id = tenant_id
        self.user_id = user_id
        self.role = role


def get_tenant_context(
    x_tenant_id: Annotated[UUID | None, Header(alias="X-Tenant-Id")] = None,
    x_user_id: Annotated[UUID | None, Header(alias="X-User-Id")] = None,
    x_role: Annotated[str | None, Header(alias="X-Role")] = None,
) -> TenantContext:
    if x_tenant_id is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="X-Tenant-Id header required")
    return TenantContext(
        tenant_id=x_tenant_id,
        user_id=x_user_id or UUID("00000000-0000-0000-0000-000000000000"),
        role=x_role or "Dispatcher",
    )


# ---- Composition root (in-memory singletons for the MVP) ----

class _Container:
    """Lightweight DI container. Production: replace with FastAPI Depends + lru_cache."""

    def __init__(self) -> None:
        self.jobs: InMemoryJobRepository = InMemoryJobRepository()
        self.customers: InMemoryCustomerRepository = InMemoryCustomerRepository()
        self.technicians: InMemoryTechnicianRepository = InMemoryTechnicianRepository()
        self.parts: StaticPartsClient = StaticPartsClient()


_container: _Container | None = None


def get_container() -> _Container:
    global _container
    if _container is None:
        _container = _Container()
    return _container


def reset_container() -> None:
    """For tests; resets the in-memory state."""
    global _container
    _container = _Container()


TenantContextDep = Annotated[TenantContext, Depends(get_tenant_context)]
