#!/usr/bin/env python3
"""
Plan to Issues - Convert plan files to GitHub Issues.

Creates a parent issue for the plan and child issues for each phase,
with tasks as checklists in the issue bodies.
"""

import argparse
import json
import logging
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

import yaml

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s",
)

LABEL_PREFIX = "plan"
PHASE_LABEL_PREFIX = "phase"


@dataclass
class Task:
    """A task (checkbox) in a phase."""

    description: str
    completed: bool
    line_number: int


@dataclass
class Phase:
    """A phase in a plan, containing tasks."""

    name: str
    number: int
    tasks: list[Task] = field(default_factory=list)
    context: str = ""  # Additional content under the phase header


@dataclass
class Plan:
    """A parsed plan with phases."""

    title: str
    overview: str
    phases: list[Phase]
    frontmatter: dict
    file_path: Path


class PlanParser:
    """Parser for plan files - extracts phases and tasks from markdown."""

    # Keywords that indicate a line is likely a phase header
    PHASE_KEYWORDS: ClassVar[list[str]] = [
        "implementation",
        "setup",
        "testing",
        "verification",
        "integration",
        "deployment",
        "cleanup",
        "backend",
        "frontend",
        "database",
    ]

    def __init__(self, plan_path: Path) -> None:
        """Initialize parser with path to plan file."""
        self.plan_path = plan_path
        self.content = plan_path.read_text()

    def _extract_frontmatter(self) -> tuple[dict, str]:
        """Extract YAML frontmatter and return (frontmatter_dict, markdown_content)."""
        if not self.content.startswith("---\n"):
            return {}, self.content

        lines = self.content.split("\n")
        for i in range(1, min(len(lines), 200)):
            if lines[i] == "---":
                frontmatter_raw = "\n".join(lines[1:i])
                markdown_content = "\n".join(lines[i + 1 :])
                try:
                    frontmatter = yaml.safe_load(frontmatter_raw) or {}
                except yaml.YAMLError:
                    frontmatter = {}
                return frontmatter, markdown_content

        return {}, self.content

    def _extract_title(self, frontmatter: dict, markdown_content: str) -> str:
        """Extract title from frontmatter or first H1 heading."""
        title = frontmatter.get("title", "")
        if title:
            return title

        h1_match = re.search(r"^#\s+(.+)$", markdown_content, re.MULTILINE)
        return h1_match.group(1).strip() if h1_match else self.plan_path.stem

    def _clean_phase_name(self, name: str) -> str:
        """Remove completion markers and time estimates from phase name."""
        cleaned = re.sub(r"\s*✅\s*COMPLETE\s*$", "", name)
        cleaned = re.sub(r"\s*✅\s*$", "", cleaned)
        return re.sub(r"\s*\([^)]*hours?\).*$", "", cleaned, flags=re.I)

    def _parse_numbered_phase_header(self, line: str) -> tuple[str, int] | None:
        """Parse a numbered phase header like '## Phase N: Name'.

        Returns (phase_name, phase_number) or None if not a match.
        """
        phase_match = re.match(r"^#{2,4}\s+(?:Phase\s+)?(\d+)[\.:]\s*(.+)$", line, re.IGNORECASE)
        if not phase_match:
            return None

        phase_number = int(phase_match.group(1))
        phase_name = self._clean_phase_name(phase_match.group(2).strip())
        return phase_name, phase_number

    def _parse_keyword_phase_header(self, line: str, current_phase_number: int) -> tuple[str, int] | None:
        """Parse a keyword-based phase header like '## Implementation'.

        Returns (phase_name, new_phase_number) or None if not a match.
        """
        alt_phase_match = re.match(r"^#{2,3}\s+(?!Phase\s+\d)([\w\s]+)(?:\s*[-:]\s*(.+))?$", line)
        if not alt_phase_match:
            return None

        header = line.lower()
        if not any(kw in header for kw in self.PHASE_KEYWORDS):
            return None

        phase_name = alt_phase_match.group(1).strip()
        if alt_phase_match.group(2):
            phase_name += " - " + alt_phase_match.group(2).strip()

        return phase_name, current_phase_number + 1

    def _parse_task_line(self, line: str, line_num: int) -> Task | None:
        """Parse a task checkbox line. Returns Task or None if not a task."""
        checkbox_match = re.match(r"^\s*[-*+]\s+\[([xX ])\]\s+(.+)$", line)
        if not checkbox_match:
            return None

        completed = checkbox_match.group(1).lower() == "x"
        description = checkbox_match.group(2).strip()

        # Skip strikethrough tasks
        if re.match(r"^~~.+~~", description):
            return None

        return Task(description=description, completed=completed, line_number=line_num)

    def _save_phase(
        self,
        phase: Phase | None,
        context_lines: list[str],
        phases: list[Phase],
    ) -> None:
        """Save a completed phase to the phases list."""
        if phase is not None:
            phase.context = "\n".join(context_lines).strip()
            phases.append(phase)

    def parse(self) -> Plan:
        """Parse the plan file and return a Plan object."""
        frontmatter, markdown_content = self._extract_frontmatter()
        title = self._extract_title(frontmatter, markdown_content)

        overview_lines: list[str] = []
        phases: list[Phase] = []
        current_phase: Phase | None = None
        phase_context_lines: list[str] = []
        in_overview = True
        phase_number = 0

        for line_num, line in enumerate(markdown_content.split("\n"), start=1):
            # Try numbered phase header first
            numbered_result = self._parse_numbered_phase_header(line)
            if numbered_result:
                self._save_phase(current_phase, phase_context_lines, phases)
                phase_name, phase_number = numbered_result
                current_phase = Phase(name=phase_name, number=phase_number)
                phase_context_lines = []
                in_overview = False
                continue

            # Try keyword-based phase header (only after overview)
            if not in_overview:
                keyword_result = self._parse_keyword_phase_header(line, phase_number)
                if keyword_result:
                    self._save_phase(current_phase, phase_context_lines, phases)
                    phase_name, phase_number = keyword_result
                    current_phase = Phase(name=phase_name, number=phase_number)
                    phase_context_lines = []
                    continue

            # Handle content lines
            if in_overview:
                overview_lines.append(line)
            elif current_phase is not None:
                task = self._parse_task_line(line, line_num)
                if task:
                    current_phase.tasks.append(task)
                else:
                    phase_context_lines.append(line)

        # Save final phase
        self._save_phase(current_phase, phase_context_lines, phases)

        return Plan(
            title=title,
            overview="\n".join(overview_lines).strip(),
            phases=phases,
            frontmatter=frontmatter,
            file_path=self.plan_path,
        )


