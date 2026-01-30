"""
Session context collector for pattern extraction.

Collects information about the current coding session including:
- Files edited
- Ruff violations encountered
- Review feedback (if available)

This context is used by the learner to extract new patterns.
"""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

# Ruff output pattern: path/file.py:10:5: CODE message
RUFF_VIOLATION_PATTERN = re.compile(
    r"^(?P<file>[^:]+):(?P<line>\d+):(?P<col>\d+):\s+(?P<code>[A-Z]+\d+)\s+(?P<message>.+)$",
    re.MULTILINE,
)

# Session context temp file (set by hooks)
SESSION_CONTEXT_FILE = Path(os.environ.get("HOME") or "/tmp") / ".claude" / "session-context.json"  # noqa: S108


@dataclass
class RuffViolation:
    """A single ruff linting violation."""

    file: Path
    line: int
    column: int
    code: str
    message: str

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "file": str(self.file),
            "line": self.line,
            "column": self.column,
            "code": self.code,
            "message": self.message,
        }


@dataclass
class PatternCandidate:
    """A potential pattern extracted from repeated violations."""

    violation_code: str
    count: int
    message: str
    examples: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "violation_code": self.violation_code,
            "count": self.count,
            "message": self.message,
            "examples": self.examples,
            "files": self.files,
        }


@dataclass
class SessionContext:
    """Collected context from a coding session."""

    files_edited: list[Path] = field(default_factory=list)
    ruff_violations: list[RuffViolation] = field(default_factory=list)
    review_feedback: list[str] = field(default_factory=list)
    git_diff_summary: str = ""
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "files_edited": [str(f) for f in self.files_edited],
            "ruff_violations": [v.to_dict() for v in self.ruff_violations],
            "review_feedback": self.review_feedback,
            "git_diff_summary": self.git_diff_summary,
            "timestamp": self.timestamp.isoformat(),
        }


def parse_ruff_violations(output: str) -> list[RuffViolation]:
    """Parse ruff output into structured violations.

    Args:
        output: Raw output from `ruff check` command.

    Returns:
        List of parsed violations.
    """
    violations: list[RuffViolation] = []

    for match in RUFF_VIOLATION_PATTERN.finditer(output):
        violations.append(
            RuffViolation(
                file=Path(match.group("file")),
                line=int(match.group("line")),
                column=int(match.group("col")),
                code=match.group("code"),
                message=match.group("message").strip(),
            )
        )

    return violations


def aggregate_violations(
    violations: Sequence[RuffViolation],
    min_count: int = 2,
) -> list[PatternCandidate]:
    """Aggregate violations by code to find patterns.

    Args:
        violations: List of ruff violations.
        min_count: Minimum occurrences to consider a pattern.

    Returns:
        List of pattern candidates that meet the minimum count.
    """
    # Group by violation code
    by_code: dict[str, list[RuffViolation]] = {}
    for v in violations:
        if v.code not in by_code:
            by_code[v.code] = []
        by_code[v.code].append(v)

    candidates: list[PatternCandidate] = []

    for code, code_violations in by_code.items():
        if len(code_violations) >= min_count:
            # Use first message as representative
            message = code_violations[0].message

            # Collect unique examples (file:line format)
            examples = [f"{v.file}:{v.line}" for v in code_violations[:5]]

            # Collect unique files
            files = list({str(v.file) for v in code_violations})

            candidates.append(
                PatternCandidate(
                    violation_code=code,
                    count=len(code_violations),
                    message=message,
                    examples=examples,
                    files=files,
                )
            )

    # Sort by count descending
    candidates.sort(key=lambda c: c.count, reverse=True)

    return candidates


