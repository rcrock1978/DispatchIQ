# Research: DispatchIQ — AI Dispatch & Route Optimizer

**Date**: 2026-07-03 | **Feature**: 001-dispatch-optimizer
**Purpose**: Resolve the design decisions surfaced during planning. All "NEEDS CLARIFICATION" items from the Technical Context were eliminated by the locked constitution stack; this document captures the integration-pattern and best-practice research that informed the architecture.

## 1. Vehicle Routing Problem (VRP) Solver

**Decision**: Use Google OR-Tools' CP-SAT routing solver via a domain-layer adapter.

**Rationale**:
- Open-source, Apache-2.0 licensed, no per-route API fees (vs. Mapbox Optimization API which charges per request and would not meet 1,000-tech × 10K jobs/day economics)
- Native support for time windows, capacity constraints, multi-vehicle, soft/hard constraint priorities — matches FR-001/FR-002/FR-006 directly
- Deterministic and locally executable, which is required to verify the "within 5% of theoretical optimum" success criterion (SC-007) against reproducible benchmark instances
- Python bindings integrate cleanly with the rest of the Python stack
- Supports search-time limits (10s–120s) to bound p95 latency at the 30s target

**Alternatives considered**:
- **VROOM**: faster for plain CVRP, but weaker on time-window/capacity expression; would need custom constraint layer
- **Mapbox Optimization v1 API**: cloud-based, charges per request; would inflate 10K-jobs/day economics 5–10x and add an external dependency to the SC-007 measurement
- **Custom heuristic (ALNS/genetic)**: more flexibility but unverifiable optimality gap; contradicts the testable SC-007

**Implementation pattern**:
- `application/ports/optimization_solver.py` (abstract)
- `infrastructure/optimization/ortools_adapter.py` (concrete)
- Solver invoked asynchronously via Celery (`optimize_route` task) with timeout + checkpoint to Redis
- Solver emits `RouteOptimized` event → consumed by dispatch notification fan-out

## 2. Authentication & Authorization

**Decision**: JWT (RS256) issued by a DispatchIQ auth service, validated by the FastAPI gateway. RBAC enforced via a permission table (Dispatcher, Manager, TenantAdmin) loaded into the request context.

**Rationale**:
- Stateless validation suits horizontal scaling (NFR-004: multi-replica API)
- RS256 (asymmetric) allows the auth service to rotate keys without redeploying every API replica
- Three-role RBAC matches the FR-008 / NFR-001 clarification
- Tenant claim (`tid`) is signed into the JWT and used by Postgres RLS policies

**Alternatives considered**:
- **Session cookies**: stateful, breaks horizontal scaling
- **OIDC delegation to external IdP (Auth0, Okta)**: deferred to post-MVP per spec scope; auth service is in-scope but external IdP integration is not
- **API keys**: insufficient for end-user dispatcher/technician personas

**Implementation pattern**:
- `presentation/api/v1/auth.py` — login, refresh, logout
- `presentation/middleware/auth.py` — JWT decode, attach `Principal(tenant_id, user_id, role)` to request
- `presentation/deps.py` — `require_role("Manager")` dependency factory
- Postgres RLS policy reads `current_setting('app.tenant_id')` set by `presentation/middleware/tenant_context.py`

## 3. Multi-Tenancy Pattern

**Decision**: Shared schema with PostgreSQL Row-Level Security (RLS). Every tenant-scoped table has a `tenant_id` column; RLS policies scope SELECT/INSERT/UPDATE/DELETE based on `current_setting('app.tenant_id')`.

**Rationale**:
- Mandated by constitution Principle V ("MUST be enforced at the data layer (row-level security, tenant key on every table)")
- Lowest operational cost vs. schema-per-tenant or DB-per-tenant
- Simplest migration path and cross-tenant analytics
- TenantAdmin role retains `BYPASSRLS` for legitimate cross-tenant operations (e.g., support tooling)

