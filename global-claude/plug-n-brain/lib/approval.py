"""
Approval workflow for pending pattern entries.

Provides functions to list, approve, reject, and edit pending patterns
extracted from learning sessions.
"""

from __future__ import annotations

import contextlib
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

# Default paths
DEFAULT_PLUG_N_BRAIN_DIR = Path(__file__).parent.parent
DEFAULT_PENDING_DIR = DEFAULT_PLUG_N_BRAIN_DIR / "learning" / "pending"
DEFAULT_REJECTED_DIR = DEFAULT_PLUG_N_BRAIN_DIR / "learning" / "rejected"
DEFAULT_KNOWLEDGE_DIR = DEFAULT_PLUG_N_BRAIN_DIR / "knowledge"

# Minimum path parts for category extraction (e.g., "python/rules" has 2 parts)
MIN_PATH_PARTS_FOR_CATEGORY = 2


@dataclass
class PendingEntry:
    """A pending pattern entry awaiting approval."""

    index: int  # 1-based index for user reference
    entry_id: str
    rule: str
    priority: int
    confidence: float
    enforcement: str
    ruff_codes: list[str]
    source_file: Path
    raw_entry: dict = field(repr=False)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "index": self.index,
            "entry_id": self.entry_id,
            "rule": self.rule,
            "priority": self.priority,
            "confidence": self.confidence,
            "enforcement": self.enforcement,
            "ruff_codes": self.ruff_codes,
            "source_file": str(self.source_file),
        }


def get_pending_files(pending_dir: Path | None = None) -> list[Path]:
    """Get list of pending entry files.

    Args:
        pending_dir: Directory to search.

    Returns:
        List of JSON files sorted by modification time (newest first).
    """
    directory = pending_dir or DEFAULT_PENDING_DIR
    if not directory.exists():
        return []

    files = list(directory.glob("*.json"))
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return files


def load_pending_entries(pending_dir: Path | None = None) -> list[PendingEntry]:
    """Load all pending entries from all pending files.

    Args:
        pending_dir: Directory to search.

    Returns:
        List of pending entries with unique indices.
    """
    files = get_pending_files(pending_dir)
    entries: list[PendingEntry] = []
    index = 1

    for file_path in files:
        try:
            data = json.loads(file_path.read_text())
            file_entries = data.get("entries", [])

            for raw_entry in file_entries:
                metadata = raw_entry.get("metadata", {})
                content = raw_entry.get("content", {})

                entries.append(
                    PendingEntry(
                        index=index,
                        entry_id=raw_entry.get("id", f"unknown-{index}"),
                        rule=content.get("rule", "No rule"),
                        priority=metadata.get("priority", 5),
                        confidence=metadata.get("confidence", 0.5),
                        enforcement=metadata.get("enforcement", "recommended"),
                        ruff_codes=metadata.get("ruff_codes", []),
                        source_file=file_path,
                        raw_entry=raw_entry,
                    )
                )
                index += 1

        except (json.JSONDecodeError, OSError):
            continue

    return entries


def parse_entry_selection(
    selection: str,
    total_count: int,
) -> list[int]:
    """Parse user selection string into indices.

    Args:
        selection: User input like "1,3,5" or "all" or "1-3".
        total_count: Total number of available entries.

    Returns:
        List of 1-based indices.

    Raises:
        ValueError: If selection is invalid.
    """
    selection = selection.strip().lower()

    if selection == "all":
        return list(range(1, total_count + 1))

    indices: list[int] = []

    for raw_part in selection.split(","):
        part = raw_part.strip()

        if "-" in part:
            # Range like "1-3"
            try:
                start, end = part.split("-", 1)
                start_idx = int(start.strip())
                end_idx = int(end.strip())
                indices.extend(range(start_idx, end_idx + 1))
            except ValueError as e:
                msg = f"Invalid range: {part}"
                raise ValueError(msg) from e
        else:
            # Single index
            try:
                indices.append(int(part))
            except ValueError as e:
                msg = f"Invalid index: {part}"
                raise ValueError(msg) from e

    # Validate indices
    for idx in indices:
        if idx < 1 or idx > total_count:
            msg = f"Index {idx} out of range (1-{total_count})"
            raise ValueError(msg)

    return sorted(set(indices))


def _determine_knowledge_path(entry: dict, knowledge_dir: Path | None = None) -> Path:
    """Determine the knowledge directory path for an entry.

    Args:
        entry: The entry dict with id field.
        knowledge_dir: Base knowledge directory.

    Returns:
        Path where the entry should be saved.
    """
    base_dir = knowledge_dir or DEFAULT_KNOWLEDGE_DIR
    entry_id = entry.get("id", "unknown")
    parts = entry_id.split("/")

    # Use first part as category directory
    if len(parts) >= MIN_PATH_PARTS_FOR_CATEGORY:
        category = parts[0]
        filename = "-".join(parts[1:]) + ".json"
    else:
        category = "misc"
        filename = entry_id + ".json"

    return base_dir / category / filename


def approve_entries(
    indices: Sequence[int],
    pending_dir: Path | None = None,
    knowledge_dir: Path | None = None,
) -> list[Path]:
    """Approve pending entries and move to knowledge base.

    Args:
        indices: 1-based indices of entries to approve.
        pending_dir: Directory with pending entries.
        knowledge_dir: Directory for approved knowledge.

    Returns:
        List of paths where entries were saved.
    """
    entries = load_pending_entries(pending_dir)
    approved_paths: list[Path] = []
    target_knowledge_dir = knowledge_dir or DEFAULT_KNOWLEDGE_DIR

    # Map indices to entries
    entries_by_index = {e.index: e for e in entries}

    for idx in indices:
        if idx not in entries_by_index:
            continue

        pending = entries_by_index[idx]
        raw_entry = pending.raw_entry

        # Determine output path
        output_path = _determine_knowledge_path(raw_entry, target_knowledge_dir)

        # Create directory if needed
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Update metadata for approved entry
        raw_entry["metadata"]["source"] = "session-learning-approved"
        raw_entry["metadata"]["approved_at"] = datetime.now(UTC).isoformat()

        # Save entry
        output_path.write_text(json.dumps(raw_entry, indent=2))
        approved_paths.append(output_path)

    # Clean up source files that have no remaining entries
    _cleanup_empty_pending_files(indices, pending_dir)

    return approved_paths


