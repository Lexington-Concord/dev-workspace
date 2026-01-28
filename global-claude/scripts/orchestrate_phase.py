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
class ReviewFinding:
    """A single code review finding."""

    severity: str  # "critical", "major", "low"
    title: str
    file_path: str | None
    line_number: int | None
    problem: str
    impact: str | None
    fix: str | None

    def is_auto_fixable(self) -> bool:
        """Check if this finding can be auto-fixed.

        Auto-fixable findings are typically:
        - Linting violations (ruff can fix)
        - Simple formatting issues
        - Type annotation additions
        """
        auto_fix_keywords = [
            "ruff",
            "lint",
            "format",
            "import",
            "unused",
            "whitespace",
            "trailing",
        ]
        problem_lower = self.problem.lower()
        return any(kw in problem_lower for kw in auto_fix_keywords)


@dataclass
class ReviewReport:
    """Structured code review report with parsed findings."""

    findings: list[ReviewFinding]
    files_reviewed: int
    tests_passing: int | None
    tests_total: int | None
    ruff_status: str | None  # "pass", "fail", or None
    mypy_status: str | None  # "pass", "fail", or None
    overall_status: str  # "BLOCKED", "NEEDS_CHANGES", "READY"
    raw_text: str

    @property
    def findings_critical(self) -> int:
        """Count of critical findings."""
        return sum(1 for f in self.findings if f.severity == "critical")

    @property
    def findings_major(self) -> int:
        """Count of major findings."""
        return sum(1 for f in self.findings if f.severity == "major")

    @property
    def findings_low(self) -> int:
        """Count of low-priority findings."""
        return sum(1 for f in self.findings if f.severity == "low")

    @property
    def total_findings(self) -> int:
        """Total count of all findings."""
        return len(self.findings)

    @property
    def auto_fixable_count(self) -> int:
        """Count of findings that can be auto-fixed."""
        return sum(1 for f in self.findings if f.is_auto_fixable())

    def to_review_result(self) -> "ReviewResult":
        """Convert to legacy ReviewResult for compatibility."""
        return ReviewResult(
            approved=self.overall_status == "READY",
            findings_critical=self.findings_critical,
            findings_major=self.findings_major,
            findings_low=self.findings_low,
            findings_text=self.raw_text,
        )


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


# --- Review Report Parsing ---


def parse_review_finding(section_text: str, severity: str) -> ReviewFinding | None:
    """Parse a single finding from a review section.

    Expected format:
    #### [Issue Title]
    - **File**: `path/to/file.py:123`
    - **Problem**: [What is wrong]
    - **Impact**: [Why it matters]
    - **Fix**: [Specific action]

    Args:
        section_text: The text of the finding section
        severity: The severity level ("critical", "major", "low")

    Returns:
        ReviewFinding or None if parsing fails
    """
    title_match = re.search(r"^####\s+(.+)$", section_text, re.MULTILINE)
    if not title_match:
        return None

    title = title_match.group(1).strip()

    # Extract file path and line number
    file_path = None
    line_number = None
    file_match = re.search(r"\*\*File\*\*:\s*`([^`]+)`", section_text)
    if file_match:
        file_str = file_match.group(1)
        if ":" in file_str:
            parts = file_str.rsplit(":", 1)
            file_path = parts[0]
            try:
                line_number = int(parts[1])
            except ValueError:
                file_path = file_str
        else:
            file_path = file_str

    # Extract problem
    problem_match = re.search(r"\*\*Problem\*\*:\s*(.+?)(?=\n-|\n\n|\Z)", section_text, re.DOTALL)
    problem = problem_match.group(1).strip() if problem_match else title

    # Extract impact (optional)
    impact_match = re.search(r"\*\*Impact\*\*:\s*(.+?)(?=\n-|\n\n|\Z)", section_text, re.DOTALL)
    impact = impact_match.group(1).strip() if impact_match else None

    # Extract fix (optional)
    fix_match = re.search(r"\*\*Fix\*\*:\s*(.+?)(?=\n-|\n\n|\Z)", section_text, re.DOTALL)
    fix = fix_match.group(1).strip() if fix_match else None

    return ReviewFinding(
        severity=severity,
        title=title,
        file_path=file_path,
        line_number=line_number,
        problem=problem,
        impact=impact,
        fix=fix,
    )


def _parse_findings_section(section_text: str, severity: str) -> list[ReviewFinding]:
    """Parse findings from a severity section.

    Args:
        section_text: The text content of the section
        severity: The severity level ("critical", "major", "low")

    Returns:
        List of ReviewFinding objects
    """
    findings: list[ReviewFinding] = []
    finding_sections = re.split(r"(?=^####\s+)", section_text, flags=re.MULTILINE)
    for section in finding_sections:
        if section.strip():
            finding = parse_review_finding(section, severity)
            if finding:
                findings.append(finding)
    return findings


def _parse_low_priority_bullets(section_text: str) -> list[ReviewFinding]:
    """Parse bullet-point format findings from low priority section.

    Args:
        section_text: The low priority section text

    Returns:
        List of ReviewFinding objects
    """
    findings: list[ReviewFinding] = []
    bullet_matches = re.findall(r"^-\s+\*\*([^*]+)\*\*:\s*(.+)$", section_text, re.MULTILINE)
    for title, description in bullet_matches:
        findings.append(
            ReviewFinding(
                severity="low",
                title=title.strip(),
                file_path=None,
                line_number=None,
                problem=description.strip(),
                impact=None,
                fix=None,
            )
        )
    return findings