def run_ruff_check(path: Path | str) -> tuple[str, list[RuffViolation]]:
    """Run ruff check on a path and parse results.

    Args:
        path: File or directory to check.

    Returns:
        Tuple of (raw_output, parsed_violations).
    """
    try:
        result = subprocess.run(  # noqa: S603 - trusted subprocess
            ["uv", "run", "ruff", "check", str(path)],  # noqa: S607
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        output = result.stdout + result.stderr
        violations = parse_ruff_violations(output)
    except subprocess.TimeoutExpired:
        return "ruff check timed out", []
    except FileNotFoundError:
        return "ruff not found", []
    else:
        return output, violations


def get_git_changed_files(repo_path: Path | str | None = None) -> list[Path]:
    """Get list of files changed in current git session.

    Args:
        repo_path: Path to git repository (uses cwd if None).

    Returns:
        List of changed file paths.
    """
    try:
        cwd = Path(repo_path) if repo_path else None
        result = subprocess.run(
            ["git", "diff", "--name-only", "HEAD"],  # noqa: S607 - trusted subprocess
            capture_output=True,
            text=True,
            timeout=10,
            cwd=cwd,
            check=False,
        )
        if result.returncode != 0:
            return []

        return [Path(line.strip()) for line in result.stdout.splitlines() if line.strip()]
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return []


def get_git_diff_summary(repo_path: Path | str | None = None) -> str:
    """Get a summary of git changes in current session.

    Args:
        repo_path: Path to git repository (uses cwd if None).

    Returns:
        Diff stat summary string.
    """
    try:
        cwd = Path(repo_path) if repo_path else None
        result = subprocess.run(
            ["git", "diff", "--stat", "HEAD"],  # noqa: S607 - trusted subprocess
            capture_output=True,
            text=True,
            timeout=10,
            cwd=cwd,
            check=False,
        )
        if result.returncode != 0:
            return ""
        return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return ""


def collect_session_context(
    repo_path: Path | str | None = None,
    run_ruff: bool = True,
) -> SessionContext:
    """Collect all available session context.

    Args:
        repo_path: Path to git repository (uses cwd if None).
        run_ruff: Whether to run ruff check on changed files.

    Returns:
        SessionContext with collected data.
    """
    context = SessionContext()

    # Get changed files from git
    context.files_edited = get_git_changed_files(repo_path)

    # Get git diff summary
    context.git_diff_summary = get_git_diff_summary(repo_path)

    # Run ruff on changed Python files
    if run_ruff:
        python_files = [f for f in context.files_edited if f.suffix == ".py"]
        for py_file in python_files:
            # Check if file exists (might be deleted)
            full_path = Path(repo_path or ".") / py_file
            if full_path.exists():
                _, violations = run_ruff_check(full_path)
                context.ruff_violations.extend(violations)

    return context


def format_context_for_extraction(context: SessionContext) -> str:
    """Format session context for the extraction prompt.

    Args:
        context: Collected session context.

    Returns:
        Formatted string for LLM prompt.
    """
    lines: list[str] = []

    # Files edited
    if context.files_edited:
        lines.append("## Files Edited")
        for f in context.files_edited:
            lines.append(f"- {f}")
        lines.append("")

    # Git diff summary
    if context.git_diff_summary:
        lines.append("## Git Changes Summary")
        lines.append("```")
        lines.append(context.git_diff_summary)
        lines.append("```")
        lines.append("")

    # Ruff violations
    if context.ruff_violations:
        lines.append("## Ruff Violations Found")
        # Group by code
        candidates = aggregate_violations(context.ruff_violations, min_count=1)
        for candidate in candidates:
            lines.append(f"- **{candidate.violation_code}** ({candidate.count}x): {candidate.message}")
            for example in candidate.examples[:3]:
                lines.append(f"  - {example}")
        lines.append("")

    # Review feedback
    if context.review_feedback:
        lines.append("## Review Feedback")
        for feedback in context.review_feedback:
            lines.append(f"- {feedback}")
        lines.append("")

    return "\n".join(lines) if lines else "No significant session activity detected."


if __name__ == "__main__":
    # Test collection
    import json

    context = collect_session_context()
    print("Session Context:")
    print(json.dumps(context.to_dict(), indent=2))
    print("\nFormatted for extraction:")
    print(format_context_for_extraction(context))