**Alternatives considered**:
- **Schema-per-tenant**: noisy migrations, no good fit for cross-tenant benchmarking
- **DB-per-tenant**: highest isolation, highest cost; contradicted by the 1,000-tech/tenant economics
- **Application-layer filtering only**: explicitly rejected by constitution ("No cross-tenant data access by construction")

**Implementation pattern**:
- `Base = declarative_base()` mixin with `tenant_id: UUID` (NOT NULL, indexed)
- Alembic migration emits `ALTER TABLE … ENABLE ROW LEVEL SECURITY` + `CREATE POLICY tenant_isolation ON … USING (tenant_id = current_setting('app.tenant_id')::uuid)`
- Middleware sets `SET app.tenant_id = '<jwt claim>'` on every pooled connection check-out

## 4. Real-Time Re-Planning Architecture

**Decision**: Event-driven via RabbitMQ. Domain events (`JobCancelled`, `UrgentJobReceived`, `TechnicianDelayed`, `TechniumLocationUpdate`) are published to a topic exchange; a Celery worker subscribes and triggers the OR-Tools solver scoped to the affected technician(s).

**Rationale**:
- Decouples the synchronous request path from the (potentially multi-second) optimization
- RabbitMQ topic exchange allows filtered subscriptions (e.g., `dispatch.replan.urgent.*`)
- Celery's task retry/backoff semantics handle transient Mapbox failures (IR-002 fallback)
- The 2-minute revert window (clarification Q3) is implemented as a soft TTL: the re-plan is committed to the DB but flagged `pending_revert` for 120s; a follow-up event or dispatcher action either confirms or rolls it back

**Alternatives considered**:
- **In-process re-planning (blocking call)**: would fail p95 latency and p99 availability under load
- **Kafka**: heavier operational footprint; RabbitMQ is the constitution's mandated messaging choice

**Implementation pattern**:
- `domain/job_management/events.py` — pure dataclass events (no transport)
- `infrastructure/messaging/publisher.py` — Celery task that publishes; subscribers are also Celery tasks
- `application/use_cases/trigger_replan.py` — orchestrates solve → emit `RouteOptimized` → set `pending_revert` flag → schedule confirmation Celery task at +120s

## 5. Mapbox Integration & Caching

**Decision**: Anti-corruption layer wraps Mapbox Directions, Matrix, and Geocoding APIs. Responses cached in Redis with TTLs tuned per endpoint (Matrix: 5 min; Directions: 60 s; Geocoding: 30 days).

**Rationale**:
- IR-002 mandates graceful degradation — the anti-corruption layer exposes a `MapboxClient` port that falls back to last-cached data on rate-limit/timeout
- Aggressive caching dramatically reduces per-tenant Mapbox spend at the 1,000-tech scale (the chosen tier in spec clarification)
- TTLs reflect the freshness-vs-cost tradeoff: Matrix traffic conditions age fast, geocoded addresses are stable

**Alternatives considered**:
- **Direct Mapbox calls in use cases**: couples business logic to a vendor SDK, breaks constitution Principle II
- **Storing full Mapbox responses in Postgres**: wasteful; Redis TTL semantics are the right tool

**Implementation pattern**:
- `application/ports/mapbox_client.py` — abstract; methods: `get_directions`, `get_matrix`, `geocode`
- `infrastructure/mapbox/client.py` — httpx + tenacity retry; on failure returns last-cached response with `MapboxResponse(freshness=…stale…)`
- `infrastructure/mapbox/cache.py` — Redis-backed decorator; keys include `tenant_id` (no cross-tenant cache leakage)
- Dispatcher UI middleware reads `freshness` to display the "stale map data" banner per clarification Q4

## 6. Notification Channels (SMS + Email)

**Decision**: Twilio for SMS, SendGrid for email. Anti-corruption layer abstracts both behind a `NotificationGateway` port with method `send_eta_update(customer_id, job_id, new_eta, channel)`.

**Rationale**:
- Spec clarification Q1 commits to SMS + Email for MVP; in-app deferred
- Twilio/SendGrid have HIPAA-grade deliverability, GDPR-compliant data handling, and per-tenant API keys
- RabbitMQ-driven fan-out from `RouteOptimized`/`ETARecalculated` events allows retry on transient provider failures