# Regex patterns for parsing review sections (using Unicode escapes for emoji)
# U+2139 = info, U+26A0 = warning, U+1F6A8 = siren
CRITICAL_SECTION_PATTERN = r"###\s*\U0001F6A8\s*Critical Issues.*?\n(.*?)(?=###\s*\u26a0|###\s*\u2139|##\s+Summary|\Z)"
MAJOR_SECTION_PATTERN = r"###\s*\u26a0\ufe0f?\s*Major Concerns.*?\n(.*?)(?=###\s*\u2139|##\s+Summary|\Z)"
LOW_SECTION_PATTERN = r"###\s*\u2139\ufe0f?\s*Low Priority.*?\n(.*?)(?=##\s+Summary|\Z)"


@dataclass
class ReviewSummary:
    """Parsed summary statistics from a review."""

    files_reviewed: int = 0
    tests_passing: int | None = None
    tests_total: int | None = None
    ruff_status: str | None = None
    mypy_status: str | None = None
    overall_status: str = "NEEDS_CHANGES"


def _parse_review_summary(review_text: str) -> ReviewSummary:
    """Parse the summary section of a review report.

    Args:
        review_text: The full review text

    Returns:
        ReviewSummary with parsed statistics
    """
    summary = ReviewSummary()

    summary_match = re.search(r"##\s+Summary\s*(.*?)(?=\Z)", review_text, re.DOTALL)
    if not summary_match:
        return summary

    text = summary_match.group(1)

    # Files reviewed
    files_match = re.search(r"\*\*Files reviewed\*\*:\s*(\d+)", text)
    if files_match:
        summary.files_reviewed = int(files_match.group(1))

    # Tests
    tests_match = re.search(r"\*\*Tests\*\*:\s*(\d+)/(\d+)", text)
    if tests_match:
        summary.tests_passing = int(tests_match.group(1))
        summary.tests_total = int(tests_match.group(2))

    # Linting status
    text_lower = text.lower()
    if "ruff" in text_lower:
        summary.ruff_status = "pass" if "\u2705" in text else "fail"
    if "mypy" in text_lower:
        summary.mypy_status = "pass" if "\u2705" in text else "fail"

    # Overall status
    if "BLOCKED" in text or "\U0001f6a8" in text:
        summary.overall_status = "BLOCKED"
    elif "READY" in text or "\u2705 READY" in text:
        summary.overall_status = "READY"

    return summary


def parse_review_report(review_text: str) -> ReviewReport:
    """Parse a code review report into structured format.

    Parses the standard review format with severity sections
    (Critical, Major, Low) and summary statistics.

    Args:
        review_text: The raw review report text

    Returns:
        ReviewReport with parsed findings
    """
    findings: list[ReviewFinding] = []

    # Parse Critical Issues section
    critical_match = re.search(CRITICAL_SECTION_PATTERN, review_text, re.DOTALL | re.IGNORECASE)
    if critical_match:
        findings.extend(_parse_findings_section(critical_match.group(1), "critical"))

    # Parse Major Concerns section
    major_match = re.search(MAJOR_SECTION_PATTERN, review_text, re.DOTALL | re.IGNORECASE)
    if major_match:
        findings.extend(_parse_findings_section(major_match.group(1), "major"))

    # Parse Low Priority section
    low_match = re.search(LOW_SECTION_PATTERN, review_text, re.DOTALL | re.IGNORECASE)
    if low_match:
        low_section = low_match.group(1)
        findings.extend(_parse_findings_section(low_section, "low"))
        findings.extend(_parse_low_priority_bullets(low_section))

    # Parse summary
    summary = _parse_review_summary(review_text)

    # Determine status from findings if not explicitly set
    if summary.overall_status == "NEEDS_CHANGES":
        critical_count = sum(1 for f in findings if f.severity == "critical")
        if critical_count > 0:
            summary.overall_status = "BLOCKED"
        elif len(findings) == 0:
            summary.overall_status = "READY"

    return ReviewReport(
        findings=findings,
        files_reviewed=summary.files_reviewed,
        tests_passing=summary.tests_passing,
        tests_total=summary.tests_total,
        ruff_status=summary.ruff_status,
        mypy_status=summary.mypy_status,
        overall_status=summary.overall_status,
        raw_text=review_text,
    )


# --- Helper Functions ---

# Exit codes
EXIT_SUCCESS = 0
EXIT_BLOCKED = 1
EXIT_ERROR = 2


# Trusted CLI commands that run_command is designed to execute.
# SECURITY: Only these commands should be passed to run_command().
# Adding untrusted user input as commands is a security risk.
TRUSTED_COMMANDS = frozenset({"git", "gh", "uv"})


