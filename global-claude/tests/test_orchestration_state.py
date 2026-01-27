#!/usr/bin/env python3
"""
Unit tests for orchestration_state.py.

Tests:
- PhaseState enum and transitions
- OrchestrationState dataclass
- Checkpoint management
- State validation and recovery
- Local file persistence
"""

import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from orchestration_state import (
    VALID_TRANSITIONS,
    Checkpoint,
    OrchestrationState,
    PhaseState,
    create_initial_state,
    delete_state_locally,
    load_state_locally,
    recover_state,
    save_state_locally,
    validate_state,
)


class TestPhaseState:
    """Tests for PhaseState enum."""

    def test_all_states_defined(self) -> None:
        """Verify all expected states exist."""
        expected_states = [
            "pending",
            "pre_validation",
            "pre_review",
            "implementing",
            "post_review",
            "fixing",
            "re_review",
            "complete",
            "blocked",
            "failed",
        ]
        actual_states = [s.value for s in PhaseState]
        assert sorted(actual_states) == sorted(expected_states)

    def test_valid_transitions_complete(self) -> None:
        """Verify all states have defined transitions."""
        for state in PhaseState:
            assert state in VALID_TRANSITIONS, f"Missing transitions for {state}"


class TestOrchestrationState:
    """Tests for OrchestrationState dataclass."""

    def test_create_initial_state(self) -> None:
        """Test creating initial state."""
        state = create_initial_state(42)

        assert state.issue_number == 42
        assert state.state == PhaseState.PENDING
        assert state.review_cycles == 0
        assert state.max_review_cycles == 3
        assert state.blocked_reason is None
        assert len(state.checkpoints) == 0
        assert len(state.agents_spawned) == 0

    def test_to_dict_and_from_dict(self) -> None:
        """Test round-trip serialization."""
        state = create_initial_state(42)
        state.state = PhaseState.IMPLEMENTING
        state.review_cycles = 2
        state.add_checkpoint("pre_validation", passed=True)

        # Convert to dict and back
        state_dict = state.to_dict()
        restored = OrchestrationState.from_dict(state_dict)

        assert restored.issue_number == 42
        assert restored.state == PhaseState.IMPLEMENTING
        assert restored.review_cycles == 2
        assert "pre_validation" in restored.checkpoints
        assert restored.checkpoints["pre_validation"].passed is True

    def test_can_transition_to_valid(self) -> None:
        """Test valid state transitions."""
        state = create_initial_state(42)

        # PENDING -> PRE_VALIDATION is valid
        assert state.can_transition_to(PhaseState.PRE_VALIDATION) is True

        # PENDING -> COMPLETE is not valid
        assert state.can_transition_to(PhaseState.COMPLETE) is False

    def test_transition_to_valid(self) -> None:
        """Test executing a valid transition."""
        state = create_initial_state(42)
        result = state.transition_to(PhaseState.PRE_VALIDATION)

        assert result is True
        assert state.state == PhaseState.PRE_VALIDATION

    def test_transition_to_invalid(self) -> None:
        """Test executing an invalid transition."""
        state = create_initial_state(42)
        result = state.transition_to(PhaseState.COMPLETE)

        assert result is False
        assert state.state == PhaseState.PENDING  # Unchanged

    def test_transition_to_blocked_requires_reason(self) -> None:
        """Test that BLOCKED state requires a reason."""
        state = create_initial_state(42)
        state.state = PhaseState.PRE_VALIDATION

        # Without reason - should fail
        result = state.transition_to(PhaseState.BLOCKED)
        assert result is False

        # With reason - should succeed
        result = state.transition_to(PhaseState.BLOCKED, reason="Test reason")
        assert result is True
        assert state.state == PhaseState.BLOCKED
        assert state.blocked_reason == "Test reason"

    def test_add_checkpoint(self) -> None:
        """Test adding checkpoints."""
        state = create_initial_state(42)

        state.add_checkpoint(
            "pre_validation",
            passed=True,
            agent_id="agent123",
            details={"checks": {"ruff": True, "mypy": True}},
        )

        assert "pre_validation" in state.checkpoints
        cp = state.checkpoints["pre_validation"]
        assert cp.passed is True
        assert cp.agent_id == "agent123"
        assert cp.details["checks"]["ruff"] is True

    def test_increment_review_cycle(self) -> None:
        """Test review cycle incrementing."""
        state = create_initial_state(42)
        state.max_review_cycles = 3

        # First 3 cycles should succeed
        assert state.increment_review_cycle() is True
        assert state.review_cycles == 1

        assert state.increment_review_cycle() is True
        assert state.review_cycles == 2

        assert state.increment_review_cycle() is True
        assert state.review_cycles == 3

        # 4th cycle should fail (exceeds max)
        assert state.increment_review_cycle() is False
        assert state.review_cycles == 4


