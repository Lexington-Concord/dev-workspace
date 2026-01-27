#!/usr/bin/env python3
"""
Phase Orchestration Engine.

Manages the automated implementation workflow for a single phase:
1. Pre-validation (prerequisites + project checks)
2. Pre-review (architectural review of phase plan)
3. Implementation (execute phase tasks)
4. Post-review (code review of changes)
5. Fix cycles (address review findings)
6. Results & commit signoff

Usage:
    orchestrate_phase.py <issue_number> [options]
    orchestrate_phase.py <issue_number> --resume
    orchestrate_phase.py <issue_number> --status
    orchestrate_phase.py <issue_number> --pause
    orchestrate_phase.py <issue_number> --abort
"""

import argparse
import json
import logging
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

# Add scripts directory to path for local imports
sys.path.insert(0, str(Path(__file__).parent))

from orchestration_state import (
    OrchestrationState,
    PhaseState,
    TaskRecord,
    create_initial_state,
    delete_state_locally,
    load_state,
    save_state,
    state_exists,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)


@dataclass
class ValidationResult:
    """Result of a validation check."""

    passed: bool
    checks: dict[str, bool]  # Individual check results
    errors: list[str]
    warnings: list[str]


@dataclass
class ReviewResult:
    """Result of a code review."""

    approved: bool
    findings_critical: int
    findings_major: int
    findings_low: int
    findings_text: str
    agent_id: str | None = None


@dataclass
class ImplementationResult:
    """Result of implementation stage."""

    success: bool
    tasks_completed: int
    tasks_total: int
    files_changed: list[str]
    error: str | None = None


# --- Helper Functions ---

# Exit codes
EXIT_SUCCESS = 0
EXIT_BLOCKED = 1
EXIT_ERROR = 2


def run_command(cmd: list[str], cwd: str | None = None) -> subprocess.CompletedProcess:
    """Run a shell command and return the result."""
    logging.debug(f"Running: {' '.join(cmd)}")
    return subprocess.run(  # noqa: S603 - Trusted CLI commands (git, gh, uv)
        cmd, capture_output=True, text=True, cwd=cwd, check=False
    )


def get_repo_from_remote() -> str | None:
    """Extract owner/repo from git remote."""
    result = run_command(["git", "remote", "get-url", "origin"])
    if result.returncode != 0:
        return None

    url = result.stdout.strip()
    match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", url)
    if match:
        return match.group(1)
    return None


def get_issue_details(issue_number: int, repo: str | None = None) -> dict | None:
    """Fetch issue details from GitHub.

    Returns:
        Dictionary with issue title, body, labels, state, or None on error
    """
    args = [
        "gh",
        "issue",
        "view",
        str(issue_number),
        "--json",
        "title,body,labels,state,url",
    ]
    if repo:
        args.extend(["--repo", repo])

    result = run_command(args)
    if result.returncode != 0:
        logging.error(f"Failed to fetch issue: {result.stderr}")
        return None

    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        logging.exception("Failed to parse issue JSON")
        return None


def parse_tasks_from_issue(body: str) -> list[dict]:
    """Parse task checkboxes from issue body.

    Returns:
        List of dicts with 'description' and 'completed' keys
    """
    tasks = []
    for line in body.split("\n"):
        match = re.match(r"^\s*[-*+]\s+\[([xX ])\]\s+(.+)$", line)
        if match:
            completed = match.group(1).lower() == "x"
            description = match.group(2).strip()
            tasks.append({"description": description, "completed": completed})
    return tasks


def update_issue_checkbox(
    issue_number: int,
    task_description: str,
    completed: bool,
    repo: str | None = None,
) -> bool:
    """Update a single task checkbox in the issue body.

    Uses regex replacement to find the task by description and update its checkbox.

    Args:
        issue_number: GitHub issue number
        task_description: The task description to find
        completed: Whether to mark as completed (True) or incomplete (False)
        repo: Optional repo in owner/repo format

    Returns:
        True if updated successfully, False otherwise
    """
    # Fetch current issue body
    args = ["gh", "issue", "view", str(issue_number), "--json", "body"]
    if repo:
        args.extend(["--repo", repo])

    result = run_command(args)
    if result.returncode != 0:
        logging.error(f"Failed to fetch issue body: {result.stderr}")
        return False

    try:
        data = json.loads(result.stdout)
        body = data.get("body", "")
    except json.JSONDecodeError:
        logging.exception("Failed to parse issue JSON")
        return False

    # Escape special regex characters in the task description
    escaped_desc = re.escape(task_description)

    # Build pattern to match the checkbox line
    # Match: optional whitespace, bullet, checkbox, task description
    pattern = rf"^(\s*[-*+]\s+\[)([xX ])(\]\s+{escaped_desc})$"

    # Determine new checkbox state
    new_state = "x" if completed else " "

    # Replace the checkbox state
    new_body, count = re.subn(
        pattern,
        rf"\g<1>{new_state}\g<3>",
        body,
        flags=re.MULTILINE,
    )

    if count == 0:
        logging.warning(f"Task not found in issue body: {task_description[:50]}...")
        return False

    # Update the issue
    args = ["gh", "issue", "edit", str(issue_number), "--body", new_body]
    if repo:
        args.extend(["--repo", repo])

    result = run_command(args)
    if result.returncode != 0:
        logging.error(f"Failed to update issue: {result.stderr}")
        return False

    logging.debug(f"Updated checkbox for task: {task_description[:50]}...")
    return True


