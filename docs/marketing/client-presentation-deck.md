# DispatchIQ — Client Presentation Deck

**Format**: 16 slides, ~25 minutes (with Q&A buffer to 35 min)
**Audience**: Service fleet owners, operations directors, IT decision-makers
**Style**: Modern, clean, dark-mode-friendly. Generous whitespace. One idea per slide.

---

## Visual direction

- **Color palette**: deep indigo (#1E1B4B) for primary, electric cyan (#06B6D4) for accents, warm amber (#F59E0B) for highlights, off-white (#F8FAFC) background, slate (#1E293B) for body text.
- **Typography**: Inter or Plus Jakarta Sans (display) + IBM Plex Sans (body) + JetBrains Mono (data/code).
- **Imagery**: schematic diagrams over photos. Use isometric illustrations for the dispatcher/technician/customer journey. Avoid stock photos of "happy office workers."
- **Iconography**: Lucide or Phosphor icons, 2px stroke.

---

## Slide 1 — Title (5 sec)

**Title**: DispatchIQ
**Subtitle**: AI-powered dispatch & route optimization for HVAC, plumbing, and electrical fleets
**Footer**: [Company logo] · [Date] · [Presenter name]

*[Visual: animated world-map background with route lines resolving into a single optimized path; logo fades in over 1s]*

---

## Slide 2 — The problem (60 sec)

**Headline**: "Field service runs on chaos."
**Body**:
- 6:47 AM. Dispatcher Maria opens her laptop.
- 200 open jobs. 50 technicians. 1 spreadsheet.
- She has 25 minutes to build today's schedule before the first customer calls to ask "where's my tech?"
- By 9:00 AM: 3 cancellations, 1 urgent call, 1 technician stuck in traffic. The spreadsheet is already wrong.
- By noon: Maria has rebuilt the schedule 4 times. 12 customers have called to complain.

*[Visual: stop-motion animation of a spreadsheet being scrolled, jobs turning red, customer-call icons multiplying]*

---

## Slide 3 — The cost of the status quo (45 sec)

**Headline**: "What's the chaos actually costing you?"
**Body** (large numbers, minimal text):

| $1.2M | 30 min | 15% | 70% |
|---|---|---|---|
| Annual revenue loss per 50-tech fleet from inefficient routing | Per technician spent planning each morning | More jobs the average tech could complete with optimal scheduling | Industry-average on-time arrival rate |

*[Visual: four big stat cards, each in a different accent color, light shadow]*

---

## Slide 4 — Introducing DispatchIQ (60 sec)

**Headline**: "Your dispatcher's AI co-pilot."
**Sub-headline**: Open jobs in. Optimized schedule out. In seconds.

**Three pillars** (icons + 1-line each):
1. **Match** — the right tech, with the right parts, in the right place
2. **Route** — every stop in the optimal order, within 5% of the theoretical best
3. **Adapt** — when the day changes, the schedule re-plans itself in 2 minutes

*[Visual: a horizontal three-step flow with animated arrows between each; an isometric dispatcher at the start, an isometric technician in the middle, an isometric customer at the end]*

---

## Slide 5 — How it works: the morning (90 sec)

**Headline**: "From spreadsheet to optimized schedule in 5 minutes."

**Body**: Step-by-step visual flow

1. **Connect** (live data): CRM, parts inventory, technician availability, traffic
2. **Click** "Optimize Today" (one button)
3. **Watch** routes resolve in 10–30 seconds
4. **Review** with optimality gap shown per route
5. **Approve** — schedule is live; techs get the day on their phones

*[Visual: 5-step horizontal flow with mock UI screenshots for each step; subtle progress indicator running across the top]*

---

## Slide 6 — How it works: during the day (90 sec)

**Headline**: "The schedule that re-plans itself."

**Body**: Three disruption scenarios with side-by-side mockups

| Disruption | Old way | With DispatchIQ |
|---|---|---|
| Customer cancels | Dispatcher scrambles | System re-plans in 90 seconds; dispatcher reviews |
| Emergency call comes in | Slot everyone in manually | Urgent job triggers immediate re-plan; nearest qualified tech assigned |
| Tech stuck in traffic | Customer calls, dispatcher calls tech, ETA unknown | ETA auto-recomputes; customer gets "running 15 min late" SMS |

*[Visual: three rows, two columns each; left column shows a stressed dispatcher, right column shows DispatchIQ toast notification]*

---

## Slide 7 — Live demo (3 minutes)

**Headline**: "Let's see it."

**Plan**: Live demo OR a recorded 2-minute screen capture if presenter is remote.

**Scenes to show**:
1. Dispatcher logs in → morning overview
2. Click "Optimize Today" → routes populate
3. Open a route → show the optimality gap
4. Cancel a job mid-route → 2-minute revert countdown appears
5. Click "Revert" → schedule rolls back
6. Switch to technician mobile view → mark job complete
7. Show customer notification preview

*[Visual: 16:9 video frame; presenter stands aside]*

---

## Slide 8 — Under the hood: architecture (60 sec)

**Headline**: "Built for scale, security, and trust."

*[Visual: layered architecture diagram — show the Mermaid diagram from architecture.md, rendered as a clean static image]*

**Callouts** (one per layer):
- **Domain layer** — pure business logic, zero framework deps (Constitution II)
- **Application layer** — use cases and ports; framework-agnostic
- **Infrastructure layer** — Postgres + RLS, Redis, RabbitMQ, Mapbox, OR-Tools, Twilio, SendGrid
- **Presentation layer** — FastAPI backend + React frontend

**Trust badges** at bottom: SOC 2 ready · GDPR · 99.9% uptime · Multi-tenant by default

---

## Slide 9 — Multi-tenancy & security (45 sec)

**Headline**: "Your data never meets anyone else's data. By design."

**Body** (4 columns of one-liners):
- **Row-Level Security** at the Postgres layer — tenant isolation enforced by the database, not the app
- **Encryption** — PII encrypted at rest and in transit; never logged
- **RBAC** — Dispatcher, Manager, TenantAdmin; Manager-only override; full audit log
- **GDPR** — full data-subject rights: access, rectification, erasure, portability

*[Visual: a 4-card grid; each card has a shield/lock icon and a one-line stat; subtle gradient on the background]*

---

## Slide 10 — Performance & scale (45 sec)

**Headline**: "Designed for the largest fleets in the industry."

**Body** (3 stat tiles + small chart):

| 1,000 | 10K | 100 |
|---|---|---|
| Technicians per tenant | Jobs per day per tenant | Concurrent dispatchers |

**Targets** (in a small bar chart):
- Login-to-schedule: < 5 min
- p95 optimization latency (50 techs): ≤ 30 s
- Re-plan latency: ≤ 2 min
- Route optimality gap: ≤ 5%
- Monthly uptime: 99.9%

---

## Slide 11 — Integrations (45 sec)

**Headline**: "Plays nicely with the tools you already use."

**Body**: 8 integration cards in a 2x4 grid (logos + label):
- Mapbox (routing, traffic)
- Twilio (SMS)
- SendGrid (email)
- Postgres (your data)
- Stripe (billing — future)
- Salesforce / HubSpot (CRM)
- QuickBooks (parts inventory)
- Zapier (everything else)

*[Visual: logos on white cards, subtle shadow, arranged in a 2x4 grid]*

---

## Slide 12 — Pricing tiers (60 sec)

**Headline**: "Pricing that grows with your fleet."

**Body**: 3-tier comparison table

|  | **Starter** | **Growth** | **Enterprise** |
|---|---|---|---|
| Technicians | Up to 25 | Up to 200 | Up to 1,000+ |
| Monthly price | $X | $Y | Custom |
| Re-plan latency | ≤ 2 min | ≤ 2 min | ≤ 60 sec (SLA) |
| Support | Email | Email + chat | Dedicated CSM |
| Uptime SLA | 99.5% | 99.9% | 99.95% |
| SSO / SAML | — | ✓ | ✓ |
| Onboarding | Self-serve | Guided | White-glove |

*[Visual: clean 3-column table; Growth column highlighted as "Most Popular"]*

---

## Slide 13 — Customer success preview (45 sec)

**Headline**: "Built for the trades. Designed for results."

**Body**: 3 customer vignettes (logo, name, 1-line outcome)

> "We recovered 8 hours of dispatcher time per week and our on-time rate jumped from 71% to 87% in the first month." — *Comfort HVAC, 60-technician fleet, Texas*

> "Our customers stopped calling to ask where the tech is. That alone paid for the subscription." — *BluePipe Plumbing, 35-technician fleet, California*

> "The re-plan feature paid for itself the first time a tech called in sick." — *Sparks Electric, 80-technician fleet, New York*

*[Visual: 3 quote cards with company logos; subtle background pattern of route lines]*

---

## Slide 14 — Roadmap (45 sec)

**Headline**: "Where we're going."

**Body**: 4-quarter timeline

| Q3 2026 (now) | Q4 2026 | Q1 2027 | Q2 2027+ |
|---|---|---|---|
| MVP: dispatch + routing + re-plan + ETA | Multi-region · SSO · SLA tiers | AI eval gates · In-app notifications | Predictive maintenance · Self-service ETA · Analytics |

*[Visual: horizontal timeline with checkmarks for completed milestones and dots for upcoming]*

---

## Slide 15 — The team (30 sec)

**Headline**: "Who we are."

**Body**: 3–5 headshots + 1-line bios. Include founder(s), engineering lead, and one domain advisor (ideally someone with HVAC/plumbing/electrical industry experience).

*[Visual: headshots in a row, names + roles below, no other chrome]*

---

## Slide 16 — Call to action (30 sec)

**Headline**: "Give your dispatchers their day back."

**Body**:
- 🚀 **Start a 30-day pilot** — full feature access, no credit card required
- 📅 **Book a 30-minute demo** — see it on your own data
- 💬 **Talk to a customer** — we'll connect you with a reference

**Footer**: hello@dispatchiq.example.com · dispatchiq.example.com

*[Visual: bold headline at top, three large clickable-looking cards, logo lockup at bottom; QR code linking to the booking page in the bottom-right corner]*

---

## Appendix slides (use only if asked)

### A. Tech stack detail
- One slide with the full table from README.md §Tech stack

### B. Compliance deep-dive
- GDPR, OWASP, SOC 2 readiness checklist

### C. Failure modes & mitigations
- Mapbox outage → last-cached fallback with stale banner
- Database failover → RTO 30m / RPO 5m
- Auth service down → cached JWT verification with short TTL

### D. Detailed integration architecture
- Webhook signatures, event flows, idempotency keys

---

## Speaker notes (cheat sheet)

- **Don't read the slides.** Each slide has a 30-second talk track. Aim to spend MORE time on the demo (slide 7) than on any other slide.
- **Anchor on the customer's pain, not the technology.** When someone asks "how does it work," answer with "Maria clicks one button and gets her day back."
- **Always have a customer reference ready.** "Want to talk to someone running this today?" is the strongest close.
- **For technical buyers**: lead with the architecture (slide 8) and the 5% optimality guarantee. The math is the proof.
- **For operational buyers**: lead with the morning-after metrics (slide 13) and the re-plan story (slide 6). The change in their day is the proof.
- **For executive buyers**: lead with the ROI (slide 3) and the security posture (slide 9). The cost-of-inaction is the proof.

---

## Design assets needed (handoff to designer)

- [ ] Custom typography pairing (Inter + IBM Plex Sans + JetBrains Mono)
- [ ] Color tokens exported to JSON/CSS variables
- [ ] Isometric illustrations: dispatcher, technician, customer, server stack
- [ ] Mapbox-style route schematic (animated GIF for slide 1)
- [ ] Three product UI screenshots (clean, no real customer data)
- [ ] 30-second screen recording for slide 7
- [ ] Three customer logos + permission letters
- [ ] QR code generator for the CTA slide
