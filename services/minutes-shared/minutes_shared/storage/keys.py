"""Centralized MinIO object key construction.

All pipeline artifact paths are defined here to ensure consistent
naming conventions and make it easy to add tenant prefixes,
versioning, or other path changes in one place.
"""

from __future__ import annotations

from uuid import UUID

MEETINGS_PREFIX = "meetings"


def video_key(meeting_id: UUID, suffix: str = ".mp4") -> str:
    """Object key for downloaded video file."""
    return f"{MEETINGS_PREFIX}/{meeting_id}/video{suffix}"


def audio_key(meeting_id: UUID) -> str:
    """Object key for extracted audio WAV file."""
    return f"{MEETINGS_PREFIX}/{meeting_id}/audio.wav"


def preprocessed_audio_key(meeting_id: UUID) -> str:
    """Object key for preprocessed audio WAV file."""
    return f"{MEETINGS_PREFIX}/{meeting_id}/preprocessed_audio.wav"


def transcript_key(meeting_id: UUID) -> str:
    """Object key for raw transcript JSON (faster-whisper output)."""
    return f"{MEETINGS_PREFIX}/{meeting_id}/transcript.json"


def diarization_key(meeting_id: UUID) -> str:
    """Object key for speaker diarization JSON (pyannote output)."""
    return f"{MEETINGS_PREFIX}/{meeting_id}/diarization.json"


def merged_transcript_key(meeting_id: UUID) -> str:
    """Object key for speaker-attributed transcript JSON."""
    return f"{MEETINGS_PREFIX}/{meeting_id}/merged_transcript.json"


def draft_minutes_key(meeting_id: UUID) -> str:
    """Object key for draft meeting minutes markdown."""
    return f"{MEETINGS_PREFIX}/{meeting_id}/draft_minutes.md"


def llm_chain_outputs_key(meeting_id: UUID) -> str:
    """Object key for LLM chain debug outputs JSON."""
    return f"{MEETINGS_PREFIX}/{meeting_id}/llm_chain_outputs.json"
