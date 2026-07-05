# Quickstart Validation Guide — DispatchIQ

**Date**: 2026-07-03 | **Feature**: 001-dispatch-optimizer
**Purpose**: End-to-end validation scenarios that prove the feature works against the spec's success criteria. This is a run guide, not an implementation guide — code belongs in `tasks.md` and the implementation phase.

## Prerequisites

- Docker 24+ and docker-compose 2.20+
- Python 3.12 (for ad-hoc CLI checks)
- Node 20+ (for the React dev server)
- `make` (for the convenience targets)
- A Mapbox account (free tier is sufficient for dev)
- A Twilio trial account + a SendGrid sandbox key (notifications can be stubbed if absent)

## Setup

```bash
# 1. Clone and enter the repo
git clone <repo-url> dispatchiq && cd dispatchiq

# 2. Boot the local stack (Postgres+pgvector, Redis, RabbitMQ, backend, frontend, workers)
make up

# 3. Apply database migrations and seed a demo tenant
make migrate
make seed-demo

# 4. Verify the backend is healthy
curl http://localhost:8000/v1/health
# Expected: {"status":"ok","checks":{"db":"ok","redis":"ok","rabbitmq":"ok"}}
```

The seed creates one tenant (`Acme HVAC`) with:
- 1 TenantAdmin, 2 Managers, 5 Dispatchers
- 15 Technicians (with realistic skills and locations)
- 40 jobs (mix of states: 12 Open, 10 Assigned, 8 InProgress, 5 Completed, 3 Cancelled, 2 OnHold)
- 5 service territories

## Validation Scenarios

Each scenario maps to a spec requirement and a measurable success criterion.

### Scenario 1 — Login to optimized schedule in < 5 min (SC-001)

1. Open `http://localhost:5173` and log in as a Dispatcher.
2. Click **Optimize Today** in the header.
3. Verify the dashboard renders all 12 Open jobs assigned to technicians with optimality gaps ≤ 5% (visible per-route in the right panel).
4. Time the end-to-end flow: login click → fully-rendered schedule.

**Expected**: end-to-end < 5 minutes for 12 jobs / 15 technicians. Per-route `optimality_gap_pct` ≤ 5.0 (SC-007).

### Scenario 2 — Route optimality gap (SC-007)

1. With the schedule from Scenario 1, click **Export Route Audit**.
2. Open `routes.csv` and confirm every row's `optimality_gap_pct` ≤ 5.0.
3. Re-run optimization 5 times on the same input; results should be deterministic within ±0.1%.

**Expected**: every route passes the 5% ceiling; results are stable across re-runs.

### Scenario 3 — Skill/parts matching (US-1)

1. As Dispatcher, create a new job requiring skill `hvac_refrigerant_410a` and part `CAP-45MF`.
2. Confirm the parts webhook has populated the cache (parts list visible in DevTools → Network).
3. Click **Optimize**.
4. Verify the job is assigned only to a technician with that skill AND whose home base has part `CAP-45MF` available (per the parts cache).
5. If no qualified technician exists, the UI shows the job in **Unassignable** with the documented gap.

**Expected**: FR-001, FR-002 enforced. Failed match surfaces reason.

### Scenario 4 — Live re-plan with 2-minute revert window (US-3, clarification Q3)

1. Open a committed route (status `committed`) in the dispatcher console.
2. Cancel a mid-route job from the **Job Detail** panel.
3. Watch the route flip to `pending_revert` with a visible countdown ("Revert in 1:58…").
4. Within the window, click **Revert** and confirm the route returns to `draft` and a fresh optimization is queued.
5. Repeat, but let the countdown expire; confirm the route transitions to `committed` and downstream ETAs are recomputed.

**Expected**: dispatch event `route.optimized` published with `status: pending_revert`; revert action publishes `route.reverted`; expiry publishes `route.optimized` with `status: committed`.

### Scenario 5 — Mapbox outage fallback (IR-002, clarification Q4)

