# Redaction Assistant — Specification

Cartridge #2. On-prem redaction assistant for public-records (FOIA) response:
PII-first, human-accountable, format-robust. Positioning: **acceleration, not
automation** — a 98%-good unattended redactor that leaks one SSN on page 40 is
actionable against the town, so the human review loop is the product, not a
compromise.

## The invariant

**Detection is advisory. Application is verified. A human owns every
disposition.** The liability lives at the moment ink hits the page, so that
boundary gets the most engineering — not the ML.

Scope discipline: PII categories get asserted; statutory exemptions
(MA Ch. 4 §7 cl. 26, ~20 of them) are legal judgments — only ever *suggested*
at low confidence and routed to counsel. The system never asserts a legal
exemption.

## Pipeline — five decoupled phases

Never let these collapse into one call.

### 1. Ingest & normalize

Goal: any input → canonical page-model = `{ per-page raster image, text layer
with word-level bboxes }`.

- 1.1 Native PDF → PyMuPDF/pdfplumber for text + word bboxes.
- 1.2 Scanned/image PDF → OCR (Tesseract for V1; evaluate stronger engines
  later) → text + bboxes + per-word confidence.
- 1.3 DOCX/XLSX → render to PDF first, then treat as 1.1. Don't redact in the
  source format — you'll miss tracked changes/comments.
- 1.4 Email (EML/MSG) → split into messages, flatten quoted history, recurse
  into attachments through 1.1–1.3.

Design against: **an OCR miss is a silent un-redacted leak.** Gate on OCR
confidence — any region below threshold is force-flagged for mandatory human
view, never auto-passed.

### 2. Detect (candidate spans)

Output: `Span{page, bboxes[], text, category, source_tier, confidence}`.
Proposes only; decides nothing.

- 2.1 **Tier 1 — deterministic**: regex + validators for SSN, phone, email,
  account/plate numbers, DOB. Highest precision, runs first.
- 2.2 **Tier 2 — statistical NER**: Presidio + spaCy/transformer models for
  names, orgs, locations, unstructured PII. (Fresh build on OSS components.)
- 2.3 **Tier 3 — LLM resolver** (local Ollama): the municipal-specific
  judgment Tier 1/2 can't make — public official acting officially (keep)
  vs. private citizen (redact).

### 3. Review (human-in-the-loop) — the accountability layer

- 3.1 Page image with candidate spans overlaid; reviewer approves / rejects /
  edits bbox / adds manual spans.
- 3.2 **Every candidate must be dispositioned — no silent pass.**
  Low-OCR-confidence regions and all Tier-3 calls are mandatory-view.
- 3.3 Capture a reason per applied redaction → feeds the response
  justification log.

This is the product. Value = review speed.

### 4. Apply (irreversible burn-in) — the liability boundary

- 4.1 Rasterize page → draw opaque boxes onto the image → rebuild the PDF
  from redacted images. No original text layer survives (kills the classic
  copy-paste-under-the-black-box failure).
- 4.2 Strip metadata: author, comments, tracked changes, XMP, EXIF, embedded
  thumbnails.
- 4.3 **Verify gate (non-negotiable):** extract text + re-OCR the output,
  assert zero redacted strings are recoverable. Fail → block export. This
  automated post-check is the single most important piece of code in the
  system.

### 5. Audit & export

Redacted PDF + append-only hashed redaction log
`{span, category, reason, reviewer, timestamp}` + manifest. Doubles as the
records-response cover ("reviewer X approved at time Y").

## Data model

`Document → Page → Span(candidate) → Disposition`, plus `RedactionJob`,
`AuditEntry`.

## API surface (FastAPI)

`POST /jobs` → `GET /jobs/{id}` (spans) → `POST /jobs/{id}/dispositions` →
`POST /jobs/{id}/apply` (burn + verify) → `GET /jobs/{id}/export`.

## Deployment

Appliance-only channel (see [DEPLOYMENT-MODEL.md](DEPLOYMENT-MODEL.md)).
Services: `redact-api` (FastAPI + TaskIQ tasks following minutes-worker
middleware patterns), OCR, LLM via the box's existing Ollama, Postgres,
MinIO. OCR is happy on big-RAM CPU.

## Build order — deliberately backwards from the danger

- **V1**: native-PDF only → Tier 1+2 detect → minimal review UI → burn-in +
  verify gate → export. Prove the irreversible-apply loop while inputs are
  trivial.
- **V2**: OCR + confidence gating (scanned docs).
- **V3**: Tier-3 LLM resolver + exemption suggestions.
- **V4**: email/attachment recursion, batch, metadata-scrub hardening.

Build the dangerous part first, on the simplest input, so format complexity
never stacks on an unproven safety boundary. Within V1, the verify gate is
written first, against fixture PDFs, before there is anything to verify.

## Known commercial constraints

- Town counsel signs off on records responses — the clerk champion can't buy
  alone. Sales cycle is longer than minutes; budget for it.
- Never market as "FOIA automation." It's an on-prem redaction assistant.
