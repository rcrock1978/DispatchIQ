"""Application ports: abstract interfaces (Constitution II).

Infrastructure adapters implement these. Application use cases depend on the
abstractions, not on concrete adapters.
"""
from __future__ import annotations

from typing import Protocol
from uuid import UUID

from dispatchiq.domain.job_management.entities import Customer, Job
from dispatchiq.domain.scheduling_routing.entities import Technician


class JobRepository(Protocol):
    async def get(self, tenant_id: UUID, job_id: UUID) -> Job | None: ...
    async def list(
        self,
        tenant_id: UUID,
        *,
        state: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Job]: ...
    async def count(self, tenant_id: UUID, *, state: str | None = None) -> int: ...
    async def add(self, job: Job) -> None: ...
    async def update(self, job: Job) -> None: ...


class CustomerRepository(Protocol):
    async def get(self, tenant_id: UUID, customer_id: UUID) -> Customer | None: ...
    async def add(self, customer: Customer) -> None: ...


class TechnicianRepository(Protocol):
    async def get(self, tenant_id: UUID, technician_id: UUID) -> Technician | None: ...
    async def list(self, tenant_id: UUID) -> list[Technician]: ...
    async def list_available(self, tenant_id: UUID) -> list[Technician]: ...
    async def add(self, technician: Technician) -> None: ...
    async def update(self, technician: Technician) -> None: ...


class PartsClient(Protocol):
    """Read-only client to the external parts availability system (IR-003)."""

    async def available_parts(self, tenant_id: UUID, skus: list[str]) -> set[str]: ...