class TestCheckpoint:
    """Tests for Checkpoint dataclass."""

    def test_checkpoint_creation(self) -> None:
        """Test creating a checkpoint."""
        cp = Checkpoint(
            passed=True,
            timestamp="2026-01-26T12:00:00+00:00",
            agent_id="agent123",
            error=None,
            details={"key": "value"},
        )

        assert cp.passed is True
        assert cp.agent_id == "agent123"
        assert cp.error is None
        assert cp.details["key"] == "value"

    def test_checkpoint_with_error(self) -> None:
        """Test checkpoint with error."""
        cp = Checkpoint(
            passed=False,
            timestamp="2026-01-26T12:00:00+00:00",
            error="Something went wrong",
        )

        assert cp.passed is False
        assert cp.error == "Something went wrong"


class TestStateValidation:
    """Tests for state validation."""

    def test_validate_valid_state(self) -> None:
        """Test validating a valid state."""
        state = create_initial_state(42)
        result = validate_state(state)

        assert result.valid is True
        assert len(result.errors) == 0

    def test_validate_invalid_issue_number(self) -> None:
        """Test validation fails for invalid issue number."""
        state = create_initial_state(0)
        result = validate_state(state)

        assert result.valid is False
        assert any("issue_number" in e for e in result.errors)

    def test_validate_invalid_timestamps(self) -> None:
        """Test validation catches invalid timestamps."""
        state = create_initial_state(42)
        state.started = "not-a-timestamp"

        result = validate_state(state)

        assert result.valid is False
        assert any("timestamp" in e for e in result.errors)

    def test_validate_blocked_without_reason(self) -> None:
        """Test validation warns about BLOCKED without reason."""
        state = create_initial_state(42)
        state.state = PhaseState.BLOCKED
        state.blocked_reason = None

        result = validate_state(state)

        # Should be valid but with warnings
        assert result.valid is True
        assert any("blocked_reason" in w for w in result.warnings)

    def test_validate_progress_consistency(self) -> None:
        """Test validation checks progress consistency."""
        state = create_initial_state(42)
        state.tasks_total = 5
        state.tasks_completed = 10  # More than total!

        result = validate_state(state)

        assert result.valid is False
        assert any("tasks_completed" in e for e in result.errors)


class TestStateRecovery:
    """Tests for state recovery."""

    def test_recover_invalid_timestamps(self) -> None:
        """Test recovering state with invalid timestamps."""
        state = create_initial_state(42)
        state.started = "invalid"
        state.updated = "also-invalid"

        validation = validate_state(state)
        assert not validation.valid

        recovered = recover_state(state, validation)

        # Timestamps should be fixed
        assert recovered.started != "invalid"
        assert recovered.updated != "also-invalid"

    def test_recover_blocked_without_reason(self) -> None:
        """Test recovering BLOCKED state without reason."""
        state = create_initial_state(42)
        state.state = PhaseState.BLOCKED
        state.blocked_reason = None

        validation = validate_state(state)
        recovered = recover_state(state, validation)

        assert recovered.blocked_reason is not None

    def test_recover_progress_overflow(self) -> None:
        """Test recovering state with progress overflow."""
        state = create_initial_state(42)
        state.tasks_total = 5
        state.tasks_completed = 10
        state.implementation_progress = 150

        validation = validate_state(state)
        recovered = recover_state(state, validation)

        assert recovered.tasks_completed == 5  # Clamped to total
        assert recovered.implementation_progress == 100  # Clamped to 100


