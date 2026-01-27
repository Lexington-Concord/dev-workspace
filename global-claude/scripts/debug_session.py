#!/usr/bin/env python3
"""
Debug session management for bug-fixing workflows.

Provides utilities for creating, tracking, and summarizing debug sessions.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, TypeAlias

if TYPE_CHECKING:
    from collections.abc import Callable

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

# Session file location relative to repo root
SESSION_DIR = ".debug"

# Issue statuses
ISSUE_STATUSES = ("fixed", "deferred", "escalated", "investigating")


# ---------------------------------------------------------------------------
# SessionParser - Handles parsing session files into structured data
# ---------------------------------------------------------------------------


class SessionParser:
    """Parses session files into structured data."""

    # Field name mapping for issue parsing
    ISSUE_FIELD_MAP: ClassVar[dict[str, str]] = {
        "status": "status",
        "time_spent": "time_spent",
        "root_cause": "root_cause",
        "fix": "fix",
        "attempts": "attempts",
        "context": "context",
        "blocker": "blocker",
        "agent_id": "agent_id",
    }

    def __init__(self, session_path: Path) -> None:
        """Initialize parser with session file path.

        Args:
            session_path: Path to the session file
        """
        self.session_path = session_path
        self.content = session_path.read_text()

    def _parse_frontmatter(self) -> dict[str, str | int | None]:
        """Parse YAML frontmatter from session content.

        Returns:
            Dictionary of frontmatter key-value pairs
        """
        frontmatter: dict[str, str | int | None] = {}
        frontmatter_match = re.search(r"^---\n(.*?)\n---", self.content, re.DOTALL)
        if not frontmatter_match:
            return frontmatter

        for line in frontmatter_match.group(1).strip().split("\n"):
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            value = value.strip()
            # Parse known types
            if key == "project":
                frontmatter[key.strip()] = int(value) if value.isdigit() else None
            else:
                frontmatter[key.strip()] = value

        return frontmatter

    def _parse_issue_fields(self, body: str) -> dict[str, str | int | None]:
        """Parse fields from an issue body.

        Args:
            body: The body text of an issue section

        Returns:
            Dictionary of parsed field values
        """
        fields: dict[str, str | int | None] = {
            "status": "investigating",
            "time_spent": None,
            "root_cause": None,
            "fix": None,
            "attempts": 1,
            "context": None,
            "blocker": None,
            "agent_id": None,
        }

        field_pattern = re.compile(r"- \*\*(.+?)\*\*: (.+)")
        for field_match in field_pattern.finditer(body):
            field_name = field_match.group(1).lower().replace(" ", "_")
            field_value = field_match.group(2).strip()

            if field_name not in self.ISSUE_FIELD_MAP:
                continue

            if field_name == "attempts":
                fields["attempts"] = int(field_value) if field_value.isdigit() else 1
            else:
                fields[field_name] = field_value

        return fields

    def _parse_issues(self) -> list[dict[str, str | int | None]]:
        """Parse issues from session content.

        Returns:
            List of issue dictionaries
        """
        issues: list[dict[str, str | int | None]] = []
        issue_pattern = re.compile(
            r"### Issue (\d+): (.+?)\n(.*?)(?=### Issue|\Z)",
            re.DOTALL,
        )

        for match in issue_pattern.finditer(self.content):
            issue_num = int(match.group(1))
            title = match.group(2).strip()
            body = match.group(3).strip()

            issue: dict[str, str | int | None] = {
                "number": issue_num,
                "title": title,
            }
            issue.update(self._parse_issue_fields(body))
            issues.append(issue)

        return issues

    def _parse_agents(self) -> list[dict[str, str]]:
        """Parse running agents from session content.

        Returns:
            List of agent dictionaries with id and task
        """
        agents: list[dict[str, str]] = []
        agents_section = re.search(
            r"## Running Agents\n(.*?)(?=##|\Z)",
            self.content,
            re.DOTALL,
        )
        if not agents_section:
            return agents

        agent_pattern = re.compile(r"- Agent (\w+): (.+)")
        for match in agent_pattern.finditer(agents_section.group(1)):
            agents.append(
                {
                    "id": match.group(1),
                    "task": match.group(2).strip(),
                }
            )

        return agents

    def parse(self) -> dict:
        """Parse the session file into structured data.

        Returns:
            Dictionary with session data including frontmatter, issues, and agents
        """
        return {
            "path": str(self.session_path),
            "frontmatter": self._parse_frontmatter(),
            "issues": self._parse_issues(),
            "agents": self._parse_agents(),
        }


# ---------------------------------------------------------------------------
# PostmortemBuilder - Builds postmortem documents from session summaries
# ---------------------------------------------------------------------------


class PostmortemBuilder:
    """Builds postmortem markdown documents from session summaries."""

    def __init__(self, summary: dict, session_path: Path) -> None:
        """Initialize builder with session summary.

        Args:
            summary: Session summary from get_session_summary()
            session_path: Path to the original session file
        """
        self.summary = summary
        self.session_path = session_path
        self._lines: list[str] = []

    def _extract_date_from_session(self) -> str:
        """Extract date string from session path.

        Returns:
            Date string in YYYY-MM-DD format, or 'Unknown'
        """
        session_name = self.session_path.stem
        date_match = re.search(r"(\d{4}-\d{2}-\d{2})", session_name)
        return date_match.group(1) if date_match else "Unknown"

    def _build_header(self) -> list[str]:
        """Build postmortem header section.

        Returns:
            List of header lines
        """
        date_str = self._extract_date_from_session()
        return [
            f"# Debug Postmortem: {date_str}",
            "",
        ]

    def _build_summary_section(self) -> list[str]:
        """Build summary statistics section.

        Returns:
            List of summary section lines
        """
        return [
            "## Summary",
            f"- **Duration**: {self.summary['duration'] or 'Unknown'}",
            f"- **Issues found**: {self.summary['total_issues']}",
            f"- **Fixed**: {self.summary['fixed']}",
            f"- **Deferred**: {self.summary['deferred']}",
            f"- **Escalated**: {self.summary['escalated']}",
            "",
        ]

    def _build_fixed_section(self) -> list[str]:
        """Build fixed issues section.

        Returns:
            List of fixed issues section lines (empty if no fixed issues)
        """
        if not self.summary["fixed_issues"]:
            return []

        lines = ["## Fixed Issues"]
        for i, issue in enumerate(self.summary["fixed_issues"], 1):
            fix_desc = issue.get("fix") or issue.get("root_cause") or "See session file"
            lines.append(f"{i}. **{issue['title']}** - {fix_desc}")
        lines.append("")
        return lines

    def _build_deferred_section(self) -> list[str]:
        """Build deferred issues section.

        Returns:
            List of deferred issues section lines (empty if no deferred issues)
        """
        if not self.summary["deferred_issues"]:
            return []

        lines = ["## Deferred Issues"]
        for i, issue in enumerate(self.summary["deferred_issues"], 1):
            blocker = issue.get("blocker") or issue.get("context") or "No context captured"
            lines.append(f"{i}. **{issue['title']}** - {blocker}")
        lines.append("")
        return lines

    def _build_escalated_section(self) -> list[str]:
        """Build escalated issues section.

        Returns:
            List of escalated issues section lines (empty if no escalated issues)
        """
        if not self.summary["escalated_issues"]:
            return []

        lines = ["## Escalated Issues"]
        for i, issue in enumerate(self.summary["escalated_issues"], 1):
            agent_id = issue.get("agent_id")
            if agent_id:
                lines.append(f"{i}. **{issue['title']}** - Agent {agent_id}: pending")
            else:
                lines.append(f"{i}. **{issue['title']}** - See session file")
        lines.append("")
        return lines

    def _build_agents_warning(self) -> list[str]:
        """Build running agents warning section.

        Returns:
            List of agents warning section lines (empty if no running agents)
        """
        if not self.summary["running_agents"]:
            return []

        lines = [
            "## Running Agents",
            "",
            "**Note**: These agents were still running when the session ended:",
        ]
        for agent in self.summary["running_agents"]:
            lines.append(f"- Agent {agent['id']}: {agent['task']}")
        lines.append("")
        return lines

    def _build_next_steps(self) -> list[str]:
        """Build next steps section.

        Returns:
            List of next steps section lines
        """
        lines = ["## Next Steps"]

        if self.summary["deferred_issues"]:
            lines.append("- [ ] Address deferred issues when time permits")
        if self.summary["escalated_issues"] or self.summary["running_agents"]:
            lines.append("- [ ] Review agent findings for escalated issues")
        if not self.summary["deferred_issues"] and not self.summary["escalated_issues"]:
            lines.append("- All issues resolved!")

        lines.append("")
        return lines

    def _build_session_link(self) -> list[str]:
        """Build session details link section.

        Returns:
            List of session link section lines
        """
        return [
            "## Session Details",
            f"See: [{self.session_path}]({self.session_path})",
            "",
        ]

    def build(self) -> str:
        """Build complete postmortem document.

        Returns:
            Complete postmortem markdown content
        """
        lines: list[str] = []
        lines.extend(self._build_header())
        lines.extend(self._build_summary_section())
        lines.extend(self._build_fixed_section())
        lines.extend(self._build_deferred_section())
        lines.extend(self._build_escalated_section())
        lines.extend(self._build_agents_warning())
        lines.extend(self._build_next_steps())
        lines.extend(self._build_session_link())
        return "\n".join(lines)


def create_session(project: int | None = None) -> Path:
    """Create a new debug session file.

    Args:
        project: Optional GitHub Project number for tracking

    Returns:
        Path to the created session file
    """
    session_dir = Path(SESSION_DIR)
    session_dir.mkdir(exist_ok=True)

    timestamp = datetime.now(UTC)
    filename = f"session-{timestamp.strftime('%Y-%m-%d-%H%M')}.md"
    session_path = session_dir / filename

    # Build frontmatter
    frontmatter_lines = [
        "---",
        f"started: {timestamp.isoformat()}",
        "status: active",
    ]
    if project is not None:
        frontmatter_lines.append(f"project: {project}")
    frontmatter_lines.append("---")

    # Build content
    content_lines = [
        "",
        f"# Debug Session: {timestamp.strftime('%Y-%m-%d %H:%M')}",
        "",
        "## Issues",
        "",
        "_No issues logged yet._",
        "",
        "## Running Agents",
        "",
        "_No agents running._",
        "",
    ]

    full_content = "\n".join(frontmatter_lines + content_lines)
    session_path.write_text(full_content)

    logger.info(f"Created session: {session_path}")
    return session_path


def find_active_session() -> Path | None:
    """Find the most recent active debug session.

    Returns:
        Path to active session file, or None if not found
    """
    session_dir = Path(SESSION_DIR)
    if not session_dir.exists():
        return None

    # Find most recent session file
    sessions = sorted(session_dir.glob("session-*.md"), reverse=True)
    for session_path in sessions:
        content = session_path.read_text()
        if "status: active" in content:
            return session_path

    return None


def parse_session(session_path: Path) -> dict:
    """Parse a session file into structured data.

    Args:
        session_path: Path to session file

    Returns:
        Dictionary with session data including frontmatter and issues
    """
    return SessionParser(session_path).parse()


def add_issue(
    session_path: Path,
    title: str,
    status: str = "investigating",
    context: str | None = None,
) -> int:
    """Add an issue to the session file.

    Args:
        session_path: Path to session file
        title: Brief title for the issue
        status: Initial status (fixed, deferred, escalated, investigating)
        context: Optional context about the issue

    Returns:
        The issue number (1-indexed)
    """
    session_data = parse_session(session_path)
    issues = session_data["issues"]

    # Determine next issue number
    next_num = max((i["number"] for i in issues), default=0) + 1

    # Build issue section
    issue_lines = [
        f"### Issue {next_num}: {title}",
        f"- **Status**: {status}",
        "- **Attempts**: 1",
    ]
    if context:
        issue_lines.append(f"- **Context**: {context}")
    issue_lines.append("")

    # Read current content
    content = session_path.read_text()

    # Replace placeholder if first issue
    if "_No issues logged yet._" in content:
        content = content.replace("_No issues logged yet._\n", "")

    # Insert before ## Running Agents section
    insertion_point = content.find("## Running Agents")
    if insertion_point == -1:
        # No agents section, append at end
        content = content.rstrip() + "\n\n" + "\n".join(issue_lines)
    else:
        # Insert before agents section
        content = (
            content[:insertion_point].rstrip() + "\n\n" + "\n".join(issue_lines) + "\n" + content[insertion_point:]
        )

    session_path.write_text(content)
    logger.info(f"Added issue {next_num}: {title}")

    return next_num


def update_issue(
    session_path: Path,
    issue_num: int,
    updates: dict,
) -> bool:
    """Update an issue in the session file.

    Args:
        session_path: Path to session file
        issue_num: Issue number to update
        updates: Dictionary of fields to update

    Returns:
        True if issue was found and updated
    """
    content = session_path.read_text()

    # Find the issue section
    issue_pattern = re.compile(
        rf"(### Issue {issue_num}: .+?\n)(.*?)(?=### Issue|\Z)",
        re.DOTALL,
    )

    match = issue_pattern.search(content)
    if not match:
        logger.warning(f"Issue {issue_num} not found")
        return False

    header = match.group(1)
    body = match.group(2)

    # Update fields in body
    for field, value in updates.items():
        field_display = field.replace("_", " ").title()
        field_pattern = re.compile(rf"- \*\*{field_display}\*\*: .+")

        if field_pattern.search(body):
            # Update existing field
            body = field_pattern.sub(f"- **{field_display}**: {value}", body)
        else:
            # Add new field after status line
            status_match = re.search(r"(- \*\*Status\*\*: .+\n)", body)
            if status_match:
                insertion = status_match.end()
                body = body[:insertion] + f"- **{field_display}**: {value}\n" + body[insertion:]

    # Replace in content
    new_section = header + body
    content = content[: match.start()] + new_section + content[match.end() :]
    session_path.write_text(content)

    logger.info(f"Updated issue {issue_num}")
    return True


def add_agent(session_path: Path, agent_id: str, task: str) -> None:
    """Add a running agent to the session.

    Args:
        session_path: Path to session file
        agent_id: Agent ID
        task: Description of what the agent is doing
    """
    content = session_path.read_text()

    # Replace placeholder if first agent
    if "_No agents running._" in content:
        content = content.replace(
            "_No agents running._",
            f"- Agent {agent_id}: {task}",
        )
    else:
        # Append to agents section
        content = content.rstrip() + f"\n- Agent {agent_id}: {task}\n"

    session_path.write_text(content)
    logger.info(f"Added agent {agent_id}: {task}")


def remove_agent(session_path: Path, agent_id: str) -> bool:
    """Remove an agent from the running agents list.

    Args:
        session_path: Path to session file
        agent_id: Agent ID to remove

    Returns:
        True if agent was found and removed
    """
    content = session_path.read_text()

    pattern = re.compile(rf"- Agent {agent_id}: .+\n?")
    if not pattern.search(content):
        return False

    content = pattern.sub("", content)

    # Restore placeholder if no agents left
    agents_section = re.search(
        r"## Running Agents\n(.*?)(?=##|\Z)",
        content,
        re.DOTALL,
    )
    if agents_section and not agents_section.group(1).strip():
        content = content.replace(
            "## Running Agents\n\n",
            "## Running Agents\n\n_No agents running._\n\n",
        )

    session_path.write_text(content)
    logger.info(f"Removed agent {agent_id}")
    return True


def close_session(session_path: Path) -> None:
    """Mark a session as completed.

    Args:
        session_path: Path to session file
    """
    content = session_path.read_text()
    content = content.replace("status: active", "status: completed")
    session_path.write_text(content)
    logger.info(f"Closed session: {session_path}")


def generate_postmortem(session_path: Path) -> Path:
    """Generate a postmortem document from the session.

    Args:
        session_path: Path to session file

    Returns:
        Path to the generated postmortem file
    """
    summary = get_session_summary(session_path)
    session_dir = Path(SESSION_DIR)

    # Generate postmortem filename from session filename
    session_name = Path(session_path).stem  # e.g., "session-2026-01-25-1430"
    postmortem_name = session_name.replace("session-", "postmortem-")
    postmortem_path = session_dir / f"{postmortem_name}.md"

    # Build postmortem content using builder
    builder = PostmortemBuilder(summary, session_path)
    postmortem_path.write_text(builder.build())
    logger.info(f"Generated postmortem: {postmortem_path}")

    return postmortem_path


def get_session_summary(session_path: Path) -> dict:
    """Generate a summary of the debug session.

    Args:
        session_path: Path to session file

    Returns:
        Dictionary with session summary statistics
    """
    session_data = parse_session(session_path)
    issues = session_data["issues"]
    frontmatter = session_data["frontmatter"]

    # Count by status
    fixed = [i for i in issues if i["status"] == "fixed"]
    deferred = [i for i in issues if i["status"] == "deferred"]
    escalated = [i for i in issues if i["status"] == "escalated"]
    investigating = [i for i in issues if i["status"] == "investigating"]

    # Calculate duration if started time is available
    duration = None
    if "started" in frontmatter:
        started_str = frontmatter["started"]
        try:
            started = datetime.fromisoformat(started_str)
            duration_td = datetime.now(UTC) - started
            minutes = int(duration_td.total_seconds() / 60)
            duration = f"~{minutes} min"
        except ValueError:
            pass

    return {
        "session_path": str(session_path),
        "status": frontmatter.get("status", "unknown"),
        "project": frontmatter.get("project"),
        "duration": duration,
        "total_issues": len(issues),
        "fixed": len(fixed),
        "deferred": len(deferred),
        "escalated": len(escalated),
        "investigating": len(investigating),
        "fixed_issues": fixed,
        "deferred_issues": deferred,
        "escalated_issues": escalated,
        "investigating_issues": investigating,
        "running_agents": session_data["agents"],
    }


def find_latest_postmortem() -> Path | None:
    """Find the most recent postmortem file.

    Returns:
        Path to most recent postmortem, or None if not found
    """
    session_dir = Path(SESSION_DIR)
    if not session_dir.exists():
        return None

    postmortems = sorted(session_dir.glob("postmortem-*.md"), reverse=True)
    return postmortems[0] if postmortems else None


def parse_postmortem(postmortem_path: Path) -> dict:
    """Parse a postmortem file for publishing.

    Args:
        postmortem_path: Path to postmortem file

    Returns:
        Dictionary with parsed postmortem data
    """
    content = postmortem_path.read_text()

    # Extract date from title
    date_match = re.search(r"# Debug Postmortem: (\d{4}-\d{2}-\d{2})", content)
    date_str = date_match.group(1) if date_match else "Unknown"

    # Extract summary stats
    stats = {
        "duration": "Unknown",
        "total_issues": 0,
        "fixed": 0,
        "deferred": 0,
        "escalated": 0,
    }

    duration_match = re.search(r"\*\*Duration\*\*: (.+)", content)
    if duration_match:
        stats["duration"] = duration_match.group(1)

    for key in ["Issues found", "Fixed", "Deferred", "Escalated"]:
        match = re.search(rf"\*\*{key}\*\*: (\d+)", content)
        if match:
            stat_key = key.lower().replace(" ", "_").replace("issues_found", "total_issues")
            if "issues" in key.lower():
                stat_key = "total_issues"
            stats[stat_key] = int(match.group(1))

    # Extract deferred issues
    deferred_issues = []
    deferred_section = re.search(
        r"## Deferred Issues\n(.*?)(?=##|\Z)",
        content,
        re.DOTALL,
    )
    if deferred_section:
        issue_pattern = re.compile(r"\d+\. \*\*(.+?)\*\* - (.+)")
        for match in issue_pattern.finditer(deferred_section.group(1)):
            deferred_issues.append(
                {
                    "title": match.group(1),
                    "context": match.group(2),
                }
            )

    # Extract escalated issues
    escalated_issues = []
    escalated_section = re.search(
        r"## Escalated Issues\n(.*?)(?=##|\Z)",
        content,
        re.DOTALL,
    )
    if escalated_section:
        issue_pattern = re.compile(r"\d+\. \*\*(.+?)\*\* - (.+)")
        for match in issue_pattern.finditer(escalated_section.group(1)):
            escalated_issues.append(
                {
                    "title": match.group(1),
                    "context": match.group(2),
                }
            )

    # Extract session file link
    session_match = re.search(r"See: \[(.+?)\]", content)
    session_path = session_match.group(1) if session_match else None

    return {
        "date": date_str,
        "stats": stats,
        "deferred_issues": deferred_issues,
        "escalated_issues": escalated_issues,
        "session_path": session_path,
        "postmortem_path": str(postmortem_path),
    }


def ensure_label_exists(label: str, description: str = "", color: str = "ededed") -> bool:
    """Ensure a GitHub label exists, creating it if needed.

    Args:
        label: Label name
        description: Label description
        color: Hex color without # prefix

    Returns:
        True if label exists or was created
    """
    # Check if label exists
    check_cmd = ["gh", "label", "list", "--search", label, "--json", "name"]
    try:
        result = subprocess.run(check_cmd, capture_output=True, text=True, check=True)  # noqa: S603  # S603: gh is a trusted CLI, arguments are programmatic
        stdout = result.stdout.strip()
        if stdout:
            labels_data = json.loads(stdout)
            if any(label_item.get("name") == label for label_item in labels_data):
                return True
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        pass  # Label doesn't exist or command failed

    # Create label
    create_cmd = ["gh", "label", "create", label, "--color", color]
    if description:
        create_cmd.extend(["--description", description])

    try:
        subprocess.run(create_cmd, capture_output=True, text=True, check=True)  # noqa: S603  # S603: gh is a trusted CLI, arguments are programmatic
    except subprocess.CalledProcessError as e:
        # Label might already exist (race condition)
        if "already exists" in e.stderr.lower():
            return True
        logger.warning(f"Could not create label {label}: {e.stderr}")
        return False
    else:
        logger.info(f"Created label: {label}")
        return True


# Label configuration for debug sessions
DEBUG_LABELS = {
    "debug-session": ("Debug session tracking", "d93f0b"),
    "deferred": ("Deferred for later", "fbca04"),
}


def create_github_issue(
    title: str,
    body: str,
    labels: list[str] | None = None,
    project: int | None = None,
) -> int | None:
    """Create a GitHub issue using gh CLI.

    Args:
        title: Issue title
        body: Issue body (markdown)
        labels: Optional list of labels
        project: Optional project number to add issue to

    Returns:
        Issue number if created, None on failure
    """
    # Ensure required labels exist
    if labels:
        for label in labels:
            if label in DEBUG_LABELS:
                desc, color = DEBUG_LABELS[label]
                ensure_label_exists(label, desc, color)
            else:
                ensure_label_exists(label)

    cmd = ["gh", "issue", "create", "--title", title, "--body", body]

    if labels:
        for label in labels:
            cmd.extend(["--label", label])

    if project:
        cmd.extend(["--project", str(project)])

    try:
        result = subprocess.run(  # noqa: S603  # S603: gh is a trusted CLI, arguments are programmatic
            cmd,
            capture_output=True,
            text=True,
            check=True,
        )
        # Parse issue URL to get number
        # Output is like: https://github.com/owner/repo/issues/123
        url = result.stdout.strip()
        issue_num = int(url.split("/")[-1])
    except subprocess.CalledProcessError as e:
        logger.exception(f"Failed to create issue: {e.stderr}")
        return None
    except (ValueError, IndexError):
        logger.exception("Failed to parse issue number")
        return None
    else:
        logger.info(f"Created issue #{issue_num}: {title}")
        return issue_num


def publish_to_github(
    postmortem_path: Path,
    project: int | None = None,
) -> dict:
    """Publish postmortem to GitHub.

    Creates a summary issue and individual issues for deferred items.

    Args:
        postmortem_path: Path to postmortem file
        project: Optional GitHub Project number

    Returns:
        Dictionary with created issue numbers
    """
    data = parse_postmortem(postmortem_path)

    # Create individual issues for deferred items first
    deferred_issue_nums = []
    for issue in data["deferred_issues"]:
        body = f"""## Debug Session Deferred: {issue["title"]}

