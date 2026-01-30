"""
Learning pipeline orchestrator for pattern extraction.

Coordinates session context collection, Ollama extraction,
and storage of pending patterns for approval.
"""

from __future__ import annotations

import asyncio
import json
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

# Support both relative imports (when used as package) and absolute (when lib is on sys.path)
try:
    from .ollama_client import OllamaClient, OllamaError, check_ollama_available
    from .session_collector import (
        SessionContext,
        collect_session_context,
        format_context_for_extraction,
    )
except ImportError:
    from ollama_client import OllamaClient, OllamaError, check_ollama_available
    from session_collector import (
        SessionContext,
        collect_session_context,
        format_context_for_extraction,
    )

# Default paths (relative to plug-n-brain root)
DEFAULT_PROMPT_PATH = Path(__file__).parent.parent / "config" / "extraction-prompt.txt"
DEFAULT_LEARNING_DIR = Path(__file__).parent.parent / "learning" / "pending"

# Minimum session activity to trigger learning
MIN_FILES_FOR_LEARNING = 1
MIN_VIOLATIONS_FOR_LEARNING = 2


class LearningError(Exception):
    """Base exception for learning errors."""


class NoActivityError(LearningError):
    """Raised when session has insufficient activity for learning."""


def load_extraction_prompt(prompt_path: Path | None = None) -> str:
    """Load the extraction prompt template.

    Args:
        prompt_path: Path to prompt file. Uses default if None.

    Returns:
        Prompt template string.

    Raises:
        LearningError: If prompt file cannot be loaded.
    """
    path = prompt_path or DEFAULT_PROMPT_PATH
    try:
        return path.read_text()
    except OSError as e:
        msg = f"Failed to load extraction prompt from {path}: {e}"
        raise LearningError(msg) from e


def build_extraction_prompt(
    context: SessionContext,
    template: str,
) -> str:
    """Build the full extraction prompt with session context.

    Args:
        context: Collected session context.
        template: Prompt template with {session_context} placeholder.

    Returns:
        Full prompt ready for Ollama.
    """
    formatted_context = format_context_for_extraction(context)
    return template.replace("{session_context}", formatted_context)


# Schema validation constants
REQUIRED_FIELDS = ["id", "triggers", "content", "metadata"]
REQUIRED_TRIGGERS = ["file_patterns", "keywords", "contexts"]
REQUIRED_CONTENT = ["rule", "reasoning"]
REQUIRED_METADATA = ["priority", "enforcement", "confidence", "source"]
VALID_ENFORCEMENT = ["strict", "recommended", "suggestion"]
PRIORITY_MIN = 1
PRIORITY_MAX = 10


def _is_valid_entry(entry: dict) -> bool:
    """Check if a single entry is valid.

    Args:
        entry: Entry dict to validate.

    Returns:
        True if entry is valid, False otherwise.
    """
    # Check required top-level fields
    if not all(field in entry for field in REQUIRED_FIELDS):
        return False

    # Check triggers
    triggers = entry.get("triggers", {})
    if not all(field in triggers for field in REQUIRED_TRIGGERS):
        return False
    if not triggers.get("file_patterns"):
        return False

    # Check content
    content = entry.get("content", {})
    if not all(field in content for field in REQUIRED_CONTENT):
        return False

    # Check metadata
    metadata = entry.get("metadata", {})
    if not all(field in metadata for field in REQUIRED_METADATA):
        return False

    # Validate metadata types and ranges
    return _validate_metadata(metadata)


def _validate_metadata(metadata: dict) -> bool:
    """Validate metadata types and ranges.

    Args:
        metadata: Metadata dict from entry.

    Returns:
        True if valid, False otherwise.
    """
    if not isinstance(metadata.get("priority"), int):
        return False
    if not PRIORITY_MIN <= metadata["priority"] <= PRIORITY_MAX:
        return False
    if metadata.get("enforcement") not in VALID_ENFORCEMENT:
        return False
    if not isinstance(metadata.get("confidence"), int | float):
        return False
    return 0 <= metadata["confidence"] <= 1


def validate_extracted_entries(entries: list[dict]) -> list[dict]:
    """Validate extracted entries match the schema.

    Args:
        entries: Raw entries from Ollama.

    Returns:
        List of valid entries (invalid ones are filtered out).
    """
    valid_entries: list[dict] = []

    for entry in entries:
        try:
            if _is_valid_entry(entry):
                valid_entries.append(entry)
        except (TypeError, KeyError):
            continue

    return valid_entries


async def extract_patterns(
    context: SessionContext,
    prompt_path: Path | None = None,
) -> list[dict]:
    """Extract patterns from session context using Ollama.

    Args:
        context: Collected session context.
        prompt_path: Path to prompt template.

    Returns:
        List of extracted and validated pattern entries.

    Raises:
        LearningError: If extraction fails.
    """
    # Load prompt template
    template = load_extraction_prompt(prompt_path)

    # Build full prompt
    prompt = build_extraction_prompt(context, template)

    # Call Ollama
    async with OllamaClient() as client:
        try:
            result = await client.generate_json(prompt)
        except OllamaError as e:
            msg = f"Ollama extraction failed: {e}"
            raise LearningError(msg) from e

    # Validate entries
    return validate_extracted_entries(result) if isinstance(result, list) else []


