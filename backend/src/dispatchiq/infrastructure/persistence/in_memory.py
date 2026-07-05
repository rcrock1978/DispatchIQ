"""In-memory implementations of application ports for development and testing.

Production replaces these with SQLAlchemy + Postgres adapters; the interfaces in
`application.ports` are the contract that must be preserved (Constitution II).
"""
from __future__ import annotations

import asyncio
from collections import defaultdict
from uuid import UUID

from dispatchiq.application.ports import (
    CustomerRepository,
    JobRepository,
    PartsClient,
    TechnicianRepository,
)
from dispatchiq.domain.job_management.entities import Customer, Job
from dispatchiq.domain.scheduling_routing.entities import Technician


class InMemoryJobRepository:
    def __init__(self) -> None:
        self._store: dict[tuple[UUID, UUID], Job] = {}
        self._lock = asyncio.Lock()

    async def get(self, tenant_id: UUID, job_id: UUID) -> Job | None:
        return self._store.get((tenant_id, job_id))

    async def list(
        self,
        tenant_id: UUID,
        *,
        state: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Job]:
        items = [j for (tid, _), j in self._store.items() if tid == tenant_id]
        if state is not None:
            items = [j for j in items if j.lifecycle_state.value == state]
        items.sort(key=lambda j: j.created_at, reverse=True)
        return items[offset : offset + limit]

    async def count(self, tenant_id: UUID, *, state: str | None = None) -> int:
        return len(await self.list(tenant_id, state=state, limit=10_000, offset=0))

    async def add(self, job: Job) -> None:
        async with self._lock:
            self._store[(job.tenant_id, job.id)] = job

    async def update(self, job: Job) -> None:
        async with self._lock:
            self._store[(job.tenant_id, job.id)] = job


class InMemoryCustomerRepository:
    def __init__(self) -> None:
        self._store: dict[tuple[UUID, UUID], Customer] = {}

    async def get(self, tenant_id: UUID, customer_id: UUID) -> Customer | None:
        return self._store.get((tenant_id, customer_id))

    async def add(self, customer: Customer) -> None:
        self._store[(customer.tenant_id, customer.id)] = customer


class InMemoryTechnicianRepository:
    def __init__(self) -> None:
        self._store: dict[tuple[UUID, UUID], Technician] = {}

    async def get(self, tenant_id: UUID, technician_id: UUID) -> Technician | None:
        return self._store.get((tenant_id, technician_id))

    async def list(self, tenant_id: UUID) -> list[Technician]:
        return [t for (tid, _), t in self._store.items() if tid == tenant_id]

    async def list_available(self, tenant_id: UUID) -> list[Technician]:
        return [t for t in await self.list(tenant_id) if t.is_available]

    async def add(self, technician: Technician) -> None:
        self._store[(technician.tenant_id, technician.id)] = technician

    async def update(self, technician: Technician) -> None:
        self._store[(technician.tenant_id, technician.id)] = technician


class StaticPartsClient:
    """Deterministic parts client that returns a fixed set as 'available'."""

    def __init__(self, available: set[str] | None = None) -> None:
        self._available = available or set()
        self.requests: dict[UUID, list[str]] = defaultdict(list)

    async def available_parts(self, tenant_id: UUID, skus: list[str]) -> set[str]:
        self.requests[tenant_id].append(list(skus))
        return {s for s in skus if s in self._available}

    def configure(self, available: set[str]) -> None:
        self._available = set(available)
