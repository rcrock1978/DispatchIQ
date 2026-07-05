"""T032: Unit test for parts availability check."""
import pytest

from dispatchiq.infrastructure.persistence.in_memory import StaticPartsClient

from tests.conftest import TENANT_A


@pytest.mark.asyncio
async def test_available_parts_filters_by_sku():
    client = StaticPartsClient(available={"CAP-45MF", "WIRE-12AWG"})
    result = await client.available_parts(TENANT_A, ["CAP-45MF", "MISSING-SKU"])
    assert result == {"CAP-45MF"}


@pytest.mark.asyncio
async def test_available_parts_empty_request():
    client = StaticPartsClient(available={"X"})
    result = await client.available_parts(TENANT_A, [])
    assert result == set()


@pytest.mark.asyncio
async def test_available_parts_all_present():
    client = StaticPartsClient(available={"A", "B", "C"})
    result = await client.available_parts(TENANT_A, ["A", "B"])
    assert result == {"A", "B"}