def update_all_issue_checkboxes(
    issue_number: int,
    task_records: list[TaskRecord],
    repo: str | None = None,
) -> bool:
    """Update all task checkboxes in the issue body based on task records.

    More efficient than updating one at a time - does a single issue edit.

    Args:
        issue_number: GitHub issue number
        task_records: List of TaskRecord objects with completion status
        repo: Optional repo in owner/repo format

    Returns:
        True if updated successfully, False otherwise
    """
    # Fetch current issue body
    args = ["gh", "issue", "view", str(issue_number), "--json", "body"]
    if repo:
        args.extend(["--repo", repo])

    result = run_command(args)
    if result.returncode != 0:
        logging.error(f"Failed to fetch issue body: {result.stderr}")
        return False

    try:
        data = json.loads(result.stdout)
        body = data.get("body", "")
    except json.JSONDecodeError:
        logging.exception("Failed to parse issue JSON")
        return False

    # Build a map of description -> completed status
    completion_map = {task.description: task.completed for task in task_records}

    # Process each line, updating checkboxes
    new_lines = []
    for line in body.split("\n"):
        updated_line = line
        match = re.match(r"^(\s*[-*+]\s+\[)([xX ])(\]\s+)(.+)$", line)
        if match:
            prefix = match.group(1)
            suffix = match.group(3)
            description = match.group(4).strip()

            if description in completion_map:
                new_state = "x" if completion_map[description] else " "
                updated_line = f"{prefix}{new_state}{suffix}{description}"

        new_lines.append(updated_line)

    new_body = "\n".join(new_lines)

    # Update the issue
    args = ["gh", "issue", "edit", str(issue_number), "--body", new_body]
    if repo:
        args.extend(["--repo", repo])

    result = run_command(args)
    if result.returncode != 0:
        logging.error(f"Failed to update issue: {result.stderr}")
        return False

    logging.info(f"Updated {len(task_records)} task checkboxes in issue #{issue_number}")
    return True


def format_task_for_output(task: TaskRecord, status: str = "") -> str:
    """Format a task for terminal output.

    Args:
        task: The TaskRecord to format
        status: Optional status indicator (e.g., "→", "✓", "✗")

    Returns:
        Formatted string for display
    """
    checkbox = "[x]" if task.completed else "[ ]"
    prefix = f"{status} " if status else ""
    return f"{prefix}{checkbox} Task {task.index + 1}: {task.description}"


def post_orchestration_status(
    state: OrchestrationState,
    stage: str,
    status: str,
    details: str,
    repo: str | None = None,
) -> bool:
    """Post orchestration status update to GitHub issue.

    Posts a formatted comment showing current orchestration state, stage,
    and any relevant details (errors, warnings, etc.).

    Args:
        state: Current orchestration state
        stage: The stage being reported (e.g., "Pre-Validation", "Pre-Review")
        status: Status emoji/text (e.g., "✅ PASSED", "❌ BLOCKED")
        details: Detailed information about the status
        repo: Optional repo in owner/repo format

    Returns:
        True if comment posted successfully, False otherwise
    """
    timestamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")

    body_parts = [
        f"## 🔄 Orchestration Update: {stage}",
        "",
        f"**Status**: {status}",
        f"**State**: `{state.state.value.upper()}`",
        f"**Time**: {timestamp}",
        "",
    ]

    if details:
        body_parts.append("### Details")
        body_parts.append("")
        body_parts.append(details)
        body_parts.append("")

    # Add resume instructions if blocked
    if state.state == PhaseState.BLOCKED:
        body_parts.extend(
            [
                "---",
                "### Resume Instructions",
                "",
                "After addressing the issue above, resume with:",
                "```bash",
                f"/orchestrate-phase {state.issue_number} --resume",
                "```",
                "",
            ]
        )

    body_parts.extend(
        [
            "---",
            "_Posted by `/orchestrate-phase`_",
        ]
    )

    body = "\n".join(body_parts)

    args = ["gh", "issue", "comment", str(state.issue_number), "--body", body]
    if repo:
        args.extend(["--repo", repo])

    result = run_command(args)
    if result.returncode != 0:
        logging.warning(f"Failed to post status to GitHub: {result.stderr}")
        return False

    logging.info(f"Posted orchestration status to #{state.issue_number}")
    return True


def get_phase_number_from_labels(labels: list[dict]) -> int | None:
    """Extract phase number from issue labels."""
    for label in labels:
        name = label.get("name", "")
        if name.startswith("phase:"):
            try:
                return int(name.split(":")[1])
            except (IndexError, ValueError):
                pass
    return None


def check_previous_phases_complete(
    current_phase: int, plan_label: str, repo: str | None = None
) -> tuple[bool, list[str]]:
    """Check if all previous phases are complete.

    Args:
        current_phase: The current phase number
        plan_label: The plan label (e.g., 'plan:my-feature')
        repo: Optional repo in owner/repo format

    Returns:
        Tuple of (all_complete, list of incomplete phase descriptions)
    """
    if current_phase <= 1:
        return True, []

    incomplete = []
    for phase_num in range(1, current_phase):
        # Search for phase issue
        args = [
            "gh",
            "issue",
            "list",
            "--label",
            plan_label,
            "--label",
            f"phase:{phase_num}",
            "--json",
            "number,state,title",
            "--state",
            "all",
        ]
        if repo:
            args.extend(["--repo", repo])

        result = run_command(args)
        if result.returncode != 0:
            logging.warning(f"Could not check phase {phase_num}")
            continue

        try:
            issues = json.loads(result.stdout)
            if issues:
                issue = issues[0]  # Should only be one
                if issue.get("state") != "CLOSED":
                    incomplete.append(f"Phase {phase_num}: {issue.get('title', 'Unknown')}")
        except json.JSONDecodeError:
            continue

    return len(incomplete) == 0, incomplete


