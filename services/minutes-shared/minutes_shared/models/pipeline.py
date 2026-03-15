"""Pipeline state machine and Meeting model.

The meeting minutes pipeline processes audio through a series of states.
Each state transition is validated — only forward progression or failure allowed.
"""

from __future__ import annotations

import enum
from datetime import datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlmodel import Field

from minutes_shared.models.base import TimestampedTable


class PipelineState(enum.StrEnum):
    """States in the meeting minutes processing pipeline.

    Progression: QUEUED -> download -> extract -> preprocess -> transcribe ->
    diarize -> merge -> draft -> review -> publish.

    Each task sets state to "in progress" then "completed" before
    enqueuing the next task.
    """

    # Ingestion (Phase 2 — CPU worker)
    QUEUED = "queued"
    DOWNLOADING = "downloading"
    DOWNLOADED = "downloaded"
    EXTRACTING_AUDIO = "extracting_audio"
    AUDIO_EXTRACTED = "audio_extracted"
    PREPROCESSING = "preprocessing"
    PREPROCESSED = "preprocessed"

    # Transcription (Phase 3 — GPU worker)
    TRANSCRIBING = "transcribing"
    TRANSCRIBED = "transcribed"
    DIARIZING = "diarizing"
    DIARIZED = "diarized"

    # Merging (Phase 3 — CPU worker)
    MERGING = "merging"
    MERGED = "merged"

    # Drafting (Phase 4 — CPU worker)
    PARSING_AGENDA = "parsing_agenda"
    AGENDA_PARSED = "agenda_parsed"
    DRAFTING = "drafting"
    DRAFTED = "drafted"

    # Review workflow (Phase 6)
    REVIEW = "review"
    APPROVED = "approved"
    PUBLISHED = "published"

    # Terminal error state
    FAILED = "failed"


# Valid state transitions: current_state -> set of allowed next states.
# Every state can transition to FAILED.
VALID_TRANSITIONS: dict[PipelineState, frozenset[PipelineState]] = {
    PipelineState.QUEUED: frozenset({PipelineState.DOWNLOADING, PipelineState.FAILED}),
    PipelineState.DOWNLOADING: frozenset(
        {PipelineState.DOWNLOADING, PipelineState.DOWNLOADED, PipelineState.FAILED},
    ),
    PipelineState.DOWNLOADED: frozenset({PipelineState.EXTRACTING_AUDIO, PipelineState.FAILED}),
    PipelineState.EXTRACTING_AUDIO: frozenset(
        {PipelineState.EXTRACTING_AUDIO, PipelineState.AUDIO_EXTRACTED, PipelineState.FAILED},
    ),
    PipelineState.AUDIO_EXTRACTED: frozenset({PipelineState.PREPROCESSING, PipelineState.FAILED}),
    PipelineState.PREPROCESSING: frozenset(
        {PipelineState.PREPROCESSING, PipelineState.PREPROCESSED, PipelineState.FAILED},
    ),
    PipelineState.PREPROCESSED: frozenset({PipelineState.TRANSCRIBING, PipelineState.FAILED}),
    PipelineState.TRANSCRIBING: frozenset(
        {PipelineState.TRANSCRIBING, PipelineState.TRANSCRIBED, PipelineState.FAILED},
    ),
    PipelineState.TRANSCRIBED: frozenset({PipelineState.DIARIZING, PipelineState.FAILED}),
    PipelineState.DIARIZING: frozenset({PipelineState.DIARIZING, PipelineState.DIARIZED, PipelineState.FAILED}),
    PipelineState.DIARIZED: frozenset({PipelineState.MERGING, PipelineState.FAILED}),
    PipelineState.MERGING: frozenset({PipelineState.MERGING, PipelineState.MERGED, PipelineState.FAILED}),
    PipelineState.MERGED: frozenset({PipelineState.PARSING_AGENDA, PipelineState.DRAFTING, PipelineState.FAILED}),
    PipelineState.PARSING_AGENDA: frozenset(
        {PipelineState.PARSING_AGENDA, PipelineState.AGENDA_PARSED, PipelineState.FAILED},
    ),
    PipelineState.AGENDA_PARSED: frozenset({PipelineState.DRAFTING, PipelineState.FAILED}),
    PipelineState.DRAFTING: frozenset({PipelineState.DRAFTING, PipelineState.DRAFTED, PipelineState.FAILED}),
    PipelineState.DRAFTED: frozenset({PipelineState.REVIEW, PipelineState.FAILED}),
    PipelineState.REVIEW: frozenset({PipelineState.APPROVED, PipelineState.DRAFTED, PipelineState.FAILED}),
    PipelineState.APPROVED: frozenset({PipelineState.PUBLISHED, PipelineState.FAILED}),
    PipelineState.PUBLISHED: frozenset(),
    PipelineState.FAILED: frozenset({PipelineState.QUEUED}),  # retry from beginning
}


class SourceType(enum.StrEnum):
    """Supported meeting video/audio source types."""

    YOUTUBE = "youtube"
    VIMEO = "vimeo"
    ZOOM = "zoom"
    DIRECT_UPLOAD = "direct_upload"


class Meeting(TimestampedTable, table=True):
    """A municipal meeting being processed through the pipeline.

    State is tracked via the pipeline_state field. Each worker task
    advances the state as it processes the meeting.
    """

    __tablename__ = "meeting"
    __table_args__ = (
        sa.Index("ix_meeting_tenant_state", "tenant_id", "pipeline_state"),
        sa.Index("ix_meeting_source_url", "source_url"),
    )

    source_url: str = Field(max_length=2048)
    source_type: SourceType = Field(  # type: ignore[call-overload]
        sa_type=sa.Enum(SourceType, name="sourcetype", create_constraint=True),
    )
    pipeline_state: PipelineState = Field(  # type: ignore[call-overload]
        default=PipelineState.QUEUED,
        sa_type=sa.Enum(PipelineState, name="pipelinestate", create_constraint=True),
        index=True,
    )
    tenant_id: UUID = Field(  # type: ignore[call-overload]
        sa_type=PGUUID(as_uuid=True),
        index=True,
    )

    # Object storage keys for pipeline artifacts
    video_object_key: str | None = Field(default=None, max_length=1024)
    audio_object_key: str | None = Field(default=None, max_length=1024)
    preprocessed_audio_object_key: str | None = Field(default=None, max_length=1024)
    transcript_object_key: str | None = Field(default=None, max_length=1024)
    diarization_object_key: str | None = Field(default=None, max_length=1024)
    merged_transcript_object_key: str | None = Field(default=None, max_length=1024)

    # Processing timestamps
    processing_started_at: datetime | None = Field(  # type: ignore[call-overload]
        default=None,
        sa_type=sa.DateTime(timezone=True),
        description="When the current processing step began",
    )

    # Error tracking
    error_detail: str | None = Field(default=None)
    error_state: PipelineState | None = Field(  # type: ignore[call-overload]
        default=None,
        sa_type=sa.Enum(PipelineState, name="pipelinestate", create_constraint=False),
        description="The state the meeting was in when the error occurred",
    )

    # Draft artifacts (Phase 4)
    draft_minutes_object_key: str | None = Field(default=None, max_length=1024)
    draft_model_used: str | None = Field(default=None, max_length=256)

    # Metadata
    title: str | None = Field(default=None, max_length=500)
    duration_seconds: float | None = Field(default=None)
