# Roadmap

Working doc — rolled forward as epics land. Ticket links are the source of
truth for status; this file is the narrative order.

## Now

**Minutes (cartridge #1) — finish the pipeline.** Existing phase plan
(Notion 📋 Product Roadmap, Phases 0–7) continues: real Whisper/diarization
model deployment (currently stubbed), clerk review workflow, citations.
Tracked by existing issues in minutes-api/worker/portal; not re-filed here.

**Redaction Assistant V1 (cartridge #2).** Native-PDF-only slice that proves
the irreversible-apply safety loop. Spec: [REDACTION-SPEC.md](REDACTION-SPEC.md).
Epic + tickets: see [../sprints/sprint-01.md](../sprints/sprint-01.md).

**Platform hardening for the appliance story.** Cartridge conventions,
release/update channel definition. Filed as `platform` tickets in
dev-workspace.

## Next

- Redaction V2 (OCR + confidence gating), V3 (Tier-3 LLM resolver), V4
  (email recursion, batch).
- Translation as an attached feature on minutes/notices (termbase + QE gates).
- Portal shell generalization (portal as appliance front door).

## Later (epic stubs, filed but not broken down)

- Accessibility remediation (DOJ Title II deadlines 2026–27 — re-verify dates
  when picking up).
- Bylaw/municipal-code copilot (local RAG, cited answers).
- Agenda/packet generation (Ch. 30A posting compliance).
- Second tier, unfiled: Ch. 30B procurement review, grant drafting,
  constituent triage.

## Sequencing rationale

Redaction before the others because it scores hardest on all four fit axes
(see [PRODUCT.md](PRODUCT.md)) and reuses the most platform substrate. Its V1
is also the smallest slice that proves the appliance channel end-to-end:
sensitive input, human review, verified irreversible output, audit trail.