# --- Validation Stage ---


def run_project_checks() -> ValidationResult:
    """Run ruff, mypy, and pytest checks.

    Returns:
        ValidationResult with pass/fail and details
    """
    checks: dict[str, bool] = {}
    errors: list[str] = []
    warnings: list[str] = []

    # Ruff check
    logging.info("Running ruff check...")
    result = run_command(["uv", "run", "ruff", "check", "."])
    ruff_passed = result.returncode == 0
    checks["ruff"] = ruff_passed
    if not ruff_passed:
        errors.append(f"Ruff violations found:\n{result.stdout[:500]}")

    # MyPy check
    logging.info("Running mypy...")
    result = run_command(["uv", "run", "mypy", "."])
    mypy_passed = result.returncode == 0
    checks["mypy"] = mypy_passed
    if not mypy_passed:
        errors.append(f"MyPy errors found:\n{result.stdout[:500]}")

    # Pytest
    logging.info("Running pytest...")
    result = run_command(["uv", "run", "pytest", "--tb=short", "-q"])
    pytest_passed = result.returncode == 0
    checks["pytest"] = pytest_passed
    if not pytest_passed:
        errors.append(f"Test failures:\n{result.stdout[:500]}")

    return ValidationResult(
        passed=all(checks.values()),
        checks=checks,
        errors=errors,
        warnings=warnings,
    )


def validate_prerequisites(state: OrchestrationState, repo: str | None = None) -> ValidationResult:
    """Run pre-implementation validation.

    Checks:
    1. Previous phases are complete
    2. Project checks pass (ruff, mypy, pytest)

    Args:
        state: Current orchestration state
        repo: Optional repo in owner/repo format

    Returns:
        ValidationResult with pass/fail and details
    """
    checks = {}
    errors = []
    warnings = []

    # Get issue details
    issue = get_issue_details(state.issue_number, repo)
    if not issue:
        return ValidationResult(
            passed=False,
            checks={"issue_exists": False},
            errors=["Could not fetch issue details"],
            warnings=[],
        )

    labels = issue.get("labels", [])
    phase_number = get_phase_number_from_labels(labels)

    # Find plan label
    plan_label = None
    for label in labels:
        name = label.get("name", "")
        if name.startswith("plan:"):
            plan_label = name
            break

    # Check previous phases (if we know phase number and plan)
    if phase_number and plan_label:
        phases_complete, incomplete = check_previous_phases_complete(phase_number, plan_label, repo)
        checks["previous_phases"] = phases_complete
        if not phases_complete:
            errors.append(f"Previous phases not complete: {', '.join(incomplete)}")
    else:
        checks["previous_phases"] = True
        warnings.append("Could not determine phase number, skipping phase dependency check")

    # Run project checks
    logging.info("Running project validation checks...")
    project_result = run_project_checks()
    checks.update(project_result.checks)
    errors.extend(project_result.errors)
    warnings.extend(project_result.warnings)

    return ValidationResult(
        passed=all(checks.values()),
        checks=checks,
        errors=errors,
        warnings=warnings,
    )


# --- Pre-Review Stage ---


def validate_phase_plan(tasks: list[dict], body: str) -> tuple[list[str], list[str], list[str]]:
    """Validate the phase plan for common issues.

    Returns:
        Tuple of (critical_issues, major_issues, low_issues)
    """
    critical: list[str] = []
    major: list[str] = []
    low: list[str] = []

    # Critical: No tasks
    if not tasks:
        critical.append("No tasks found in phase issue")
        return critical, major, low

    # Major: Tasks with very short descriptions (likely incomplete)
    min_task_length = 10
    short_tasks = [t for t in tasks if len(t["description"]) < min_task_length]
    if short_tasks:
        major.append(f"{len(short_tasks)} task(s) have very short descriptions (<{min_task_length} chars)")

    # Major: No acceptance criteria or test mentions
    body_lower = body.lower()
    has_acceptance_criteria = any(
        term in body_lower for term in ["acceptance criteria", "requirements", "expected", "should"]
    )
    has_test_mention = any(term in body_lower for term in ["test", "verify", "validate", "check"])

    if not has_acceptance_criteria:
        low.append("No clear acceptance criteria found in issue body")

    if not has_test_mention:
        low.append("No testing requirements mentioned in issue body")

    # Major: All tasks already completed (nothing to do)
    completed = sum(1 for t in tasks if t["completed"])
    if completed == len(tasks):
        major.append("All tasks are already marked complete")

    return critical, major, low


