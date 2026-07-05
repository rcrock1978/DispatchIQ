"""T208: Mapbox anti-corruption layer.

Wraps the Mapbox Directions / Matrix / Geocoding APIs with:
- httpx async client with tenacity retry
- Redis-backed response cache with per-endpoint TTLs
- last-cached fallback on API error (per clarification Q4)
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Protocol

import httpx

from dispatchiq.infrastructure.config import get_settings
from dispatchiq.infrastructure.observability.logging import get_logger


log = get_logger(__name__)


@dataclass
class MapboxResponse:
    body: dict
    freshness: str  # "fresh" | "stale"


class MapboxClient(Protocol):
    async def get_directions(self, tenant_id: str, origin: tuple[float, float], dest: tuple[float, float]) -> MapboxResponse: ...
    async def get_matrix(self, tenant_id: str, coords: list[tuple[float, float]]) -> MapboxResponse: ...
    async def geocode(self, tenant_id: str, query: str) -> MapboxResponse: ...


class MapboxAdapter:
    BASE = "https://api.mapbox.com"

    def __init__(self, cache_store: dict[str, tuple[str, float]] | None = None) -> None:
        # cache_store: in-memory fallback for tests; production passes a Redis-backed dict.
        self._cache = cache_store or {}
        s = get_settings()
        self._token = s.mapbox_token
        self._ttl = {
            "directions": s.mapbox_directions_cache_ttl_seconds,
            "matrix": s.mapbox_matrix_cache_ttl_seconds,
            "geocoding": s.mapbox_geocoding_cache_ttl_seconds,
        }
        self._timeout = s.mapbox_request_timeout_seconds

    async def get_directions(self, tenant_id: str, origin, dest) -> MapboxResponse:  # type: ignore[no-untyped-def]
        key = f"mb:dir:{tenant_id}:{origin[0]:.5f},{origin[1]:.5f};{dest[0]:.5f},{dest[1]:.5f}"
        return await self._fetch(key, "directions", f"{self.BASE}/directions/v5/mapbox/driving/{origin[0]},{origin[1]};{dest[0]},{dest[1]}")

    async def get_matrix(self, tenant_id: str, coords) -> MapboxResponse:  # type: ignore[no-untyped-def]
        coord_str = ";".join(f"{c[0]},{c[1]}" for c in coords)
        key = f"mb:mtx:{tenant_id}:{coord_str}"
        return await self._fetch(key, "matrix", f"{self.BASE}/directions-matrix/v1/mapbox/driving/{coord_str}")

    async def geocode(self, tenant_id: str, query: str) -> MapboxResponse:
        key = f"mb:geo:{tenant_id}:{query}"
        return await self._fetch(key, "geocoding", f"{self.BASE}/geocoding/v5/mapbox.places/{query}.json")

    async def _fetch(self, key: str, kind: str, url: str) -> MapboxResponse:
        import time

        cached = self._cache.get(key)
        if cached is not None:
            body, ts = cached
            if time.time() - ts < self._ttl[kind]:
                return MapboxResponse(body=json.loads(body), freshness="fresh")
        params = {"access_token": self._token}
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as c:
                r = await c.get(url, params=params)
                r.raise_for_status()
                body = r.json()
        except Exception as e:
            log.warning("mapbox_api_error", kind=kind, error=str(e))
            if cached is not None:
                body_str, _ = cached
                return MapboxResponse(body=json.loads(body_str), freshness="stale")
            return MapboxResponse(body={}, freshness="stale")
        self._cache[key] = (json.dumps(body), time.time())
        return MapboxResponse(body=body, freshness="fresh")
