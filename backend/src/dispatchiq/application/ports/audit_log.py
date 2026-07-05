"""T194: AuditLog port — application-layer interface for audit persistence.

Implementations live in infrastructure/. The application layer records dispatch
events (state changes, overrides, re-plans) via this port per FR-009.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class AuditEvent:
    tenant_id: UUID
    job_id: UUID
    actor_id: UUID | None
    action: str
    from_state: str | None = None
    to_state: str | None = None
    reason: str | None = None
    payload: dict | None = None


class AuditLog(Protocol):
    def record(self, event: AuditEvent) -> None: ...
