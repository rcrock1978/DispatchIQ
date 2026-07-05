"""Domain exceptions.

Pure-Python exceptions raised by domain and application layers. Independent of any
framework. Presentation layer maps these to HTTP responses.
"""

from __future__ import annotations


class DomainError(Exception):
    """Base class for all domain rule violations."""


class InvalidStateTransition(DomainError):
    """A job or route state transition is not permitted from the current state."""

    def __init__(self, current_state: str, target_state: str) -> None:
        super().__init__(f"Cannot transition from {current_state} to {target_state}")
        self.current_state = current_state
        self.target_state = target_state


class UnassignableJob(DomainError):
    """A job cannot be matched to any qualified technician.

    Carries the documented reason (FR-001 acceptance scenario 2).
    """

    def __init__(self, job_id: str, reason: str) -> None:
        super().__init__(f"Job {job_id} is unassignable: {reason}")
        self.job_id = job_id
        self.reason = reason


class TenantScopeViolation(DomainError):
    """A cross-tenant access attempt was blocked."""


class EntityNotFound(DomainError):
    """Generic not-found. The presentation layer maps to 404."""

    def __init__(self, entity_type: str, entity_id: str) -> None:
        super().__init__(f"{entity_type} {entity_id} not found")
        self.entity_type = entity_type
        self.entity_id = entity_id
