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


def run_gh_command(
    args: list[str], capture_output: bool = True
) -> subprocess.CompletedProcess:
    """Run a gh CLI command."""
    cmd = ["gh"] + args
    logging.debug(f"Running: {' '.join(cmd)}")
    return subprocess.run(cmd, capture_output=capture_output, text=True)


def check_gh_auth() -> bool:
    """Check if gh CLI is authenticated."""
    result = run_gh_command(["auth", "status"])
    return result.returncode == 0


def get_repo_from_remote() -> str | None:
    """Extract owner/repo from git remote."""
    result = subprocess.run(
        ["git", "remote", "get-url", "origin"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None

    url = result.stdout.strip()
    match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", url)
    if match:
        return match.group(1)
    return None


def parse_plan_file(plan_path: Path) -> Plan:
    """Parse a plan file and extract phases with tasks."""
    content = plan_path.read_text()

    # Extract frontmatter
    frontmatter: dict = {}
    markdown_content = content
    if content.startswith("---\n"):
        lines = content.split("\n")
        for i in range(1, min(len(lines), 200)):
            if lines[i] == "---":
                frontmatter_raw = "\n".join(lines[1:i])
                markdown_content = "\n".join(lines[i + 1 :])
                try:
                    frontmatter = yaml.safe_load(frontmatter_raw) or {}
                except yaml.YAMLError:
                    frontmatter = {}
                break

    # Get title from frontmatter or first H1
    title = frontmatter.get("title", "")
    if not title:
        h1_match = re.search(r"^#\s+(.+)$", markdown_content, re.MULTILINE)
        if h1_match:
            title = h1_match.group(1).strip()
        else:
            title = plan_path.stem

    # Extract overview (content before first phase)
    overview_lines = []
    phases: list[Phase] = []
    current_phase: Phase | None = None
    phase_context_lines: list[str] = []

    lines = markdown_content.split("\n")
    in_overview = True
    phase_number = 0

    for line_num, line in enumerate(lines, start=1):
        # Detect phase headers: ## Phase N:, ### Phase N:, etc.
        phase_match = re.match(
            r"^#{2,4}\s+(?:Phase\s+)?(\d+)[\.:]\s*(.+)$", line, re.IGNORECASE
        )
        if phase_match:
            # Save previous phase if exists
            if current_phase is not None:
                current_phase.context = "\n".join(phase_context_lines).strip()
                phases.append(current_phase)

            phase_number = int(phase_match.group(1))
            phase_name = phase_match.group(2).strip()
            # Clean up phase name
            phase_name = re.sub(r"\s*✅\s*COMPLETE\s*$", "", phase_name)
            phase_name = re.sub(r"\s*✅\s*$", "", phase_name)
            phase_name = re.sub(r"\s*\([^)]*hours?\).*$", "", phase_name, flags=re.I)

            current_phase = Phase(name=phase_name, number=phase_number)
            phase_context_lines = []
            in_overview = False
            continue

        # Also match: ## Phase Name (without number) - assign incrementing numbers
        alt_phase_match = re.match(
            r"^#{2,3}\s+(?!Phase\s+\d)([\w\s]+)(?:\s*[-:]\s*(.+))?$", line
        )
        if alt_phase_match and not in_overview:
            # Check if this looks like a phase header (contains key words)
            header = line.lower()
            phase_keywords = [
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
            if any(kw in header for kw in phase_keywords):
                if current_phase is not None:
                    current_phase.context = "\n".join(phase_context_lines).strip()
                    phases.append(current_phase)

                phase_number += 1
                phase_name = alt_phase_match.group(1).strip()
                if alt_phase_match.group(2):
                    phase_name += " - " + alt_phase_match.group(2).strip()

                current_phase = Phase(name=phase_name, number=phase_number)
                phase_context_lines = []
                continue

        if in_overview:
            overview_lines.append(line)
        elif current_phase is not None:
            # Check for task checkbox
            checkbox_match = re.match(r"^\s*[-*+]\s+\[([xX ])\]\s+(.+)$", line)
            if checkbox_match:
                completed = checkbox_match.group(1).lower() == "x"
                description = checkbox_match.group(2).strip()
                # Skip strikethrough tasks
                if not re.match(r"^~~.+~~", description):
                    current_phase.tasks.append(
                        Task(
                            description=description,
                            completed=completed,
                            line_number=line_num,
                        )
                    )
            else:
                phase_context_lines.append(line)

    # Save last phase
    if current_phase is not None:
        current_phase.context = "\n".join(phase_context_lines).strip()
        phases.append(current_phase)

    overview = "\n".join(overview_lines).strip()

    return Plan(
        title=title,
        overview=overview,
        phases=phases,
        frontmatter=frontmatter,
        file_path=plan_path,
    )


def get_plan_label(plan: Plan) -> str:
    """Get the label for a plan."""
    plan_id = plan.frontmatter.get("plan_id")
    if plan_id:
        return f"{LABEL_PREFIX}:{plan_id}"

    # Use directory name if in plans directory
    if plan.file_path.parent.name != "plans":
        return f"{LABEL_PREFIX}:{plan.file_path.parent.name}"

    return f"{LABEL_PREFIX}:{plan.file_path.stem}"


def ensure_labels_exist(
    repo: str, labels: list[str], dry_run: bool = False
) -> bool:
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
            result = run_gh_command([
                "label",
                "create",
                label,
                "--repo",
                repo,
                "--description",
                f"Auto-created by /plan-to-issues",
                "--color",
                color,
            ])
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

    result = run_gh_command([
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
    ])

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
    results = {
        "plan_path": str(plan_path),
        "phase_issues": [],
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
    ensure_labels_exist(repo, [plan_label] + phase_labels, dry_run)

    # Create phase issues (no parent issue - Project is the container)
    for phase in plan.phases:
        phase_issue = create_phase_issue(
            repo, phase, plan, plan_label, dry_run
        )
        results["phase_issues"].append({
            "number": phase.number,
            "name": phase.name,
            "issue": phase_issue,
            "task_count": len(phase.tasks),
        })

    return results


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

    result = run_gh_command([
        "project",
        "item-add",
        str(project_number),
        "--owner",
        owner,
        "--url",
        issue_url,
    ])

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
        print(f"**Project:** {results['project']}")

    if results.get("phase_issues"):
        print(f"\n## Phase Issues")
        for phase in results["phase_issues"]:
            issue_ref = f"#{phase['issue']}" if phase["issue"] else "(would create)"
            print(
                f"- {issue_ref} - Phase {phase['number']}: {phase['name']} "
                f"({phase['task_count']} tasks)"
            )

    print("\n## Summary")
    print(f"- Phase issues: {len(results.get('phase_issues', []))}")
    total_tasks = sum(p["task_count"] for p in results.get("phase_issues", []))
    print(f"- Total tasks: {total_tasks}")
    if results.get("project"):
        print(f"- Added to project: {results['project']}")


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Convert plan files to GitHub Issues"
    )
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
        help="GitHub Project number to add issues to",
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

    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    # Determine plan file
    plan_path_str = args.plan_file_flag or args.plan_file
    if not plan_path_str:
        logging.error("No plan file specified")
        print("\nUsage:")
        print("  plan_to_issues.py ~/.claude/plans/my-plan/main.md")
        print("  plan_to_issues.py --plan ~/.claude/plans/my-plan/main.md --dry-run")
        return 1

    plan_path = Path(plan_path_str).resolve()
    if not plan_path.exists():
        logging.error(f"Plan file not found: {plan_path}")
        return 1

    # Determine repo
    repo = args.repo
    if not repo:
        repo = get_repo_from_remote()
        if not repo:
            logging.error("Could not determine repo. Specify with --repo.")
            return 1

    # Check gh auth
    if not check_gh_auth():
        logging.error("gh CLI not authenticated. Run 'gh auth login' first.")
        return 1

    logging.info(f"Converting plan: {plan_path}")
    logging.info(f"Target repo: {repo}")

    # Convert
    results = convert_plan_to_issues(plan_path, repo, args.dry_run)

    # Add to project if specified
    if args.project:
        owner = repo.split("/")[0]
        results["project"] = args.project
        for phase in results.get("phase_issues", []):
            if phase.get("issue"):
                issue_url = f"https://github.com/{repo}/issues/{phase['issue']}"
                add_issue_to_project(owner, args.project, issue_url, args.dry_run)

    # Print results
    print_results(results)

    return 0


if __name__ == "__main__":
    sys.exit(main())