**From session**: {data["date"]}

### Context
{issue["context"]}

### Related
- Session: {data["session_path"]}
- Postmortem: {data["postmortem_path"]}
"""
        issue_num = create_github_issue(
            title=f"Debug Deferred: {issue['title']}",
            body=body,
            labels=["debug-session", "deferred"],
            project=project,
        )
        if issue_num:
            deferred_issue_nums.append(
                {
                    "number": issue_num,
                    "title": issue["title"],
                }
            )

    # Build summary issue body
    stats = data["stats"]
    summary_body = f"""## Debug Session Summary: {data["date"]}

| Status | Count |
|--------|-------|
| Fixed | {stats["fixed"]} |
| Deferred | {stats["deferred"]} |
| Escalated | {stats["escalated"]} |

**Duration**: {stats["duration"]}
"""

    if deferred_issue_nums:
        summary_body += "\n### Deferred Issues\n"
        for issue in deferred_issue_nums:
            summary_body += f"- [ ] #{issue['number']} - {issue['title']}\n"

    if data["escalated_issues"]:
        summary_body += "\n### Escalated Issues\n"
        for issue in data["escalated_issues"]:
            summary_body += f"- {issue['title']} - {issue['context']}\n"

    summary_body += f"""
### Details
- Session: [{data["session_path"]}]({data["session_path"]})
- Postmortem: [{data["postmortem_path"]}]({data["postmortem_path"]})
"""

    # Create summary issue
    summary_num = create_github_issue(
        title=f"Debug Session Summary: {data['date']}",
        body=summary_body,
        labels=["debug-session"],
        project=project,
    )

    return {
        "summary_issue": summary_num,
        "deferred_issues": deferred_issue_nums,
        "date": data["date"],
    }


# ---------------------------------------------------------------------------
# CLI Command Handlers
# ---------------------------------------------------------------------------

# Type alias for session getter function
SessionGetter: TypeAlias = "Callable[[Path | None], Path]"


def _cmd_create(args: argparse.Namespace) -> None:
    """Handle 'create' command."""
    session_path = create_session(project=args.project)
    if args.json:
        print(json.dumps({"session_path": str(session_path)}))
    else:
        print(f"Session created: {session_path}")


def _cmd_find(args: argparse.Namespace) -> None:
    """Handle 'find' command."""
    active = find_active_session()
    if args.json:
        print(json.dumps({"session_path": str(active) if active else None}))
    elif active:
        print(f"Active session: {active}")
    else:
        print("No active session found")
        sys.exit(1)


def _cmd_add_issue(args: argparse.Namespace, get_session: SessionGetter) -> None:
    """Handle 'add-issue' command."""
    session_path = get_session(args.session)
    issue_num = add_issue(
        session_path,
        args.title,
        status=args.status,
        context=args.context,
    )
    if args.json:
        print(json.dumps({"issue_number": issue_num}))
    else:
        print(f"Added issue {issue_num}: {args.title}")


def _build_updates_from_args(args: argparse.Namespace) -> dict[str, str | int]:
    """Build updates dictionary from command line arguments.

    Args:
        args: Parsed command line arguments

    Returns:
        Dictionary of field updates
    """
    updates: dict[str, str | int] = {}
    update_fields = [
        "status",
        "time_spent",
        "root_cause",
        "fix",
        "attempts",
        "context",
        "blocker",
        "agent_id",
    ]
    for field in update_fields:
        value = getattr(args, field, None)
        if value is not None:
            updates[field] = value
    return updates


def _cmd_update_issue(args: argparse.Namespace, get_session: SessionGetter) -> None:
    """Handle 'update-issue' command."""
    session_path = get_session(args.session)
    updates = _build_updates_from_args(args)

    if not updates:
        logger.error("No updates provided")
        sys.exit(1)

    if not update_issue(session_path, args.issue_num, updates):
        sys.exit(1)


def _cmd_add_agent(args: argparse.Namespace, get_session: SessionGetter) -> None:
    """Handle 'add-agent' command."""
    session_path = get_session(args.session)
    add_agent(session_path, args.agent_id, args.task)


def _cmd_remove_agent(args: argparse.Namespace, get_session: SessionGetter) -> None:
    """Handle 'remove-agent' command."""
    session_path = get_session(args.session)
    if not remove_agent(session_path, args.agent_id):
        logger.error(f"Agent {args.agent_id} not found")
        sys.exit(1)


def _print_summary_text(summary: dict) -> None:
    """Print session summary in human-readable format.

    Args:
        summary: Session summary dictionary
    """
    print(f"\nDebug Session Summary: {summary['session_path']}")
    print(f"Status: {summary['status']}")
    if summary["duration"]:
        print(f"Duration: {summary['duration']}")
    print(f"\nIssues: {summary['total_issues']}")
    print(f"  Fixed: {summary['fixed']}")
    print(f"  Deferred: {summary['deferred']}")
    print(f"  Escalated: {summary['escalated']}")
    print(f"  Investigating: {summary['investigating']}")
    if summary["running_agents"]:
        print(f"\nRunning Agents: {len(summary['running_agents'])}")


def _cmd_summary(args: argparse.Namespace, get_session: SessionGetter) -> None:
    """Handle 'summary' command."""
    session_path = get_session(args.session)
    summary = get_session_summary(session_path)
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        _print_summary_text(summary)


def _cmd_close(args: argparse.Namespace, get_session: SessionGetter) -> None:
    """Handle 'close' command."""
    session_path = get_session(args.session)
    close_session(session_path)
    print(f"Session closed: {session_path}")


def _cmd_postmortem(args: argparse.Namespace, get_session: SessionGetter) -> None:
    """Handle 'postmortem' command."""
    session_path = get_session(args.session)
    postmortem_path = generate_postmortem(session_path)
    close_session(session_path)
    if args.json:
        print(
            json.dumps(
                {
                    "postmortem_path": str(postmortem_path),
                    "session_path": str(session_path),
                }
            )
        )
    else:
        print(f"Postmortem generated: {postmortem_path}")
        print(f"Session closed: {session_path}")


def _get_postmortem_path(args: argparse.Namespace) -> Path:
    """Get postmortem path from args or find latest.

    Args:
        args: Parsed command line arguments

    Returns:
        Path to postmortem file

    Raises:
        SystemExit: If no postmortem found or file doesn't exist
    """
    if args.postmortem:
        postmortem_path = args.postmortem
    else:
        postmortem_path = find_latest_postmortem()
        if not postmortem_path:
            logger.error("No postmortem found. Run 'postmortem' first.")
            sys.exit(1)

    if not postmortem_path.exists():
        logger.error(f"Postmortem not found: {postmortem_path}")
        sys.exit(1)

    return postmortem_path


def _print_publish_result(result: dict) -> None:
    """Print publish result in human-readable format.

    Args:
        result: Publish result dictionary
    """
    if result["summary_issue"]:
        print(f"\nPublished Debug Session: {result['date']}")
        print(f"Summary issue: #{result['summary_issue']}")
        if result["deferred_issues"]:
            print("\nDeferred issues created:")
            for issue in result["deferred_issues"]:
                print(f"  #{issue['number']} - {issue['title']}")
    else:
        print("Failed to create summary issue")
        sys.exit(1)


def _cmd_publish(args: argparse.Namespace) -> None:
    """Handle 'publish' command."""
    postmortem_path = _get_postmortem_path(args)
    result = publish_to_github(postmortem_path, project=args.project)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        _print_publish_result(result)


# ---------------------------------------------------------------------------
# Argument Parser Setup
# ---------------------------------------------------------------------------


def _setup_create_parser(subparsers: argparse._SubParsersAction) -> None:
    """Setup 'create' subcommand parser."""
    create_parser = subparsers.add_parser("create", help="Create new session")
    create_parser.add_argument(
        "--project",
        type=int,
        help="GitHub Project number for tracking",
    )
    create_parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON",
    )


def _setup_find_parser(subparsers: argparse._SubParsersAction) -> None:
    """Setup 'find' subcommand parser."""
    find_parser = subparsers.add_parser("find", help="Find active session")
    find_parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON",
    )


def _setup_add_issue_parser(subparsers: argparse._SubParsersAction) -> None:
    """Setup 'add-issue' subcommand parser."""
    add_issue_parser = subparsers.add_parser("add-issue", help="Add issue to session")
    add_issue_parser.add_argument("title", help="Issue title")
    add_issue_parser.add_argument(
        "--session",
        type=Path,
        help="Session file path (default: active session)",
    )
    add_issue_parser.add_argument(
        "--status",
        choices=ISSUE_STATUSES,
        default="investigating",
        help="Initial status",
    )
    add_issue_parser.add_argument(
        "--context",
        help="Additional context",
    )
    add_issue_parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON",
    )


def _setup_update_issue_parser(subparsers: argparse._SubParsersAction) -> None:
    """Setup 'update-issue' subcommand parser."""
    update_parser = subparsers.add_parser("update-issue", help="Update issue")
    update_parser.add_argument("issue_num", type=int, help="Issue number")
    update_parser.add_argument(
        "--session",
        type=Path,
        help="Session file path (default: active session)",
    )
    update_parser.add_argument("--status", choices=ISSUE_STATUSES)
    update_parser.add_argument("--time-spent", dest="time_spent")
    update_parser.add_argument("--root-cause", dest="root_cause")
    update_parser.add_argument("--fix")
    update_parser.add_argument("--attempts", type=int)
    update_parser.add_argument("--context")
    update_parser.add_argument("--blocker")
    update_parser.add_argument("--agent-id", dest="agent_id")


def _setup_add_agent_parser(subparsers: argparse._SubParsersAction) -> None:
    """Setup 'add-agent' subcommand parser."""
    add_agent_parser = subparsers.add_parser("add-agent", help="Add running agent")
    add_agent_parser.add_argument("agent_id", help="Agent ID")
    add_agent_parser.add_argument("task", help="Task description")
    add_agent_parser.add_argument(
        "--session",
        type=Path,
        help="Session file path (default: active session)",
    )


def _setup_remove_agent_parser(subparsers: argparse._SubParsersAction) -> None:
    """Setup 'remove-agent' subcommand parser."""
    remove_agent_parser = subparsers.add_parser("remove-agent", help="Remove agent")
    remove_agent_parser.add_argument("agent_id", help="Agent ID")
    remove_agent_parser.add_argument(
        "--session",
        type=Path,
        help="Session file path (default: active session)",
    )


def _setup_summary_parser(subparsers: argparse._SubParsersAction) -> None:
    """Setup 'summary' subcommand parser."""
    summary_parser = subparsers.add_parser("summary", help="Get session summary")
    summary_parser.add_argument(
        "--session",
        type=Path,
        help="Session file path (default: active session)",
    )
    summary_parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON",
    )


def _setup_close_parser(subparsers: argparse._SubParsersAction) -> None:
    """Setup 'close' subcommand parser."""
    close_parser = subparsers.add_parser("close", help="Close session")
    close_parser.add_argument(
        "--session",
        type=Path,
        help="Session file path (default: active session)",
    )


def _setup_postmortem_parser(subparsers: argparse._SubParsersAction) -> None:
    """Setup 'postmortem' subcommand parser."""
    postmortem_parser = subparsers.add_parser(
        "postmortem",
        help="Generate postmortem document",
    )
    postmortem_parser.add_argument(
        "--session",
        type=Path,
        help="Session file path (default: active session)",
    )
    postmortem_parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON",
    )


def _setup_publish_parser(subparsers: argparse._SubParsersAction) -> None:
    """Setup 'publish' subcommand parser."""
    publish_parser = subparsers.add_parser(
        "publish",
        help="Publish postmortem to GitHub",
    )
    publish_parser.add_argument(
        "--postmortem",
        type=Path,
        help="Postmortem file path (default: most recent)",
    )
    publish_parser.add_argument(
        "--project",
        type=int,
        help="GitHub Project number to add issues to",
    )
    publish_parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON",
    )


def _build_argument_parser() -> argparse.ArgumentParser:
    """Build the complete argument parser.

    Returns:
        Configured argument parser
    """
    parser = argparse.ArgumentParser(
        description="Debug session management",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    _setup_create_parser(subparsers)
    _setup_find_parser(subparsers)
    _setup_add_issue_parser(subparsers)
    _setup_update_issue_parser(subparsers)
    _setup_add_agent_parser(subparsers)
    _setup_remove_agent_parser(subparsers)
    _setup_summary_parser(subparsers)
    _setup_close_parser(subparsers)
    _setup_postmortem_parser(subparsers)
    _setup_publish_parser(subparsers)

    return parser


def _make_session_getter() -> SessionGetter:
    """Create a session getter function.

    Returns:
        Function that gets session path from args or finds active session
    """

    def get_session(args_session: Path | None) -> Path:
        if args_session:
            return args_session
        active = find_active_session()
        if not active:
            logger.error("No active session found. Run 'create' first.")
            sys.exit(1)
        return active

    return get_session


def _dispatch_command(args: argparse.Namespace, get_session: SessionGetter) -> None:
    """Dispatch to appropriate command handler.

    Args:
        args: Parsed command line arguments
        get_session: Function to get session path
    """
    # Commands that don't need session getter
    commands_no_session: dict[str, Callable[[argparse.Namespace], None]] = {
        "create": _cmd_create,
        "find": _cmd_find,
        "publish": _cmd_publish,
    }

    # Commands that need session getter
    commands_with_session: dict[str, Callable[[argparse.Namespace, SessionGetter], None]] = {
        "add-issue": _cmd_add_issue,
        "update-issue": _cmd_update_issue,
        "add-agent": _cmd_add_agent,
        "remove-agent": _cmd_remove_agent,
        "summary": _cmd_summary,
        "close": _cmd_close,
        "postmortem": _cmd_postmortem,
    }

    if args.command in commands_no_session:
        commands_no_session[args.command](args)
    elif args.command in commands_with_session:
        commands_with_session[args.command](args, get_session)


def main() -> None:
    """CLI entry point."""
    parser = _build_argument_parser()
    args = parser.parse_args()
    get_session = _make_session_getter()
    _dispatch_command(args, get_session)


if __name__ == "__main__":
    main()
