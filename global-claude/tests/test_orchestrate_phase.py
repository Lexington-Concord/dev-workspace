#!/usr/bin/env python3
"""
Unit tests for orchestrate_phase.py.

Tests:
- ValidationResult and ReviewResult dataclasses
- Project validation (run_project_checks)
- Phase plan validation (validate_phase_plan)
- Task parsing from issue body
- State handler functions
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from orchestrate_phase import (
    EXIT_BLOCKED,
    EXIT_SUCCESS,
    ImplementationResult,
    ReviewResult,
    ValidationResult,
    _handle_blocked,
    _handle_complete,
    _handle_pending,
    _handle_pre_validation,
    get_phase_number_from_labels,
    parse_tasks_from_issue,
    post_orchestration_status,
    pre_review_phase,
    run_project_checks,
    validate_phase_plan,
)
from orchestration_state import (
    PhaseState,
    create_initial_state,
)


class TestDataclasses:
    """Tests for result dataclasses."""

    def test_validation_result_passed(self) -> None:
        """Test ValidationResult for passed validation."""
        result = ValidationResult(
            passed=True,
            checks={"ruff": True, "mypy": True, "pytest": True},
            errors=[],
            warnings=[],
        )
        assert result.passed is True
        assert all(result.checks.values())
        assert len(result.errors) == 0

    def test_validation_result_failed(self) -> None:
        """Test ValidationResult for failed validation."""
        result = ValidationResult(
            passed=False,
            checks={"ruff": True, "mypy": False, "pytest": True},
            errors=["MyPy errors found"],
            warnings=["Consider adding type hints"],
        )
        assert result.passed is False
        assert result.checks["mypy"] is False
        assert len(result.errors) == 1
        assert len(result.warnings) == 1

    def test_review_result_approved(self) -> None:
        """Test ReviewResult for approved review."""
        result = ReviewResult(
            approved=True,
            findings_critical=0,
            findings_major=0,
            findings_low=2,
            findings_text="Minor suggestions",
            agent_id="agent-123",
        )
        assert result.approved is True
        assert result.findings_critical == 0
        assert result.agent_id == "agent-123"

    def test_review_result_rejected(self) -> None:
        """Test ReviewResult for rejected review."""
        result = ReviewResult(
            approved=False,
            findings_critical=2,
            findings_major=3,
            findings_low=5,
            findings_text="Critical issues found",
        )
        assert result.approved is False
        assert result.findings_critical == 2
        assert result.agent_id is None

    def test_implementation_result_success(self) -> None:
        """Test ImplementationResult for successful implementation."""
        result = ImplementationResult(
            success=True,
            tasks_completed=5,
            tasks_total=5,
            files_changed=["src/main.py", "tests/test_main.py"],
        )
        assert result.success is True
        assert result.tasks_completed == result.tasks_total
        assert len(result.files_changed) == 2
        assert result.error is None

    def test_implementation_result_partial(self) -> None:
        """Test ImplementationResult for partial implementation."""
        result = ImplementationResult(
            success=False,
            tasks_completed=3,
            tasks_total=5,
            files_changed=["src/main.py"],
            error="Task 4 failed: dependency not found",
        )
        assert result.success is False
        assert result.tasks_completed < result.tasks_total
        assert result.error is not None


class TestParseTasksFromIssue:
    """Tests for task parsing from issue body."""

    def test_parse_basic_tasks(self) -> None:
        """Test parsing basic task list."""
        body = """
## Phase 1: Setup

- [x] Create project structure
- [ ] Add dependencies
- [ ] Write initial tests
"""
        tasks = parse_tasks_from_issue(body)
        assert len(tasks) == 3
        assert tasks[0]["completed"] is True
        assert tasks[0]["description"] == "Create project structure"
        assert tasks[1]["completed"] is False
        assert tasks[2]["completed"] is False

    def test_parse_uppercase_x(self) -> None:
        """Test parsing tasks with uppercase X."""
        body = "- [X] Completed task"
        tasks = parse_tasks_from_issue(body)
        assert len(tasks) == 1
        assert tasks[0]["completed"] is True

    def test_parse_asterisk_bullets(self) -> None:
        """Test parsing tasks with asterisk bullets."""
        body = """
