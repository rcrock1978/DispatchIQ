"""Domain entities for Job Management bounded context.

Pure dataclasses. No SQLAlchemy, no Pydantic — those concerns live in infrastructure
and presentation layers respectively (Constitution Principle II).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from dispatchiq.domain.exceptions import DomainError, InvalidStateTransition
from dispatchiq.domain.job_management.value_objects import (
    GeoPoint,
    JobLifecycleState,
    Priority,
    TimeWindow,
)


# Forward declarations: Customer, Technician, AuditEntry are imported lazily to avoid
# circular imports between bounded contexts. Use TYPE_CHECKING for type hints.
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dispatchiq.domain.scheduling_routing.entities import Technician


@dataclass
class Job:
    id: UUID
    tenant_id: UUID
    customer_id: UUID
    required_skills: list[str]
    required_parts: list[str]
    location: GeoPoint
    address: str
    priority: Priority
    lifecycle_state: JobLifecycleState = JobLifecycleState.OPEN
    time_window: TimeWindow | None = None
    external_ref: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: UUID | None = None
    estimated_duration_minutes: int = 60
    _assigned_technician_id: UUID | None = None
    _domain_events: list[Any] = field(default_factory=list)

    @classmethod
    def create(
        cls,
        tenant_id: UUID,
        customer_id: UUID,
        required_skills: list[str],
        required_parts: list[str],
        location: GeoPoint,
        address: str,
        priority: Priority,
        time_window: TimeWindow | None = None,
        external_ref: str | None = None,
        created_by: UUID | None = None,
        estimated_duration_minutes: int = 60,
    ) -> "Job":
        if not required_skills:
            raise DomainError("Job must have at least one required skill")
        if not address or not address.strip():
            raise DomainError("Job address cannot be empty")
        if estimated_duration_minutes <= 0:
            raise DomainError("estimated_duration_minutes must be positive")
        return cls(
            id=uuid4(),
            tenant_id=tenant_id,
            customer_id=customer_id,
            required_skills=list(required_skills),
            required_parts=list(required_parts),
            location=location,
            address=address,
            priority=priority,
            time_window=time_window,
            external_ref=external_ref,
            created_by=created_by,
            estimated_duration_minutes=estimated_duration_minutes,
        )

    def transition_to(self, target: JobLifecycleState) -> None:
        """Enforce the legal state machine (data-model.md)."""
        legal = self._legal_transitions(self.lifecycle_state)
        if target not in legal:
            raise InvalidStateTransition(self.lifecycle_state.value, target.value)
        self.lifecycle_state = target
        self.updated_at = datetime.now(timezone.utc)

    @staticmethod
    def _legal_transitions(current: JobLifecycleState) -> set[JobLifecycleState]:
        if current.is_terminal:
            return set()
        if current == JobLifecycleState.ON_HOLD:
            return {
                JobLifecycleState.ASSIGNED,
                JobLifecycleState.OPEN,
                JobLifecycleState.CANCELLED,
            }
        legal = {
            JobLifecycleState.OPEN: {JobLifecycleState.ASSIGNED, JobLifecycleState.CANCELLED},
            JobLifecycleState.ASSIGNED: {
                JobLifecycleState.EN_ROUTE,
                JobLifecycleState.ON_HOLD,
                JobLifecycleState.CANCELLED,
            },
            JobLifecycleState.EN_ROUTE: {
                JobLifecycleState.ON_SITE,
                JobLifecycleState.ON_HOLD,
                JobLifecycleState.CANCELLED,
            },
            JobLifecycleState.ON_SITE: {
                JobLifecycleState.IN_PROGRESS,
                JobLifecycleState.ON_HOLD,
                JobLifecycleState.CANCELLED,
            },
            JobLifecycleState.IN_PROGRESS: {
                JobLifecycleState.COMPLETED,
                JobLifecycleState.ON_HOLD,
                JobLifecycleState.CANCELLED,
            },
        }
        return legal.get(current, set())

    def assign_to(self, technician_id: UUID) -> None:
        if self.lifecycle_state != JobLifecycleState.OPEN:
            raise InvalidStateTransition(self.lifecycle_state.value, JobLifecycleState.ASSIGNED.value)
        self._assigned_technician_id = technician_id
        self.transition_to(JobLifecycleState.ASSIGNED)

    def cancel(self, reason: str) -> None:
        if self.lifecycle_state.is_terminal:
            raise InvalidStateTransition(self.lifecycle_state.value, JobLifecycleState.CANCELLED.value)
        if not reason or not reason.strip():
            raise DomainError("Cancel reason cannot be empty")
        self._domain_events.append({"event": "JobCancelled", "reason": reason})
        self.transition_to(JobLifecycleState.CANCELLED)

    @property
    def assigned_technician_id(self) -> UUID | None:
        return self._assigned_technician_id


@dataclass
class Customer:
    id: UUID
    tenant_id: UUID
    name: str
    phone: str
    email: str | None
    address: str
    consent_sms: bool = False
    consent_email: bool = False
    gdpr_erasure_requested_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def create(
        cls,
        tenant_id: UUID,
        name: str,
        phone: str,
        email: str | None,
        address: str,
    ) -> "Customer":
        if not name or not name.strip():
            raise DomainError("Customer name required")
        if not phone or not phone.strip():
            raise DomainError("Customer phone required")
        if not address or not address.strip():
            raise DomainError("Customer address required")
        return cls(
            id=uuid4(),
            tenant_id=tenant_id,
            name=name,
            phone=phone,
            email=email,
            address=address,
        )
