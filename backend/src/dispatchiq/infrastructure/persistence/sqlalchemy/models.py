"""T193: SQLAlchemy 2.0 ORM models and session factory.

Implements the application ports (JobRepository, TechnicianRepository, etc.) against
PostgreSQL with Row-Level Security. The session factory also wires `app.tenant_id`
on every checkout so RLS policies can scope reads/writes.
"""
from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
    event,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID as PG_UUID
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    relationship,
    sessionmaker,
)

from dispatchiq.domain.job_management.value_objects import (
    JobLifecycleState,
    Priority,
    RouteStatus,
    UserRole,
)


DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg://dispatchiq:dispatchiq@localhost:5432/dispatchiq",
)


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


class TenantScopedMixin:
    tenant_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)


class Tenant(Base, TimestampMixin):
    __tablename__ = "tenants"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    users: Mapped[list["User"]] = relationship(back_populates="tenant")


class User(Base, TimestampMixin, TenantScopedMixin):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SAEnum(UserRole, name="user_role"), nullable=False, default=UserRole.DISPATCHER
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    mfa_secret: Mapped[str | None] = mapped_column(String(64), nullable=True)

    tenant: Mapped[Tenant] = relationship(back_populates="users")


class Skill(Base, TimestampMixin, TenantScopedMixin):
    __tablename__ = "skills"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    trade: Mapped[str] = mapped_column(String(32), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Customer(Base, TimestampMixin, TenantScopedMixin):
    __tablename__ = "customers"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)  # encrypted in prod
    phone: Mapped[str] = mapped_column(String(32), nullable=False)  # encrypted in prod
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)  # encrypted in prod
    address: Mapped[str] = mapped_column(Text, nullable=False)  # encrypted in prod
    consent_sms: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    consent_email: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    gdpr_erasure_requested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class Job(Base, TimestampMixin, TenantScopedMixin):
    __tablename__ = "jobs"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    customer_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False, index=True
    )
    required_skills: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    required_parts: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    location_lat: Mapped[float] = mapped_column(Float, nullable=False)
    location_lon: Mapped[float] = mapped_column(Float, nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[Priority] = mapped_column(
        SAEnum(Priority, name="priority"), nullable=False, default=Priority.NORMAL
    )
    lifecycle_state: Mapped[JobLifecycleState] = mapped_column(
        SAEnum(JobLifecycleState, name="job_lifecycle_state"),
        nullable=False,
        default=JobLifecycleState.OPEN,
        index=True,
    )
    time_window_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    time_window_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    external_ref: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    created_by: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    assigned_technician_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("technicians.id"), nullable=True
    )
    estimated_duration_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)


class Technician(Base, TimestampMixin, TenantScopedMixin):
    __tablename__ = "technicians"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    skills: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    home_base_lat: Mapped[float] = mapped_column(Float, nullable=False)
    home_base_lon: Mapped[float] = mapped_column(Float, nullable=False)
    current_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    capacity_hours_per_day: Mapped[float] = mapped_column(Float, nullable=False)
    overtime_threshold_hours: Mapped[float] = mapped_column(Float, nullable=False)
    working_hours_start: Mapped[str] = mapped_column(String(8), nullable=False)
    working_hours_end: Mapped[str] = mapped_column(String(8), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="available")
    assigned_hours_today: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)


class Route(Base, TimestampMixin, TenantScopedMixin):
    __tablename__ = "routes"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    technician_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("technicians.id"), nullable=False, index=True
    )
    shift_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[RouteStatus] = mapped_column(
        SAEnum(RouteStatus, name="route_status"),
        nullable=False,
        default=RouteStatus.DRAFT,
    )
    total_distance_meters: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    optimality_gap_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    revert_window_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    committed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Assignment(Base, TimestampMixin, TenantScopedMixin):
    __tablename__ = "assignments"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    job_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False, unique=True
    )
    technician_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("technicians.id"), nullable=False
    )
    route_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("routes.id"), nullable=False
    )
    sequence_in_route: Mapped[int] = mapped_column(Integer, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_override: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    override_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class ServiceTerritory(Base, TimestampMixin, TenantScopedMixin):
    __tablename__ = "service_territories"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    boundary: Mapped[str] = mapped_column(Text, nullable=False)
    dispatch_priority: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class JobAuditEntry(Base, TimestampMixin, TenantScopedMixin):
    __tablename__ = "job_audit_entries"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    job_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False, index=True
    )
    actor_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    from_state: Mapped[str | None] = mapped_column(String(32), nullable=True)
    to_state: Mapped[str | None] = mapped_column(String(32), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class DispatchOverride(Base, TimestampMixin, TenantScopedMixin):
    __tablename__ = "dispatch_overrides"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    actor_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    before_state: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    after_state: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class PIIAccessLog(Base, TenantScopedMixin):
    __tablename__ = "pii_access_logs"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    actor_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    customer_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False
    )
    fields_accessed: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, nullable=False
    )


class ReplanEvent(Base, TenantScopedMixin):
    __tablename__ = "replan_events"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    trigger: Mapped[str] = mapped_column(String(64), nullable=False)
    affected_route_ids: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    solve_duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    optimality_gap_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    dispatcher_reverted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    committed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


# --- Engine & session factory ---

engine = create_engine(DATABASE_URL, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False, future=True)


# RLS helper: set per-session tenant_id so RLS policies scope queries.
@event.listens_for(Session, "after_begin")
def _set_tenant_var(session: Session, transaction, connection) -> None:  # type: ignore[no-untyped-def]
    tenant_id = session.info.get("tenant_id")
    if tenant_id is not None:
        connection.exec_driver_sql(
            "SELECT set_config('app.tenant_id', :tid, true)", {"tid": str(tenant_id)}
        )


@contextmanager
def tenant_session(tenant_id: UUID) -> Iterator[Session]:
    """Yield a session scoped to the given tenant via RLS."""
    s = SessionLocal()
    s.info["tenant_id"] = tenant_id
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()