def pre_review_phase(state: OrchestrationState, repo: str | None = None) -> ReviewResult:
    """Run pre-implementation architectural review.

    Validates the phase plan structure and content. Full architectural review
    by an agent requires user intervention (run /review-quick or similar).

    Args:
        state: Current orchestration state
        repo: Optional repo in owner/repo format

    Returns:
        ReviewResult with approval status and findings
    """
    # Get issue details for plan context
    issue = get_issue_details(state.issue_number, repo)
    if not issue:
        return ReviewResult(
            approved=False,
            findings_critical=1,
            findings_major=0,
            findings_low=0,
            findings_text="Could not fetch issue details for review",
        )

    title = issue.get("title", "Unknown")
    body = issue.get("body", "")
    tasks = parse_tasks_from_issue(body)

    logging.info(f"Pre-reviewing phase plan: {title}")
    logging.info(f"Found {len(tasks)} tasks in phase")

    # Validate phase plan
    critical, major, low = validate_phase_plan(tasks, body)

    # Build findings text
    findings_parts = []
    if critical:
        findings_parts.append("**Critical Issues:**")
        findings_parts.extend([f"- {issue}" for issue in critical])
    if major:
        findings_parts.append("\n**Major Concerns:**")
        findings_parts.extend([f"- {issue}" for issue in major])
    if low:
        findings_parts.append("\n**Suggestions:**")
        findings_parts.extend([f"- {issue}" for issue in low])

    findings_text = "\n".join(findings_parts) if findings_parts else "Phase plan validation passed"

    # Auto-approve if no critical issues
    approved = len(critical) == 0

    if approved:
        logging.info("Pre-review passed (automated validation)")
    else:
        logging.warning("Pre-review found critical issues")

    # Note: Full architectural review by agent would require:
    # 1. User runs: /review-quick --architecture-only
    # 2. Or orchestration pauses for manual review approval

    return ReviewResult(
        approved=approved,
        findings_critical=len(critical),
        findings_major=len(major),
        findings_low=len(low),
        findings_text=findings_text,
        agent_id=None,  # No agent spawned - automated validation only
    )


# --- Implementation Stage ---


def get_changed_files() -> list[str]:
    """Get list of files changed since last commit.

    Returns:
        List of changed file paths
    """
    result = run_command(["git", "diff", "--name-only", "HEAD"])
    if result.returncode != 0:
        return []
    return [f for f in result.stdout.strip().split("\n") if f]


def output_task_list(state: OrchestrationState) -> None:
    """Output the task list for visibility.

    This displays tasks in a format that's easy to read in the terminal
    and could be picked up by Claude Code's TodoWrite system.

    Args:
        state: Current orchestration state with task_records
    """
    if not state.task_records:
        return

    print("\n" + "=" * 50)
    print(f"PHASE #{state.issue_number} TASKS")
    print("=" * 50)

    for task in state.task_records:
        status = ""
        if task.completed:
            status = "✓"
        elif task.index == state.current_task_index and task.started_at:
            status = "→"

        print(format_task_for_output(task, status))

    completed = sum(1 for t in state.task_records if t.completed)
    print("-" * 50)
    print(f"Progress: {completed}/{len(state.task_records)} ({state.implementation_progress}%)")
    print("=" * 50 + "\n")


def save_implementation_checkpoint(
    state: OrchestrationState,
    repo: str | None,
    force: bool = False,
) -> None:
    """Save a checkpoint during implementation if enough time has passed.

    Args:
        state: Current orchestration state
        repo: Optional repo in owner/repo format
        force: If True, save regardless of time elapsed
    """
    if force or state.should_checkpoint():
        state.record_checkpoint()
        state.add_checkpoint(
            "implementation",
            passed=state.tasks_completed == state.tasks_total,
            details={
                "tasks_completed": state.tasks_completed,
                "tasks_total": state.tasks_total,
                "current_task_index": state.current_task_index,
            },
        )
        save_state(state, repo)
        logging.debug(f"Saved checkpoint: {state.tasks_completed}/{state.tasks_total} tasks")