* [ ] Task with asterisk
* [x] Done task
"""
        tasks = parse_tasks_from_issue(body)
        assert len(tasks) == 2
        assert tasks[0]["completed"] is False
        assert tasks[1]["completed"] is True

    def test_parse_plus_bullets(self) -> None:
        """Test parsing tasks with plus bullets."""
        body = "+ [ ] Task with plus"
        tasks = parse_tasks_from_issue(body)
        assert len(tasks) == 1

    def test_parse_empty_body(self) -> None:
        """Test parsing empty body."""
        tasks = parse_tasks_from_issue("")
        assert len(tasks) == 0

    def test_parse_no_tasks(self) -> None:
        """Test parsing body without tasks."""
        body = """
## Description

This is a description without any checkboxes.

- Regular list item
- Another item
"""
        tasks = parse_tasks_from_issue(body)
        assert len(tasks) == 0

    def test_parse_indented_tasks(self) -> None:
        """Test parsing indented task items."""
        body = """
- [ ] Top level task
  - [ ] Nested task (should be parsed)
    - [ ] Double nested
"""
        tasks = parse_tasks_from_issue(body)
        assert len(tasks) == 3


class TestValidatePhasePlan:
    """Tests for phase plan validation."""

    def test_validate_empty_tasks(self) -> None:
        """Test validation fails for empty task list."""
        tasks: list[dict] = []
        body = "No tasks here"
        critical, _major, _low = validate_phase_plan(tasks, body)
        assert len(critical) == 1
        assert "No tasks found" in critical[0]

    def test_validate_short_descriptions(self) -> None:
        """Test validation warns about short task descriptions."""
        tasks = [
            {"description": "Fix bug", "completed": False},  # 7 chars
            {"description": "Test", "completed": False},  # 4 chars
        ]
        body = "Phase with short tasks"
        critical, major, _low = validate_phase_plan(tasks, body)
        assert len(critical) == 0
        assert len(major) >= 1
        assert "short descriptions" in major[0].lower()

    def test_validate_all_completed(self) -> None:
        """Test validation warns when all tasks complete."""
        tasks = [
            {"description": "Already done task one", "completed": True},
            {"description": "Already done task two", "completed": True},
        ]
        body = "Everything is done already"
        critical, major, _low = validate_phase_plan(tasks, body)
        assert len(critical) == 0
        assert any("already marked complete" in issue.lower() for issue in major)

    def test_validate_no_acceptance_criteria(self) -> None:
        """Test validation suggests acceptance criteria."""
        tasks = [{"description": "Implement the feature completely", "completed": False}]
        body = "Just do the thing"
        _critical, _major, low = validate_phase_plan(tasks, body)
        assert any("acceptance criteria" in issue.lower() for issue in low)

    def test_validate_no_testing_mention(self) -> None:
        """Test validation suggests testing requirements."""
        tasks = [{"description": "Build the user interface", "completed": False}]
        body = "Create a new UI component"
        _critical, _major, low = validate_phase_plan(tasks, body)
        assert any("test" in issue.lower() for issue in low)

    def test_validate_good_plan(self) -> None:
        """Test validation passes for a good plan."""
        tasks = [
            {"description": "Implement user authentication service", "completed": False},
            {"description": "Add unit tests for auth service", "completed": False},
            {"description": "Update API documentation", "completed": False},
        ]
        body = """
## Requirements

The authentication should meet the following criteria:
- Users can log in with email/password
- Sessions expire after 24 hours

## Testing

