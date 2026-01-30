"""End-to-end integration tests for plug-n-brain learning pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from approval import approve_entries, load_pending_entries, reject_entries
from learner import (
    LearningError,
    NoActivityError,
    build_extraction_prompt,
    extract_patterns,
    format_extraction_summary,
    load_extraction_prompt,
    run_learning_pipeline,
    save_pending_entries,
    validate_extracted_entries,
)
from session_collector import RuffViolation, SessionContext


class TestLearningPipelineComponents:
    """Tests for learning pipeline component functions."""

    def test_load_extraction_prompt(self) -> None:
        """Test loading extraction prompt from config."""
        prompt = load_extraction_prompt()
        assert len(prompt) > 0
        assert "{session_context}" in prompt

    def test_build_extraction_prompt(self) -> None:
        """Test building full prompt with context."""
        context = SessionContext(
            files_edited=[Path("test.py")],
            ruff_violations=[
                RuffViolation(Path("test.py"), 10, 5, "ANN401", "Test violation")
            ],
        )
        template = "Extract patterns from:\n{session_context}\nOutput JSON."

        prompt = build_extraction_prompt(context, template)

        assert "test.py" in prompt
        assert "ANN401" in prompt
        assert "Extract patterns" in prompt

    def test_validate_extracted_entries_valid(self) -> None:
        """Test validation passes for valid entries."""
        entries = [
            {
                "id": "python/test",
                "triggers": {
                    "file_patterns": ["*.py"],
                    "keywords": ["test"],
                    "contexts": ["testing"],
                },
                "content": {
                    "rule": "Test rule",
                    "reasoning": "Test reasoning",
                },
                "metadata": {
                    "priority": 7,
                    "enforcement": "recommended",
                    "confidence": 0.8,
                    "source": "session",
                },
            }
        ]

        valid = validate_extracted_entries(entries)
        assert len(valid) == 1

    def test_validate_extracted_entries_filters_invalid(self) -> None:
        """Test validation filters out invalid entries."""
        entries = [
            {"id": "valid", "triggers": {"file_patterns": ["*.py"], "keywords": [], "contexts": []},
             "content": {"rule": "R", "reasoning": "R"},
             "metadata": {"priority": 5, "enforcement": "recommended", "confidence": 0.5, "source": "s"}},
            {"id": "missing-triggers"},  # Invalid - missing fields
            # Invalid priority value (100 > 10)
            {"id": "invalid-priority", "triggers": {"file_patterns": ["*.py"], "keywords": [], "contexts": []},
             "content": {"rule": "R", "reasoning": "R"},
             "metadata": {"priority": 100, "enforcement": "recommended", "confidence": 0.5, "source": "s"}},
        ]

        valid = validate_extracted_entries(entries)
        assert len(valid) == 1
        assert valid[0]["id"] == "valid"

    def test_save_pending_entries(self, tmp_path: Path) -> None:
        """Test saving entries to pending directory."""
        entries = [
            {
                "id": "test/entry",
                "content": {"rule": "Test"},
                "metadata": {"priority": 5},
            }
        ]
        learning_dir = tmp_path / "pending"

        output_path = save_pending_entries(entries, learning_dir, session_id="test123")

        assert output_path is not None
        assert output_path.exists()
        assert "test123" in output_path.name

        data = json.loads(output_path.read_text())
        assert data["session_id"] == "test123"
        assert data["entry_count"] == 1

    def test_save_pending_entries_empty(self, tmp_path: Path) -> None:
        """Test saving empty entries returns None."""
        output_path = save_pending_entries([], tmp_path)
        assert output_path is None

    def test_format_extraction_summary(self) -> None:
        """Test formatting extraction summary."""
        entries = [
            {
                "id": "python/test",
                "content": {"rule": "Use type hints"},
                "metadata": {"priority": 8, "confidence": 0.9},
            }
        ]

        summary = format_extraction_summary(entries)

        assert "1 potential pattern(s)" in summary
        assert "python/test" in summary
        assert "Priority 8" in summary
        assert "/brain-approve" in summary

    def test_format_extraction_summary_empty(self) -> None:
        """Test formatting empty summary."""
        summary = format_extraction_summary([])
        assert "No patterns extracted" in summary


class TestEndToEndWorkflow:
    """End-to-end workflow tests."""

    @pytest.mark.asyncio
    async def test_extract_patterns_success(self) -> None:
        """Test pattern extraction with mocked Ollama."""
        context = SessionContext(
            files_edited=[Path("test.py")],
            ruff_violations=[
                RuffViolation(Path("test.py"), 10, 5, "ANN401", "Test")
            ],
        )

        mock_entries = [
            {
                "id": "python/test",
                "triggers": {"file_patterns": ["*.py"], "keywords": [], "contexts": []},
                "content": {"rule": "Test", "reasoning": "Test"},
                "metadata": {"priority": 5, "enforcement": "recommended",
                            "confidence": 0.8, "source": "session"},
            }
        ]

        with patch("learner.OllamaClient") as mock_client_cls:
            mock_client = MagicMock()
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock()
            mock_client.generate_json = AsyncMock(return_value=mock_entries)
            mock_client_cls.return_value = mock_client

            entries = await extract_patterns(context)

        assert len(entries) == 1
        assert entries[0]["id"] == "python/test"

    @pytest.mark.asyncio
    async def test_run_learning_pipeline_insufficient_activity(self) -> None:
        """Test pipeline raises NoActivityError when insufficient activity."""
        with patch("learner.check_ollama_available", new_callable=AsyncMock) as mock_check:
            mock_check.return_value = (True, "Ready")

            with patch("learner.collect_session_context") as mock_collect:
                mock_collect.return_value = SessionContext()  # Empty context

                with pytest.raises(NoActivityError):
                    await run_learning_pipeline(min_files=1, min_violations=1)

    @pytest.mark.asyncio
    async def test_run_learning_pipeline_ollama_unavailable(self) -> None:
        """Test pipeline raises LearningError when Ollama unavailable."""
        with patch("learner.check_ollama_available", new_callable=AsyncMock) as mock_check:
            mock_check.return_value = (False, "Connection refused")

            with pytest.raises(LearningError, match="not available"):
                await run_learning_pipeline()

    def test_full_approval_workflow(
        self,
        tmp_path: Path,
        sample_pending_entry: dict,
    ) -> None:
        """Test full workflow: pending -> approve -> knowledge."""
        # Setup directories
        pending_dir = tmp_path / "pending"
        pending_dir.mkdir()
        knowledge_dir = tmp_path / "knowledge"
        knowledge_dir.mkdir()

        # Create pending file
        pending_file = pending_dir / "session.json"
        pending_file.write_text(json.dumps({
            "session_id": "test",
            "entries": [sample_pending_entry],
        }))

        # Load and verify
        entries = load_pending_entries(pending_dir)
        assert len(entries) == 1
        assert entries[0].index == 1

        # Approve
        approved_paths = approve_entries([1], pending_dir, knowledge_dir)
        assert len(approved_paths) == 1
        assert approved_paths[0].exists()

        # Verify knowledge file
        data = json.loads(approved_paths[0].read_text())
        assert data["id"] == "python/test-pattern"
        assert data["metadata"]["source"] == "session-learning-approved"

        # Verify pending file cleaned up
        entries_after = load_pending_entries(pending_dir)
        assert len(entries_after) == 0

    def test_full_rejection_workflow(
        self,
        tmp_path: Path,
        sample_pending_entry: dict,
    ) -> None:
        """Test full workflow: pending -> reject -> archive."""
        # Setup directories
        pending_dir = tmp_path / "pending"
        pending_dir.mkdir()
        rejected_dir = tmp_path / "rejected"

        # Create pending file
        pending_file = pending_dir / "session.json"
        pending_file.write_text(json.dumps({
            "session_id": "test",
            "entries": [sample_pending_entry],
        }))

        # Reject
        count = reject_entries([1], "Not useful", pending_dir, rejected_dir)
        assert count == 1

        # Verify archive
        archive_files = list(rejected_dir.glob("rejected-*.json"))
        assert len(archive_files) == 1

        data = json.loads(archive_files[0].read_text())
        assert data["reason"] == "Not useful"
        assert len(data["entries"]) == 1

        # Verify pending cleaned up
        entries_after = load_pending_entries(pending_dir)
        assert len(entries_after) == 0


class TestMultipleEntryWorkflow:
    """Tests for workflows with multiple entries."""

    def test_partial_approval(self, tmp_path: Path) -> None:
        """Test approving some entries while leaving others."""
        pending_dir = tmp_path / "pending"
        pending_dir.mkdir()
        knowledge_dir = tmp_path / "knowledge"

        # Create file with 3 entries
        entries = [
            {"id": f"python/entry{i}", "content": {"rule": f"Rule {i}", "reasoning": "R"},
             "triggers": {"file_patterns": ["*.py"], "keywords": [], "contexts": []},
             "metadata": {"priority": 5, "enforcement": "recommended",
                         "confidence": 0.8, "source": "s"}}
            for i in range(3)
        ]
        (pending_dir / "session.json").write_text(json.dumps({
            "session_id": "test",
            "entries": entries,
        }))

        # Approve only entries 1 and 3
        approved = approve_entries([1, 3], pending_dir, knowledge_dir)
        assert len(approved) == 2

        # Entry 2 should still be pending
        remaining = load_pending_entries(pending_dir)
        assert len(remaining) == 1
        assert remaining[0].entry_id == "python/entry1"  # Entry indices are 0-based in id

    def test_mixed_approve_and_reject(self, tmp_path: Path) -> None:
        """Test approving some and rejecting others."""
        pending_dir = tmp_path / "pending"
        pending_dir.mkdir()
        knowledge_dir = tmp_path / "knowledge"
        rejected_dir = tmp_path / "rejected"

        # Create file with 3 entries
        entries = [
            {"id": f"python/entry{i}", "content": {"rule": f"Rule {i}", "reasoning": "R"},
             "triggers": {"file_patterns": ["*.py"], "keywords": [], "contexts": []},
             "metadata": {"priority": 5, "enforcement": "recommended",
                         "confidence": 0.8, "source": "s"}}
            for i in range(3)
        ]
        (pending_dir / "session.json").write_text(json.dumps({
            "session_id": "test",
            "entries": entries,
        }))

        # Approve entry 1
        approve_entries([1], pending_dir, knowledge_dir)

        # Reject entry 2 (now index 1 after removal)
        remaining = load_pending_entries(pending_dir)
        assert len(remaining) == 2

        reject_entries([1], "Not useful", pending_dir, rejected_dir)

        # One entry should remain
        final = load_pending_entries(pending_dir)
        assert len(final) == 1
