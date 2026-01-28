#!/usr/bin/env python3
"""
Orchestration State Management.

Defines the state machine for phase orchestration and handles state persistence
to both GitHub issue comments and local JSON files.

State Flow:
    PENDING → PRE_VALIDATION → PRE_REVIEW → IMPLEMENTING → POST_REVIEW
                ↓               ↓              ↓             ↓
            BLOCKED         BLOCKED        BLOCKED       FIXING
                                                          ↓
                                                      RE_REVIEW
                                                          ↓
                                                      COMPLETE
"""

import json
import logging
import re
import subprocess
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s",
)

# Constants
ORCHESTRATION_DIR = Path.home() / ".claude" / "orchestration"
STATE_COMMENT_MARKER = "<!-- ORCHESTRATION_STATE"
STATE_COMMENT_END = "-->"
PROGRESS_MAX = 100  # Maximum progress percentage


class PhaseState(Enum):
    """States in the orchestration workflow."""

    PENDING = "pending"  # Issue created, not started
    PRE_VALIDATION = "pre_validation"  # Running prerequisite checks
    PRE_REVIEW = "pre_review"  # Reviewing phase plan
    IMPLEMENTING = "implementing"  # Executing phase tasks
    POST_REVIEW = "post_review"  # Reviewing implementation
    FIXING = "fixing"  # Addressing review feedback
    RE_REVIEW = "re_review"  # Re-reviewing after fixes
    COMPLETE = "complete"  # All checks passed
    BLOCKED = "blocked"  # User input required
    FAILED = "failed"  # Unrecoverable error


# Valid state transitions
VALID_TRANSITIONS: dict[PhaseState, list[PhaseState]] = {
    PhaseState.PENDING: [PhaseState.PRE_VALIDATION],
    PhaseState.PRE_VALIDATION: [PhaseState.PRE_REVIEW, PhaseState.BLOCKED],
    PhaseState.PRE_REVIEW: [PhaseState.IMPLEMENTING, PhaseState.BLOCKED],
    PhaseState.IMPLEMENTING: [PhaseState.POST_REVIEW, PhaseState.BLOCKED],
    PhaseState.POST_REVIEW: [PhaseState.FIXING, PhaseState.COMPLETE, PhaseState.BLOCKED],
    PhaseState.FIXING: [PhaseState.RE_REVIEW, PhaseState.BLOCKED],
    PhaseState.RE_REVIEW: [PhaseState.FIXING, PhaseState.COMPLETE, PhaseState.BLOCKED],
    PhaseState.BLOCKED: [
        PhaseState.PRE_VALIDATION,
        PhaseState.PRE_REVIEW,
        PhaseState.IMPLEMENTING,
        PhaseState.POST_REVIEW,
        PhaseState.FIXING,
        PhaseState.RE_REVIEW,
    ],
    PhaseState.COMPLETE: [],
    PhaseState.FAILED: [],
}


@dataclass
class Checkpoint:
    """A checkpoint for a specific stage."""

    passed: bool
    timestamp: str
    agent_id: str | None = None
    error: str | None = None
    details: dict = field(default_factory=dict)


@dataclass
class TaskRecord:
    """Record of a task from the phase issue."""

    index: int
    description: str
    completed: bool
    error: str | None = None
    started_at: str | None = None
    completed_at: str | None = None