**Alternatives considered**:
- **Amazon SNS/SES**: viable but lock-in to AWS; Twilio/SendGrid are provider-agnostic
- **Direct SMTP/Telephony**: no — must use vetted transactional providers for deliverability + compliance
- **In-app push**: out of scope for MVP per clarification Q1

**Implementation pattern**:
- `application/ports/notification_gateway.py`
- `infrastructure/notifications/twilio_sms.py`
- `infrastructure/notifications/sendgrid_email.py`
- `workers/notification_worker.py` consumes `CustomerNotificationRequested` events
- PII (phone/email) is read from the encrypted store, never logged in plaintext (NFR-003)

## 7. AI / Optimization Telemetry

**Decision**: Use OpenTelemetry SDK with a custom `dispatch.optimization` span around the OR-Tools solve. Span attributes: `tenant_id`, `fleet_size`, `job_count`, `solve_duration_ms`, `optimality_gap_pct`, `solver_status`.

**Rationale**:
- Constitution Principle IV requires distributed tracing across "gateway → services → data → AI calls"; the solve is the most expensive AI call
- The span attribute `optimality_gap_pct` directly feeds the SC-007 monthly metric
- RED/USE pattern works here: rate (solves/min), errors (solver failures), duration (p50/p95/p99)

**Alternatives considered**:
- **Custom Prometheus metrics only**: insufficient for the "AI calls" trace requirement
- **No telemetry on solver**: would make SC-007 unverifiable

**Implementation pattern**:
- `infrastructure/observability/tracing.py` — OTel TracerProvider setup
- `application/services/optimization_orchestrator.py` — wraps `with tracer.start_as_current_span("dispatch.optimization", attributes={…})`
- `infrastructure/observability/monthly_metrics_job.py` — Celery beat task aggregating span attributes into the published metric

## 8. Testing Strategy

**Decision**: 4-tier test pyramid per constitution Principle III.

1. **Unit (pytest)**: Domain entities, value objects, use cases with in-memory fakes for ports. No I/O. Target ≥ 90% coverage.
2. **Integration (pytest + testcontainers)**: Real Postgres+pgvector, Redis, RabbitMQ in containers. RLS policies exercised end-to-end. Tenant-isolation test suite. Target ≥ 80% coverage on infra adapters.
3. **Contract (Schemathesis / openapi-spec-validator)**: OpenAPI conformance, response schema validation, breaking-change detection.
4. **E2E (Playwright)**: Dispatcher login → optimize → view stale-banner → override; technician mobile view. Smoke tests in CI.
5. **AI Eval (pytest + custom graders)**: NL intake agent — relevance, faithfulness, refusal-on-prompt-injection, PII leakage.

**Rationale**:
- Constitution mandates test-first with 80% coverage on new code and tenant-isolation tests
- Integration tests against real Postgres are required to verify RLS policies; mocks would defeat the purpose
- Contract tests catch breaking changes during refactors without coupling to implementation

**Alternatives considered**:
- **Mocking the DB layer**: explicitly rejected for tenant-isolation tests
- **Manual QA only**: contradicts constitution Principle III

## Summary of Resolved Decisions

| Unknown | Resolution | Source |
|---|---|---|
| Optimization solver | OR-Tools CP-SAT | §1 |
| AuthN/Z | JWT RS256 + RBAC (3 roles) | §2 + spec clarification Q2 |
| Multi-tenancy | Postgres RLS | §3 + constitution V |
| Re-plan architecture | RabbitMQ + Celery + 120s revert window | §4 + spec clarification Q3 |
| Mapbox integration | Anti-corruption + Redis cache + last-cached fallback | §5 + spec clarification Q4 |
| Notifications | Twilio SMS + SendGrid Email | §6 + spec clarification Q1 |
| AI telemetry | OTel custom span with optimality_gap_pct | §7 + SC-007 |
| Testing strategy | 4-tier pyramid with real Postgres for RLS | §8 + constitution III |

No NEEDS CLARIFICATION items remain. Ready for Phase 1 design.
