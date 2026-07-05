"""T034: Contract test for POST /v1/jobs using FastAPI's TestClient.

Verifies OpenAPI-shaped requests produce the expected response shape and status codes.
"""
from datetime import time
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from dispatchiq.domain.scheduling_routing.entities import Technician
from dispatchiq.domain.job_management.value_objects import GeoPoint
from dispatchiq.infrastructure.persistence.in_memory import InMemoryTechnicianRepository
from dispatchiq.presentation.main import create_app
from dispatchiq.presentation.schemas.jobs import get_container, reset_container
from tests.conftest import TENANT_A


@pytest.fixture
def client():
    reset_container()
    app = create_app()
    return TestClient(app)


@pytest.fixture
def tenant_headers():
    return {
        "X-Tenant-Id": str(TENANT_A),
        "X-User-Id": "00000000-0000-0000-0000-000000000099",
        "X-Role": "Dispatcher",
    }


def test_health(client):
    r = client.get("/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_create_job_returns_201_with_required_fields(client, tenant_headers):
    body = {
        "customer_id": "00000000-0000-0000-0000-000000000010",
        "required_skills": ["hvac_410a"],
        "required_parts": ["CAP-45MF"],
        "location": {"lat": 37.78, "lon": -122.41},
        "address": "456 Market St",
        "priority": "urgent",
    }
    r = client.post("/v1/jobs", json=body, headers=tenant_headers)
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["lifecycle_state"] == "Open"
    assert data["tenant_id"] == str(TENANT_A)
    assert data["required_skills"] == ["hvac_410a"]


def test_create_job_validation_error_returns_422(client, tenant_headers):
    body = {
        "customer_id": "00000000-0000-0000-0000-000000000010",
        "required_skills": [],  # empty: invalid
        "required_parts": [],
        "location": {"lat": 0, "lon": 0},
        "address": "",
        "priority": "normal",
    }
    r = client.post("/v1/jobs", json=body, headers=tenant_headers)
    assert r.status_code == 422


def test_get_unknown_job_returns_404(client, tenant_headers):
    r = client.get(
        "/v1/jobs/00000000-0000-0000-0000-000000000abc", headers=tenant_headers
    )
    assert r.status_code == 404


def test_match_endpoint_assigns_qualified_technician(client, tenant_headers):
    container = get_container()
    tech = Technician.create(
        tenant_id=TENANT_A,
        user_id=UUID("00000000-0000-0000-0000-000000000099"),
        name="Alice",
        skills=["hvac_410a"],
        home_base=GeoPoint(lat=37.78, lon=-122.41),
        capacity_hours_per_day=8.0,
        overtime_threshold_hours=10.0,
        working_hours_start=time(8, 0),
        working_hours_end=time(18, 0),
    )
    import asyncio

    asyncio.run(container.technicians.add(tech))
    container.parts.configure({"CAP-45MF"})

    body = {
        "customer_id": "00000000-0000-0000-0000-000000000010",
        "required_skills": ["hvac_410a"],
        "required_parts": ["CAP-45MF"],
        "location": {"lat": 37.78, "lon": -122.41},
        "address": "x",
        "priority": "high",
    }
    r = client.post("/v1/jobs", json=body, headers=tenant_headers)
    assert r.status_code == 201
    job_id = r.json()["id"]

    r2 = client.post("/v1/jobs/_match", headers=tenant_headers)
    assert r2.status_code == 200
    payload = r2.json()
    assert payload["matched"] == 1
    assert payload["unassignable"] == 0
    result = payload["results"][0]
    assert result["job_id"] == job_id
    assert result["technician_id"] is not None
    assert result["reason"] is None


def test_tenant_isolation_returns_404_not_403(client):
    """Tenant B must not be able to read tenant A's job (and must not learn of its existence)."""
    headers_a = {
        "X-Tenant-Id": str(TENANT_A),
        "X-User-Id": "00000000-0000-0000-0000-000000000099",
        "X-Role": "Dispatcher",
    }
    headers_b = {
        "X-Tenant-Id": "22222222-2222-2222-2222-222222222222",
        "X-User-Id": "00000000-0000-0000-0000-000000000099",
        "X-Role": "Dispatcher",
    }
    body = {
        "customer_id": "00000000-0000-0000-0000-000000000010",
        "required_skills": ["a"],
        "required_parts": [],
        "location": {"lat": 0, "lon": 0},
        "address": "x",
        "priority": "normal",
    }
    r = client.post("/v1/jobs", json=body, headers=headers_a)
    job_id = r.json()["id"]

    r2 = client.get(f"/v1/jobs/{job_id}", headers=headers_b)
    assert r2.status_code == 404  # not 403 — do not leak existence