def run_command(cmd: list[str], cwd: str | None = None) -> subprocess.CompletedProcess:
    """Run a shell command and return the result.

    Args:
        cmd: Command as list of strings. First element must be a trusted command.
        cwd: Optional working directory for the command.

    Returns:
        CompletedProcess with stdout, stderr, and returncode.

    Raises:
        ValueError: If command is empty or not in TRUSTED_COMMANDS.
    """
    if not cmd or cmd[0] not in TRUSTED_COMMANDS:
        msg = f"Untrusted command: {cmd[0] if cmd else 'empty'}. Allowed: {TRUSTED_COMMANDS}"
        raise ValueError(msg)

    logging.debug(f"Running: {' '.join(cmd)}")
    return subprocess.run(  # noqa: S603 - Validated against TRUSTED_COMMANDS above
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
        state.update_progress()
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

# Threshold for direct fixes vs spawning agents
DIRECT_FIX_THRESHOLD = 3  # Fix directly if <= 3 findings
PARALLEL_FIX_THRESHOLD = 5  # Spawn parallel agents if >= 5 findings


def collect_review_findings(validation: ValidationResult) -> list[ReviewFinding]:
    """Convert validation errors into review findings.

    Args:
        validation: The validation result with errors

    Returns:
        List of ReviewFinding objects
    """
    findings: list[ReviewFinding] = []

    for error in validation.errors:
        # Determine severity based on error type
        severity = "critical"  # Linting/type/test failures are critical

        # Try to extract file info from error message
        file_match = re.search(r"([^\s:]+\.py):?(\d+)?", error)
        file_path = file_match.group(1) if file_match else None
        line_number = int(file_match.group(2)) if file_match and file_match.group(2) else None

        # Determine finding type
        if "Ruff" in error or "ruff" in error.lower():
            title = "Ruff Linting Violation"
            fix = "Run `ruff check --fix .` to auto-fix or manually resolve violations"
        elif "MyPy" in error or "mypy" in error.lower() or "type" in error.lower():
            title = "Type Error"
            fix = "Add proper type annotations or fix type mismatches"
        elif "Test" in error or "pytest" in error.lower():
            title = "Test Failure"
            fix = "Fix failing tests or update tests to match new behavior"
        else:
            title = "Validation Error"
            fix = "Review and fix the reported issue"

        findings.append(
            ReviewFinding(
                severity=severity,
                title=title,
                file_path=file_path,
                line_number=line_number,
                problem=error[:500],  # Truncate long errors
                impact="Blocks merge - must be fixed before commit",
                fix=fix,
            )
        )

    return findings


def _format_finding_markdown(finding: ReviewFinding, include_impact: bool = True) -> list[str]:
    """Format a single finding as markdown lines.

    Args:
        finding: The finding to format
        include_impact: Whether to include impact field (for critical findings)

    Returns:
        List of markdown lines
    """
    lines = [f"#### {finding.title}"]
    if finding.file_path:
        loc = f"{finding.file_path}:{finding.line_number}" if finding.line_number else finding.file_path
        lines.append(f"- **File**: `{loc}`")
    lines.append(f"- **Problem**: {finding.problem}")
    if include_impact and finding.impact:
        lines.append(f"- **Impact**: {finding.impact}")
    if finding.fix:
        lines.append(f"- **Fix**: {finding.fix}")
    lines.append("")
    return lines


def _generate_findings_markdown(findings: list[ReviewFinding]) -> list[str]:
    """Generate markdown for all findings organized by severity.

    Args:
        findings: List of findings to format

    Returns:
        List of markdown lines
    """
    if not findings:
        return []

    lines = ["## Findings by Severity", ""]

    critical = [f for f in findings if f.severity == "critical"]
    if critical:
        lines.append("\U0001f6a8 Critical Issues (Must Fix)")  # 🚨
        lines.append("")
        for f in critical:
            lines.extend(_format_finding_markdown(f, include_impact=True))

    major = [f for f in findings if f.severity == "major"]
    if major:
        lines.append("### \u26a0\ufe0f Major Concerns (Should Fix)")  # ⚠️
        lines.append("")
        for f in major:
            lines.extend(_format_finding_markdown(f, include_impact=False))

    low = [f for f in findings if f.severity == "low"]
    if low:
        lines.append("### \u2139\ufe0f Low Priority (Nice to Fix)")
        lines.append("")
        for f in low:
            lines.append(f"- **{f.title}**: {f.problem}")
        lines.append("")

    return lines


def _generate_summary_markdown(
    findings: list[ReviewFinding],
    files_changed: list[str],
    validation: ValidationResult,
    overall_status: str,
) -> list[str]:
    """Generate markdown summary section.

    Args:
        findings: List of all findings
        files_changed: List of changed files
        validation: Validation result with check status
        overall_status: Overall review status

    Returns:
        List of markdown lines
    """
    lines = ["## Summary", "", f"- **Files reviewed**: {len(files_changed)}"]

    critical_count = sum(1 for f in findings if f.severity == "critical")
    major_count = sum(1 for f in findings if f.severity == "major")
    low_count = sum(1 for f in findings if f.severity == "low")
    lines.append(f"- **Findings**: {critical_count} critical, {major_count} major, {low_count} low")

    ruff_icon = "\u2705" if validation.checks.get("ruff", False) else "\u274c"  # ✅ or ❌
    mypy_icon = "\u2705" if validation.checks.get("mypy", False) else "\u274c"
    pytest_icon = "\u2705" if validation.checks.get("pytest", False) else "\u274c"

    lines.append(f"- **Ruff**: {ruff_icon}")
    lines.append(f"- **MyPy**: {mypy_icon}")
    lines.append(f"- **Tests**: {pytest_icon}")

    status_icons = {
        "READY": "\u2705 READY",
        "NEEDS_CHANGES": "\u26a0\ufe0f NEEDS CHANGES",
        "BLOCKED": "\U0001f6a8 BLOCKED",
    }
    lines.append(f"- **Status**: {status_icons.get(overall_status, overall_status)}")

    return lines


def generate_review_report(
    validation: ValidationResult,
    files_changed: list[str],
) -> ReviewReport:
    """Generate a structured review report from validation results.

    Args:
        validation: The validation result
        files_changed: List of files that were changed

    Returns:
        ReviewReport with findings and status
    """
    findings = collect_review_findings(validation)

    # Determine test status
    tests_passing = None
    tests_total = None
    if "pytest" in validation.checks:
        for error in validation.errors:
            if re.search(r"(\d+)\s*(?:failed|passed)", error):
                tests_total = 1
                tests_passing = 1 if validation.checks.get("pytest", False) else 0
                break

    # Determine overall status
    if validation.passed:
        overall_status = "READY"
    elif any(f.severity == "critical" for f in findings):
        overall_status = "BLOCKED"
    else:
        overall_status = "NEEDS_CHANGES"

    # Generate raw text
    raw_parts = ["# Code Review: Post-Implementation", ""]
    raw_parts.extend(_generate_findings_markdown(findings))
    raw_parts.extend(_generate_summary_markdown(findings, files_changed, validation, overall_status))

    return ReviewReport(
        findings=findings,
        files_reviewed=len(files_changed),
        tests_passing=tests_passing,
        tests_total=tests_total,
        ruff_status="pass" if validation.checks.get("ruff", False) else "fail",
        mypy_status="pass" if validation.checks.get("mypy", False) else "fail",
        overall_status=overall_status,
        raw_text="\n".join(raw_parts),
    )


def post_review_implementation(
    state: OrchestrationState,
    _repo: str | None = None,  # Reserved for future GitHub integration
) -> ReviewResult:
    """Run post-implementation code review.

    Runs project validation checks and generates a structured review report.
    The report includes findings categorized by severity.

    Args:
        state: Current orchestration state
        _repo: Optional repo in owner/repo format (reserved for future use)

    Returns:
        ReviewResult with findings
    """
    logging.info("Running post-implementation review...")

    # Check if there are uncommitted changes
    result = run_command(["git", "diff", "--stat"])
    changes = result.stdout.strip()

    if not changes:
        logging.warning("No changes detected - implementation may be incomplete")
        return ReviewResult(
            approved=True,
            findings_critical=0,
            findings_major=0,
            findings_low=0,
            findings_text="No changes detected. Implementation may be incomplete.",
        )

    # Get list of changed files
    files_changed = get_changed_files()
    logging.info(f"Reviewing {len(files_changed)} changed files")

    # Run project validation
    validation = run_project_checks()

    # Generate structured review report
    report = generate_review_report(validation, files_changed)

    # Store the report in state for use by fix_review_issues
    state.add_checkpoint(
        "post_review",
        report.overall_status == "READY",
        details={
            "findings_critical": report.findings_critical,
            "findings_major": report.findings_major,
            "findings_low": report.findings_low,
            "total_findings": report.total_findings,
            "auto_fixable": report.auto_fixable_count,
            "ruff_status": report.ruff_status,
            "mypy_status": report.mypy_status,
            "overall_status": report.overall_status,
            "files_changed": files_changed,
        },
    )

    # Log findings summary
    if report.total_findings > 0:
        logging.warning(
            f"Review found {report.findings_critical} critical, "
            f"{report.findings_major} major, {report.findings_low} low issues"
        )
        if report.auto_fixable_count > 0:
            logging.info(f"{report.auto_fixable_count} issues may be auto-fixable")
    else:
        logging.info("No review findings - code passes all checks")

    return report.to_review_result()


# --- Fix Cycle Stage ---


@dataclass
class FixStrategy:
    """Strategy for fixing review findings.

    Attributes:
        approach: The fix approach. Valid values:
            - "none": No findings to fix
            - "auto": Most findings are auto-fixable via ruff --fix
            - "direct": Small number of findings, fix directly
            - "parallel_agents": Many findings, spawn parallel agents
            - "manual": Manual intervention required
        auto_fix_count: Number of findings that can be auto-fixed
        manual_fix_count: Number of findings requiring manual intervention
        reason: Human-readable explanation of why this strategy was chosen
    """

    approach: str
    auto_fix_count: int
    manual_fix_count: int
    reason: str


def determine_fix_strategy(
    findings_critical: int,
    findings_major: int,
    findings_low: int,
    auto_fixable: int,
) -> FixStrategy:
    """Determine the best strategy for fixing review findings.

    Strategy selection:
    - If most findings are auto-fixable: run ruff --fix
    - If 1-3 findings: fix directly
    - If 5+ independent findings: spawn parallel agents
    - If cycle limit approaching: manual intervention

    Args:
        findings_critical: Count of critical findings
        findings_major: Count of major findings
        findings_low: Count of low-priority findings
        auto_fixable: Count of auto-fixable findings

    Returns:
        FixStrategy with recommended approach
    """
    total = findings_critical + findings_major + findings_low

    if total == 0:
        return FixStrategy(
            approach="none",
            auto_fix_count=0,
            manual_fix_count=0,
            reason="No findings to fix",
        )

    # If most findings are auto-fixable, try auto-fix first
    if auto_fixable > 0 and auto_fixable >= total * 0.5:
        return FixStrategy(
            approach="auto",
            auto_fix_count=auto_fixable,
            manual_fix_count=total - auto_fixable,
            reason=f"{auto_fixable}/{total} findings are auto-fixable via ruff --fix",
        )

    # Small number of findings - fix directly
    if total <= DIRECT_FIX_THRESHOLD:
        return FixStrategy(
            approach="direct",
            auto_fix_count=auto_fixable,
            manual_fix_count=total - auto_fixable,
            reason=f"Small number of findings ({total}) - fix directly",
        )

    # Many findings - parallel agents
    if total >= PARALLEL_FIX_THRESHOLD:
        return FixStrategy(
            approach="parallel_agents",
            auto_fix_count=auto_fixable,
            manual_fix_count=total - auto_fixable,
            reason=f"Many findings ({total}) - spawn parallel fix agents",
        )

    # Medium number - direct fixes
    return FixStrategy(
        approach="direct",
        auto_fix_count=auto_fixable,
        manual_fix_count=total - auto_fixable,
        reason=f"Medium number of findings ({total}) - fix directly",
    )


def attempt_auto_fixes() -> tuple[bool, str]:
    """Attempt to auto-fix issues using ruff.

    Runs:
    - ruff check --fix . (auto-fix safe violations)
    - ruff format . (apply formatting)

    Returns:
        Tuple of (success, message)
    """
    logging.info("Attempting auto-fixes with ruff...")

    # Run ruff check --fix
    result = run_command(["uv", "run", "ruff", "check", "--fix", "."])
    if result.returncode != 0:
        # ruff --fix returns non-zero if unfixable violations remain
        logging.warning("Some violations could not be auto-fixed")

    # Run ruff format
    result = run_command(["uv", "run", "ruff", "format", "."])
    if result.returncode != 0:
        return False, f"ruff format failed: {result.stderr}"

    # Verify remaining violations
    result = run_command(["uv", "run", "ruff", "check", "."])
    if result.returncode == 0:
        return True, "Auto-fix successful - all ruff violations resolved"

    remaining = result.stdout.count("\n")
    return False, f"Auto-fix applied but {remaining} violations remain"


def fix_review_issues(
    state: OrchestrationState,
    review_result: ReviewResult,
    _repo: str | None = None,  # Reserved for future parallel agent spawning
) -> tuple[bool, str]:
    """Address review findings.

    Strategy:
    - If most findings are auto-fixable: run ruff --fix
    - For 1-3 issues: report for direct fix (orchestration blocks)
    - For 5+ issues: report for parallel agents (orchestration blocks)

    Note: Actual implementation of fixes would require user/Claude intervention.
    This function determines the strategy and attempts auto-fixes.

    Args:
        state: Current orchestration state
        review_result: The review result with findings
        repo: Optional repo in owner/repo format

    Returns:
        Tuple of (fixes_attempted, message)
    """
    total_findings = review_result.findings_critical + review_result.findings_major + review_result.findings_low

    if total_findings == 0:
        logging.info("No findings to fix")
        return False, "No findings to fix"

    logging.info(f"Analyzing {total_findings} review findings...")

    # Get auto-fixable count from checkpoint if available
    checkpoint = state.checkpoints.get("post_review")
    auto_fixable = checkpoint.details.get("auto_fixable", 0) if checkpoint else 0

    # Determine fix strategy
    strategy = determine_fix_strategy(
        review_result.findings_critical,
        review_result.findings_major,
        review_result.findings_low,
        auto_fixable,
    )

    logging.info(f"Fix strategy: {strategy.approach} - {strategy.reason}")

    # Attempt auto-fixes if applicable
    if strategy.approach == "auto" or (strategy.auto_fix_count > 0 and strategy.approach != "none"):
        success, message = attempt_auto_fixes()
        logging.info(f"Auto-fix result: {message}")

        if success:
            # Record that auto-fix was attempted
            state.add_checkpoint(
                f"fix_cycle_{state.review_cycles}",
                passed=True,
                details={
                    "strategy": strategy.approach,
                    "auto_fixes_applied": True,
                    "message": message,
                },
            )
            return True, message

        # Auto-fix didn't fully resolve - continue with strategy
        if strategy.manual_fix_count > 0:
            logging.warning(f"{strategy.manual_fix_count} findings require manual intervention")

    # Record fix attempt in checkpoint
    state.add_checkpoint(
        f"fix_cycle_{state.review_cycles}",
        passed=False,
        details={
            "strategy": strategy.approach,
            "auto_fixes_applied": strategy.approach == "auto",
            "findings_critical": review_result.findings_critical,
            "findings_major": review_result.findings_major,
            "findings_low": review_result.findings_low,
            "manual_required": strategy.manual_fix_count,
        },
    )

    # Build guidance message
    guidance_parts = [
        f"Fix strategy: {strategy.approach}",
        f"Total findings: {total_findings}",
        f"  Critical: {review_result.findings_critical}",
        f"  Major: {review_result.findings_major}",
        f"  Low: {review_result.findings_low}",
    ]

    if strategy.approach == "direct":
        guidance_parts.extend(
            [
                "",
                "Recommended: Fix these issues directly",
                "Resume orchestration after fixes are applied.",
            ]
        )
    elif strategy.approach == "parallel_agents":
        guidance_parts.extend(
            [
                "",
                "Recommended: Spawn parallel agents to fix independent issues",
                "Categories to parallelize:",
                "  - Linting fixes (ruff violations)",
                "  - Type fixes (mypy errors)",
                "  - Test fixes (failing tests)",
                "",
                "After agents complete, run integration tests before resuming.",
            ]
        )

    message = "\n".join(guidance_parts)

    # For strategies requiring manual intervention, we return True to indicate
    # fixes were attempted (auto-fix), but the orchestration should still block
    # waiting for manual resolution
    return True, message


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


def prompt_commit_signoff(results: dict, auto_approve: bool = False) -> bool:
    """Prompt user for commit signoff.

    Args:
        results: Results dict from present_results()
        auto_approve: If True, skip prompt and return True

    Returns:
        True if user approves, False otherwise

    Raises:
        RuntimeError: If non-interactive without auto_approve flag
    """
    print("\n" + "=" * 50)
    print("COMMIT SIGNOFF REQUIRED")
    print("=" * 50)
    print(f"Issue: #{results['issue_number']}")
    print(f"Tasks: {results['tasks_completed']}/{results['tasks_total']}")
    print(f"Review cycles: {results['review_cycles']}")
    print(f"Files changed: {results['files_changed']}")
    if results["diff_stat"]:
        print("\nChanges:")
        print(results["diff_stat"])
    print("=" * 50)
    print()

    # Auto-approve if flag is set
    if auto_approve:
        logging.info("Auto-approve enabled - creating commit")
        return True

    # Require interactive terminal
    if not sys.stdin.isatty():
        msg = "Non-interactive mode requires --auto-approve flag for commit signoff"
        raise RuntimeError(msg)

    response = input("Create commit? [Y/n]: ").strip().lower()
    return response in ("", "y", "yes")


def create_commit(state: OrchestrationState, repo: str | None = None) -> str | None:
    """Create a commit for the completed phase.

    Args:
        state: Current orchestration state
        repo: Optional repo in owner/repo format

    Returns:
        Short commit hash if successful, None on failure
    """
    issue = get_issue_details(state.issue_number, repo)
    title = issue.get("title", f"Phase #{state.issue_number}") if issue else f"Phase #{state.issue_number}"

    # Stage all changes
    result = run_command(["git", "add", "-A"])
    if result.returncode != 0:
        logging.error(f"Failed to stage changes: {result.stderr}")
        return None

    # Create commit message
    commit_msg = f"""feat: {title}

Completes phase #{state.issue_number}

Tasks completed: {state.tasks_completed}/{state.tasks_total}
Review cycles: {state.review_cycles}

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
"""

    # Create commit
    result = run_command(["git", "commit", "-m", commit_msg])
    if result.returncode != 0:
        logging.error(f"Failed to create commit: {result.stderr}")
        return None

    # Get the commit hash
    result = run_command(["git", "rev-parse", "HEAD"])
    if result.returncode != 0:
        logging.error(f"Failed to get commit hash: {result.stderr}")
        return None

    commit_hash = result.stdout.strip()[:7]  # Short hash
    logging.info(f"Commit created: {commit_hash}")
    return commit_hash


def create_pr(
    state: OrchestrationState,
    commit_hash: str,
    repo: str | None = None,
) -> str:
    """Create a pull request for the completed phase.

    Args:
        state: Current orchestration state
        commit_hash: Short commit hash to include in PR
        repo: Optional repo in owner/repo format

    Returns:
        PR URL if successful

    Raises:
        RuntimeError: If on main/master branch or PR creation fails
    """
    # Check if on main branch (error - require feature branch)
    result = run_command(["git", "branch", "--show-current"])
    if result.returncode != 0:
        msg = f"Failed to get current branch: {result.stderr}"
        raise RuntimeError(msg)

    current_branch = result.stdout.strip()
    if current_branch in ("main", "master"):
        msg = (
            f"Cannot complete orchestration on {current_branch} branch. "
            "Please work on a feature branch to enable PR creation."
        )
        raise RuntimeError(msg)

    # Get issue details for PR title
    issue = get_issue_details(state.issue_number, repo)
    title = issue.get("title", f"Phase #{state.issue_number}") if issue else f"Phase #{state.issue_number}"

    # Build PR body
    body = f"""## Summary

Completes phase #{state.issue_number}: {title}

- Tasks completed: {state.tasks_completed}/{state.tasks_total}
- Review cycles: {state.review_cycles}
- Commit: {commit_hash}

Closes #{state.issue_number}

---
🤖 Generated with [Claude Code](https://claude.com/claude-code)
"""

    # Push branch to remote first
    result = run_command(["git", "push", "-u", "origin", current_branch])
    if result.returncode != 0:
        msg = f"Failed to push branch: {result.stderr}"
        raise RuntimeError(msg)

    # Create PR using gh CLI
    cmd = ["gh", "pr", "create", "--title", f"feat: {title}", "--body", body]
    if repo:
        cmd.extend(["--repo", repo])

    result = run_command(cmd)
    if result.returncode != 0:
        msg = f"Failed to create PR: {result.stderr}"
        raise RuntimeError(msg)

    # Extract PR URL from output
    pr_url = result.stdout.strip()
    logging.info(f"PR created: {pr_url}")
    return pr_url


def close_issue(
    issue_number: int,
    commit_hash: str,
    repo: str | None = None,
) -> bool:
    """Close the GitHub issue with completion comment.

    Args:
        issue_number: GitHub issue number
        commit_hash: Commit hash to include in comment
        repo: Optional repo in owner/repo format

    Returns:
        True if closed successfully
    """
    comment = f"✅ Phase complete!\n\nCommit: {commit_hash}"

    cmd = ["gh", "issue", "close", str(issue_number), "--comment", comment]
    if repo:
        cmd.extend(["--repo", repo])

    result = run_command(cmd)
    if result.returncode != 0:
        logging.error(f"Failed to close issue: {result.stderr}")
        return False

    logging.info(f"Closed issue #{issue_number}")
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
) -> PhaseState | tuple[PhaseState, str]:
    """Handle POST_REVIEW state - code review of implementation."""
    logging.info("=== Post-Review Stage ===")
    result = post_review_implementation(state, repo)

    # Checkpoint is added inside post_review_implementation with full details

    if result.approved:
        logging.info("Post-review passed - all checks clean")
        return PhaseState.COMPLETE

    # Log detailed findings summary
    total = result.findings_critical + result.findings_major + result.findings_low
    logging.warning(
        f"Post-review found {total} issues: "
        f"{result.findings_critical} critical, "
        f"{result.findings_major} major, "
        f"{result.findings_low} low"
    )

    # Check if we've exceeded review cycles before even trying fixes
    if state.review_cycles >= state.max_review_cycles:
        blocked_reason = (
            f"Review cycle limit reached ({state.review_cycles}/{state.max_review_cycles})\n\n"
            f"**Findings:**\n"
            f"- Critical: {result.findings_critical}\n"
            f"- Major: {result.findings_major}\n"
            f"- Low: {result.findings_low}\n\n"
            f"User intervention required to decide next steps."
        )
        return PhaseState.BLOCKED, blocked_reason

    return PhaseState.FIXING


