"""T198: Value objects for the scheduling & routing bounded context."""
from __future__ import annotations

import enum


class RouteStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING_REVERT = "pending_revert"
    COMMITTED = "committed"
    COMPLETED = "completed"


class DisruptionType(str, enum.Enum):
    JOB_CANCELLED = "job_cancelled"
    URGENT_JOB_RECEIVED = "urgent_job_received"
    TECHNICIAN_DELAYED = "technician_delayed"
    TRAFFIC_CHANGE = "traffic_change"
    MANUAL = "manual"
