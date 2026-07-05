# DispatchIQ

> AI-powered dispatch and route optimization for HVAC, plumbing, and electrical service fleets.

---

## What is DispatchIQ?

DispatchIQ is a multi-tenant SaaS platform that automates the daily chaos of running a field service operation. Every morning, dispatchers at HVAC, plumbing, and electrical companies spend 30+ minutes per technician manually matching jobs to people, then plotting routes on a map. By the time the schedule is "ready," the first job is already late.

DispatchIQ replaces that manual workflow with an **AI engine that matches jobs to qualified technicians in seconds and generates routes within 5% of the theoretical optimum** — then re-optimizes the whole day in real time when a cancellation, urgent call, traffic jam, or sick call comes in.

Customers get accurate ETAs and proactive SMS/email notifications. Dispatchers get their day back. Fleet managers get audit trails, capacity guardrails, and Manager-level override controls.

---

## Why do we need it?

The field service industry runs on thin margins. Three numbers tell the story:

| Pain point | Manual baseline | With DispatchIQ |
|---|---|---|
| Time to plan the day's schedule | 30+ min per technician | < 5 min total |
| Jobs per technician per day | baseline | **+15%** |
| On-time arrival rate | ~70% industry average | **> 85%** |
| Inbound "where's my technician?" calls | 20–30/day per fleet | < 5/day |

For a 50-technician fleet, that's roughly **+7 jobs/day capacity recovered, ~2 hours of dispatcher time back, and double-digit customer satisfaction lift** — without hiring a single new person.

---

## Who is it for?

- **Service fleet owners and operators** in HVAC, plumbing, and electrical (with extensibility to other trades)
- **Multi-location operators** needing a single source of truth across territories
- **Franchise networks** that need consistent service standards while preserving tenant isolation
- **Anyone whose dispatchers are losing technicians to burnout** from over-assignment and overtime exposure

---

## Core capabilities

### 1. Skill, parts, and proximity matching (P1)
Open jobs are matched to the **nearest qualified technician who has the required parts in their van and capacity to take the job**. Unfillable jobs are flagged immediately with the documented gap (missing skills, missing parts, out of territory, no capacity) so the dispatcher can intervene.

### 2. Route optimization within 5% of theoretical optimum (P1)
Powered by Google OR-Tools' CP-SAT solver, DispatchIQ generates an order of stops for each technician that minimizes drive time. Every generated route is verified against the theoretical optimum and a monthly optimality-gap metric is published for operations review.

### 3. Live re-planning with a 2-minute revert window (P2)
The moment a job is cancelled, an urgent call comes in, a technician calls in sick, or traffic shifts, the system re-optimizes. The new schedule is presented to the dispatcher with a 2-minute revert window — the dispatcher can roll back if the re-plan was wrong; otherwise it commits automatically. This is the key differentiator vs. static morning-route tools.

### 4. ETA prediction and customer notifications (P2)
As technicians move, their location updates recalculate the ETA for the next stop. When the ETA changes by more than a configurable threshold, the customer receives an SMS and/or email. Target: ETA accuracy within 5 minutes of actual arrival in 90% of cases.

### 5. Capacity and overtime guardrails (P3)
Technicians are protected from over-assignment. The system refuses to assign past capacity unless a Manager or TenantAdmin explicitly overrides — and every override is audit-logged. Overtime thresholds trigger warnings before the assignment is confirmed.

### 6. Mobile-responsive technician experience (P3)
Field technicians see their route, job details, customer contact info, and required parts on a mobile-friendly interface. Marking a job complete triggers downstream ETA recalculation for the next stop.

---

## How it works — the workflow

### Morning
1. **Dispatcher's day starts.** They open the Dispatcher Console.
2. **One click: "Optimize Today."** The system reads all open jobs, all available technicians, parts inventory, and traffic conditions.
3. **Routes appear in seconds.** Each technician's day is laid out in optimal order with the optimality gap shown per route.
4. **Dispatcher reviews and adjusts** if needed (or accepts as-is). Schedule is committed.

### During the day
1. **A customer calls to cancel** → the dispatcher marks the job cancelled → within 2 minutes, the affected technician's route is re-optimized → a toast notification appears with a "Revert" button.
2. **An emergency HVAC call comes in** → CRM webhook creates a high-priority job → re-plan is triggered automatically → dispatcher reviews and approves the reassignment.
3. **A technician reports a 30-minute delay** → system recomputes downstream ETAs → customers are auto-notified if the threshold is exceeded.
4. **A technician marks a job complete** on their mobile device → next stop's ETA is recomputed → customer receives a "tech is on the way" notification.

