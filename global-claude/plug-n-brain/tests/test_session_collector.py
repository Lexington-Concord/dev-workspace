"""Tests for session_collector module."""

from __future__ import annotations

from pathlib import Path

from session_collector import (
    PatternCandidate,
    RuffViolation,
    SessionContext,
    aggregate_violations,
    format_context_for_extraction,
    parse_ruff_violations,
)


class TestParseRuffViolations:
    """Tests for parse_ruff_violations function."""

    def test_parse_single_violation(self) -> None:
        """Test parsing a single ruff violation."""
        output = "app/main.py:10:5: ANN401 Dynamically typed expressions disallowed"
        violations = parse_ruff_violations(output)

        assert len(violations) == 1
        assert violations[0].file == Path("app/main.py")
        assert violations[0].line == 10
        assert violations[0].column == 5
        assert violations[0].code == "ANN401"
        assert "Dynamically typed" in violations[0].message

    def test_parse_multiple_violations(self, sample_ruff_output: str) -> None:
        """Test parsing multiple ruff violations."""
        violations = parse_ruff_violations(sample_ruff_output)

        assert len(violations) == 5
        codes = [v.code for v in violations]
        assert codes.count("ANN401") == 2
        assert codes.count("EM101") == 2
        assert codes.count("E501") == 1

    def test_parse_empty_output(self) -> None:
        """Test parsing empty output returns empty list."""
        violations = parse_ruff_violations("")
        assert violations == []

    def test_parse_non_matching_output(self) -> None:
        """Test non-ruff output is ignored."""
        output = "Some random text\nNot a ruff violation"
        violations = parse_ruff_violations(output)
        assert violations == []

    def test_violation_to_dict(self) -> None:
        """Test RuffViolation.to_dict serialization."""
        violation = RuffViolation(
            file=Path("test.py"),
            line=10,
            column=5,
            code="ANN401",
            message="Test message",
        )
        data = violation.to_dict()

        assert data["file"] == "test.py"
        assert data["line"] == 10
        assert data["column"] == 5
        assert data["code"] == "ANN401"
        assert data["message"] == "Test message"


class TestAggregateViolations:
    """Tests for aggregate_violations function."""

    def test_aggregate_by_code(self, sample_ruff_output: str) -> None:
        """Test violations are aggregated by code."""
        violations = parse_ruff_violations(sample_ruff_output)
        candidates = aggregate_violations(violations, min_count=2)

        assert len(candidates) == 2  # Only ANN401 and EM101 have 2+ occurrences
        codes = [c.violation_code for c in candidates]
        assert "ANN401" in codes
        assert "EM101" in codes
        assert "E501" not in codes  # Only 1 occurrence

    def test_min_count_threshold(self, sample_ruff_output: str) -> None:
        """Test min_count filters out low-count violations."""
        violations = parse_ruff_violations(sample_ruff_output)

        # With min_count=1, all unique codes appear
        all_candidates = aggregate_violations(violations, min_count=1)
        assert len(all_candidates) == 3

        # With min_count=3, only EM101 would appear... but it only has 2
        high_threshold = aggregate_violations(violations, min_count=3)
        assert len(high_threshold) == 0

    def test_sorted_by_count_descending(self, sample_ruff_output: str) -> None:
        """Test candidates are sorted by count (highest first)."""
        violations = parse_ruff_violations(sample_ruff_output)
        candidates = aggregate_violations(violations, min_count=1)

        counts = [c.count for c in candidates]
        assert counts == sorted(counts, reverse=True)

    def test_examples_limited_to_five(self) -> None:
        """Test examples are limited to 5 per candidate."""
        # Create 10 violations with same code
        violations = [
            RuffViolation(
                file=Path(f"file{i}.py"),
                line=i,
                column=1,
                code="ANN401",
                message="Test",
            )
            for i in range(10)
        ]

        candidates = aggregate_violations(violations, min_count=1)

        assert len(candidates) == 1
        assert candidates[0].count == 10
        assert len(candidates[0].examples) == 5

    def test_pattern_candidate_to_dict(self) -> None:
        """Test PatternCandidate.to_dict serialization."""
        candidate = PatternCandidate(
            violation_code="ANN401",
            count=3,
            message="Test message",
            examples=["file1.py:10", "file2.py:20"],
            files=["file1.py", "file2.py"],
        )
        data = candidate.to_dict()

        assert data["violation_code"] == "ANN401"
        assert data["count"] == 3
        assert data["message"] == "Test message"
        assert len(data["examples"]) == 2


class TestSessionContext:
    """Tests for SessionContext dataclass."""

    def test_to_dict_serialization(self) -> None:
        """Test SessionContext.to_dict serialization."""
        context = SessionContext(
            files_edited=[Path("file1.py"), Path("file2.py")],
            ruff_violations=[
                RuffViolation(Path("file1.py"), 10, 5, "ANN401", "Test")
            ],
            review_feedback=["Good job"],
            git_diff_summary="+10 -5",
        )
        data = context.to_dict()

        assert data["files_edited"] == ["file1.py", "file2.py"]
        assert len(data["ruff_violations"]) == 1
        assert data["review_feedback"] == ["Good job"]
        assert data["git_diff_summary"] == "+10 -5"
        assert "timestamp" in data


class TestFormatContextForExtraction:
    """Tests for format_context_for_extraction function."""

    def test_format_with_files_and_violations(self, sample_ruff_output: str) -> None:
        """Test formatting context with files and violations."""
        violations = parse_ruff_violations(sample_ruff_output)
        context = SessionContext(
            files_edited=[Path("app/main.py")],
            ruff_violations=violations,
            git_diff_summary="1 file changed, 10 insertions(+)",
        )

        formatted = format_context_for_extraction(context)

        assert "## Files Edited" in formatted
        assert "app/main.py" in formatted
        assert "## Git Changes Summary" in formatted
        assert "## Ruff Violations Found" in formatted
        assert "ANN401" in formatted
        assert "EM101" in formatted

    def test_format_empty_context(self) -> None:
        """Test formatting empty context."""
        context = SessionContext()
        formatted = format_context_for_extraction(context)

        assert "No significant session activity" in formatted

    def test_format_with_review_feedback(self) -> None:
        """Test formatting context with review feedback."""
        context = SessionContext(
            review_feedback=["Consider using type hints", "Add tests"],
        )

        formatted = format_context_for_extraction(context)

        assert "## Review Feedback" in formatted
        assert "Consider using type hints" in formatted
        assert "Add tests" in formatted