def implement_phase(
    state: OrchestrationState,
    repo: str | None = None,
    simulate_execution: bool = True,
) -> ImplementationResult:
    """Execute phase implementation.

    Loads tasks from issue, tracks progress, updates checkboxes, and manages
    checkpoints for resume capability.

    In simulation mode (default), this:
    - Loads and displays tasks
    - Tracks which tasks are complete based on issue checkboxes
    - Provides resume capability if interrupted

    In execution mode (when integrated with Claude Code):
    - Would dispatch tasks to appropriate agents
    - Monitor execution and update checkboxes on completion

    Args:
        state: Current orchestration state
        repo: Optional repo in owner/repo format
        simulate_execution: If True, don't actually execute tasks (default)
            The orchestration system reports status and lets the user/Claude
            execute tasks manually or via agents.

    Returns:
        ImplementationResult with success status and progress
    """
    # Fetch issue details
    issue = get_issue_details(state.issue_number, repo)
    if not issue:
        return ImplementationResult(
            success=False,
            tasks_completed=0,
            tasks_total=0,
            files_changed=[],
            error="Could not fetch issue details",
        )

    issue_title = issue.get("title", f"Phase #{state.issue_number}")
    body = issue.get("body", "")
    tasks = parse_tasks_from_issue(body)

    if not tasks:
        logging.warning("No tasks found in phase issue")
        return ImplementationResult(
            success=True,  # No tasks = nothing to do = success
            tasks_completed=0,
            tasks_total=0,
            files_changed=[],
        )

    # Load tasks into state (or update from existing)
    if not state.task_records:
        # Fresh start - load tasks from issue
        state.load_tasks(tasks)
        logging.info(f"Loaded {state.tasks_total} tasks for: {issue_title}")
    else:
        # Resuming - sync with current issue state
        # Update completion status from issue (in case user manually checked items)
        task_completion = {t["description"]: t["completed"] for t in tasks}
        for task_record in state.task_records:
            is_in_issue = task_record.description in task_completion
            is_newly_complete = is_in_issue and task_completion[task_record.description] and not task_record.completed
            if is_newly_complete:
                task_record.completed = True
                task_record.completed_at = datetime.now(UTC).isoformat()
                logging.info(f"Task marked complete (synced from issue): {task_record.description[:40]}...")

        state.tasks_completed = sum(1 for t in state.task_records if t.completed)
        state._update_progress()
        logging.info(f"Resumed with {state.tasks_completed}/{state.tasks_total} tasks already complete")

    # Display current task list
    output_task_list(state)

    # Save initial checkpoint
    save_implementation_checkpoint(state, repo, force=True)

    # Check if all tasks are already complete
    if state.tasks_completed == state.tasks_total:
        logging.info("All tasks complete")
        return ImplementationResult(
            success=True,
            tasks_completed=state.tasks_completed,
            tasks_total=state.tasks_total,
            files_changed=get_changed_files(),
        )

    # In simulation mode, we report incomplete tasks and let user/Claude handle execution
    if simulate_execution:
        next_task = state.get_next_incomplete_task()
        if next_task:
            logging.info(f"Next task to complete: {next_task.description}")

            # Output guidance for the user/Claude
            print("\n" + "-" * 50)
            print("IMPLEMENTATION GUIDANCE")
            print("-" * 50)
            print(f"Next task: {next_task.description}")
            print()
            print("To mark a task complete:")
            print("  1. Complete the task implementation")
            print("  2. Check the box in the GitHub issue, OR")
            print(f"  3. Resume orchestration: /orchestrate-phase {state.issue_number} --resume")
            print("-" * 50 + "\n")

            # Mark task as started for tracking
            state.mark_task_started(next_task.index)
            save_implementation_checkpoint(state, repo, force=True)

        # Return incomplete status - orchestration will block
        return ImplementationResult(
            success=False,
            tasks_completed=state.tasks_completed,
            tasks_total=state.tasks_total,
            files_changed=get_changed_files(),
            error=f"Implementation in progress: {state.tasks_completed}/{state.tasks_total} tasks complete",
        )

    # Non-simulation mode would go here (future: agent dispatch)
    # For now, this path is not used
    return ImplementationResult(
        success=state.tasks_completed == state.tasks_total,
        tasks_completed=state.tasks_completed,
        tasks_total=state.tasks_total,
        files_changed=get_changed_files(),
    )


def sync_issue_checkboxes(state: OrchestrationState, repo: str | None = None) -> bool:
    """Sync task completion status back to the GitHub issue.

    Called after implementation to update the issue checkboxes to match
    the orchestration state.

    Args:
        state: Current orchestration state with task_records
        repo: Optional repo in owner/repo format

    Returns:
        True if sync successful, False otherwise
    """
    if not state.task_records:
        return True

    return update_all_issue_checkboxes(
        state.issue_number,
        state.task_records,
        repo,
    )


# --- Post-Review Stage ---


def post_review_implementation(_state: OrchestrationState, _repo: str | None = None) -> ReviewResult:
    """Run post-implementation code review.

    Uses /review-standard to review the changes.

    Args:
        _state: Current orchestration state (unused, for future use)
        _repo: Optional repo in owner/repo format (unused, for future use)

    Returns:
        ReviewResult with findings
    """
    # TODO: Integrate with /review-standard skill
    # For now, run basic checks

    logging.info("Running post-implementation review...")

    # Check if there are uncommitted changes
    result = run_command(["git", "diff", "--stat"])
    changes = result.stdout.strip()

    if not changes:
        return ReviewResult(
            approved=True,
            findings_critical=0,
            findings_major=0,
            findings_low=0,
            findings_text="No changes detected. Implementation may be incomplete.",
        )

    # Run project checks as basic review
    validation = run_project_checks()

    if not validation.passed:
        findings_text = "Code review failed:\n" + "\n".join(validation.errors)
        return ReviewResult(
            approved=False,
            findings_critical=len([c for c, v in validation.checks.items() if not v]),
            findings_major=0,
            findings_low=0,
            findings_text=findings_text,
        )

    return ReviewResult(
        approved=True,
        findings_critical=0,
        findings_major=0,
        findings_low=0,
        findings_text="All checks passed. Ready for commit.",
    )


# --- Fix Cycle Stage ---


def fix_review_issues(
    _state: OrchestrationState,
    review_result: ReviewResult,
    _repo: str | None = None,
) -> bool:
    """Address review findings.

    For 1-3 issues: fix directly
    For 5+ issues: spawn parallel fix agents

    Args:
        _state: Current orchestration state (unused, for future use)
        review_result: The review result with findings
        _repo: Optional repo in owner/repo format (unused, for future use)

    Returns:
        True if fixes were attempted, False if nothing to fix
    """
    total_findings = review_result.findings_critical + review_result.findings_major + review_result.findings_low

    if total_findings == 0:
        logging.info("No findings to fix")
        return False

    logging.info(f"Attempting to fix {total_findings} review findings...")

    # TODO: Implement actual fix logic
    # - Parse findings from review_result.findings_text
    # - For small number: fix directly
    # - For large number: spawn parallel agents

    return True


# --- Results & Commit Stage ---