def parse_plan_file(plan_path: Path) -> Plan:
    """Parse a plan file and extract phases with tasks.

    This is the public API - delegates to PlanParser class.
    """
    return PlanParser(plan_path).parse()


def run_gh_command(args: list[str], capture_output: bool = True) -> subprocess.CompletedProcess:
    """Run a gh CLI command."""
    cmd = ["gh", *args]
    logging.debug(f"Running: {' '.join(cmd)}")
    return subprocess.run(  # noqa: S603 # gh is a trusted CLI tool
        cmd, capture_output=capture_output, text=True, check=False
    )


def check_gh_auth() -> bool:
    """Check if gh CLI is authenticated."""
    result = run_gh_command(["auth", "status"])
    return result.returncode == 0


def get_repo_from_remote() -> str | None:
    """Extract owner/repo from git remote."""
    result = subprocess.run(
        ["git", "remote", "get-url", "origin"],  # noqa: S607 # git is a trusted CLI tool
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None

    url = result.stdout.strip()
    match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", url)
    if match:
        return match.group(1)
    return None


def get_plan_label(plan: Plan) -> str:
    """Get the label for a plan."""
    plan_id = plan.frontmatter.get("plan_id")
    if plan_id:
        return f"{LABEL_PREFIX}:{plan_id}"

    # Use directory name if in plans directory
    if plan.file_path.parent.name != "plans":
        return f"{LABEL_PREFIX}:{plan.file_path.parent.name}"

    return f"{LABEL_PREFIX}:{plan.file_path.stem}"


def ensure_labels_exist(repo: str, labels: list[str], dry_run: bool = False) -> bool:
    """Ensure labels exist in the repo."""
    result = run_gh_command(["label", "list", "--repo", repo, "--json", "name"])
    if result.returncode != 0:
        logging.warning(f"Failed to list labels: {result.stderr}")
        return False

    existing = {label["name"] for label in json.loads(result.stdout)}

    for label in labels:
        if label not in existing:
            if dry_run:
                logging.info(f"Would create label: {label}")
                continue

            color = "0366d6" if label.startswith(LABEL_PREFIX) else "6f42c1"
            result = run_gh_command(
                [
                    "label",
                    "create",
                    label,
                    "--repo",
                    repo,
                    "--description",
                    "Auto-created by /plan-to-issues",
                    "--color",
                    color,
                ]
            )
            if result.returncode != 0:
                logging.warning(f"Failed to create label {label}: {result.stderr}")
            else:
                logging.info(f"Created label: {label}")

    return True


def create_phase_issue(
    repo: str,
    phase: Phase,
    plan: Plan,
    plan_label: str,
    dry_run: bool = False,
) -> int | None:
    """Create an issue for a phase."""
    title = f"Phase {phase.number}: {phase.name}"

    body_parts = [f"## {phase.name}\n"]

    # Add plan context
    body_parts.append(f"**Plan:** {plan.title}")
    body_parts.append("")

    if phase.context:
        # Clean up context - remove nested headers
        context = re.sub(r"^#{3,}\s+", "### ", phase.context, flags=re.MULTILINE)
        body_parts.append(context)
        body_parts.append("")

    if phase.tasks:
        body_parts.append("### Tasks\n")
        for task in phase.tasks:
            checkbox = "[x]" if task.completed else "[ ]"
            body_parts.append(f"- {checkbox} {task.description}")
        body_parts.append("")

    body_parts.append("---")
    body_parts.append(f"_Plan: {plan.title}_")
    body_parts.append("_Auto-generated by `/plan-to-issues`_")

    body = "\n".join(body_parts)

    phase_label = f"{PHASE_LABEL_PREFIX}:{phase.number}"
    labels = f"{plan_label},{phase_label}"

    if dry_run:
        logging.info(f"Would create phase issue: {title}")
        return None

    result = run_gh_command(
        [
            "issue",
            "create",
            "--repo",
            repo,
            "--title",
            title,
            "--body",
            body,
            "--label",
            labels,
        ]
    )

    if result.returncode != 0:
        logging.error(f"Failed to create phase issue: {result.stderr}")
        return None

    match = re.search(r"/issues/(\d+)", result.stdout)
    if match:
        issue_num = int(match.group(1))
        logging.info(f"Created phase issue #{issue_num}: {title}")
        return issue_num
    return None


def convert_plan_to_issues(
    plan_path: Path,
    repo: str,
    dry_run: bool = False,
) -> dict:
    """Convert a plan file to GitHub Issues."""
    phase_issues: list[dict[str, object]] = []
    results: dict[str, object] = {
        "plan_path": str(plan_path),
        "phase_issues": phase_issues,
        "dry_run": dry_run,
    }

    # Parse plan
    plan = parse_plan_file(plan_path)

    if not plan.phases:
        logging.warning("No phases found in plan file")
        # Try to create at least tasks as a single phase
        return results

    logging.info(f"Found {len(plan.phases)} phases in plan: {plan.title}")

    # Get plan label
    plan_label = get_plan_label(plan)
    results["label"] = plan_label

    # Ensure labels exist
    phase_labels = [f"{PHASE_LABEL_PREFIX}:{p.number}" for p in plan.phases]
    ensure_labels_exist(repo, [plan_label, *phase_labels], dry_run)

    # Create phase issues (no parent issue - Project is the container)
    for phase in plan.phases:
        phase_issue = create_phase_issue(repo, phase, plan, plan_label, dry_run)
        phase_issues.append(
            {
                "number": phase.number,
                "name": phase.name,
                "issue": phase_issue,
                "task_count": len(phase.tasks),
            }
        )

    return results


def create_project(
    owner: str,
    title: str,
    dry_run: bool = False,
) -> int | None:
    """Create a new GitHub Project."""
    if dry_run:
        logging.info(f"Would create project: {title}")
        return None

    result = run_gh_command(
        [
            "project",
            "create",
            "--owner",
            owner,
            "--title",
            title,
            "--format",
            "json",
        ]
    )

    if result.returncode != 0:
        logging.error(f"Failed to create project: {result.stderr}")
        return None

    try:
        project_data = json.loads(result.stdout)
        project_number = project_data.get("number")
        if project_number:
            logging.info(f"Created project #{project_number}: {title}")
            return project_number
    except json.JSONDecodeError:
        logging.exception(f"Failed to parse project creation response: {result.stdout}")

    return None


def add_issue_to_project(
    owner: str,
    project_number: int,
    issue_url: str,
    dry_run: bool = False,
) -> bool:
    """Add an issue to a GitHub Project."""
    if dry_run:
        logging.info(f"Would add {issue_url} to project {project_number}")
        return True

    result = run_gh_command(
        [
            "project",
            "item-add",
            str(project_number),
            "--owner",
            owner,
            "--url",
            issue_url,
        ]
    )

    if result.returncode != 0:
        logging.warning(f"Failed to add to project: {result.stderr}")
        return False

    return True


def print_results(results: dict) -> None:
    """Print conversion results."""
    prefix = "[DRY RUN] " if results.get("dry_run") else ""

    print(f"\n{prefix}# Plan to Issues Results\n")
    print(f"**Plan:** {results['plan_path']}")
    print(f"**Label:** {results.get('label', 'N/A')}")

    if results.get("project"):
        project_num = results["project"]
        project_status = (
            "will create"
            if (results.get("project_created") and project_num == "(new)")
            else ("created" if results.get("project_created") else "existing")
        )
        if project_num == "(new)":
            print(f"**Project:** {project_status}")
        else:
            print(f"**Project:** #{project_num} ({project_status})")

        if results.get("project_title"):
            print(f"**Project Title:** {results['project_title']}")

    if results.get("phase_issues"):
        print("\n## Phase Issues")
        for phase in results["phase_issues"]:
            issue_ref = f"#{phase['issue']}" if phase["issue"] else "(would create)"
            print(f"- {issue_ref} - Phase {phase['number']}: {phase['name']} ({phase['task_count']} tasks)")

    print("\n## Summary")
    print(f"- Phase issues: {len(results.get('phase_issues', []))}")
    total_tasks = sum(p["task_count"] for p in results.get("phase_issues", []))
    print(f"- Total tasks: {total_tasks}")
    if results.get("project"):
        project_num = results["project"]
        if project_num == "(new)":
            project_action = "Will create new project and add issues"
        elif results.get("project_created"):
            project_action = f"Created and added to project #{project_num}"
        else:
            project_action = f"Added to existing project #{project_num}"
        print(f"- {project_action}")


def _resolve_plan_path(args: argparse.Namespace) -> Path | None:
    """Resolve plan path from arguments.

    Returns resolved Path or None if not found/specified.
    Logs appropriate error messages.
    """
    plan_path_str = args.plan_file_flag or args.plan_file
    if not plan_path_str:
        logging.error("No plan file specified")
        print("\nUsage:")
        print("  plan_to_issues.py ~/.claude/plans/my-plan/main.md")
        print("  plan_to_issues.py --plan ~/.claude/plans/my-plan/main.md --dry-run")
        return None

    plan_path = Path(plan_path_str).resolve()
    if not plan_path.exists():
        logging.error(f"Plan file not found: {plan_path}")
        return None

    return plan_path


def _resolve_repo(args: argparse.Namespace) -> str | None:
    """Resolve repository from arguments or git remote.

    Returns owner/repo string or None if not found.
    """
    if args.repo:
        return args.repo

    repo = get_repo_from_remote()
    if not repo:
        logging.error("Could not determine repo. Specify with --repo.")
        return None

    return repo


def _get_or_create_project(
    owner: str,
    plan_title: str,
    project_num: int | None,
    dry_run: bool,
) -> tuple[int | None, bool]:
    """Get existing project or create a new one.

    Returns (project_number, was_created).
    In dry-run mode, returns (None, True) for new project intent.
    """
    if project_num:
        logging.info(f"Using existing project #{project_num}")
        return project_num, False

    logging.info(f"Creating new project: {plan_title}")
    created_num = create_project(owner, plan_title, dry_run)

    if dry_run:
        return None, True

    if created_num:
        return created_num, True

    logging.warning("Failed to create project - issues created but not added to project")
    return None, False


def _add_issues_to_project(
    results: dict,
    repo: str,
    owner: str,
    project_number: int | None,
    dry_run: bool,
) -> None:
    """Add all phase issues to the project."""
    if not project_number and not dry_run:
        return

    for phase in results.get("phase_issues", []):
        if phase.get("issue") or dry_run:
            issue_url = f"https://github.com/{repo}/issues/{phase.get('issue', 'N/A')}"
            add_issue_to_project(owner, project_number or 0, issue_url, dry_run)


def _create_argument_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(description="Convert plan files to GitHub Issues")
    parser.add_argument(
        "plan_file",
        nargs="?",
        help="Path to plan file",
    )
    parser.add_argument(
        "--plan",
        dest="plan_file_flag",
        help="Path to plan file (alternative to positional)",
    )
    parser.add_argument(
        "--repo",
        help="GitHub repository (owner/repo). Defaults to git remote origin.",
    )
    parser.add_argument(
        "--project",
        type=int,
        help="GitHub Project number to add issues to (creates new project if not specified)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without creating issues",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging",
    )
    return parser


def main() -> int:
    """Main entry point."""
    parser = _create_argument_parser()
    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    # Resolve inputs
    plan_path = _resolve_plan_path(args)
    if not plan_path:
        return 1

    repo = _resolve_repo(args)
    if not repo:
        return 1

    # Check gh auth
    if not check_gh_auth():
        logging.error("gh CLI not authenticated. Run 'gh auth login' first.")
        return 1

    logging.info(f"Converting plan: {plan_path}")
    logging.info(f"Target repo: {repo}")

    # Convert plan to issues
    results = convert_plan_to_issues(plan_path, repo, args.dry_run)

    # Handle project creation/assignment
    plan = parse_plan_file(plan_path)
    owner = repo.split("/")[0]

    project_number, was_created = _get_or_create_project(owner, plan.title, args.project, args.dry_run)

    # Update results with project info
    if project_number or args.dry_run:
        results["project"] = project_number if project_number else "(new)"
        results["project_created"] = was_created
        if was_created:
            results["project_title"] = plan.title

    # Add issues to project
    _add_issues_to_project(results, repo, owner, project_number, args.dry_run)

    # Print results
    print_results(results)

    return 0


if __name__ == "__main__":
    sys.exit(main())
