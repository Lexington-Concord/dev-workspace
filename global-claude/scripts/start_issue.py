#!/usr/bin/env python3
"""
Start Issue - Pull a GitHub Issue to start work.

Fetches issue details, parses task checklist, and outputs context
for Claude to set up the work session.
"""

import argparse
import contextlib
import json
import logging
import re
import subprocess
import sys
from dataclasses import dataclass

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s",
)

# Constants
SUCCESS_EXIT_CODE = 0
ERROR_EXIT_CODE = 1
PHASE_LABEL_PREFIX = "phase:"


@dataclass
class Task:
    """A task from an issue checklist."""

    description: str
    completed: bool


@dataclass
class IssueContext:
    """Parsed issue context for work session."""

    number: int
    title: str
    body: str
    state: str
    labels: list[str]
    tasks: list[Task]
    parent_issue: int | None
    plan_label: str | None
    phase_number: int | None
    url: str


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


def fetch_issue(repo: str, issue_number: int) -> IssueContext | None:
    """Fetch and parse a GitHub Issue."""
    result = run_gh_command(
        [
            "issue",
            "view",
            str(issue_number),
            "--repo",
            repo,
            "--json",
            "number,title,body,state,labels,url",
        ]
    )

    if result.returncode != SUCCESS_EXIT_CODE:
        logging.error(f"Failed to fetch issue #{issue_number}: {result.stderr}")
        return None

    data = json.loads(result.stdout)

    # Parse labels
    labels = [label["name"] for label in data.get("labels", [])]

    # Extract plan label
    plan_label = None
    for label in labels:
        if label.startswith("plan:"):
            plan_label = label
            break

    # Extract phase number
    phase_number = None
    for label in labels:
        if label.startswith(PHASE_LABEL_PREFIX):
            with contextlib.suppress(ValueError):
                phase_number = int(label.split(":")[1])
            break

    # Parse tasks from body
    body = data.get("body", "") or ""
    tasks = parse_tasks_from_body(body)

    # Find parent issue reference
    parent_issue = None
    parent_match = re.search(r"\*\*Parent:\*\*\s*#(\d+)", body)
    if parent_match:
        parent_issue = int(parent_match.group(1))

    return IssueContext(
        number=data["number"],
        title=data["title"],
        body=body,
        state=data["state"],
        labels=labels,
        tasks=tasks,
        parent_issue=parent_issue,
        plan_label=plan_label,
        phase_number=phase_number,
        url=data["url"],
    )


def parse_tasks_from_body(body: str) -> list[Task]:
    """Parse task checkboxes from issue body."""
    tasks = []
    for line in body.split("\n"):
        checkbox_match = re.match(r"^\s*[-*+]\s+\[([xX ])\]\s+(.+)$", line)
        if checkbox_match:
            completed = checkbox_match.group(1).lower() == "x"
            description = checkbox_match.group(2).strip()
            tasks.append(Task(description=description, completed=completed))
    return tasks


def fetch_parent_issue(repo: str, parent_number: int) -> dict | None:
    """Fetch parent issue for context."""
    result = run_gh_command(
        [
            "issue",
            "view",
            str(parent_number),
            "--repo",
            repo,
            "--json",
            "number,title",
        ]
    )

    if result.returncode != SUCCESS_EXIT_CODE:
        return None

    return json.loads(result.stdout)


def _print_header(issue: IssueContext) -> None:
    """Print session header."""
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"Starting work on #{issue.number}")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print()


def _print_metadata(issue: IssueContext, repo: str) -> None:
    """Print issue metadata section."""
    print(f"## {issue.title}")
    print()

    if issue.parent_issue:
        parent = fetch_parent_issue(repo, issue.parent_issue)
        if parent:
            print(f"**Parent Plan:** #{parent['number']} - {parent['title']}")

    if issue.plan_label:
        print(f"**Plan Label:** {issue.plan_label}")

    if issue.phase_number:
        print(f"**Phase:** {issue.phase_number}")

    print(f"**URL:** {issue.url}")
    print()


def _print_tasks(issue: IssueContext) -> None:
    """Print task summary and lists."""
    total_tasks = len(issue.tasks)
    completed_count = sum(1 for t in issue.tasks if t.completed)
    remaining_count = total_tasks - completed_count

    print(f"**Tasks:** {remaining_count} remaining ({completed_count}/{total_tasks} complete)")
    print()

    if not issue.tasks:
        return

    print("### Active Tasks")
    print()
    for task in issue.tasks:
        if not task.completed:
            print(f"- [ ] {task.description}")
    print()

    if completed_count > 0:
        print(f"### Completed Tasks ({completed_count})")
        print()
        for task in issue.tasks:
            if task.completed:
                print(f"- [x] {task.description}")
        print()


def _print_json_context(issue: IssueContext, parallel: bool) -> None:
    """Print JSON context block for Claude."""
    context = {
        "issue_number": issue.number,
        "title": issue.title,
        "url": issue.url,
        "plan_label": issue.plan_label,
        "phase_number": issue.phase_number,
        "parent_issue": issue.parent_issue,
        "tasks": [{"description": t.description, "completed": t.completed} for t in issue.tasks],
        "parallel_mode": parallel,
    }

    print("### Session Context")
    print()
    print("```json")
    print(json.dumps(context, indent=2))
    print("```")
    print()


def _print_instructions(parallel: bool) -> None:
    """Print instructions for Claude."""
    print("### Instructions")
    print()
    if parallel:
        print("**Parallel mode enabled.** Create worktrees and spawn agents for independent tasks.")
        print()
        print("1. Analyze tasks for independence")
        print("2. Create worktrees with /worktree-create")
        print("3. Spawn agents for each independent task")
        print("4. Monitor progress with /feature-status")
    else:
        print("1. Add remaining tasks to TodoWrite")
        print("2. Work through tasks sequentially")
        print("3. Run /session-done when finished")

    print()
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")


def output_session_context(
    issue: IssueContext,
    repo: str,
    parallel: bool = False,
) -> None:
    """Output the session context for Claude."""
    _print_header(issue)
    _print_metadata(issue, repo)
    _print_tasks(issue)
    _print_json_context(issue, parallel)
    _print_instructions(parallel)


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Start work on a GitHub Issue")
    parser.add_argument(
        "issue_number",
        type=int,
        help="GitHub Issue number",
    )
    parser.add_argument(
        "--repo",
        help="GitHub repository (owner/repo). Defaults to git remote origin.",
    )
    parser.add_argument(
        "--parallel",
        action="store_true",
        help="Enable parallel execution mode",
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

    # Fetch issue
    issue = fetch_issue(repo, args.issue_number)
    if not issue:
        return ERROR_EXIT_CODE

    if issue.state == "CLOSED":
        logging.warning(f"Issue #{issue.number} is closed. Reopening may be needed.")

    # Output context
    output_session_context(issue, repo, args.parallel)

    return SUCCESS_EXIT_CODE


if __name__ == "__main__":
    sys.exit(main())