def reject_entries(
    indices: Sequence[int],
    reason: str | None = None,
    pending_dir: Path | None = None,
    rejected_dir: Path | None = None,
) -> int:
    """Reject pending entries and optionally archive them.

    Args:
        indices: 1-based indices of entries to reject.
        reason: Optional rejection reason.
        pending_dir: Directory with pending entries.
        rejected_dir: Directory for rejected entries archive.

    Returns:
        Number of entries rejected.
    """
    entries = load_pending_entries(pending_dir)
    rejected_count = 0

    # Map indices to entries
    entries_by_index = {e.index: e for e in entries}

    # Archive rejected entries if directory specified
    archive_dir = rejected_dir or DEFAULT_REJECTED_DIR
    archive_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(UTC).strftime("%Y-%m-%d-%H%M%S")
    archive_file = archive_dir / f"rejected-{timestamp}.json"
    archived_entries: list[dict] = []

    for idx in indices:
        if idx not in entries_by_index:
            continue

        pending = entries_by_index[idx]
        raw_entry = pending.raw_entry

        # Add rejection metadata
        raw_entry["_rejected"] = {
            "at": datetime.now(UTC).isoformat(),
            "reason": reason,
        }
        archived_entries.append(raw_entry)
        rejected_count += 1

    # Save archive
    if archived_entries:
        archive_data = {
            "rejected_at": datetime.now(UTC).isoformat(),
            "reason": reason,
            "entries": archived_entries,
        }
        archive_file.write_text(json.dumps(archive_data, indent=2))

    # Clean up source files
    _cleanup_empty_pending_files(indices, pending_dir)

    return rejected_count


def _cleanup_empty_pending_files(
    removed_indices: Sequence[int],
    pending_dir: Path | None = None,
) -> None:
    """Remove entries from pending files and delete empty files.

    Args:
        removed_indices: Indices of entries that were removed.
        pending_dir: Directory with pending files.
    """
    entries = load_pending_entries(pending_dir)
    removed_set = set(removed_indices)

    # Group entries by source file
    by_file: dict[Path, list[PendingEntry]] = {}
    for entry in entries:
        if entry.source_file not in by_file:
            by_file[entry.source_file] = []
        by_file[entry.source_file].append(entry)

    # Update or delete each file
    for file_path, file_entries in by_file.items():
        remaining = [e for e in file_entries if e.index not in removed_set]

        if not remaining:
            # Delete file if no entries remain
            with contextlib.suppress(OSError):
                file_path.unlink()
        else:
            # Update file with remaining entries
            try:
                data = json.loads(file_path.read_text())
                remaining_raw = [e.raw_entry for e in remaining]
                data["entries"] = remaining_raw
                data["entry_count"] = len(remaining_raw)
                file_path.write_text(json.dumps(data, indent=2))
            except (json.JSONDecodeError, OSError):
                pass


def format_pending_summary(entries: Sequence[PendingEntry] | None = None) -> str:
    """Format pending entries for display.

    Args:
        entries: Entries to display. Loads from disk if None.

    Returns:
        Formatted summary string.
    """
    if entries is None:
        entries = load_pending_entries()

    if not entries:
        return "No pending patterns to review."

    lines = [f"📋 {len(entries)} pending pattern(s) for review:", ""]

    for entry in entries:
        ruff_str = f" [{', '.join(entry.ruff_codes)}]" if entry.ruff_codes else ""
        lines.append(
            f"{entry.index}. [{entry.entry_id}] - Priority {entry.priority}, "
            f"Confidence {entry.confidence:.0%}{ruff_str}"
        )
        lines.append(f"   {entry.rule}")
        lines.append(f"   Enforcement: {entry.enforcement}")
        lines.append("")

    lines.extend(
        [
            "Commands:",
            "  /brain-approve 1,3   - Approve specific entries",
            "  /brain-approve all   - Approve all entries",
            "  /brain-reject 2      - Reject specific entries",
        ]
    )

    return "\n".join(lines)


def format_approval_result(approved_paths: Sequence[Path]) -> str:
    """Format approval result for display.

    Args:
        approved_paths: Paths where entries were saved.

    Returns:
        Formatted result string.
    """
    if not approved_paths:
        return "No entries were approved."

    lines = [f"✅ Approved {len(approved_paths)} pattern(s):", ""]

    for path in approved_paths:
        # Show relative path from knowledge dir
        try:
            rel_path = path.relative_to(DEFAULT_KNOWLEDGE_DIR)
            lines.append(f"  - {rel_path}")
        except ValueError:
            lines.append(f"  - {path}")

    lines.append("")
    lines.append("Patterns are now active and will be injected when relevant.")

    return "\n".join(lines)


def format_rejection_result(count: int) -> str:
    """Format rejection result for display.

    Args:
        count: Number of entries rejected.

    Returns:
        Formatted result string.
    """
    if count == 0:
        return "No entries were rejected."

    return f"❌ Rejected {count} pattern(s). Archived for reference."


if __name__ == "__main__":
    # Show pending entries
    print(format_pending_summary())
