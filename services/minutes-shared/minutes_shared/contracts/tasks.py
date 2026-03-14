"""Pydantic data contracts for task inputs and outputs.

All task inputs/outputs are Pydantic models. This ensures:
- Type-safe serialization to message broker (model_dump -> JSON)
- Validated deserialization on worker (model_validate -> typed object)
- Failed validation = reject message (no silent corruption)

Usage:
    class MyTaskInput(TaskInput):
        document_url: str
        output_format: str = "pdf"

    class MyTaskOutput(TaskOutput):
        processed_url: str | None = None
"""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field

from minutes_shared.models.pipeline import SourceType

MIN_PRIORITY = 0
MAX_PRIORITY = 10
DEFAULT_PRIORITY = 5


class TaskInput(BaseModel):
    """Base for all task inputs. Every task carries tenant context."""

    tenant_id: UUID
    priority: int = Field(default=DEFAULT_PRIORITY, ge=MIN_PRIORITY, le=MAX_PRIORITY)
    parent_task_id: UUID | None = None


class TaskOutput(BaseModel):
    """Base for all task outputs."""

    success: bool
    result_url: str | None = None
    error_detail: str | None = None


class ExampleTaskInput(TaskInput):
    """Example task input demonstrating extension pattern."""

    document_url: str
    output_format: str = "pdf"


class ExampleTaskOutput(TaskOutput):
    """Example task output demonstrating extension pattern."""

    processed_url: str | None = None
    page_count: int | None = None


# ---------------------------------------------------------------------------
# Pipeline task contracts (Phase 2: Audio Ingestion)
# ---------------------------------------------------------------------------


class DownloadVideoInput(TaskInput):
    """Input for the download_video task."""

    meeting_id: UUID
    source_url: str
    source_type: SourceType = SourceType.YOUTUBE


class DownloadVideoOutput(TaskOutput):
    """Output from the download_video task."""

    video_object_key: str | None = None
    title: str | None = None
    duration_seconds: float | None = None


class ExtractAudioInput(TaskInput):
    """Input for the extract_audio task."""

    meeting_id: UUID
    video_object_key: str


class ExtractAudioOutput(TaskOutput):
    """Output from the extract_audio task."""

    audio_object_key: str | None = None
    sample_rate: int = 16000
    channels: int = 1


class PreprocessAudioInput(TaskInput):
    """Input for the preprocess_audio task."""

    meeting_id: UUID
    audio_object_key: str


class PreprocessAudioOutput(TaskOutput):
    """Output from the preprocess_audio task."""

    preprocessed_audio_object_key: str | None = None


# ---------------------------------------------------------------------------
# Pipeline task contracts (Phase 3: Transcription + Diarization)
# ---------------------------------------------------------------------------


class TranscribeAudioInput(TaskInput):
    """Input for the transcribe_audio task (GPU)."""

    meeting_id: UUID
    preprocessed_audio_object_key: str


class TranscribeAudioOutput(TaskOutput):
    """Output from the transcribe_audio task."""

    transcript_object_key: str | None = None
    language: str | None = None
    language_probability: float | None = None
    segment_count: int | None = None


class DiarizeAudioInput(TaskInput):
    """Input for the diarize_audio task (GPU)."""

    meeting_id: UUID
    preprocessed_audio_object_key: str


class DiarizeAudioOutput(TaskOutput):
    """Output from the diarize_audio task."""

    diarization_object_key: str | None = None
    num_speakers: int | None = None
    segment_count: int | None = None


class MergeTranscriptInput(TaskInput):
    """Input for the merge_transcript task (CPU)."""

    meeting_id: UUID
    transcript_object_key: str
    diarization_object_key: str


class MergeTranscriptOutput(TaskOutput):
    """Output from the merge_transcript task."""

    merged_transcript_object_key: str | None = None
    num_speakers: int | None = None
    segment_count: int | None = None


# ---------------------------------------------------------------------------
# Pipeline task contracts (Phase 4: Minutes Drafting)
# ---------------------------------------------------------------------------


class DraftMinutesInput(TaskInput):
    """Input for the draft_minutes task (CPU)."""

    meeting_id: UUID
    merged_transcript_object_key: str


class DraftMinutesOutput(TaskOutput):
    """Output from the draft_minutes task."""

    draft_minutes_object_key: str | None = None
    llm_chain_outputs_object_key: str | None = None
    model_used: str | None = None
    chunk_count: int | None = None
