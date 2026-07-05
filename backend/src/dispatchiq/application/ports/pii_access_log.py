"""T195: PII access logger.

The application layer wraps PII reads through `record_pii_access`. Middleware
catches every Customer PII read at the HTTP boundary and emits the log row.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class PIIAccessEvent:
    tenant_id: UUID
    actor_id: UUID
    customer_id: UUID
    fields: list[str]
    purpose: str


class PIIAccessLogPort(Protocol):
    def record(self, event: PIIAccessEvent) -> None: ...


class SQLAlchemyPIIAccessLog:
    def __init__(self, session) -> None:  # type: ignore[no-untyped-def]
        self._s = session

    def record(self, event: PIIAccessEvent) -> None:
        from dispatchiq.infrastructure.persistence.sqlalchemy.models import PIIAccessLog

        self._s.add(
            PIIAccessLog(
                tenant_id=event.tenant_id,
                actor_id=event.actor_id,
                customer_id=event.customer_id,
                fields_accessed=event.fields,
                purpose=event.purpose,
            )
        )
        self._s.flush()
