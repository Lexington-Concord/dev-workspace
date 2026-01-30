"""Tests for approval module."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from approval import (
    approve_entries,
    format_approval_result,
    format_pending_summary,
    format_rejection_result,
    get_pending_files,
    load_pending_entries,
    parse_entry_selection,
    reject_entries,
)


class TestGetPendingFiles:
    """Tests for get_pending_files function."""

    def test_returns_json_files(self, temp_pending_dir: Path) -> None:
        """Test returns only JSON files."""
        (temp_pending_dir / "entry1.json").write_text("{}")
        (temp_pending_dir / "entry2.json").write_text("{}")
        (temp_pending_dir / "readme.txt").write_text("ignore")

        files = get_pending_files(temp_pending_dir)

        assert len(files) == 2
        assert all(f.suffix == ".json" for f in files)

    def test_returns_empty_for_missing_dir(self, tmp_path: Path) -> None:
        """Test returns empty list for non-existent directory."""
        missing_dir = tmp_path / "does-not-exist"
        files = get_pending_files(missing_dir)
        assert files == []

    def test_sorted_by_mtime_newest_first(self, temp_pending_dir: Path) -> None:
        """Test files are sorted by modification time (newest first)."""
        file1 = temp_pending_dir / "old.json"
        file1.write_text("{}")
        time.sleep(0.01)

        file2 = temp_pending_dir / "new.json"
        file2.write_text("{}")

        files = get_pending_files(temp_pending_dir)

        assert files[0].name == "new.json"
        assert files[1].name == "old.json"


class TestLoadPendingEntries:
    """Tests for load_pending_entries function."""

    def test_loads_entries_from_file(
        self,
        sample_pending_file: Path,
        temp_pending_dir: Path,
    ) -> None:
        """Test loads entries from pending files."""
        entries = load_pending_entries(temp_pending_dir)

        assert len(entries) == 1
        assert entries[0].entry_id == "python/test-pattern"
        assert entries[0].priority == 7
        assert entries[0].confidence == 0.85

    def test_assigns_sequential_indices(self, temp_pending_dir: Path) -> None:
        """Test entries get sequential 1-based indices."""
        data = {
            "entries": [
                {"id": "entry1", "content": {"rule": "R1"}, "metadata": {}},
                {"id": "entry2", "content": {"rule": "R2"}, "metadata": {}},
            ]
        }
        (temp_pending_dir / "test.json").write_text(json.dumps(data))

        entries = load_pending_entries(temp_pending_dir)

        assert entries[0].index == 1
        assert entries[1].index == 2

    def test_handles_invalid_json(self, temp_pending_dir: Path) -> None:
        """Test gracefully handles invalid JSON files."""
        (temp_pending_dir / "invalid.json").write_text("not json")
        (temp_pending_dir / "valid.json").write_text(
            json.dumps({"entries": [{"id": "test", "content": {"rule": "R"}, "metadata": {}}]})
        )

        entries = load_pending_entries(temp_pending_dir)

        # Should only load valid file
        assert len(entries) == 1


class TestParseEntrySelection:
    """Tests for parse_entry_selection function."""

    def test_parse_single_index(self) -> None:
        """Test parsing single index."""
        indices = parse_entry_selection("3", 5)
        assert indices == [3]

    def test_parse_comma_separated(self) -> None:
        """Test parsing comma-separated indices."""
        indices = parse_entry_selection("1,3,5", 5)
        assert indices == [1, 3, 5]

    def test_parse_range(self) -> None:
        """Test parsing range."""
        indices = parse_entry_selection("1-3", 5)
        assert indices == [1, 2, 3]

    def test_parse_all(self) -> None:
        """Test parsing 'all' keyword."""
        indices = parse_entry_selection("all", 5)
        assert indices == [1, 2, 3, 4, 5]

    def test_parse_mixed(self) -> None:
        """Test parsing mixed selection."""
        indices = parse_entry_selection("1, 3-5, 7", 10)
        assert indices == [1, 3, 4, 5, 7]

    def test_deduplicate_indices(self) -> None:
        """Test duplicate indices are removed."""
        indices = parse_entry_selection("1,1,2,2", 5)
        assert indices == [1, 2]

    def test_invalid_index_out_of_range(self) -> None:
        """Test raises error for out-of-range index."""
        with pytest.raises(ValueError, match="out of range"):
            parse_entry_selection("10", 5)

    def test_invalid_index_zero(self) -> None:
        """Test raises error for zero index."""
        with pytest.raises(ValueError, match="out of range"):
            parse_entry_selection("0", 5)

    def test_invalid_format(self) -> None:
        """Test raises error for invalid format."""
        with pytest.raises(ValueError, match="Invalid"):
            parse_entry_selection("abc", 5)


class TestApproveEntries:
    """Tests for approve_entries function."""

    def test_approve_creates_knowledge_file(
        self,
        sample_pending_file: Path,
        temp_pending_dir: Path,
        temp_knowledge_dir: Path,
    ) -> None:
        """Test approving entry creates file in knowledge dir."""
        approved_paths = approve_entries(
            [1],
            pending_dir=temp_pending_dir,
            knowledge_dir=temp_knowledge_dir,
        )

        assert len(approved_paths) == 1
        assert approved_paths[0].exists()
        assert approved_paths[0].parent == temp_knowledge_dir / "python"

    def test_approve_adds_metadata(
        self,
        sample_pending_file: Path,
        temp_pending_dir: Path,
        temp_knowledge_dir: Path,
    ) -> None:
        """Test approved entry has approval metadata."""
        approve_entries(
            [1],
            pending_dir=temp_pending_dir,
            knowledge_dir=temp_knowledge_dir,
        )

        # Find the created file
        files = list(temp_knowledge_dir.rglob("*.json"))
        assert len(files) == 1

        data = json.loads(files[0].read_text())
        assert data["metadata"]["source"] == "session-learning-approved"
        assert "approved_at" in data["metadata"]

    def test_approve_invalid_index_ignored(
        self,
        sample_pending_file: Path,
        temp_pending_dir: Path,
        temp_knowledge_dir: Path,
    ) -> None:
        """Test invalid indices are silently ignored."""
        approved_paths = approve_entries(
            [99],  # Invalid index
            pending_dir=temp_pending_dir,
            knowledge_dir=temp_knowledge_dir,
        )

        assert len(approved_paths) == 0


class TestRejectEntries:
    """Tests for reject_entries function."""

    def test_reject_archives_entry(
        self,
        sample_pending_file: Path,
        temp_pending_dir: Path,
        temp_rejected_dir: Path,
    ) -> None:
        """Test rejecting entry creates archive file."""
        count = reject_entries(
            [1],
            reason="Not applicable",
            pending_dir=temp_pending_dir,
            rejected_dir=temp_rejected_dir,
        )

        assert count == 1

        # Check archive created
        archive_files = list(temp_rejected_dir.glob("rejected-*.json"))
        assert len(archive_files) == 1

        data = json.loads(archive_files[0].read_text())
        assert data["reason"] == "Not applicable"
        assert len(data["entries"]) == 1

    def test_reject_invalid_index_returns_zero(
        self,
        sample_pending_file: Path,
        temp_pending_dir: Path,
        temp_rejected_dir: Path,
    ) -> None:
        """Test rejecting invalid index returns zero count."""
        count = reject_entries(
            [99],
            pending_dir=temp_pending_dir,
            rejected_dir=temp_rejected_dir,
        )

        assert count == 0


class TestFormatFunctions:
    """Tests for formatting functions."""

    def test_format_pending_summary_with_entries(
        self,
        sample_pending_file: Path,
        temp_pending_dir: Path,
    ) -> None:
        """Test formatting pending summary with entries."""
        entries = load_pending_entries(temp_pending_dir)
        summary = format_pending_summary(entries)

        assert "1 pending pattern(s)" in summary
        assert "python/test-pattern" in summary
        assert "Priority 7" in summary
        assert "/brain-approve" in summary

    def test_format_pending_summary_empty(self) -> None:
        """Test formatting empty pending summary."""
        summary = format_pending_summary([])
        assert "No pending patterns" in summary

    def test_format_approval_result(self, tmp_path: Path) -> None:
        """Test formatting approval result."""
        paths = [tmp_path / "python" / "test.json"]
        result = format_approval_result(paths)

        assert "Approved 1 pattern(s)" in result

    def test_format_approval_result_empty(self) -> None:
        """Test formatting empty approval result."""
        result = format_approval_result([])
        assert "No entries were approved" in result

    def test_format_rejection_result(self) -> None:
        """Test formatting rejection result."""
        result = format_rejection_result(3)
        assert "Rejected 3 pattern(s)" in result

    def test_format_rejection_result_zero(self) -> None:
        """Test formatting zero rejections."""
        result = format_rejection_result(0)
        assert "No entries were rejected" in result
