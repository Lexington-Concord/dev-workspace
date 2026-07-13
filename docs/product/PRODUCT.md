# Product: The Municipal AI Appliance

**One box, many cartridges.** We are not shipping five products — we ship one
on-prem municipal AI appliance and a set of pluggable modules ("cartridges").
The brutal part of govtech — getting through procurement and IT review once —
amortizes across the whole suite. Any single cartridge is worth more attached
to the platform than standalone.

The minutes pipeline (this workspace's existing services) is cartridge #1 and
proves the platform: ingestion, GPU inference, LLM chain, human-review portal,
multi-tenant auth, and audit trails all generalize.

## The fit test (4 axes)

A candidate cartridge must score on all four:

1. **Cloud is genuinely blocked** — the data is PII, sealed, or
   public-records-sensitive enough that sending it to a cloud API is a
   procurement/legal non-starter. On-prem becomes the moat, not a limitation.
2. **Precision > speed** — batch, human-in-the-loop, overnight-is-fine.
   Big models on modest hardware; undercut anyone paying per-token.
3. **Same champion** — the clerk / town administrator / municipal IT contact
   who bought minutes. Cross-sell through a door already opened.
4. **Compliance-calendar-driven** — a statute or deadline creates the pull;
   we're not inventing demand.

## Cartridge catalog

| Cartridge | Status | Cloud-blocked | Precision>speed | Same champion | Compliance-driven | Notes |
|---|---|---|---|---|---|---|
| Meeting minutes | **Shipping (pipeline built, models stubbed)** | partial | yes | yes (is the champion) | yes (MA Open Meeting Law, Ch. 30A) | Cartridge #1; proves the platform |
| Records/FOIA redaction | **Next — V1 specced** | **yes — the unredacted doc is the thing protected** | yes | yes | yes (MA Public Records Law, Ch. 66; exemptions Ch. 4 §7 cl. 26) | Strongest adjacency. Sell as *acceleration*, not automation: AI proposes, human confirms, human is accountable. PII-first; statutory-exemption calls stay advisory. See [REDACTION-SPEC.md](REDACTION-SPEC.md) |
| Accessibility remediation | Epic stub | weak (public docs) | yes | yes | **yes — DOJ Title II ADA deadlines land 2026–2027 (verify exact dates before pitching urgency)** | PDF auto-tagging, alt-text, reading order, batch remediation |
| Bylaw/municipal-code copilot | Epic stub | soft (avoids "sent our legal corpus to OpenAI") | yes | yes | partial | Local RAG over town ordinances + MGL, cited answers; read-only, low risk |
| Agenda/packet generation | Epic stub | partial | yes | yes | yes (Ch. 30A 48-hour posting rule) | Mirror image of minutes; shares ingestion; lands us on both ends of the meeting lifecycle |
| Translation | Epic stub — **feature, not cartridge** | **no** (public notices; Google Translate is known-good) | yes | yes | partial (Title VI vital documents + local ordinance; no statewide MA mandate) | Upsell attached to minutes/records/notices: draft translation + bilingual review workflow + municipal termbase. Low-resource languages (Haitian Creole, Khmer) fail *fluently* — quality-estimation gates (round-trip back-translation, COMET-Kiwi-style scoring) route low-confidence segments to a bilingual reviewer. Standalone it loses to Google on the easy 80% |
| Second tier (unfiled) | — | varies | — | — | — | Ch. 30B procurement/contract review; grant discovery + narrative drafting; constituent-correspondence triage (311-style) |

## The through-line

Our differentiator is **the box being on-prem and already paid for, plus
human-in-the-loop where liability is real**. Redaction earns that framing
outright; translation borrows it. Every cartridge that touches a legal
document is "AI proposes, human confirms" — never unattended automation.

## What "cartridge" means technically

A cartridge is a service (or service pair) in this workspace:

- Generated from the templates via `/init-microservice`, registered in
  `services.yaml` — the `enabled` flag *is* the module toggle on an appliance.
- Hosted tenants get the same toggle as a per-tenant entitlement flag.
- Shares the platform substrate: Postgres, RabbitMQ/Redis (TaskIQ), MinIO,
  Kratos/Oathkeeper auth, the portal shell, Prometheus/Grafana.
- UI surfaces mount as sections in `minutes-portal` (the portal is the
  appliance's front door, not a minutes-only app — rename is future debt).

Formal conventions: tracked as a platform ticket (cartridge conventions doc).

## Business context

Strategy pages live in Notion (🏛️ Warren Computing → 🧩 Municipal AI
Appliance — Platform & Cartridges). Standing decisions that bind this doc:

- **Full open source (MIT), the service is the product** (Product Planning,
  Mar 2026). Repo goes public at demo-ready. Red Hat model, not Oracle.
- **Hybrid delivery** — see [DEPLOYMENT-MODEL.md](DEPLOYMENT-MODEL.md).
- Roadmap: [ROADMAP.md](ROADMAP.md). Sprint process: [../sprints/](../sprints/).
