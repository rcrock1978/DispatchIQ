"""T036: Tenant isolation test — cross-tenant job read returns not-found (not 403)
to avoid leaking existence across tenants.
"""
from uuid import UUID

import pytest

from dispatchiq.application.use_cases import CreateJob, CreateJobCommand, GetJob
from dispatchiq.domain.exceptions import EntityNotFound
from dispatchiq.domain.job_management.value_objects import GeoPoint, Priority
from tests.conftest import TENANT_A, TENANT_B


@pytest.mark.asyncio
async def test_cross_tenant_read_raises_not_found(jobs_repo):
    create = CreateJob(jobs_repo)
    job = await create.execute(
        CreateJobCommand(
            tenant_id=TENANT_A,
            customer_id=UUID("00000000-0000-0000-0000-000000000010"),
            required_skills=["a"],
            required_parts=[],
            location=GeoPoint(lat=0, lon=0),
            address="x",
            priority=Priority.NORMAL,
        )
    )

    # Tenant A can read it
    fetched = await GetJob(jobs_repo).execute(TENANT_A, job.id)
    assert fetched.id == job.id

    # Tenant B cannot — must raise EntityNotFound (404 at the HTTP layer)
    with pytest.raises(EntityNotFound):
        await GetJob(jobs_repo).execute(TENANT_B, job.id)