def _handle_fixing(
    state: OrchestrationState,
    repo: str | None,
    dry_run: bool,
) -> PhaseState | tuple[PhaseState, str]:
    """Handle FIXING state - address review findings."""
    logging.info(f"=== Fix Cycle Stage (Cycle {state.review_cycles + 1}/{state.max_review_cycles}) ===")

    # Get review findings from checkpoint
    post_review_cp = state.checkpoints.get("post_review")
    if not post_review_cp:
        # Also check for re-review checkpoints
        for i in range(state.review_cycles, 0, -1):
            cp_name = f"re_review_{i}"
            if cp_name in state.checkpoints:
                post_review_cp = state.checkpoints[cp_name]
                break

    if not post_review_cp:
        logging.error("No review checkpoint found - cannot determine what to fix")
        return PhaseState.BLOCKED, "No review findings available - cannot proceed with fixes"

    # Build ReviewResult from checkpoint details
    # MIGRATION: Checkpoint key format changed from Phase 3 to Phase 4:
    #   Old format (Phase 3): "critical", "major", "low"
    #   New format (Phase 4): "findings_critical", "findings_major", "findings_low"
    # Support both formats for backward compatibility with existing state files.
    # TODO: Remove old format support in Phase 7 after all states have migrated.
    findings_critical = post_review_cp.details.get("findings_critical", post_review_cp.details.get("critical", 0))
    findings_major = post_review_cp.details.get("findings_major", post_review_cp.details.get("major", 0))
    findings_low = post_review_cp.details.get("findings_low", post_review_cp.details.get("low", 0))

    review_result = ReviewResult(
        approved=False,
        findings_critical=findings_critical,
        findings_major=findings_major,
        findings_low=findings_low,
        findings_text=post_review_cp.details.get("raw_text", ""),
    )

    total_findings = findings_critical + findings_major + findings_low
    logging.info(f"Attempting to fix {total_findings} findings...")

    # Attempt fixes (includes auto-fix)
    if not dry_run:
        fixes_attempted, fix_message = fix_review_issues(state, review_result, repo)
        logging.info(f"Fix result: {fix_message}")

        if fixes_attempted:
            # Auto-fix was attempted - re-verify
            validation = run_project_checks()
            if validation.passed:
                logging.info("Auto-fix resolved all issues!")
                # Go directly to re-review to confirm
                if state.increment_review_cycle():
                    return PhaseState.RE_REVIEW
    else:
        logging.info("[DRY RUN] Skipping actual fix attempts")

    # Increment review cycle
    if not state.increment_review_cycle():
        logging.error("Review cycle limit reached")
        blocked_reason = (
            f"Review cycle limit reached ({state.review_cycles}/{state.max_review_cycles})\n\n"
            f"**Remaining findings:**\n"
            f"- Critical: {findings_critical}\n"
            f"- Major: {findings_major}\n"
            f"- Low: {findings_low}\n\n"
            f"Options:\n"
            f"1. Manually fix remaining issues and resume\n"
            f"2. Increase max_review_cycles and retry\n"
            f"3. Accept current state and proceed (not recommended if critical issues remain)"
        )
        return PhaseState.BLOCKED, blocked_reason

    logging.info(f"Proceeding to re-review (cycle {state.review_cycles}/{state.max_review_cycles})")
    return PhaseState.RE_REVIEW