class TestLocalPersistence:
    """Tests for local file persistence."""

    def test_save_and_load_state(self) -> None:
        """Test saving and loading state locally."""
        with (
            tempfile.TemporaryDirectory() as tmpdir,
            patch("orchestration_state.ORCHESTRATION_DIR", Path(tmpdir) / "orchestration"),
        ):
            state = create_initial_state(42)
            state.state = PhaseState.IMPLEMENTING
            state.review_cycles = 1

            # Save
            result = save_state_locally(state)
            assert result is True

            # Load
            loaded = load_state_locally(42)
            assert loaded is not None
            assert loaded.issue_number == 42
            assert loaded.state == PhaseState.IMPLEMENTING
            assert loaded.review_cycles == 1

    def test_load_nonexistent_state(self) -> None:
        """Test loading state that doesn't exist."""
        with (
            tempfile.TemporaryDirectory() as tmpdir,
            patch(
                "orchestration_state.ORCHESTRATION_DIR",
                Path(tmpdir) / "orchestration",
            ),
        ):
            loaded = load_state_locally(99999)
            assert loaded is None

    def test_delete_state(self) -> None:
        """Test deleting local state."""
        with (
            tempfile.TemporaryDirectory() as tmpdir,
            patch(
                "orchestration_state.ORCHESTRATION_DIR",
                Path(tmpdir) / "orchestration",
            ),
        ):
            state = create_initial_state(42)
            save_state_locally(state)

            # Verify it exists
            assert load_state_locally(42) is not None

            # Delete
            result = delete_state_locally(42)
            assert result is True

            # Verify it's gone
            assert load_state_locally(42) is None


class TestStateTransitionWorkflow:
    """Tests for complete workflow state transitions."""

    def test_happy_path_workflow(self) -> None:
        """Test the happy path through all states."""
        state = create_initial_state(42)

        # PENDING -> PRE_VALIDATION
        assert state.transition_to(PhaseState.PRE_VALIDATION)
        assert state.state == PhaseState.PRE_VALIDATION

        # PRE_VALIDATION -> PRE_REVIEW
        assert state.transition_to(PhaseState.PRE_REVIEW)
        assert state.state == PhaseState.PRE_REVIEW

        # PRE_REVIEW -> IMPLEMENTING
        assert state.transition_to(PhaseState.IMPLEMENTING)
        assert state.state == PhaseState.IMPLEMENTING

        # IMPLEMENTING -> POST_REVIEW
        assert state.transition_to(PhaseState.POST_REVIEW)
        assert state.state == PhaseState.POST_REVIEW

        # POST_REVIEW -> COMPLETE (no issues)
        assert state.transition_to(PhaseState.COMPLETE)
        assert state.state == PhaseState.COMPLETE

    def test_fix_cycle_workflow(self) -> None:
        """Test workflow with fix cycles."""
        state = create_initial_state(42)
        state.state = PhaseState.POST_REVIEW

        # POST_REVIEW -> FIXING (issues found)
        assert state.transition_to(PhaseState.FIXING)
        assert state.state == PhaseState.FIXING

        # FIXING -> RE_REVIEW
        assert state.increment_review_cycle()
        assert state.transition_to(PhaseState.RE_REVIEW)
        assert state.state == PhaseState.RE_REVIEW

        # RE_REVIEW -> FIXING (more issues)
        assert state.transition_to(PhaseState.FIXING)

        # FIXING -> RE_REVIEW
        assert state.increment_review_cycle()
        assert state.transition_to(PhaseState.RE_REVIEW)

        # RE_REVIEW -> COMPLETE (finally clean)
        assert state.transition_to(PhaseState.COMPLETE)
        assert state.state == PhaseState.COMPLETE
        assert state.review_cycles == 2

    def test_blocked_and_resume(self) -> None:
        """Test blocking and resuming."""
        state = create_initial_state(42)
        state.state = PhaseState.PRE_VALIDATION

        # Block due to validation failure
        assert state.transition_to(PhaseState.BLOCKED, reason="Tests failing")
        assert state.state == PhaseState.BLOCKED
        assert state.blocked_reason == "Tests failing"

        # Resume from BLOCKED -> PRE_VALIDATION
        assert state.transition_to(PhaseState.PRE_VALIDATION)
        assert state.state == PhaseState.PRE_VALIDATION
        assert state.blocked_reason is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