@dataclass
class OrchestrationState:
    """Complete orchestration state for a phase."""

    issue_number: int
    state: PhaseState
    started: str
    updated: str
    checkpoints: dict[str, Checkpoint] = field(default_factory=dict)
    review_cycles: int = 0
    max_review_cycles: int = 3
    agents_spawned: list[str] = field(default_factory=list)
    blocked_reason: str | None = None
    implementation_progress: int = 0  # 0-100 percentage
    tasks_total: int = 0
    tasks_completed: int = 0
    # Phase 3: Task tracking for implementation stage
    current_task_index: int = 0  # Index of task currently being executed
    task_records: list[TaskRecord] = field(default_factory=list)
    last_checkpoint_at: str | None = None
    checkpoint_interval_seconds: int = 300  # 5 minutes default
    # Phase 5: Commit signoff automation
    auto_approve: bool = False  # Skip commit signoff prompt (for CI/automation)

    def to_dict(self) -> dict:
        """Convert state to dictionary for JSON serialization."""
        data = asdict(self)
        data["state"] = self.state.value
        # Convert checkpoints to plain dicts
        data["checkpoints"] = {k: asdict(v) for k, v in self.checkpoints.items()}
        # Convert task records to plain dicts
        data["task_records"] = [asdict(t) for t in self.task_records]
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "OrchestrationState":
        """Create state from dictionary."""
        # Convert state string to enum
        data["state"] = PhaseState(data["state"])
        # Convert checkpoint dicts to Checkpoint objects
        if "checkpoints" in data:
            data["checkpoints"] = {k: Checkpoint(**v) for k, v in data["checkpoints"].items()}
        # Convert task record dicts to TaskRecord objects
        if "task_records" in data:
            data["task_records"] = [TaskRecord(**t) for t in data["task_records"]]
        return cls(**data)

    def can_transition_to(self, new_state: PhaseState) -> bool:
        """Check if transition to new state is valid."""
        return new_state in VALID_TRANSITIONS.get(self.state, [])

    def transition_to(self, new_state: PhaseState, reason: str | None = None) -> bool:
        """Transition to a new state if valid.

        Args:
            new_state: The state to transition to
            reason: Optional reason (required for BLOCKED state)

        Returns:
            True if transition succeeded, False otherwise
        """
        if not self.can_transition_to(new_state):
            logging.error(f"Invalid state transition: {self.state.value} → {new_state.value}")
            return False

        if new_state == PhaseState.BLOCKED and not reason:
            logging.error("BLOCKED state requires a reason")
            return False

        self.state = new_state
        self.updated = datetime.now(UTC).isoformat()

        if new_state == PhaseState.BLOCKED:
            self.blocked_reason = reason
        else:
            self.blocked_reason = None

        logging.info(f"State transition: → {new_state.value}")
        return True

    def add_checkpoint(
        self,
        stage: str,
        passed: bool,
        agent_id: str | None = None,
        error: str | None = None,
        details: dict | None = None,
    ) -> None:
        """Add or update a checkpoint for a stage."""
        self.checkpoints[stage] = Checkpoint(
            passed=passed,
            timestamp=datetime.now(UTC).isoformat(),
            agent_id=agent_id,
            error=error,
            details=details or {},
        )
        self.updated = datetime.now(UTC).isoformat()

    def increment_review_cycle(self) -> bool:
        """Increment review cycle counter.

        Returns:
            True if within limit, False if limit exceeded
        """
        self.review_cycles += 1
        self.updated = datetime.now(UTC).isoformat()
        return self.review_cycles <= self.max_review_cycles

    def load_tasks(self, tasks: list[dict]) -> None:
        """Load tasks from parsed issue body.

        Args:
            tasks: List of dicts with 'description' and 'completed' keys
        """
        self.task_records = [
            TaskRecord(
                index=i,
                description=task["description"],
                completed=task["completed"],
            )
            for i, task in enumerate(tasks)
        ]
        self.tasks_total = len(tasks)
        self.tasks_completed = sum(1 for t in self.task_records if t.completed)
        self.update_progress()
        self.updated = datetime.now(UTC).isoformat()

    def get_next_incomplete_task(self) -> TaskRecord | None:
        """Get the next incomplete task.

        Returns:
            Next TaskRecord to execute, or None if all complete
        """
        for task in self.task_records:
            if not task.completed:
                return task
        return None

    def mark_task_started(self, index: int) -> None:
        """Mark a task as started.

        Args:
            index: Task index to mark
        """
        if 0 <= index < len(self.task_records):
            self.task_records[index].started_at = datetime.now(UTC).isoformat()
            self.current_task_index = index
            self.updated = datetime.now(UTC).isoformat()

    def mark_task_completed(self, index: int) -> None:
        """Mark a task as completed.

        Args:
            index: Task index to mark
        """
        if 0 <= index < len(self.task_records):
            self.task_records[index].completed = True
            self.task_records[index].completed_at = datetime.now(UTC).isoformat()
            self.tasks_completed = sum(1 for t in self.task_records if t.completed)
            self.update_progress()
            self.updated = datetime.now(UTC).isoformat()

    def mark_task_failed(self, index: int, error: str) -> None:
        """Mark a task as failed with error.

        Args:
            index: Task index to mark
            error: Error message describing the failure
        """
        if 0 <= index < len(self.task_records):
            self.task_records[index].error = error
            self.updated = datetime.now(UTC).isoformat()

    def update_progress(self) -> None:
        """Update implementation_progress based on task completion."""
        if self.tasks_total > 0:
            self.implementation_progress = int(self.tasks_completed / self.tasks_total * PROGRESS_MAX)
        else:
            self.implementation_progress = 0

    def should_checkpoint(self) -> bool:
        """Check if a checkpoint should be saved based on time elapsed.

        Returns:
            True if checkpoint_interval_seconds has passed since last checkpoint
        """
        if self.last_checkpoint_at is None:
            return True

        try:
            last = datetime.fromisoformat(self.last_checkpoint_at.replace("Z", "+00:00"))
            now = datetime.now(UTC)
            elapsed = (now - last).total_seconds()
        except (ValueError, AttributeError):
            return True
        else:
            return elapsed >= self.checkpoint_interval_seconds

    def record_checkpoint(self) -> None:
        """Record that a checkpoint was saved."""
        self.last_checkpoint_at = datetime.now(UTC).isoformat()
        self.updated = datetime.now(UTC).isoformat()


