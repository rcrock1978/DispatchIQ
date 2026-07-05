<!--
  Sync Impact Report — v0.0.0 → v1.0.0

  Version change: 0.0.0 (template) → 1.0.0 (initial ratified constitution)

  Modified principles:
    - [PLACEHOLDER] → I. Spec-Driven Development
    - [PLACEHOLDER] → II. Clean Architecture with Domain-Driven Design
    - [PLACEHOLDER] → III. Test-First with Evaluation Gates
    - [PLACEHOLDER] → IV. Observability by Design
    - [PLACEHOLDER] → V. Security & Tenant Isolation

  Added sections:
    - Technology Stack
    - Development Workflow

  Removed sections: none

  Templates requiring updates:
    - .specify/templates/plan-template.md — ✅ already references constitution check gate
    - .specify/templates/spec-template.md — ✅ already includes security/testing sections
    - .specify/templates/tasks-template.md — ✅ already phases test tasks

  Follow-up TODOs:
    - RATIFICATION_DATE: set to 2026-07-01 (assumed from today). Change if an earlier date applies.
-->

# DispatchIQ Constitution

## Core Principles

### I. Spec-Driven Development (NON-NEGOTIABLE)

Every feature MUST begin with a spec in `specs/###-name/spec.md`. The spec is the single source of truth — code, tests, contracts, and documentation are derived from and validated against it. No spec, no implementation.

The SDD cycle MUST be followed in order: specify → plan → tasks → implement → converge. Skipping steps is not permitted.

### II. Clean Architecture with Domain-Driven Design

Dependency rules MUST point inward: Domain has zero framework dependencies; Application depends only on Domain; Infrastructure and Presentation implement ports defined in Application.

Bounded contexts (Job Management, Scheduling & Routing, Dispatch, Tracking, Analytics) define service/module boundaries. Anti-Corruption Layers MUST isolate the domain from external SDKs and services.

### III. Test-First with Evaluation Gates

Tests MUST be written before implementation and MUST fail initially (red-green-refactor). Every change MUST pass:
- Unit/integration tests with minimum 80% coverage on new code
- AI evaluation thresholds (relevance, faithfulness, task success) where applicable
- Tenant isolation tests

### IV. Observability by Design

Every service MUST emit structured JSON logs with correlation/trace IDs, tenant ID, and user ID. Logs MUST be written to daily-rotated files (`logs/dispatchiq-YYYY-MM-DD.json`). Metrics MUST follow RED/USE patterns. Distributed tracing MUST span gateway → services → data → AI calls.

### V. Security & Tenant Isolation

Multi-tenancy MUST be enforced at the data layer (row-level security, tenant key on every table). No cross-tenant data access by construction. OWASP API Top 10 controls, prompt-injection defense, and output safety guardrails MUST be in place. Secrets MUST never appear in code or images.

## Technology Stack

| Layer | Requirement |
|-------|------------|
| Language / runtime | Python 3.12 |
| Web / API | FastAPI + Pydantic v2 |
| Persistence | PostgreSQL + pgvector via SQLAlchemy 2.0 + Alembic |
| Frontend | React (Vite) |
| Caching | Redis |
| Messaging | RabbitMQ / Celery |
| Containers | Docker + Kubernetes |
| AI orchestration | LangChain, LlamaIndex, or custom |
| Observability | OpenTelemetry, structlog, Grafana |

All services MUST use the same Python runtime. Cross-language boundaries are not permitted unless explicitly approved by constitution amendment.

## Development Workflow

1. **Specify** — create/update feature spec via `/speckit.specify`
2. **Plan** — generate architecture, research, data-model, contracts via `/speckit.plan`
3. **Tasks** — break plan into executable tasks via `/speckit.tasks`
4. **Implement** — execute tasks spec-first via `/speckit.implement`
5. **Converge** — check remaining work against spec via `/speckit.converge`

All commits MUST reference task IDs from `tasks.md`. Every PR MUST pass CI gates (tests, AI evals, security scans) before merge.

## Governance

This Constitution supersedes all other practices and ad hoc decisions. Amendments require:
1. Documented rationale in the change proposal
2. Approval by the project owner
3. Version bump per semantic versioning rules below

**Versioning policy**:
- MAJOR: backward-incompatible principle removals or redefinitions
- MINOR: new principles or materially expanded guidance
- PATCH: clarifications, wording fixes, non-semantic refinements

Compliance MUST be verified during code review and through CI gates. Complexity additions MUST be justified with simpler alternatives considered and rejected. Use `AGENTS.md` for runtime development guidance outside this constitution.

**Version**: 1.0.0 | **Ratified**: 2026-07-01 | **Last Amended**: 2026-07-01
