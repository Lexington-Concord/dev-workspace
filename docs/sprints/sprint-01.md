# Sprint 01 — Redaction Assistant V1: prove the irreversible-apply safety loop

**Dates:** 2026-07-13 → (open; set when dispatched)
**Theme:** First non-minutes cartridge. Native-PDF redaction with verified
burn-in, built verify-gate-first per [../product/REDACTION-SPEC.md](../product/REDACTION-SPEC.md).

## Goal

At sprint end: a PDF can be uploaded to a scaffolded `redact-api` service,
Tier 1+2 candidate spans proposed, every span dispositioned, redactions
burned in irreversibly, and the export blocked unless the re-OCR verify gate
proves zero redacted strings are recoverable — with an audit manifest.
Platform-side, the cartridge conventions are written so the next cartridge
has a paved road.

## Committed tickets

| Ticket | Title | Status |
|---|---|---|
| dev-workspace#20 | Scaffold redact-api service via /init-microservice | open |
| dev-workspace#21 | Cartridge conventions doc | open |
| redact-api#1 | Verify gate: post-apply recoverability check (build FIRST) | open |
| redact-api#2 | Ingest: native PDF → page-model | open |
| redact-api#3 | Data model + Alembic | open |
| redact-api#4 | Tier 1 detectors (regex + validators) | open |
| redact-api#5 | Tier 2 detectors (Presidio + spaCy) | open |
| redact-api#6 | Apply: irreversible burn-in + metadata strip | open |
| redact-api#7 | Job API surface | open |
| redact-api#8 | Async processing (TaskIQ wiring) | open |
| redact-api#9 | Audit log + export manifest | open |

**Stretch:** minutes-portal#4 (redaction review UI).

**Dependency order:** dev-workspace#20 unblocks everything in redact-api;
redact-api#1 (verify gate) before #6 (apply); #3 (data model) before #7/#8/#9.

## Carryover in

None — first sprint.

## Done / Demo

_Fill at sprint end._

## Retro / Decisions

_Fill at sprint end. Architectural decisions → Notion 🗄️ Architecture
Decisions._

## Carryover out

_Fill at sprint end._

## Next-sprint candidates

- minutes-portal#4 if not reached (review UI).
- redact-api#10 (red-team suite) — should land before any real document.
- dev-workspace#22 (release/update channel definition).
- Redaction V2 breakdown (OCR + confidence gating).
- Minutes model de-stubbing (real Whisper/diarization deploy) if hardware
  time allows.

## Related epics (not sprint work)

dev-workspace#15 (redaction), #16 (translation), #17 (accessibility),
#18 (bylaw copilot), #19 (agenda/packet).