def create_initial_state(issue_number: int) -> OrchestrationState:
    """Create a new orchestration state for an issue."""
    now = datetime.now(UTC).isoformat()
    return OrchestrationState(
        issue_number=issue_number,
        state=PhaseState.PENDING,
        started=now,
        updated=now,
    )


# --- Local File Persistence ---


def get_local_state_path(issue_number: int) -> Path:
    """Get the local state file path for an issue."""
    return ORCHESTRATION_DIR / f"{issue_number}.json"


def save_state_locally(state: OrchestrationState) -> bool:
    """Save state to local JSON file.

    Args:
        state: The orchestration state to save

    Returns:
        True if saved successfully, False otherwise
    """
    try:
        ORCHESTRATION_DIR.mkdir(parents=True, exist_ok=True)
        state_path = get_local_state_path(state.issue_number)
        with open(state_path, "w") as f:
            json.dump(state.to_dict(), f, indent=2)
        logging.debug(f"Saved state locally: {state_path}")
    except OSError:
        logging.exception("Failed to save state locally")
        return False
    else:
        return True


def load_state_locally(issue_number: int) -> OrchestrationState | None:
    """Load state from local JSON file.

    Args:
        issue_number: The GitHub issue number

    Returns:
        OrchestrationState if found and valid, None otherwise
    """
    state_path = get_local_state_path(issue_number)
    if not state_path.exists():
        logging.debug(f"No local state found for issue {issue_number}")
        return None

    try:
        with open(state_path) as f:
            data = json.load(f)
        return OrchestrationState.from_dict(data)
    except (json.JSONDecodeError, OSError, KeyError, TypeError):
        logging.exception("Failed to load local state")
        return None


def delete_state_locally(issue_number: int) -> bool:
    """Delete local state file.

    Args:
        issue_number: The GitHub issue number

    Returns:
        True if deleted (or didn't exist), False on error
    """
    state_path = get_local_state_path(issue_number)
    try:
        if state_path.exists():
            state_path.unlink()
            logging.debug(f"Deleted local state: {state_path}")
    except OSError:
        logging.exception("Failed to delete local state")
        return False
    else:
        return True


# --- GitHub Issue Persistence ---


def run_gh_command(args: list[str]) -> subprocess.CompletedProcess:
    """Run a gh CLI command."""
    cmd = ["gh", *args]
    logging.debug(f"Running: {' '.join(cmd)}")
    return subprocess.run(cmd, capture_output=True, text=True, check=False)  # noqa: S603 - gh is a trusted CLI


def get_issue_comments(issue_number: int, repo: str | None = None) -> list[dict]:
    """Fetch comments from a GitHub issue.

    Args:
        issue_number: The issue number
        repo: Optional repo in owner/repo format

    Returns:
        List of comment dictionaries with 'id' and 'body' keys
    """
    args = ["issue", "view", str(issue_number), "--json", "comments"]
    if repo:
        args.extend(["--repo", repo])

    result = run_gh_command(args)
    if result.returncode != 0:
        logging.error(f"Failed to fetch issue comments: {result.stderr}")
        return []

    try:
        data = json.loads(result.stdout)
        return data.get("comments", [])
    except json.JSONDecodeError:
        logging.exception("Failed to parse issue comments JSON")
        return []


