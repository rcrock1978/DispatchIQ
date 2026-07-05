"""T194: SQLAlchemy implementation of the AuditLog port.

Inserts a row into job_audit_entries; RLS enforces tenant scoping.
"""
from __future__ import annotations

from dispatchiq.application.ports.audit_log import AuditEvent
from dispatchiq.infrastructure.persistence.sqlalchemy.models import JobAuditEntry


class SQLAlchemyAuditLog:
    def __init__(self, session) -> None:  # type: ignore[no-untyped-def]
        self._s = session

    def record(self, event: AuditEvent) -> None:
        self._s.add(
            JobAuditEntry(
                tenant_id=event.tenant_id,
                job_id=event.job_id,
                actor_id=event.actor_id,
                action=event.action,
                from_state=event.from_state,
                to_state=event.to_state,
                reason=event.reason,
                payload=event.payload or {},
            )
        )
        self._s.flush()