def present_results(state: OrchestrationState, _repo: str | None = None) -> dict:
    """Generate results summary for user review.

    Args:
        state: Current orchestration state
        _repo: Optional repo in owner/repo format (unused, for future use)

    Returns:
        Dictionary with results summary
    """
    # Get git diff stats
    result = run_command(["git", "diff", "--stat", "HEAD"])
    diff_stat = result.stdout.strip()

    # Get list of changed files
    result = run_command(["git", "diff", "--name-only", "HEAD"])
    changed_files = [f for f in result.stdout.strip().split("\n") if f]

    return {
        "issue_number": state.issue_number,
        "tasks_completed": state.tasks_completed,
        "tasks_total": state.tasks_total,
        "review_cycles": state.review_cycles,
        "files_changed": len(changed_files),
        "diff_stat": diff_stat,
        "state": state.state.value,
    }


def create_commit(state: OrchestrationState, repo: str | None = None) -> bool:
    """Create a commit for the completed phase.

    Args:
        state: Current orchestration state
        repo: Optional repo in owner/repo format

    Returns:
        True if commit was created successfully
    """
    issue = get_issue_details(state.issue_number, repo)
    title = issue.get("title", f"Phase #{state.issue_number}") if issue else f"Phase #{state.issue_number}"

    # Stage all changes
    result = run_command(["git", "add", "-A"])
    if result.returncode != 0:
        logging.error(f"Failed to stage changes: {result.stderr}")
        return False

    # Create commit message
    commit_msg = f"""feat: {title}

Completes phase #{state.issue_number}

Tasks completed: {state.tasks_completed}/{state.tasks_total}
Review cycles: {state.review_cycles}

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
"""

    # Create commit using heredoc
    result = run_command(["git", "commit", "-m", commit_msg])
    if result.returncode != 0:
        logging.error(f"Failed to create commit: {result.stderr}")
        return False

    logging.info("Commit created successfully")
    return True


# --- State Handler Functions ---


def _handle_pending(
    _state: OrchestrationState,
    _repo: str | None,
    _dry_run: bool,
) -> PhaseState:
    """Handle PENDING state - transition to pre-validation."""
    return PhaseState.PRE_VALIDATION


def _handle_pre_validation(
    state: OrchestrationState,
    repo: str | None,
    _dry_run: bool,
) -> PhaseState | tuple[PhaseState, str]:
    """Handle PRE_VALIDATION state - run prerequisite checks."""
    logging.info("=== Pre-Validation Stage ===")
    result = validate_prerequisites(state, repo)
    state.add_checkpoint("pre_validation", result.passed, details={"checks": result.checks})

    if result.passed:
        logging.info("Pre-validation passed")
        return PhaseState.PRE_REVIEW

    logging.error("Pre-validation failed")
    for error in result.errors:
        logging.error(f"  {error}")
    return PhaseState.BLOCKED, "\n".join(result.errors)


def _handle_pre_review(
    state: OrchestrationState,
    repo: str | None,
    _dry_run: bool,
) -> PhaseState | tuple[PhaseState, str]:
    """Handle PRE_REVIEW state - architectural review of phase plan."""
    logging.info("=== Pre-Review Stage ===")
    result = pre_review_phase(state, repo)
    state.add_checkpoint(
        "pre_review",
        result.approved,
        agent_id=result.agent_id,
        details={"findings": result.findings_text},
    )

    if result.approved:
        logging.info("Pre-review approved")
        return PhaseState.IMPLEMENTING

    logging.error("Pre-review rejected")
    logging.error(f"  {result.findings_text}")
    return PhaseState.BLOCKED, result.findings_text


def _handle_implementing(
    state: OrchestrationState,
    repo: str | None,
    dry_run: bool,
) -> PhaseState | tuple[PhaseState, str]:
    """Handle IMPLEMENTING state - execute phase tasks."""
    logging.info("=== Implementation Stage ===")

    # Run implementation (simulation mode - reports status, doesn't execute)
    result = implement_phase(state, repo, simulate_execution=True)

    # State is updated by implement_phase, but sync key fields
    state.add_checkpoint(
        "implementation",
        result.success,
        details={
            "tasks_completed": result.tasks_completed,
            "tasks_total": result.tasks_total,
            "current_task_index": state.current_task_index,
            "files_changed": result.files_changed,
        },
    )

    if result.success:
        logging.info("Implementation complete")

        # Sync checkboxes back to GitHub issue (unless dry run)
        if not dry_run:
            sync_issue_checkboxes(state, repo)

        return PhaseState.POST_REVIEW

    # Not all tasks complete - report status and block
    logging.info(f"Implementation in progress: {result.tasks_completed}/{result.tasks_total}")

    # Build informative blocked reason
    next_task = state.get_next_incomplete_task()
    if next_task:
        blocked_reason = (
            f"Implementation incomplete: {result.tasks_completed}/{result.tasks_total} tasks done\n\n"
            f"**Next task:** {next_task.description}"
        )
    else:
        blocked_reason = f"Implementation incomplete: {result.tasks_completed}/{result.tasks_total} tasks done"

    return PhaseState.BLOCKED, blocked_reason


def _handle_post_review(
    state: OrchestrationState,
    repo: str | None,
    _dry_run: bool,
) -> PhaseState:
    """Handle POST_REVIEW state - code review of implementation."""
    logging.info("=== Post-Review Stage ===")
    result = post_review_implementation(state, repo)
    state.add_checkpoint(
        "post_review",
        result.approved,
        agent_id=result.agent_id,
        details={
            "critical": result.findings_critical,
            "major": result.findings_major,
            "low": result.findings_low,
        },
    )

    if result.approved:
        logging.info("Post-review passed")
        return PhaseState.COMPLETE

    logging.warning("Post-review found issues")
    return PhaseState.FIXING


