"""T193: SQLAlchemy 2.0 implementations of the application repository ports.

These replace the in-memory repos for production use. They respect RLS by routing
through `tenant_session` which sets the per-session `app.tenant_id` setting.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from dispatchiq.application.ports import (
    CustomerRepository,
    JobRepository,
    TechnicianRepository,
)
from dispatchiq.domain.job_management.entities import Customer, Job
from dispatchiq.domain.job_management.value_objects import (
    GeoPoint,
    JobLifecycleState,
    Priority,
)
from dispatchiq.domain.scheduling_routing.entities import Technician
from dispatchiq.infrastructure.persistence.sqlalchemy.models import (
    Customer as CustomerModel,
    Job as JobModel,
    Technician as TechnicianModel,
    tenant_session,
)


def _job_to_domain(j: JobModel) -> Job:
    return Job(
        id=j.id,
        tenant_id=j.tenant_id,
        customer_id=j.customer_id,
        required_skills=list(j.required_skills or []),
        required_parts=list(j.required_parts or []),
        location=GeoPoint(lat=j.location_lat, lon=j.location_lon),
        address=j.address,
        priority=j.priority,
        lifecycle_state=j.lifecycle_state,
        external_ref=j.external_ref,
        created_at=j.created_at,
        updated_at=j.updated_at,
        created_by=j.created_by,
    )


def _job_to_model(j: Job) -> JobModel:
    return JobModel(
        id=j.id,
        tenant_id=j.tenant_id,
        customer_id=j.customer_id,
        required_skills=j.required_skills,
        required_parts=j.required_parts,
        location_lat=j.location.lat,
        location_lon=j.location.lon,
        address=j.address,
        priority=j.priority,
        lifecycle_state=j.lifecycle_state,
        time_window_start=j.time_window.start if j.time_window else None,
        time_window_end=j.time_window.end if j.time_window else None,
        external_ref=j.external_ref,
        created_by=j.created_by,
        assigned_technician_id=j.assigned_technician_id,
    )


class SQLAlchemyJobRepository(JobRepository):
    def __init__(self, session: Session) -> None:
        self._s = session

    async def get(self, tenant_id: UUID, job_id: UUID) -> Job | None:
        # session already has tenant_id set via event listener; query is auto-scoped.
        j = self._s.get(JobModel, job_id)
        if j is None or j.tenant_id != tenant_id:
            return None
        return _job_to_domain(j)

    async def list(
        self,
        tenant_id: UUID,
        *,
        state: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Job]:
        stmt = select(JobModel).order_by(JobModel.created_at.desc()).limit(limit).offset(offset)
        if state is not None:
            stmt = stmt.where(JobModel.lifecycle_state == JobLifecycleState(state))
        return [_job_to_domain(j) for j in self._s.execute(stmt).scalars().all()]

    async def count(self, tenant_id: UUID, *, state: str | None = None) -> int:
        from sqlalchemy import func

        stmt = select(func.count(JobModel.id))
        if state is not None:
            stmt = stmt.where(JobModel.lifecycle_state == JobLifecycleState(state))
        return int(self._s.execute(stmt).scalar_one())

    async def add(self, job: Job) -> None:
        self._s.add(_job_to_model(job))
        self._s.flush()

    async def update(self, job: Job) -> None:
        existing = self._s.get(JobModel, job.id)
        if existing is None:
            return
        existing.lifecycle_state = job.lifecycle_state
        existing.assigned_technician_id = job.assigned_technician_id
        existing.updated_at = datetime.now(timezone.utc)


def _customer_to_domain(c: CustomerModel) -> Customer:
    return Customer(
        id=c.id,
        tenant_id=c.tenant_id,
        name=c.name,
        phone=c.phone,
        email=c.email,
        address=c.address,
        consent_sms=c.consent_sms,
        consent_email=c.consent_email,
        gdpr_erasure_requested_at=c.gdpr_erasure_requested_at,
        created_at=c.created_at,
        updated_at=c.updated_at,
    )


def _customer_to_model(c: Customer) -> CustomerModel:
    return CustomerModel(
        id=c.id,
        tenant_id=c.tenant_id,
        name=c.name,
        phone=c.phone,
        email=c.email,
        address=c.address,
        consent_sms=c.consent_sms,
        consent_email=c.consent_email,
    )


class SQLAlchemyCustomerRepository(CustomerRepository):
    def __init__(self, session: Session) -> None:
        self._s = session

    async def get(self, tenant_id: UUID, customer_id: UUID) -> Customer | None:
        c = self._s.get(CustomerModel, customer_id)
        if c is None or c.tenant_id != tenant_id:
            return None
        return _customer_to_domain(c)

    async def add(self, customer: Customer) -> None:
        self._s.add(_customer_to_model(customer))
        self._s.flush()


def _tech_to_domain(t: TechnicianModel) -> Technician:
    from datetime import time

    return Technician(
        id=t.id,
        tenant_id=t.tenant_id,
        user_id=t.user_id,
        name=t.name,
        skills=list(t.skills or []),
        home_base=GeoPoint(lat=t.home_base_lat, lon=t.home_base_lon),
        current_location=(
            GeoPoint(lat=t.current_lat, lon=t.current_lon) if t.current_lat is not None else None
        ),
        capacity_hours_per_day=t.capacity_hours_per_day,
        overtime_threshold_hours=t.overtime_threshold_hours,
        working_hours_start=time.fromisoformat(t.working_hours_start),
        working_hours_end=time.fromisoformat(t.working_hours_end),
        status=t.status,
        assigned_hours_today=t.assigned_hours_today,
        created_at=t.created_at,
        updated_at=t.updated_at,
    )


class SQLAlchemyTechnicianRepository(TechnicianRepository):
    def __init__(self, session: Session) -> None:
        self._s = session

    async def get(self, tenant_id: UUID, technician_id: UUID) -> Technician | None:
        t = self._s.get(TechnicianModel, technician_id)
        if t is None or t.tenant_id != tenant_id:
            return None
        return _tech_to_domain(t)

    async def list(self, tenant_id: UUID) -> list[Technician]:
        stmt = select(TechnicianModel)
        return [_tech_to_domain(t) for t in self._s.execute(stmt).scalars().all()]

    async def list_available(self, tenant_id: UUID) -> list[Technician]:
        stmt = select(TechnicianModel).where(TechnicianModel.status == "available")
        return [_tech_to_domain(t) for t in self._s.execute(stmt).scalars().all()]

    async def add(self, technician: Technician) -> None:
        self._s.add(
            TechnicianModel(
                id=technician.id,
                tenant_id=technician.tenant_id,
                user_id=technician.user_id,
                name=technician.name,
                skills=technician.skills,
                home_base_lat=technician.home_base.lat,
                home_base_lon=technician.home_base.lon,
                current_lat=technician.current_location.lat if technician.current_location else None,
                current_lon=technician.current_location.lon if technician.current_location else None,
                capacity_hours_per_day=technician.capacity_hours_per_day,
                overtime_threshold_hours=technician.overtime_threshold_hours,
                working_hours_start=technician.working_hours_start.isoformat(),
                working_hours_end=technician.working_hours_end.isoformat(),
                status=technician.status.value,
                assigned_hours_today=technician.assigned_hours_today,
            )
        )
        self._s.flush()

    async def update(self, technician: Technician) -> None:
        t = self._s.get(TechnicianModel, technician.id)
        if t is None:
            return
        t.assigned_hours_today = technician.assigned_hours_today
        t.status = technician.status.value
        t.current_lat = technician.current_location.lat if technician.current_location else None
        t.current_lon = technician.current_location.lon if technician.current_location else None
        t.updated_at = datetime.now(timezone.utc)