- Verify login flow works correctly
- Test session expiration
"""
        critical, major, _low = validate_phase_plan(tasks, body)
        assert len(critical) == 0
        assert len(major) == 0
        # May have low-priority suggestions, but no blockers


class TestGetPhaseNumberFromLabels:
    """Tests for extracting phase number from labels."""

    def test_extract_phase_number(self) -> None:
        """Test extracting phase number from labels."""
        labels = [
            {"name": "feature"},
            {"name": "phase:2"},
            {"name": "priority:high"},
        ]
        phase = get_phase_number_from_labels(labels)
        assert phase == 2

    def test_no_phase_label(self) -> None:
        """Test handling missing phase label."""
        labels = [
            {"name": "feature"},
            {"name": "priority:high"},
        ]
        phase = get_phase_number_from_labels(labels)
        assert phase is None

    def test_invalid_phase_number(self) -> None:
        """Test handling invalid phase number."""
        labels = [{"name": "phase:abc"}]
        phase = get_phase_number_from_labels(labels)
        assert phase is None

    def test_empty_labels(self) -> None:
        """Test handling empty labels list."""
        phase = get_phase_number_from_labels([])
        assert phase is None


class TestRunProjectChecks:
    """Tests for run_project_checks function."""

    def test_project_checks_all_pass(self) -> None:
        """Test project checks when all pass."""
        # Mock run_command to simulate passing checks
        with patch("orchestrate_phase.run_command") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
            result = run_project_checks()

        assert result.passed is True
        assert result.checks["ruff"] is True
        assert result.checks["mypy"] is True
        assert result.checks["pytest"] is True
        assert len(result.errors) == 0

    def test_project_checks_ruff_fails(self) -> None:
        """Test project checks when ruff fails."""

        def mock_run(cmd: list[str], **_kwargs: object) -> MagicMock:
            mock = MagicMock()
            if "ruff" in cmd:
                mock.returncode = 1
                mock.stdout = "error: line too long"
            else:
                mock.returncode = 0
                mock.stdout = ""
            return mock

        with patch("orchestrate_phase.run_command", side_effect=mock_run):
            result = run_project_checks()

        assert result.passed is False
        assert result.checks["ruff"] is False
        assert result.checks["mypy"] is True
        assert result.checks["pytest"] is True
        assert any("Ruff" in e for e in result.errors)

    def test_project_checks_all_fail(self) -> None:
        """Test project checks when all fail."""
        with patch("orchestrate_phase.run_command") as mock_run:
            mock_run.return_value = MagicMock(returncode=1, stdout="error", stderr="")
            result = run_project_checks()

        assert result.passed is False
        assert all(not v for v in result.checks.values())
        assert len(result.errors) == 3


class TestPreReviewPhase:
    """Tests for pre_review_phase function."""

    def test_pre_review_no_issue(self) -> None:
        """Test pre_review when issue fetch fails."""
        state = create_initial_state(42)

        with patch("orchestrate_phase.get_issue_details", return_value=None):
            result = pre_review_phase(state, repo="owner/repo")

        assert result.approved is False
        assert result.findings_critical == 1
        assert "Could not fetch issue" in result.findings_text

    def test_pre_review_empty_phase(self) -> None:
        """Test pre_review rejects empty phase."""
        state = create_initial_state(42)
        mock_issue = {
            "title": "Phase 1: Empty",
            "body": "No tasks here",
        }

        with patch("orchestrate_phase.get_issue_details", return_value=mock_issue):
            result = pre_review_phase(state, repo="owner/repo")

        assert result.approved is False
        assert result.findings_critical >= 1

    def test_pre_review_valid_phase(self) -> None:
        """Test pre_review approves valid phase."""
        state = create_initial_state(42)
        mock_issue = {
            "title": "Phase 1: Setup Authentication",
            "body": """
## Requirements

Implement basic auth. Users should be able to:
- Log in with credentials
- Test the authentication flow

## Tasks