def find_state_comment(comments: list[dict]) -> tuple[str | None, dict | None]:
    """Find orchestration state comment in issue comments.

    Args:
        comments: List of comment dictionaries

    Returns:
        Tuple of (comment_id, parsed_state_dict) or (None, None) if not found
    """
    for comment in comments:
        body = comment.get("body", "")
        if STATE_COMMENT_MARKER in body:
            # Extract JSON from comment
            match = re.search(
                rf"{re.escape(STATE_COMMENT_MARKER)}\s*\n(.*?)\n\s*{re.escape(STATE_COMMENT_END)}",
                body,
                re.DOTALL,
            )
            if match:
                try:
                    state_data = json.loads(match.group(1))
                    return comment.get("id"), state_data
                except json.JSONDecodeError:
                    logging.warning("Found state comment but JSON is invalid")
    return None, None


def format_state_comment(state: OrchestrationState) -> str:
    """Format state as a GitHub comment."""
    state_json = json.dumps(state.to_dict(), indent=2)
    return f"""{STATE_COMMENT_MARKER}
{state_json}
{STATE_COMMENT_END}

**Orchestration Status**: {state.state.value.upper()}

_Last updated: {state.updated}_
_Do not edit this comment manually._
"""


def save_state_to_github(state: OrchestrationState, repo: str | None = None) -> bool:
    """Save state to GitHub issue as a comment.

    Creates a new comment or updates existing state comment.

    Args:
        state: The orchestration state to save
        repo: Optional repo in owner/repo format

    Returns:
        True if saved successfully, False otherwise
    """
    comments = get_issue_comments(state.issue_number, repo)
    comment_id, _ = find_state_comment(comments)
    comment_body = format_state_comment(state)

    if comment_id:
        # Update existing comment
        args = ["api", f"repos/{{owner}}/{{repo}}/issues/comments/{comment_id}"]
        if repo:
            owner, repo_name = repo.split("/")
            args = ["api", f"repos/{owner}/{repo_name}/issues/comments/{comment_id}"]
        args.extend(["-X", "PATCH", "-f", f"body={comment_body}"])
    else:
        # Create new comment
        args = ["issue", "comment", str(state.issue_number), "--body", comment_body]
        if repo:
            args.extend(["--repo", repo])

    result = run_gh_command(args)
    if result.returncode != 0:
        logging.error(f"Failed to save state to GitHub: {result.stderr}")
        return False

    logging.debug(f"Saved state to GitHub issue #{state.issue_number}")
    return True


def load_state_from_github(issue_number: int, repo: str | None = None) -> OrchestrationState | None:
    """Load state from GitHub issue comment.

    Args:
        issue_number: The GitHub issue number
        repo: Optional repo in owner/repo format

    Returns:
        OrchestrationState if found and valid, None otherwise
    """
    comments = get_issue_comments(issue_number, repo)
    _, state_data = find_state_comment(comments)

    if state_data is None:
        logging.debug(f"No orchestration state found in issue #{issue_number}")
        return None

    try:
        return OrchestrationState.from_dict(state_data)
    except (KeyError, TypeError, ValueError):
        logging.exception("Failed to parse state from GitHub")
        return None


# --- Combined Persistence ---


def save_state(state: OrchestrationState, repo: str | None = None) -> bool:
    """Save state to both local file and GitHub.

    Args:
        state: The orchestration state to save
        repo: Optional repo in owner/repo format

    Returns:
        True if at least local save succeeded
    """
    local_success = save_state_locally(state)
    github_success = save_state_to_github(state, repo)

    if not local_success:
        logging.error("Failed to save state locally (critical)")
        return False

    if not github_success:
        logging.warning("Failed to save state to GitHub (will retry)")

    return True


def load_state(issue_number: int, repo: str | None = None, prefer_github: bool = True) -> OrchestrationState | None:
    """Load state from GitHub or local file.

    Args:
        issue_number: The GitHub issue number
        repo: Optional repo in owner/repo format
        prefer_github: If True, try GitHub first; otherwise, prefer local

    Returns:
        OrchestrationState if found, None otherwise
    """
    if prefer_github:
        state = load_state_from_github(issue_number, repo)
        if state:
            # Sync to local
            save_state_locally(state)
            return state

    # Fall back to local
    state = load_state_locally(issue_number)
    if state:
        return state

    # Try GitHub if we haven't yet
    if not prefer_github:
        state = load_state_from_github(issue_number, repo)
        if state:
            save_state_locally(state)
            return state

    return None


def state_exists(issue_number: int, repo: str | None = None) -> bool:
    """Check if orchestration state exists for an issue.

    Args:
        issue_number: The GitHub issue number
        repo: Optional repo in owner/repo format

    Returns:
        True if state exists (locally or on GitHub)
    """
    # Check local first (faster)
    if get_local_state_path(issue_number).exists():
        return True

    # Check GitHub
    comments = get_issue_comments(issue_number, repo)
    _, state_data = find_state_comment(comments)
    return state_data is not None


