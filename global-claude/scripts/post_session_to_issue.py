#!/usr/bin/env python3
"""
Post session summary to a GitHub Issue.

Updates the issue with a session summary comment and optionally
updates task checkboxes and closes if complete.
"""

import argparse
import json
import logging
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s",
)

# Constants
SUCCESS_EXIT_CODE = 0
ERROR_EXIT_CODE = 1


@dataclass
class SessionCommentData:
    """Data for posting a session summary comment."""

    summary: str
    completed_tasks: list[str] = field(default_factory=list)
    remaining_tasks: list[str] = field(default_factory=list)
    handoff_path: str | None = None
    pr_number: int | None = None


def run_gh_command(args: list[str], capture_output: bool = True) -> subprocess.CompletedProcess:
    """Run a gh CLI command."""
    cmd = ["gh", *args]
    logging.debug(f"Running: {' '.join(cmd)}")
    return subprocess.run(cmd, capture_output=capture_output, text=True, check=False)  # noqa: S603 - gh CLI is a trusted tool


def get_repo_from_remote() -> str | None:
    """Extract owner/repo from git remote."""
    result = subprocess.run(
        ["git", "remote", "get-url", "origin"],  # noqa: S607 - git is a trusted CLI tool
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != SUCCESS_EXIT_CODE:
        return None

    url = result.stdout.strip()
    match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", url)
    return match.group(1) if match else None


def get_issue(repo: str, issue_number: int) -> dict | None:
    """Fetch issue details."""
    result = run_gh_command(
        [
            "issue",
            "view",
            str(issue_number),
            "--repo",
            repo,
            "--json",
            "number,title,body,state",
        ]
    )

    if result.returncode != SUCCESS_EXIT_CODE:
        logging.error(f"Failed to fetch issue #{issue_number}: {result.stderr}")
        return None

    return json.loads(result.stdout)


def parse_tasks_from_body(body: str) -> list[dict]:
    """Parse task checkboxes from issue body."""
    tasks = []
    for line in body.split("\n"):
        checkbox_match = re.match(r"^(\s*[-*+]\s+)\[([xX ])\]\s+(.+)$", line)
        if checkbox_match:
            tasks.append(
                {
                    "prefix": checkbox_match.group(1),
                    "completed": checkbox_match.group(2).lower() == "x",
                    "description": checkbox_match.group(3).strip(),
                    "original_line": line,
                }
            )
    return tasks


def post_session_comment(
    repo: str,
    issue_number: int,
    data: SessionCommentData,
) -> bool:
    """Post a session summary comment to the issue.

    Args:
        repo: Repository in owner/repo format
        issue_number: GitHub issue number
        data: SessionCommentData containing summary, tasks, and optional metadata
    """
    timestamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")

    body_parts = [
        f"## Session Summary - {timestamp}",
        "",
    ]

    if data.summary:
        body_parts.append(data.summary)
        body_parts.append("")

    if data.completed_tasks:
        body_parts.append(f"### Completed ({len(data.completed_tasks)})")
        for task in data.completed_tasks:
            body_parts.append(f"- [x] {task}")
        body_parts.append("")

    if data.remaining_tasks:
        body_parts.append(f"### Remaining ({len(data.remaining_tasks)})")
        for task in data.remaining_tasks:
            body_parts.append(f"- [ ] {task}")
        body_parts.append("")

    if data.pr_number:
        body_parts.append(f"**Related PR:** #{data.pr_number}")
        body_parts.append("")

    if data.handoff_path:
        body_parts.append(f"**Handoff:** `{data.handoff_path}`")
        body_parts.append("")

    body_parts.append("---")
    body_parts.append("_Posted by `/session-done`_")

    body = "\n".join(body_parts)

    result = run_gh_command(
        [
            "issue",
            "comment",
            str(issue_number),
            "--repo",
            repo,
            "--body",
            body,
        ]
    )

    if result.returncode != SUCCESS_EXIT_CODE:
        logging.error(f"Failed to post comment: {result.stderr}")
        return False

    logging.info(f"Posted session summary to #{issue_number}")
    return True


def update_issue_tasks(
    repo: str,
    issue_number: int,
    completed_task_descriptions: list[str],
) -> bool:
    """Update issue body to check off completed tasks."""
    issue = get_issue(repo, issue_number)
    if not issue:
        return False

    body = issue.get("body", "") or ""
    if not body:
        return True  # Nothing to update

    # Parse existing tasks
    lines = body.split("\n")
    updated = False

    for i, line in enumerate(lines):
        checkbox_match = re.match(r"^(\s*[-*+]\s+)\[( )\]\s+(.+)$", line)
        if checkbox_match:
            prefix = checkbox_match.group(1)
            description = checkbox_match.group(3).strip()

            # Check if this task was completed
            if description in completed_task_descriptions:
                lines[i] = f"{prefix}[x] {description}"
                updated = True

    if not updated:
        return True  # No changes needed

    new_body = "\n".join(lines)

    result = run_gh_command(
        [
            "issue",
            "edit",
            str(issue_number),
            "--repo",
            repo,
            "--body",
            new_body,
        ]
    )

    if result.returncode != SUCCESS_EXIT_CODE:
        logging.error(f"Failed to update issue body: {result.stderr}")
        return False

    logging.info(f"Updated task checkboxes in #{issue_number}")
    return True


def close_issue_if_complete(
    repo: str,
    issue_number: int,
) -> bool:
    """Close issue if all tasks are complete."""
    issue = get_issue(repo, issue_number)
    if not issue:
        return False

    if issue["state"] == "CLOSED":
        return True  # Already closed

    body = issue.get("body", "") or ""
    tasks = parse_tasks_from_body(body)

    if not tasks:
        return True  # No tasks to track

    # Check if all tasks are complete
    all_complete = all(t["completed"] for t in tasks)

    if all_complete:
        result = run_gh_command(
            [
                "issue",
                "close",
                str(issue_number),
                "--repo",
                repo,
                "--comment",
                "All tasks complete. Closing.",
            ]
        )

        if result.returncode != SUCCESS_EXIT_CODE:
            logging.error(f"Failed to close issue: {result.stderr}")
            return False

        logging.info(f"Closed #{issue_number} - all tasks complete")

    return True


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Post session summary to GitHub Issue")
    parser.add_argument(
        "issue_number",
        type=int,
        help="GitHub Issue number",
    )
    parser.add_argument(
        "--repo",
        help="GitHub repository (owner/repo)",
    )
    parser.add_argument(
        "--summary",
        default="",
        help="Session summary text",
    )
    parser.add_argument(
        "--completed",
        default="",
        help="Comma-separated list of completed task descriptions",
    )
    parser.add_argument(
        "--handoff",
        help="Path to handoff document",
    )
    parser.add_argument(
        "--pr",
        type=int,
        help="Related PR number",
    )
    parser.add_argument(
        "--update-tasks",
        action="store_true",
        help="Update task checkboxes in issue body",
    )
    parser.add_argument(
        "--auto-close",
        action="store_true",
        help="Close issue if all tasks complete",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging",
    )

    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    # Determine repo
    repo = args.repo
    if not repo:
        repo = get_repo_from_remote()
        if not repo:
            logging.error("Could not determine repo. Specify with --repo.")
            return ERROR_EXIT_CODE

    # Parse completed tasks
    completed_tasks = []
    if args.completed:
        completed_tasks = [t.strip() for t in args.completed.split(",") if t.strip()]

    # Get issue to parse remaining tasks
    issue = get_issue(repo, args.issue_number)
    if not issue:
        return ERROR_EXIT_CODE

    body = issue.get("body", "") or ""
    all_tasks = parse_tasks_from_body(body)
    remaining_tasks = [t["description"] for t in all_tasks if not t["completed"]]

    # Filter out newly completed tasks from remaining
    remaining_tasks = [t for t in remaining_tasks if t not in completed_tasks]

    # Post comment
    comment_data = SessionCommentData(
        summary=args.summary,
        completed_tasks=completed_tasks,
        remaining_tasks=remaining_tasks,
        handoff_path=args.handoff,
        pr_number=args.pr,
    )
    if not post_session_comment(repo, args.issue_number, comment_data):
        return ERROR_EXIT_CODE

    # Update task checkboxes if requested
    if args.update_tasks and completed_tasks:
        update_issue_tasks(repo, args.issue_number, completed_tasks)

    # Auto-close if requested
    if args.auto_close:
        close_issue_if_complete(repo, args.issue_number)

    return SUCCESS_EXIT_CODE


if __name__ == "__main__":
    sys.exit(main())