- [ ] Create auth service with proper validation
- [ ] Add unit tests for auth service
- [ ] Update API documentation
""",
        }

        with patch("orchestrate_phase.get_issue_details", return_value=mock_issue):
            result = pre_review_phase(state, repo="owner/repo")

        assert result.approved is True
        assert result.findings_critical == 0


class TestStateHandlers:
    """Tests for state handler functions."""

    def test_handle_pending(self) -> None:
        """Test _handle_pending transitions to PRE_VALIDATION."""
        state = create_initial_state(42)
        result = _handle_pending(state, None, False)

        assert result == PhaseState.PRE_VALIDATION

    def test_handle_pre_validation_passes(self) -> None:
        """Test _handle_pre_validation on success."""
        state = create_initial_state(42)
        mock_issue = {"title": "Test", "body": "", "labels": []}

        with (
            patch("orchestrate_phase.get_issue_details", return_value=mock_issue),
            patch("orchestrate_phase.run_project_checks") as mock_checks,
        ):
            mock_checks.return_value = ValidationResult(
                passed=True,
                checks={"ruff": True, "mypy": True, "pytest": True},
                errors=[],
                warnings=[],
            )
            result = _handle_pre_validation(state, None, False)

        assert result == PhaseState.PRE_REVIEW
        assert "pre_validation" in state.checkpoints
        assert state.checkpoints["pre_validation"].passed is True

    def test_handle_pre_validation_fails(self) -> None:
        """Test _handle_pre_validation on failure returns BLOCKED."""
        state = create_initial_state(42)
        mock_issue = {"title": "Test", "body": "", "labels": []}

        with (
            patch("orchestrate_phase.get_issue_details", return_value=mock_issue),
            patch("orchestrate_phase.run_project_checks") as mock_checks,
        ):
            mock_checks.return_value = ValidationResult(
                passed=False,
                checks={"ruff": False, "mypy": True, "pytest": True},
                errors=["Ruff violations"],
                warnings=[],
            )
            result = _handle_pre_validation(state, None, False)

        assert isinstance(result, tuple)
        assert result[0] == PhaseState.BLOCKED
        assert "Ruff violations" in result[1]

    def test_handle_blocked_returns_exit_code(self) -> None:
        """Test _handle_blocked returns proper exit code."""
        state = create_initial_state(42)
        state.state = PhaseState.BLOCKED
        state.blocked_reason = "Tests failing"

        with patch("orchestrate_phase.post_orchestration_status"):
            result = _handle_blocked(state, None, True)  # dry_run=True to skip GitHub

        assert result == EXIT_BLOCKED

    def test_handle_complete_returns_success(self) -> None:
        """Test _handle_complete returns success exit code."""
        state = create_initial_state(42)
        state.state = PhaseState.COMPLETE
        state.tasks_completed = 5
        state.tasks_total = 5

        with (
            patch("orchestrate_phase.run_command") as mock_run,
            patch("orchestrate_phase.post_orchestration_status"),
        ):
            mock_run.return_value = MagicMock(returncode=0, stdout="")
            result = _handle_complete(state, None, True)

        assert result == EXIT_SUCCESS


class TestPostOrchestrationStatus:
    """Tests for post_orchestration_status function."""

    def test_post_status_success(self) -> None:
        """Test successful status posting."""
        state = create_initial_state(42)
        state.state = PhaseState.IMPLEMENTING

        with patch("orchestrate_phase.run_command") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout="")
            result = post_orchestration_status(
                state=state,
                stage="Pre-Validation",
                status="✅ PASSED",
                details="All checks passed",
                repo="owner/repo",
            )

        assert result is True
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert "gh" in args
        assert "issue" in args
        assert "comment" in args
        assert "42" in args

    def test_post_status_blocked_includes_resume(self) -> None:
        """Test that BLOCKED status includes resume instructions."""
        state = create_initial_state(42)
        state.state = PhaseState.BLOCKED
        state.blocked_reason = "Tests failing"

        with patch("orchestrate_phase.run_command") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout="")
            post_orchestration_status(
                state=state,
                stage="Pre-Validation",
                status="❌ BLOCKED",
                details="Tests failing",
                repo=None,
            )

        args = mock_run.call_args[0][0]
        body = args[args.index("--body") + 1]
        assert "Resume Instructions" in body
        assert "--resume" in body

    def test_post_status_failure(self) -> None:
        """Test handling of posting failure."""
        state = create_initial_state(42)

        with patch("orchestrate_phase.run_command") as mock_run:
            mock_run.return_value = MagicMock(returncode=1, stderr="Not authorized")
            result = post_orchestration_status(
                state=state,
                stage="Test",
                status="✅ PASSED",
                details="",
                repo=None,
            )

        assert result is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