def _handle_re_review(
    state: OrchestrationState,
    repo: str | None,
    _dry_run: bool,
) -> PhaseState | tuple[PhaseState, str]:
    """Handle RE_REVIEW state - re-review after fixes."""
    logging.info(f"=== Re-Review Stage (After Cycle {state.review_cycles}) ===")

    # Run the same review as post-review
    result = post_review_implementation(state, repo)

    # Store as re_review checkpoint with cycle number
    checkpoint_name = f"re_review_{state.review_cycles}"
    state.add_checkpoint(
        checkpoint_name,
        result.approved,
        agent_id=result.agent_id,
        details={
            "findings_critical": result.findings_critical,
            "findings_major": result.findings_major,
            "findings_low": result.findings_low,
            "cycle": state.review_cycles,
        },
    )

    if result.approved:
        logging.info("Re-review passed - all checks clean")
        return PhaseState.COMPLETE

    total = result.findings_critical + result.findings_major + result.findings_low
    logging.warning(
        f"Re-review found {total} remaining issues: "
        f"{result.findings_critical} critical, "
        f"{result.findings_major} major, "
        f"{result.findings_low} low"
    )

    # Check if we've hit the cycle limit
    if state.review_cycles >= state.max_review_cycles:
        blocked_reason = (
            f"Review cycle limit reached ({state.review_cycles}/{state.max_review_cycles})\n\n"
            f"After {state.review_cycles} fix cycles, issues remain:\n"
            f"- Critical: {result.findings_critical}\n"
            f"- Major: {result.findings_major}\n"
            f"- Low: {result.findings_low}\n\n"
            f"User intervention required."
        )
        return PhaseState.BLOCKED, blocked_reason

    logging.info("Continuing to next fix cycle")
    return PhaseState.FIXING


