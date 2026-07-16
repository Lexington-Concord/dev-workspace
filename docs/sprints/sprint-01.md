# Sprint 01 — Redaction Assistant V1: prove the irreversible-apply safety loop

**Dates:** 2026-07-12 → 2026-07-15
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
| dev-workspace#20 | Scaffold redact-api service via /init-microservice | done |
| dev-workspace#21 | Cartridge conventions doc | done |
| redact-api#1 | Verify gate: post-apply recoverability check (build FIRST) | done |
| redact-api#2 | Ingest: native PDF → page-model | done |
| redact-api#3 | Data model + Alembic | done |
| redact-api#4 | Tier 1 detectors (regex + validators) | done |
| redact-api#5 | Tier 2 detectors (Presidio + spaCy) | done |
| redact-api#6 | Apply: irreversible burn-in + metadata strip | done |
| redact-api#7 | Job API surface | done |
| redact-api#8 | Async processing (TaskIQ wiring) | done |
| redact-api#9 | Audit log + export manifest | done |

**Stretch:** minutes-portal#4 (redaction review UI).

**Dependency order:** dev-workspace#20 unblocks everything in redact-api;
redact-api#1 (verify gate) before #6 (apply); #3 (data model) before #7/#8/#9.

## Carryover in

None — first sprint.

## Done / Demo

All 11 committed tickets merged (2026-07-13 → 2026-07-15). The full
irreversible-apply safety loop exists end-to-end on `redact-api` main:
upload → sync structural validation (422 on bad PDFs) → async ingest
(page-model + MinIO rasters) → Tier 1 regex/validator + Tier 2
Presidio/spaCy detection → human disposition (re-disposition audited,
frozen at apply) → admin-gated apply with structurally-unskippable verify
gate (text-layer + re-OCR + metadata checks, digest-only findings) →
hash-chained audit trail → export 409-gated on chain verification, bundle
= redacted.pdf + manifest.json.

**Demo:** dev cluster runs the full stack (`devspace deploy`); redact-api
answers `/health`; job API live on :8002. Stretch ticket minutes-portal#4
(review UI) not reached — API-only demo via curl/OpenAPI docs.

Platform milestones alongside: repos public with real branch protection +
CI merge gates; ship-it commands in both repos; deploy-pipeline bug found
by live-cluster smoke and fixed (dev-workspace#27/#28).

## Retro / Decisions

**What worked:** pre-flight hardening (every ticket carried operator
resolutions; most plans passed review in ≤2 cycles); delegated plan reviews
caught real defects (stale-grounding fabrications ×2, model/DDL drift,
duplicate-Span redelivery risk, EXPORTED identity gap); the safety
invariant held — verify gate landed with zero weakening and apply calls it
structurally.

**What hurt:** cw daemon phantom-reaps (sessions killed after clean
completion — upstream claude-workspace#1149/#1172) inflated attempt
counters and forced ~10 manual requeue/reset interventions; ruff-format
env-vs-CI drift (redact-api#12) bit three PRs; the auto-mode classifier
correctly blocks headless auto-merge, so every ship needed one operator
command (documented limitation).

**Decisions made (→ Notion Architecture Decisions candidates):**
CI-trusted merge gates on public repos, humans review functionality on the
dev cluster; admin-gated apply/export (liability boundary); export
409-gated on audit-chain verification; hash-only PII everywhere outside
pre-apply Span rows; pinned 6-key audit hash payload with shared
write/verify helper; detection tier taxonomy + shared category vocabulary.

## Carryover out

- minutes-portal#4 (review UI) — not started; next-sprint candidate.
- redact-api#10 (red-team suite) — must land before any real document.
- redact-api#12 (ruff env/CI pin gap) — bit 3 PRs this sprint; prioritize.
- redact-api#19 (taskiq internal logger PII leak) — safety-adjacent.
- redact-api#22–#28 (7 deferred review findings from #9).
- dev-workspace#28 (derive deploy list from services.yaml).
- Dev-cluster demo/feedback session with operator (smoke passed; product
  walkthrough pending).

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