def _handle_fixing(
    state: OrchestrationState,
    repo: str | None,
    _dry_run: bool,
) -> PhaseState | tuple[PhaseState, str]:
    """Handle FIXING state - address review findings."""
    logging.info("=== Fix Cycle Stage ===")
    post_review_cp = state.checkpoints.get("post_review")
    if post_review_cp:
        review_result = ReviewResult(
            approved=False,
            findings_critical=post_review_cp.details.get("critical", 0),
            findings_major=post_review_cp.details.get("major", 0),
            findings_low=post_review_cp.details.get("low", 0),
            findings_text="",
        )
        fix_review_issues(state, review_result, repo)

    if state.increment_review_cycle():
        logging.info(f"Review cycle {state.review_cycles}/{state.max_review_cycles}")
        return PhaseState.RE_REVIEW

    logging.error("Review cycle limit reached")
    blocked_reason = f"Review cycle limit reached ({state.review_cycles}/{state.max_review_cycles})"
    return PhaseState.BLOCKED, blocked_reason


def _handle_re_review(
    state: OrchestrationState,
    repo: str | None,
    _dry_run: bool,
) -> PhaseState:
    """Handle RE_REVIEW state - re-review after fixes."""
    logging.info("=== Re-Review Stage ===")
    result = post_review_implementation(state, repo)
    state.add_checkpoint(
        f"re_review_{state.review_cycles}",
        result.approved,
        details={
            "critical": result.findings_critical,
            "major": result.findings_major,
            "low": result.findings_low,
        },
    )

    if result.approved:
        logging.info("Re-review passed")
        return PhaseState.COMPLETE

    logging.warning("Re-review found issues, continuing fix cycle")
    return PhaseState.FIXING


def _handle_complete(
    state: OrchestrationState,
    repo: str | None,
    dry_run: bool,
) -> int:
    """Handle COMPLETE state - present results and return success."""
    logging.info("=== Orchestration Complete ===")
    results = present_results(state, repo)
    print("\n" + "=" * 50)
    print("PHASE ORCHESTRATION COMPLETE")
    print("=" * 50)
    print(f"Issue: #{results['issue_number']}")
    print(f"Tasks: {results['tasks_completed']}/{results['tasks_total']}")
    print(f"Review cycles: {results['review_cycles']}")
    print(f"Files changed: {results['files_changed']}")
    print()
    if results["diff_stat"]:
        print("Changes:")
        print(results["diff_stat"])
    print("=" * 50)

    if not dry_run:
        # Post success to GitHub
        post_orchestration_status(
            state=state,
            stage="Complete",
            status="✅ COMPLETE",
            details=f"Tasks: {results['tasks_completed']}/{results['tasks_total']}\n"
            f"Review cycles: {results['review_cycles']}\n"
            f"Files changed: {results['files_changed']}",
            repo=repo,
        )

    return EXIT_SUCCESS


def _handle_blocked(
    state: OrchestrationState,
    repo: str | None,
    dry_run: bool,
) -> int:
    """Handle BLOCKED state - report block and return blocked exit code."""
    logging.warning(f"Orchestration BLOCKED: {state.blocked_reason}")

    # Post status to GitHub (unless dry run)
    if not dry_run:
        # Determine stage from checkpoints
        stage = "Unknown Stage"
        if "pre_validation" in state.checkpoints and not state.checkpoints["pre_validation"].passed:
            stage = "Pre-Validation"
        elif "pre_review" in state.checkpoints and not state.checkpoints["pre_review"].passed:
            stage = "Pre-Review"
        elif "implementation" in state.checkpoints and not state.checkpoints["implementation"].passed:
            stage = "Implementation"
        elif "post_review" in state.checkpoints and not state.checkpoints["post_review"].passed:
            stage = "Post-Review"
        elif state.review_cycles >= state.max_review_cycles:
            stage = "Review Cycle Limit"

        post_orchestration_status(
            state=state,
            stage=stage,
            status="❌ BLOCKED",
            details=state.blocked_reason or "Unknown reason",
            repo=repo,
        )

    print("\n" + "=" * 50)
    print("ORCHESTRATION BLOCKED")
    print("=" * 50)
    print(f"Reason: {state.blocked_reason}")
    print()
    print("To resume after addressing the issue:")
    print(f"  /orchestrate-phase {state.issue_number} --resume")
    print("=" * 50)
    return EXIT_BLOCKED


def _handle_failed(
    _state: OrchestrationState,
    _repo: str | None,
    _dry_run: bool,
) -> int:
    """Handle FAILED state - return error exit code."""
    logging.error("Orchestration FAILED")
    return EXIT_ERROR


# Type alias for handler return types
HandlerResult = PhaseState | tuple[PhaseState, str] | int

# Handler function signature
StateHandler = Callable[
    [OrchestrationState, str | None, bool],
    HandlerResult,
]

# State machine dispatch table
STATE_HANDLERS: dict[PhaseState, StateHandler] = {
    PhaseState.PENDING: _handle_pending,
    PhaseState.PRE_VALIDATION: _handle_pre_validation,
    PhaseState.PRE_REVIEW: _handle_pre_review,
    PhaseState.IMPLEMENTING: _handle_implementing,
    PhaseState.POST_REVIEW: _handle_post_review,
    PhaseState.FIXING: _handle_fixing,
    PhaseState.RE_REVIEW: _handle_re_review,
    PhaseState.COMPLETE: _handle_complete,
    PhaseState.BLOCKED: _handle_blocked,
    PhaseState.FAILED: _handle_failed,
}