def save_pending_entries(
    entries: Sequence[dict],
    learning_dir: Path | None = None,
    session_id: str | None = None,
) -> Path | None:
    """Save extracted entries to pending directory.

    Args:
        entries: Validated entries to save.
        learning_dir: Directory for pending entries.
        session_id: Optional session identifier.

    Returns:
        Path to saved file, or None if no entries.
    """
    if not entries:
        return None

    output_dir = learning_dir or DEFAULT_LEARNING_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate filename
    timestamp = datetime.now(UTC).strftime("%Y-%m-%d-%H%M%S")
    sid = session_id or uuid.uuid4().hex[:8]
    filename = f"{timestamp}-{sid}.json"
    output_path = output_dir / filename

    # Build output structure
    output = {
        "session_id": sid,
        "extracted_at": datetime.now(UTC).isoformat(),
        "entry_count": len(entries),
        "entries": list(entries),
    }

    # Save
    output_path.write_text(json.dumps(output, indent=2))
    return output_path


async def run_learning_pipeline(  # noqa: PLR0913 - many optional params for flexibility
    repo_path: Path | str | None = None,
    prompt_path: Path | None = None,
    learning_dir: Path | None = None,
    min_files: int = MIN_FILES_FOR_LEARNING,
    min_violations: int = MIN_VIOLATIONS_FOR_LEARNING,
    session_id: str | None = None,
) -> tuple[Path | None, list[dict]]:
    """Run the full learning pipeline.

    Args:
        repo_path: Path to git repository.
        prompt_path: Path to extraction prompt.
        learning_dir: Directory for pending entries.
        min_files: Minimum files edited to trigger learning.
        min_violations: Minimum ruff violations to trigger learning.
        session_id: Optional session identifier.

    Returns:
        Tuple of (output_path, extracted_entries).
        Output path is None if no entries extracted or saved.

    Raises:
        NoActivityError: If session has insufficient activity.
        LearningError: If extraction fails.
    """
    # Check Ollama availability
    available, msg = await check_ollama_available()
    if not available:
        err = f"Ollama not available: {msg}"
        raise LearningError(err)

    # Collect session context
    context = collect_session_context(repo_path, run_ruff=True)

    # Check minimum activity
    files_count = len(context.files_edited)
    violations_count = len(context.ruff_violations)
    if files_count < min_files and violations_count < min_violations:
        msg = f"Insufficient session activity: {files_count} files, {violations_count} violations"
        raise NoActivityError(msg)

    # Extract patterns
    entries = await extract_patterns(context, prompt_path)

    if not entries:
        return None, []

    # Save to pending
    output_path = save_pending_entries(entries, learning_dir, session_id)

    return output_path, entries


def format_extraction_summary(entries: Sequence[dict]) -> str:
    """Format extracted entries for display.

    Args:
        entries: Extracted pattern entries.

    Returns:
        Formatted summary string.
    """
    if not entries:
        return "No patterns extracted from this session."

    lines = [f"📚 Found {len(entries)} potential pattern(s):", ""]

    for i, entry in enumerate(entries, 1):
        entry_id = entry.get("id", "unknown")
        rule = entry.get("content", {}).get("rule", "No rule")
        priority = entry.get("metadata", {}).get("priority", "?")
        confidence = entry.get("metadata", {}).get("confidence", 0)

        lines.append(f"{i}. [{entry_id}] - Priority {priority}, Confidence {confidence:.0%}")
        lines.append(f"   {rule}")
        lines.append("")

    lines.extend(
        [
            "Commands:",
            "  /brain-approve 1,3   - Approve specific entries",
            "  /brain-approve all   - Approve all entries",
            "  /brain-reject 2      - Reject specific entries",
            "  /brain-pending       - View all pending entries",
        ]
    )

    return "\n".join(lines)


def run_sync() -> None:
    """Run learning pipeline synchronously (for CLI/hook use)."""

    async def main() -> int:
        try:
            output_path, entries = await run_learning_pipeline()
        except NoActivityError as e:
            print(f"Skipping learning: {e}", file=sys.stderr)
            return 0
        except LearningError as e:
            print(f"Learning failed: {e}", file=sys.stderr)
            return 1
        else:
            if output_path:
                print(format_extraction_summary(entries), file=sys.stderr)
                print(f"\nSaved to: {output_path}", file=sys.stderr)
                return 0
            print("No patterns extracted.", file=sys.stderr)
            return 0

    sys.exit(asyncio.run(main()))


if __name__ == "__main__":
    run_sync()
