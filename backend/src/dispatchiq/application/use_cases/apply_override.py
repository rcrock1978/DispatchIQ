"""T205: ApplyOverride use case + DispatchOverride audit (FR-006, FR-008)."""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from dispatchiq.application.ports.audit_log import AuditEvent, AuditLog
from dispatchiq.infrastructure.persistence.sqlalchemy.models import (
    Assignment,
    DispatchOverride,
    Job,
)


@dataclass(frozen=True)
class ApplyOverrideCommand:
    tenant_id: UUID
    actor_id: UUID
    target_type: str  # "assignment" | "route" | "capacity" | "overtime"
    target_id: UUID
    reason: str
    after_state: dict


class ApplyOverride:
    def __init__(self, audit: AuditLog, session) -> None:  # type: ignore[no-untyped-def]
        self._audit = audit
        self._s = session

    async def execute(self, cmd: ApplyOverrideCommand) -> UUID:
        if not cmd.reason or len(cmd.reason.strip()) < 10:
            raise ValueError("Override reason must be at least 10 characters (FR-008 audit)")
        before: dict = {}
        if cmd.target_type == "assignment":
            a = self._s.execute(
                select(Assignment).where(
                    Assignment.tenant_id == cmd.tenant_id,
                    Assignment.id == cmd.target_id,
                )
            ).scalar_one_or_none()
            if a is None:
                raise ValueError(f"Assignment {cmd.target_id} not found")
            before = {"is_override": a.is_override, "technician_id": str(a.technician_id)}
            a.is_override = True
            a.override_reason = cmd.reason
            if "technician_id" in cmd.after_state:
                a.technician_id = UUID(cmd.after_state["technician_id"])
            if "job_id" in cmd.after_state:
                a.job_id = UUID(cmd.after_state["job_id"])
        elif cmd.target_type == "job":
            j = self._s.execute(
                select(Job).where(
                    Job.tenant_id == cmd.tenant_id,
                    Job.id == cmd.target_id,
                )
            ).scalar_one_or_none()
            if j is None:
                raise ValueError(f"Job {cmd.target_id} not found")
            before = {
                "lifecycle_state": j.lifecycle_state.value,
                "assigned_technician_id": str(j.assigned_technician_id) if j.assigned_technician_id else None,
            }
            if "assigned_technician_id" in cmd.after_state:
                j.assigned_technician_id = (
                    UUID(cmd.after_state["assigned_technician_id"]) if cmd.after_state["assigned_technician_id"] else None
                )
        else:
            # route / capacity / overtime: record only, no domain mutation in MVP.
            pass

        o = DispatchOverride(
            tenant_id=cmd.tenant_id,
            actor_id=cmd.actor_id,
            target_type=cmd.target_type,
            target_id=cmd.target_id,
            reason=cmd.reason,
            before_state=before,
            after_state=cmd.after_state,
        )
        self._s.add(o)
        self._s.flush()

        # Emit an audit event (FR-009) for the override.
        if cmd.target_type == "job":
            self._audit.record(
                AuditEvent(
                    tenant_id=cmd.tenant_id,
                    job_id=cmd.target_id,
                    actor_id=cmd.actor_id,
                    action="override.applied",
                    from_state=before.get("lifecycle_state"),
                    to_state=before.get("lifecycle_state"),
                    reason=cmd.reason,
                    payload={"after": cmd.after_state},
                )
            )

        return o.id
