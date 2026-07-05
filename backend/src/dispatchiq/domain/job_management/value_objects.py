"""Domain value objects.

Immutable, equality-by-value types. Pure Python (no framework deps).
"""
from __future__ import annotations

import enum
from dataclasses import dataclass
from datetime import datetime
from typing import Self
from uuid import UUID

from dispatchiq.domain.exceptions import DomainError


class JobLifecycleState(str, enum.Enum):
    """8-state job lifecycle (FR + data-model.md).

    The happy path is: Open → Assigned → EnRoute → OnSite → InProgress → Completed.
    Cancelled and OnHold are reachable from any non-terminal state.
    """

    OPEN = "Open"
    ASSIGNED = "Assigned"
    EN_ROUTE = "EnRoute"
    ON_SITE = "OnSite"
    IN_PROGRESS = "InProgress"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"
    ON_HOLD = "OnHold"

    @property
    def is_terminal(self) -> bool:
        return self in (JobLifecycleState.COMPLETED, JobLifecycleState.CANCELLED)


class Priority(str, enum.Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class Trade(str, enum.Enum):
    HVAC = "HVAC"
    PLUMBING = "Plumbing"
    ELECTRICAL = "Electrical"


class UserRole(str, enum.Enum):
    DISPATCHER = "Dispatcher"
    MANAGER = "Manager"
    TENANT_ADMIN = "TenantAdmin"


class RouteStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING_REVERT = "pending_revert"
    COMMITTED = "committed"
    COMPLETED = "completed"


@dataclass(frozen=True, slots=True)
class GeoPoint:
    lat: float
    lon: float

    def __post_init__(self) -> None:
        if not -90.0 <= self.lat <= 90.0:
            raise DomainError(f"Invalid latitude: {self.lat}")
        if not -180.0 <= self.lon <= 180.0:
            raise DomainError(f"Invalid longitude: {self.lon}")

    def haversine_km(self, other: Self) -> float:
        """Great-circle distance in kilometers."""
        from math import asin, cos, radians, sin, sqrt

        r = 6371.0
        lat1, lon1, lat2, lon2 = map(radians, [self.lat, self.lon, other.lat, other.lon])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
        return 2 * r * asin(sqrt(a))


@dataclass(frozen=True, slots=True)
class TimeWindow:
    start: datetime | None
    end: datetime | None

    def __post_init__(self) -> None:
        if self.start is not None and self.end is not None and self.end < self.start:
            raise DomainError("time_window_end must be >= time_window_start")

    @property
    def is_hard(self) -> bool:
        return self.end is not None

    def contains(self, t: datetime) -> bool:
        if self.start is not None and t < self.start:
            return False
        if self.end is not None and t > self.end:
            return False
        return True


@dataclass(frozen=True, slots=True)
class Skill:
    """A skill tag. In MVP we use a string code; the managed taxonomy (FR-010) validates
    these against the per-tenant `Skill` table at create/update time.
    """

    code: str

    def __post_init__(self) -> None:
        if not self.code or not self.code.strip():
            raise DomainError("Skill code cannot be empty")
        if len(self.code) > 64:
            raise DomainError("Skill code too long (max 64)")


def require_tenant_id(value: UUID | None) -> UUID:
    if value is None:
        raise DomainError("tenant_id is required for every tenant-scoped entity")
    return value