def _handle_complete(
    state: OrchestrationState,
    repo: str | None,
    dry_run: bool,
) -> int:
    """Handle COMPLETE state - get signoff, create commit, create PR, close issue.

    Args:
        state: Current orchestration state
        repo: Optional repo in owner/repo format
        dry_run: If True, don't make changes

    Returns:
        Exit code
    """
    logging.info("=== Orchestration Complete ===")

    results = present_results(state, repo)

    # Dry run - just show results
    if dry_run:
        print("\n" + "=" * 50)
        print("PHASE ORCHESTRATION COMPLETE (DRY RUN)")
        print("=" * 50)
        print(f"Issue: #{results['issue_number']}")
        print(f"Tasks: {results['tasks_completed']}/{results['tasks_total']}")
        print(f"Review cycles: {results['review_cycles']}")
        print(f"Files changed: {results['files_changed']}")
        if results["diff_stat"]:
            print("\nChanges:")
            print(results["diff_stat"])
        print("=" * 50)
        return EXIT_SUCCESS

    # Prompt for commit signoff
    try:
        if not prompt_commit_signoff(results, state.auto_approve):
            logging.info("User declined commit signoff")
            print("\nCommit declined. Orchestration paused.")
            print(f"To resume: /orchestrate-phase {state.issue_number} --resume")
            return EXIT_BLOCKED
    except RuntimeError:
        logging.exception("Commit signoff failed")
        print("Use --auto-approve flag for non-interactive mode.")
        return EXIT_ERROR

    # Create commit
    commit_hash = create_commit(state, repo)
    if not commit_hash:
        logging.error("Failed to create commit")
        return EXIT_ERROR

    logging.info(f"Commit created: {commit_hash}")

    # Create PR (required - errors if on main branch)
    try:
        pr_url = create_pr(state, commit_hash, repo)
    except RuntimeError:
        logging.exception("PR creation failed")
        return EXIT_ERROR

    # Close issue (PR will link via "Closes #N" but we also post status)
    close_issue(state.issue_number, commit_hash, repo)

    # Post final status
    post_orchestration_status(
        state=state,
        stage="Complete",
        status="✅ COMPLETE",
        details=(
            f"Tasks: {results['tasks_completed']}/{results['tasks_total']}\n"
            f"Review cycles: {results['review_cycles']}\n"
            f"Files changed: {results['files_changed']}\n"
            f"Commit: {commit_hash}\n"
            f"PR: {pr_url}"
        ),
        repo=repo,
    )

    print("\n" + "=" * 50)
    print("PHASE ORCHESTRATION COMPLETE")
    print("=" * 50)
    print(f"Commit: {commit_hash}")
    print(f"PR: {pr_url}")
    print("=" * 50)

    return EXIT_SUCCESS