# --- Main Workflow ---


def run_orchestration(
    issue_number: int,
    repo: str | None = None,
    resume: bool = False,
    dry_run: bool = False,
) -> int:
    """Run the orchestration workflow for a phase.

    Uses a state machine pattern with handler functions for each state.
    Handlers return either:
    - PhaseState: transition to that state
    - tuple[PhaseState, str]: transition with reason (for BLOCKED)
    - int: terminal state, return as exit code

    Args:
        issue_number: The GitHub issue number
        repo: Optional repo in owner/repo format
        resume: If True, resume from existing state
        dry_run: If True, don't make changes

    Returns:
        Exit code (0 = success, 1 = blocked, 2 = error)
    """
    # Load or create state
    if resume or state_exists(issue_number, repo):
        state = load_state(issue_number, repo)
        if not state:
            logging.error(f"No orchestration state found for issue #{issue_number}")
            return 2
        logging.info(f"Resuming orchestration from state: {state.state.value}")
    else:
        state = create_initial_state(issue_number)
        logging.info(f"Starting new orchestration for issue #{issue_number}")

    # Main workflow loop using state machine dispatch
    while True:
        handler = STATE_HANDLERS.get(state.state)
        if handler is None:
            logging.error(f"No handler for state: {state.state.value}")
            return 2

        result = handler(state, repo, dry_run)

        # Terminal state - handler returns exit code
        if isinstance(result, int):
            return result

        # State transition
        if isinstance(result, tuple):
            # Transition with reason (for BLOCKED state)
            next_state, reason = result
            state.transition_to(next_state, reason=reason)
        else:
            # Simple transition
            state.transition_to(result)

        save_state(state, repo)


def show_status(issue_number: int, repo: str | None = None) -> int:
    """Show orchestration status for an issue.

    Args:
        issue_number: The GitHub issue number
        repo: Optional repo in owner/repo format

    Returns:
        Exit code (0 = found, 1 = not found)
    """
    state = load_state(issue_number, repo)
    if not state:
        print(f"No orchestration state found for issue #{issue_number}")
        return 1

    print()
    print(f"Orchestration Status: Issue #{state.issue_number}")
    print("=" * 50)
    print(f"State: {state.state.value.upper()}")
    print(f"Started: {state.started}")
    print(f"Updated: {state.updated}")
    print()

    print("Progress:")
    stages = [
        "pre_validation",
        "pre_review",
        "implementation",
        "post_review",
    ]
    for stage in stages:
        cp = state.checkpoints.get(stage)
        if cp:
            status = "✓" if cp.passed else "✗"
            print(f"  {status} {stage}")
        else:
            print(f"  ⏸ {stage}")

    if state.review_cycles > 0:
        print(f"\nReview cycles: {state.review_cycles}/{state.max_review_cycles}")

    if state.blocked_reason:
        print(f"\nBlocked: {state.blocked_reason}")

    print()
    return 0


def pause_orchestration(issue_number: int, repo: str | None = None) -> int:
    """Pause orchestration for an issue.

    Args:
        issue_number: The GitHub issue number
        repo: Optional repo in owner/repo format

    Returns:
        Exit code
    """
    state = load_state(issue_number, repo)
    if not state:
        print(f"No orchestration state found for issue #{issue_number}")
        return 1

    if state.state in (PhaseState.COMPLETE, PhaseState.FAILED):
        print(f"Cannot pause: orchestration is {state.state.value}")
        return 1

    state.transition_to(PhaseState.BLOCKED, reason="Paused by user")
    save_state(state, repo)
    print(f"Orchestration paused for issue #{issue_number}")
    return 0


def abort_orchestration(issue_number: int, repo: str | None = None) -> int:
    """Abort orchestration for an issue.

    Args:
        issue_number: The GitHub issue number
        repo: Optional repo in owner/repo format

    Returns:
        Exit code
    """
    state = load_state(issue_number, repo)
    if not state:
        print(f"No orchestration state found for issue #{issue_number}")
        return 1

    # Delete local state
    delete_state_locally(issue_number)
    print(f"Orchestration aborted for issue #{issue_number}")
    print("Note: GitHub state comment preserved for reference")
    return 0


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Phase Orchestration Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s 52                    Start orchestration for issue #52
  %(prog)s 52 --resume           Resume from last checkpoint
  %(prog)s 52 --status           Show current status
  %(prog)s 52 --pause            Pause orchestration
  %(prog)s 52 --abort            Abort and cleanup
  %(prog)s 52 --dry-run          Preview without making changes
""",
    )
    parser.add_argument("issue_number", type=int, help="GitHub issue number")
    parser.add_argument("--repo", help="Repository in owner/repo format")
    parser.add_argument("--resume", action="store_true", help="Resume from checkpoint")
    parser.add_argument("--status", action="store_true", help="Show status")
    parser.add_argument("--pause", action="store_true", help="Pause orchestration")
    parser.add_argument("--abort", action="store_true", help="Abort orchestration")
    parser.add_argument("--dry-run", action="store_true", help="Preview only")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")

    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    # Auto-detect repo if not specified
    repo = args.repo or get_repo_from_remote()

    # Dispatch to appropriate function
    if args.status:
        return show_status(args.issue_number, repo)
    if args.pause:
        return pause_orchestration(args.issue_number, repo)
    if args.abort:
        return abort_orchestration(args.issue_number, repo)
    return run_orchestration(
        args.issue_number,
        repo,
        resume=args.resume,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    sys.exit(main())
