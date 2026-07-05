"""T035: Integration-style test for the job lifecycle through the in-memory repos
and the application use cases. We exercise the full Create → Match → Assign flow
(US1 acceptance scenarios 1, 2, 3)."""
import pytest

from dispatchiq.application.use_cases import (
    CreateJob,
    CreateJobCommand,
    GetJob,
    ListJobs,
    ListJobsQuery,
    MatchJobsToTechnicians,
)
from dispatchiq.domain.job_management.value_objects import (
    GeoPoint,
    JobLifecycleState,
    Priority,
)
from dispatchiq.domain.scheduling_routing.entities import Technician
from tests.conftest import TENANT_A


def _make_tech(skills, location, name="Alice"):
    return Technician.create(
        tenant_id=TENANT_A,
        user_id=__import__("uuid").UUID("00000000-0000-0000-0000-000000000099"),
        name=name,
        skills=skills,
        home_base=GeoPoint(lat=location[0], lon=location[1]),
        capacity_hours_per_day=8.0,
        overtime_threshold_hours=10.0,
        working_hours_start=__import__("datetime").time(8, 0),
        working_hours_end=__import__("datetime").time(18, 0),
    )


@pytest.mark.asyncio
async def test_create_then_match_assigns_nearest_qualified(jobs_repo, techs_repo, parts_client):
    tech_near = _make_tech(["hvac_410a"], (37.78, -122.41), name="Near")
    tech_far = _make_tech(["hvac_410a"], (38.0, -123.0), name="Far")
    await techs_repo.add(tech_near)
    await techs_repo.add(tech_far)
    parts_client.configure({"CAP-45MF"})

    create = CreateJob(jobs_repo)
    job = await create.execute(
        CreateJobCommand(
            tenant_id=TENANT_A,
            customer_id=__import__("uuid").UUID("00000000-0000-0000-0000-000000000010"),
            required_skills=["hvac_410a"],
            required_parts=["CAP-45MF"],
            location=GeoPoint(lat=37.79, lon=-122.40),
            address="456 Market St",
            priority=Priority.NORMAL,
        )
    )

    matcher = MatchJobsToTechnicians(jobs_repo, techs_repo, parts_client)
    results = await matcher.execute(TENANT_A)

    assert len(results) == 1
    assert results[0].job_id == job.id
    assert results[0].technician_id == tech_near.id  # nearest qualified

    fetched = await GetJob(jobs_repo).execute(TENANT_A, job.id)
    assert fetched.lifecycle_state == JobLifecycleState.ASSIGNED
    assert fetched.assigned_technician_id == tech_near.id


@pytest.mark.asyncio
async def test_unassignable_job_has_documented_reason(jobs_repo, techs_repo, parts_client):
    tech = _make_tech(["electrical"], (0, 0), name="Elec")
    await techs_repo.add(tech)
    parts_client.configure(set())  # nothing available

    create = CreateJob(jobs_repo)
    await create.execute(
        CreateJobCommand(
            tenant_id=TENANT_A,
            customer_id=__import__("uuid").UUID("00000000-0000-0000-0000-000000000010"),
            required_skills=["hvac_410a"],
            required_parts=["CAP-45MF"],
            location=GeoPoint(lat=0, lon=0),
            address="x",
            priority=Priority.URGENT,
        )
    )

    matcher = MatchJobsToTechnicians(jobs_repo, techs_repo, parts_client)
    results = await matcher.execute(TENANT_A)
    assert results[0].technician_id is None
    assert results[0].unassignable_reason is not None
    # Reason should reference the missing skills
    assert "missing_skills" in results[0].unassignable_reason


@pytest.mark.asyncio
async def test_tenant_isolation_jobs(jobs_repo, techs_repo, parts_client):
    create = CreateJob(jobs_repo)
    job_a = await create.execute(
        CreateJobCommand(
            tenant_id=TENANT_A,
            customer_id=__import__("uuid").UUID("00000000-0000-0000-0000-000000000010"),
            required_skills=["a"],
            required_parts=[],
            location=GeoPoint(lat=0, lon=0),
            address="x",
            priority=Priority.NORMAL,
        )
    )
    from tests.conftest import TENANT_B
    from dispatchiq.domain.exceptions import EntityNotFound

    # Tenant B cannot see tenant A's job
    with pytest.raises(EntityNotFound):
        await GetJob(jobs_repo).execute(TENANT_B, job_a.id)


@pytest.mark.asyncio
async def test_list_jobs_pagination(jobs_repo, techs_repo, parts_client):
    create = CreateJob(jobs_repo)
    for i in range(5):
        await create.execute(
            CreateJobCommand(
                tenant_id=TENANT_A,
                customer_id=__import__("uuid").UUID("00000000-0000-0000-0000-000000000010"),
                required_skills=[f"skill-{i}"],
                required_parts=[],
                location=GeoPoint(lat=0, lon=0),
                address=f"addr-{i}",
                priority=Priority.NORMAL,
            )
        )

    items, total = await ListJobs(jobs_repo).execute(
        ListJobsQuery(tenant_id=TENANT_A, limit=2, offset=1)
    )
    assert total == 5
    assert len(items) == 2