# --- State Validation & Recovery ---

# Schema version for future migrations
STATE_SCHEMA_VERSION = 1


class StateValidationError(Exception):
    """Error during state validation."""

    def __init__(self, message: str, recoverable: bool = False) -> None:
        super().__init__(message)
        self.recoverable = recoverable


@dataclass
class StateValidationResult:
    """Result of state validation."""

    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    recoverable: bool = True


def _validate_required_fields(state: OrchestrationState, errors: list[str]) -> None:
    """Validate required fields are present."""
    if not state.issue_number or state.issue_number <= 0:
        errors.append("Invalid or missing issue_number")
    if not isinstance(state.state, PhaseState):
        errors.append(f"Invalid state type: {type(state.state)}")


def _validate_timestamps(state: OrchestrationState, errors: list[str]) -> None:
    """Validate timestamp fields."""
    try:
        datetime.fromisoformat(state.started.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        errors.append(f"Invalid started timestamp: {state.started}")

    try:
        datetime.fromisoformat(state.updated.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        errors.append(f"Invalid updated timestamp: {state.updated}")


def _validate_review_cycles(state: OrchestrationState, errors: list[str], warnings: list[str]) -> None:
    """Validate review cycle counts."""
    if state.review_cycles < 0:
        errors.append(f"Negative review_cycles: {state.review_cycles}")
    if state.review_cycles > state.max_review_cycles:
        warnings.append(f"review_cycles ({state.review_cycles}) exceeds max ({state.max_review_cycles})")


def _validate_progress(state: OrchestrationState, errors: list[str], warnings: list[str]) -> None:
    """Validate progress counters."""
    if state.tasks_total > 0:
        if state.tasks_completed > state.tasks_total:
            errors.append(f"tasks_completed ({state.tasks_completed}) > tasks_total ({state.tasks_total})")
        if state.implementation_progress < 0 or state.implementation_progress > PROGRESS_MAX:
            warnings.append(f"implementation_progress out of range: {state.implementation_progress}")


def _validate_blocked_state(state: OrchestrationState, warnings: list[str]) -> None:
    """Validate blocked state has reason."""
    if state.state == PhaseState.BLOCKED and not state.blocked_reason:
        warnings.append("BLOCKED state without blocked_reason")


def _validate_checkpoints(state: OrchestrationState, errors: list[str], warnings: list[str]) -> None:
    """Validate checkpoint consistency."""
    for stage, checkpoint in state.checkpoints.items():
        if not isinstance(checkpoint, Checkpoint):
            errors.append(f"Invalid checkpoint for {stage}: {type(checkpoint)}")
            continue
        try:
            datetime.fromisoformat(checkpoint.timestamp.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            warnings.append(f"Invalid timestamp in checkpoint {stage}")


def _validate_state_consistency(state: OrchestrationState, warnings: list[str]) -> None:
    """Validate state is consistent with checkpoints."""
    if state.state == PhaseState.IMPLEMENTING:
        if "pre_validation" not in state.checkpoints:
            warnings.append("IMPLEMENTING state but no pre_validation checkpoint")
        if "pre_review" not in state.checkpoints:
            warnings.append("IMPLEMENTING state but no pre_review checkpoint")


def validate_state(state: OrchestrationState) -> StateValidationResult:
    """Validate orchestration state for consistency and correctness.

    Checks:
    1. Required fields are present and valid
    2. State is a valid PhaseState
    3. Timestamps are valid ISO format
    4. Review cycles don't exceed max
    5. Checkpoints are consistent with current state

    Args:
        state: The state to validate

    Returns:
        StateValidationResult with errors and warnings
    """
    errors: list[str] = []
    warnings: list[str] = []

    _validate_required_fields(state, errors)
    _validate_timestamps(state, errors)
    _validate_review_cycles(state, errors, warnings)
    _validate_progress(state, errors, warnings)
    _validate_blocked_state(state, warnings)
    _validate_checkpoints(state, errors, warnings)
    _validate_state_consistency(state, warnings)

    return StateValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        recoverable=len(errors) == 0
        or all("timestamp" in e or "progress" in e or "tasks_completed" in e for e in errors),
    )


def _recover_timestamps(state: OrchestrationState, validation: StateValidationResult, now: str) -> bool:
    """Fix invalid timestamps. Returns True if any recovery made."""
    recovered = False
    for error in validation.errors:
        if "started timestamp" in error:
            state.started = now
            recovered = True
            logging.warning("Recovered: Reset started timestamp")
        if "updated timestamp" in error:
            state.updated = now
            recovered = True
            logging.warning("Recovered: Reset updated timestamp")
    return recovered


def _recover_progress(state: OrchestrationState) -> bool:
    """Fix invalid progress counters. Returns True if any recovery made."""
    recovered = False
    if state.tasks_completed > state.tasks_total and state.tasks_total > 0:
        state.tasks_completed = state.tasks_total
        recovered = True
        logging.warning("Recovered: Clamped tasks_completed to tasks_total")

    if state.implementation_progress < 0:
        state.implementation_progress = 0
        recovered = True
        logging.warning("Recovered: Reset negative implementation_progress")
    elif state.implementation_progress > PROGRESS_MAX:
        state.implementation_progress = PROGRESS_MAX
        recovered = True
        logging.warning("Recovered: Clamped implementation_progress to 100")
    return recovered


def _recover_blocked_reason(state: OrchestrationState) -> bool:
    """Add missing blocked reason. Returns True if any recovery made."""
    if state.state == PhaseState.BLOCKED and not state.blocked_reason:
        state.blocked_reason = "Unknown (recovered from corrupted state)"
        logging.warning("Recovered: Added missing blocked_reason")
        return True
    return False


def _recover_review_cycles(state: OrchestrationState) -> bool:
    """Clamp review cycles to max. Returns True if any recovery made."""
    if state.review_cycles > state.max_review_cycles:
        state.review_cycles = state.max_review_cycles
        logging.warning("Recovered: Clamped review_cycles to max")
        return True
    return False


def recover_state(state: OrchestrationState, validation: StateValidationResult) -> OrchestrationState:
    """Attempt to recover a state with validation errors.

    Recovery strategies:
    1. Fix timestamps to current time
    2. Reset progress counters
    3. Add missing blocked_reason
    4. Clamp review_cycles to max

    Args:
        state: The state to recover
        validation: The validation result with errors

    Returns:
        Recovered state (may still have issues)

    Raises:
        StateValidationError: If state is not recoverable
    """
    if not validation.recoverable:
        error_message = f"State is not recoverable: {', '.join(validation.errors)}"
        raise StateValidationError(error_message, recoverable=False)

    now = datetime.now(UTC).isoformat()
    recovered = _recover_timestamps(state, validation, now)
    recovered = _recover_progress(state) or recovered
    recovered = _recover_blocked_reason(state) or recovered
    recovered = _recover_review_cycles(state) or recovered

    if recovered:
        state.updated = now
        logging.info("State recovery completed")

    return state


def load_and_validate_state(
    issue_number: int,
    repo: str | None = None,
    auto_recover: bool = True,
) -> tuple[OrchestrationState | None, StateValidationResult | None]:
    """Load state and validate it.

    Args:
        issue_number: The GitHub issue number
        repo: Optional repo in owner/repo format
        auto_recover: If True, attempt to recover invalid states

    Returns:
        Tuple of (state, validation_result)
        - If state is None, no state was found
        - If validation_result has errors, state may be corrupted
    """
    state = load_state(issue_number, repo)
    if state is None:
        return None, None

    validation = validate_state(state)

    if not validation.valid:
        logging.warning(f"State validation failed: {validation.errors}")

        if auto_recover and validation.recoverable:
            try:
                state = recover_state(state, validation)
                # Re-validate after recovery
                validation = validate_state(state)
                if validation.valid:
                    # Save recovered state
                    save_state(state, repo)
                    logging.info("Recovered state saved")
            except StateValidationError:
                logging.exception("State recovery failed")

    return state, validation


if __name__ == "__main__":
    # Simple test
    import sys

    if len(sys.argv) > 1:
        issue_num = int(sys.argv[1])
        state = load_state(issue_num)
        if state:
            print(f"Found state for issue #{issue_num}:")
            print(f"  State: {state.state.value}")
            print(f"  Started: {state.started}")
            print(f"  Updated: {state.updated}")
            print(f"  Review cycles: {state.review_cycles}/{state.max_review_cycles}")
        else:
            print(f"No orchestration state found for issue #{issue_num}")
    else:
        print("Usage: orchestration_state.py <issue_number>")
