"""Conftest: shared pytest fixtures for the MVP slice."""
import sys
from datetime import time
from pathlib import Path
from uuid import UUID

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dispatchiq.domain.job_management.entities import Customer, Job  # noqa: E402
from dispatchiq.domain.job_management.value_objects import GeoPoint, Priority  # noqa: E402
from dispatchiq.domain.scheduling_routing.entities import Technician  # noqa: E402
from dispatchiq.infrastructure.persistence.in_memory import (  # noqa: E402
    InMemoryCustomerRepository,
    InMemoryJobRepository,
    InMemoryTechnicianRepository,
    StaticPartsClient,
)
from dispatchiq.presentation.schemas.jobs import reset_container  # noqa: E402


TENANT_A = UUID("11111111-1111-1111-1111-111111111111")
TENANT_B = UUID("22222222-2222-2222-2222-222222222222")


@pytest.fixture(autouse=True)
def _reset_container():
    reset_container()
    yield
    reset_container()


@pytest.fixture
def jobs_repo() -> InMemoryJobRepository:
    return InMemoryJobRepository()


@pytest.fixture
def techs_repo() -> InMemoryTechnicianRepository:
    return InMemoryTechnicianRepository()


@pytest.fixture
def parts_client() -> StaticPartsClient:
    return StaticPartsClient(available={"CAP-45MF", "WIRE-12AWG", "VALVE-3/4"})


@pytest.fixture
def sample_technician(techs_repo: InMemoryTechnicianRepository) -> Technician:
    t = Technician.create(
        tenant_id=TENANT_A,
        user_id=UUID("00000000-0000-0000-0000-000000000001"),
        name="Alice Smith",
        skills=["hvac_refrigerant_410a", "general_plumbing"],
        home_base=GeoPoint(lat=37.7749, lon=-122.4194),
        capacity_hours_per_day=8.0,
        overtime_threshold_hours=10.0,
        working_hours_start=time(8, 0),
        working_hours_end=time(18, 0),
    )
    import asyncio

    asyncio.get_event_loop().run_until_complete(techs_repo.add(t)) if False else None
    return t


@pytest.fixture
def sample_customer() -> Customer:
    return Customer.create(
        tenant_id=TENANT_A,
        name="Bob Jones",
        phone="+15555550123",
        email="bob@example.com",
        address="123 Main St",
    )


@pytest.fixture
def sample_job() -> Job:
    return Job.create(
        tenant_id=TENANT_A,
        customer_id=UUID("00000000-0000-0000-0000-000000000010"),
        required_skills=["hvac_refrigerant_410a"],
        required_parts=["CAP-45MF"],
        location=GeoPoint(lat=37.7849, lon=-122.4094),
        address="456 Market St",
        priority=Priority.NORMAL,
    )