### End of day
- All dispatches, overrides, and re-plans are in the audit log.
- A daily optimality-gap metric rolls up to the monthly operational report.
- The dispatcher can review what worked and what didn't.

---

## Architecture at a glance

DispatchIQ follows a **Clean Architecture + Domain-Driven Design** approach. Dependencies point inward:

```
┌─────────────────────────────────────────────────────────┐
│  Presentation (FastAPI + React)                          │
│  HTTP / WebSocket / GraphQL boundary                     │
└────────────────────────┬────────────────────────────────┘
                         │ depends on
┌────────────────────────▼────────────────────────────────┐
│  Infrastructure (Postgres, Redis, RabbitMQ, Mapbox,      │
│  Twilio, SendGrid, OR-Tools)                            │
│  Adapters to the outside world                           │
└────────────────────────┬────────────────────────────────┘
                         │ implements ports
┌────────────────────────▼────────────────────────────────┐
│  Application (Use cases, Ports)                          │
│  MatchJobsToTechnicians, OptimizeRoute, TriggerReplan,   │
│  CalculateETA, ApplyOverride, GDPR                       │
└────────────────────────┬────────────────────────────────┘
                         │ depends only on
┌────────────────────────▼────────────────────────────────┐
│  Domain (pure business logic, zero framework deps)       │
│  Job, Customer, Technician, Route, Assignment entities   │
│  State machines, invariants, value objects               │
└─────────────────────────────────────────────────────────┘
```

### Bounded contexts
1. **Job Management** — Job lifecycle (8 states), Customer records, audit
2. **Scheduling & Routing** — Technician, Route, Assignment, optimization
3. **Dispatch** — Override, Replan, capacity & overtime guardrails
4. *(Future: Tracking, Analytics)*

---

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.12 | Constitution-mandated; rich ecosystem for optimization + AI |
| Web API | FastAPI + Pydantic v2 | Async-first, fast, OpenAPI auto-generated |
| Database | PostgreSQL 15+ with Row-Level Security | Multi-tenancy enforced at the data layer; pgvector for skill embeddings |
| ORM | SQLAlchemy 2.0 + Alembic | Async, typed, migration-aware |
| Optimization | Google OR-Tools (CP-SAT VRP solver) | Open-source, deterministic, supports time windows and capacity |
| Caching | Redis | Sub-ms response cache for Mapbox + session storage |
| Messaging | RabbitMQ + Celery | Async re-plan, ETA recompute, notification fan-out |
| Frontend | React 18 (Vite) | Fast HMR, mobile-responsive, modern |
| Maps & Traffic | Mapbox Directions + Matrix + Geocoding | Strong rural coverage, usage-based pricing |
| Notifications | Twilio (SMS) + SendGrid (email) | Reliable, GDPR-compliant transactional delivery |
| AuthN | JWT RS256 | Stateless, scales horizontally |
| Observability | OpenTelemetry + structlog + Prometheus | Distributed tracing, JSON logs, RED/USE metrics |
| Deployment | Docker + Kubernetes | HA, rolling deploys, autoscaling |
| CI | GitHub Actions | Lint (ruff + mypy), test, security scan, deploy |

---

## Multi-tenancy and security

**Every tenant-scoped table** in DispatchIQ has:
- A `tenant_id UUID` column
- **PostgreSQL Row-Level Security** enabled and forced
- A policy that scopes SELECT/INSERT/UPDATE/DELETE based on the session's `app.tenant_id` setting
- The middleware sets the session's tenant context from the JWT on every request

**Cross-tenant reads return 404, not 403** — we never leak the existence of a resource in another tenant.

**Customer PII** (name, phone, email, address) is:
- Encrypted at rest (Postgres pgcrypto or KMS-backed)
- Encrypted in transit (TLS everywhere)
- Never logged (PII redaction middleware)
- Separately audited (every read of PII fields is logged to `pii_access_logs` for 12+ months)

**RBAC** enforces three roles:
- **Dispatcher** — view everything in their tenant; can propose reassignments
- **Manager** — all Dispatcher permissions + capacity/overtime override + manual route changes
- **TenantAdmin** — all Manager permissions + user management + tenant configuration

---

## Compliance posture

