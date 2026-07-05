"""Domain entities for Scheduling & Routing bounded context."""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import datetime, time, timezone
from uuid import UUID, uuid4

from dispatchiq.domain.exceptions import DomainError
from dispatchiq.domain.job_management.value_objects import GeoPoint


class TechnicianStatus(str, enum.Enum):
    AVAILABLE = "available"
    ON_JOB = "on_job"
    OFF_SHIFT = "off_shift"
    SICK = "sick"


@dataclass
class Technician:
    id: UUID
    tenant_id: UUID
    user_id: UUID
    name: str
    skills: list[str]
    home_base: GeoPoint
    capacity_hours_per_day: float
    overtime_threshold_hours: float
    working_hours_start: time
    working_hours_end: time
    current_location: GeoPoint | None = None
    status: TechnicianStatus = TechnicianStatus.AVAILABLE
    assigned_hours_today: float = 0.0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def create(
        cls,
        tenant_id: UUID,
        user_id: UUID,
        name: str,
        skills: list[str],
        home_base: GeoPoint,
        capacity_hours_per_day: float,
        overtime_threshold_hours: float,
        working_hours_start: time,
        working_hours_end: time,
    ) -> "Technician":
        if not name or not name.strip():
            raise DomainError("Technician name required")
        if capacity_hours_per_day <= 0 or capacity_hours_per_day > 24:
            raise DomainError("capacity_hours_per_day must be in (0, 24]")
        if overtime_threshold_hours < capacity_hours_per_day:
            raise DomainError("overtime_threshold_hours must be >= capacity_hours_per_day")
        if working_hours_end <= working_hours_start:
            raise DomainError("working_hours_end must be after working_hours_start")
        return cls(
            id=uuid4(),
            tenant_id=tenant_id,
            user_id=user_id,
            name=name,
            skills=list(skills),
            home_base=home_base,
            capacity_hours_per_day=capacity_hours_per_day,
            overtime_threshold_hours=overtime_threshold_hours,
            working_hours_start=working_hours_start,
            working_hours_end=working_hours_end,
        )

    @property
    def is_available(self) -> bool:
        return self.status == TechnicianStatus.AVAILABLE

    def has_capacity_for(self, job) -> bool:  # type: ignore[no-untyped-def]
        """T197: Use job.estimated_duration_minutes (hours) for the capacity check (FR-006)."""
        estimated_hours = getattr(job, "estimated_duration_minutes", 60) / 60.0
        return (self.assigned_hours_today + estimated_hours) <= self.capacity_hours_per_day

    def would_exceed_overtime(self, job) -> bool:  # type: ignore[no-untyped-def]
        """T197: Overtime check (FR-006)."""
        estimated_hours = getattr(job, "estimated_duration_minutes", 60) / 60.0
        return (self.assigned_hours_today + estimated_hours) > self.overtime_threshold_hours


@dataclass
class Route:
    id: UUID
    tenant_id: UUID
    technician_id: UUID
    shift_date: datetime
    status: str = "draft"  # RouteStatus value
    total_distance_meters: int = 0
    total_duration_seconds: int = 0
    optimality_gap_pct: float = 0.0
    revert_window_expires_at: datetime | None = None
    committed_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class Assignment:
    id: UUID
    tenant_id: UUID
    job_id: UUID
    technician_id: UUID
    route_id: UUID
    sequence_in_route: int
    assigned_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: datetime | None = None
    completed_at: datetime | None = None
    is_override: bool = False
    override_reason: str | None = None