1. With an active route, simulate a Mapbox outage: `docker compose stop mapbox-mock` (the mock serves canned responses; stopping it forces the anti-corruption layer into fallback mode).
2. Trigger a re-plan.
3. Confirm the route still renders (using the last-cached response) AND the dispatcher UI displays the "stale map data" banner.
4. Bring the mock back up: `docker compose start mapbox-mock`.
5. Trigger another re-plan; the banner disappears and freshness timestamps are within seconds.

**Expected**: graceful degradation; no errors in `/health`; banner visible during outage only.

### Scenario 6 — Customer ETA notification (US-4, FR-005, clarification Q1)

1. Pick a job with a real customer (phone + email both seeded with consent).
2. As the assigned technician, push a location update via `POST /v1/technicians/{id}/location` that adds a 10-minute delay.
3. Confirm a Twilio SMS and SendGrid email are both delivered to the customer.
4. Confirm only ONE is delivered if the customer has only one channel of consent on file.
5. Confirm NO notification is sent if both consent flags are false.

**Expected**: SMS + Email channels for MVP; consent enforced; events `notification.requested` and `notification.sent` published.

### Scenario 7 — Capacity / overtime guardrails (US-5)

1. As a Dispatcher, attempt to manually assign a 9th job to a technician already at 8 hours.
2. Confirm the UI blocks the action and surfaces a warning.
3. As a Manager, repeat with an explicit override and a reason.
4. Confirm the override is recorded in the audit log (`GET /v1/jobs/{id}/audit`).

**Expected**: FR-006 enforcement; Manager role required for override; audit entry created (FR-009).

### Scenario 8 — RBAC enforcement (clarification Q2, NFR-001)

1. As a Dispatcher, attempt `POST /v1/dispatch/overrides` — confirm `403 Forbidden`.
2. As a Manager, repeat — confirm `201 Created`.
3. As a TenantAdmin, attempt `DELETE /v1/users/{id}` — confirm allowed.
4. As a Manager, repeat — confirm `403 Forbidden`.

**Expected**: three roles enforce least-privilege boundary; violations return 403 with a `correlation_id` in the error body.

### Scenario 9 — Tenant isolation (constitution V)

1. Create a second tenant via the seed script: `make seed-demo TENANT_ID=tenant-b`.
2. Log in as a Dispatcher from `tenant-a`.
3. Attempt to fetch a job ID belonging to `tenant-b` via direct URL.
4. Confirm `404 Not Found` (not 403 — we do not leak existence across tenants).

**Expected**: RLS policy prevents cross-tenant reads; existence not leaked.

### Scenario 10 — GDPR data subject rights (FR-011)

1. As a Dispatcher, locate a customer and click **Request Erasure**.
2. Confirm the customer's PII fields are zeroed within 30 days (or immediately if you run the synchronous path).
3. Confirm job audit history retains the action with no PII content.
4. Confirm a subsequent `GET /v1/customers/{id}` returns the tombstone (existence only).

**Expected**: FR-011 enforced; audit trail preserved.

## Observability Smoke Checks

After running any scenario above:

```bash
# Confirm logs include correlation_id, tenant_id, user_id without PII
docker compose logs backend | grep '"correlation_id"' | head -5

# Confirm OTel traces span the full call chain
open http://localhost:16686  # Jaeger UI; search by correlation_id

# Confirm RPS / error rate / duration metrics
open http://localhost:3000  # Grafana; dashboard "DispatchIQ - RED"
```

## Performance Smoke Checks

```bash
# Locust: 100 concurrent dispatchers, 30 min
make load-test

# Expected: p95 optimize-route latency ≤ 30s; zero 5xx
```

## Done When

- [ ] All 10 scenarios pass
- [ ] Observability checks show structured logs, traces, and RED metrics
- [ ] Load test shows p95 ≤ 30s with no 5xx
- [ ] `make converge` returns zero gaps against the spec

## Reference Links

- Spec: [./spec.md](./spec.md)
- Data model: [./data-model.md](./data-model.md)
- API contract: [./contracts/openapi.yaml](./contracts/openapi.yaml)
- Event schemas: [./contracts/events.yaml](./contracts/events.yaml)
- Webhook contracts: [./contracts/webhooks.yaml](./contracts/webhooks.yaml)
- Plan: [./plan.md](./plan.md)
- Research: [./research.md](./research.md)