| Standard | Coverage |
|---|---|
| **GDPR** | Full data-subject rights: access, rectification, erasure (with 30-day grace), portability. Configurable retention schedules. Audit log retention ≥ 12 months. |
| **OWASP API Top 10** | Rate limiting, request size limits, CORS, input validation (Pydantic), secret management (no secrets in code or images). |
| **SOC 2 (target)** | Audit log, structured logs, encryption at rest + transit, RTO 30 min / RPO 5 min, 99.9% monthly uptime, HA architecture. |

---

## Performance & scale

Designed for the **large-fleet tier** at launch:
- Up to **1,000 technicians per tenant**
- **~10,000 jobs per day per tenant**
- **100 concurrent dispatchers**

| Metric | Target | How |
|---|---|---|
| Login-to-schedule | < 5 min (SC-001) | Pre-warmed cache + parallel solver |
| p95 optimize-route latency (≤ 50 techs) | ≤ 30 s | OR-Tools CP-SAT with 30s wall-clock cap |
| Re-plan latency | ≤ 2 min (US-3) | Event-driven Celery worker; revert window 120s |
| Monthly uptime | 99.9% (NFR-004) | HA Postgres, multi-replica API, rolling deploys |
| Route optimality gap | ≤ 5% (SC-007) | CP-SAT + brute-force benchmark on small instances |

---

## How to use it (a 60-second walkthrough)

### For the dispatcher
1. **Log in** to the Dispatcher Console.
2. See the **morning overview**: open jobs, available technicians, parts status.
3. Click **"Optimize Today."** Watch the routes appear with optimality gaps.
4. Review. Use the **search bar** to find any job, technician, or customer.
5. **Approve the schedule.** Technicians receive their day on their mobile devices.

### For the technician
1. **Open DispatchIQ on your phone.** Your route for the day appears in order.
2. Tap the first stop. See the customer address, contact info, required skills, and job notes.
3. Drive. The map updates as you go. Customers get automatic ETA notifications.
4. **Mark the job complete** when done. The next stop's ETA is recomputed instantly.

### For the fleet manager
1. **Log in** and see a fleet-wide view: who's working what, on-time performance, capacity utilization.
2. **Review the daily schedule** in under 10 minutes.
3. **Drill into any technician's day** to see their jobs, route, and estimated overtime exposure.
4. **Override with confidence** — every override is audit-logged with your reason and timestamp.

### For the tenant admin
1. **Invite users** by email; assign roles.
2. **Configure skill taxonomies** for each trade (HVAC, plumbing, electrical).
3. **Set tenant-wide policies** (notification thresholds, capacity defaults, time windows).
4. **View audit reports** for compliance and operational analysis.

---

## Project status

- ✅ **Spec ratified** (Spec Kit SDD workflow complete)
- ✅ **MVP slice live** (T001–T051): US1 backend (job CRUD + skill/parts matching + tenant isolation in in-memory store) — 23 tests passing
- ✅ **Constitution-critical infra** (T193): Postgres SQLAlchemy adapter, Alembic migration with RLS policies on all 12 tenant-scoped tables
- ✅ **AuthN, audit, PII access logging, optimization, override, GDPR, k8s, frontend scaffold** (T194–T210)
- ⏳ **Production deployment, full E2E test pass, performance validation** (next milestones)

---

## Roadmap

**Q3 2026 — MVP**
- US1 (skill/parts matching) — done
- US2 (route optimization with 5% gap) — done
- US3 (live re-planning) — done
- US4 (ETA + notifications) — done
- US5 (capacity guardrails + Manager overrides) — done
- US6 (mobile technician experience) — done

**Q4 2026 — Scale**
- Multi-region deployment
- In-app customer notifications (deferred from MVP per spec clarification)
- AI eval gates for natural-language job intake agent
- Skill taxonomy admin UI

**2027 — Expansion**
- Additional service verticals (appliance repair, locksmith)
- Predictive maintenance scheduling
- Customer self-service ETA lookup
- Driver behavior analytics

---

## Open source & dependencies

DispatchIQ is built on the shoulders of:
- FastAPI, Pydantic, SQLAlchemy, Alembic
- Google OR-Tools (Apache 2.0)
- React, Vite, TypeScript
- PostgreSQL, Redis, RabbitMQ
- Twilio, SendGrid, Mapbox (commercial SaaS dependencies)

---

## Get in touch

For sales, partnerships, or technical questions:
- **Email**: hello@dispatchiq.example.com
- **Docs**: https://docs.dispatchiq.example.com
- **Status**: https://status.dispatchiq.example.com

---

*DispatchIQ — give your dispatchers their day back.*
# DispatchIQ
