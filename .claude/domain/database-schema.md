# Database Schema Reference

> Use `/db-schema` to load live schema from the postgres-mcp server.
> This file provides a static overview for when the cluster isn't running.

---

## Database: `minutes_api` (PostgreSQL)

Shared by minutes-api and minutes-worker. Both services use async SQLAlchemy + SQLModel.

### Core Tables

| Table | Owner | Purpose |
|-------|-------|---------|
| `meeting` | minutes-api | Meeting records with pipeline state |
| `task_execution` | minutes-worker | TaskIQ task state machine tracking |
| `alembic_version_api` | minutes-api | Alembic migration version (API chain) |
| `alembic_version_worker` | minutes-worker | Alembic migration version (worker chain) |

### Key Models

**Meeting** (`minutes_shared.models.meeting`):
- `id` (UUID PK), `tenant_id`, `title`, `source_url`, `source_type` (SourceType enum)
- Pipeline state: `pipeline_state` (PipelineState enum), `pipeline_started_at`, `pipeline_completed_at`
- Artifacts: `audio_path`, `transcript_json`, `diarization_json`, `merged_transcript_json`, `draft_minutes_md`
- Timestamps: `created_at`, `updated_at` (with `onupdate=func.now()`)

**TaskExecution** (`minutes_shared.models.task_execution`):
- `id` (UUID PK), `task_name`, `meeting_id` (FK → meeting)
- State: `state` (TaskState enum: PENDING→QUEUED→RUNNING→COMPLETED/FAILED/PARTIAL)
- Timing: `queued_at`, `started_at`, `completed_at`
- Error: `error_detail`, `retry_count`

### Enums

- **PipelineState**: PENDING → DOWNLOADING → EXTRACTING → PREPROCESSING → TRANSCRIBING → DIARIZING → MERGING → MERGED → DRAFTING → DRAFTED → REVIEW → APPROVED → PUBLISHED
- **SourceType**: YOUTUBE, VIMEO, ZOOM, DIRECT_UPLOAD
- **TaskState**: PENDING, QUEUED, RUNNING, COMPLETED, FAILED, PARTIAL, RETRYING, CANCELLED

### Dual Alembic Chains

Both services share the same database but maintain separate migration chains:
- API: `alembic_version_api` table, `alembic/` in minutes-api
- Worker: `alembic_version_worker` table, `alembic/` in minutes-worker
- API's `env.py` has `include_object` filter to skip worker-owned tables

> **Known issue (dev-workspace #11)**: This dual-chain setup is fragile. Future autogenerate will produce conflicts. Consolidation planned.

---

**Last Updated**: 2026-03-29