def _determine_blocked_stage(state: OrchestrationState) -> str:
    """Determine which stage caused the BLOCKED state.

    Args:
        state: Current orchestration state

    Returns:
        Stage name string
    """
    # Check standard checkpoints
    checkpoint_stages = [
        ("pre_validation", "Pre-Validation"),
        ("pre_review", "Pre-Review"),
        ("implementation", "Implementation"),
        ("post_review", "Post-Review"),
    ]
    for cp_name, stage_name in checkpoint_stages:
        if cp_name in state.checkpoints and not state.checkpoints[cp_name].passed:
            return stage_name

    # Check review cycle limit
    if state.review_cycles >= state.max_review_cycles:
        return "Review Cycle Limit"

    # Check for re-review or fix cycle failures
    for i in range(state.review_cycles, 0, -1):
        if f"re_review_{i}" in state.checkpoints and not state.checkpoints[f"re_review_{i}"].passed:
            return f"Re-Review (Cycle {i})"
        if f"fix_cycle_{i}" in state.checkpoints and not state.checkpoints[f"fix_cycle_{i}"].passed:
            return f"Fix Cycle {i}"

    return "Unknown Stage"


def _handle_blocked(
    state: OrchestrationState,
    repo: str | None,
    dry_run: bool,
) -> int:
    """Handle BLOCKED state - report block and return blocked exit code."""
    logging.warning(f"Orchestration BLOCKED: {state.blocked_reason}")

    stage = _determine_blocked_stage(state)

    # Post status to GitHub (unless dry run)
    if not dry_run:
        post_orchestration_status(
            state=state,
            stage=stage,
            status="\u274c BLOCKED",  # ❌
            details=state.blocked_reason or "Unknown reason",
            repo=repo,
        )

    # Print terminal output
    print("\n" + "=" * 50)
    print("ORCHESTRATION BLOCKED")
    print("=" * 50)
    print(f"Stage: {stage}")
    print(f"Reason: {state.blocked_reason}")
    print()
    if state.review_cycles >= state.max_review_cycles:
        print(f"Review cycles exhausted: {state.review_cycles}/{state.max_review_cycles}")
        print()
        print("Options:")
        print("  1. Fix remaining issues manually and resume")
        print("  2. Override max cycles (edit state and increase max_review_cycles)")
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
    auto_approve: bool = False,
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
        auto_approve: If True, skip commit signoff prompt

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

    # Set auto_approve flag from CLI (overrides persisted state)
    state.auto_approve = auto_approve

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
  %(prog)s 52 --auto-approve     Skip commit signoff prompt
""",
    )
    parser.add_argument("issue_number", type=int, help="GitHub issue number")
    parser.add_argument("--repo", help="Repository in owner/repo format")
    parser.add_argument("--resume", action="store_true", help="Resume from checkpoint")
    parser.add_argument("--status", action="store_true", help="Show status")
    parser.add_argument("--pause", action="store_true", help="Pause orchestration")
    parser.add_argument("--abort", action="store_true", help="Abort orchestration")
    parser.add_argument("--dry-run", action="store_true", help="Preview only")
    parser.add_argument(
        "--auto-approve",
        action="store_true",
        help="Auto-approve commit signoff (for CI/automation)",
    )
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
        auto_approve=args.auto_approve,
    )


if __name__ == "__main__":
    sys.exit(main())
