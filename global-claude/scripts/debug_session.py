#!/usr/bin/env python3
"""
Debug session management for bug-fixing workflows.

Provides utilities for creating, tracking, and summarizing debug sessions.
"""

import argparse
import json
import logging
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

# Session file location relative to repo root
SESSION_DIR = ".debug"

# Issue statuses
ISSUE_STATUSES = ("fixed", "deferred", "escalated", "investigating")


def create_session(project: int | None = None) -> Path:
    """Create a new debug session file.

    Args:
        project: Optional GitHub Project number for tracking

    Returns:
        Path to the created session file
    """
    session_dir = Path(SESSION_DIR)
    session_dir.mkdir(exist_ok=True)

    timestamp = datetime.now(timezone.utc)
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
    content = session_path.read_text()

    # Parse frontmatter
    frontmatter = {}
    frontmatter_match = re.search(r"^---\n(.*?)\n---", content, re.DOTALL)
    if frontmatter_match:
        for line in frontmatter_match.group(1).strip().split("\n"):
            if ":" in line:
                key, value = line.split(":", 1)
                value = value.strip()
                # Parse known types
                if key == "project":
                    value = int(value) if value.isdigit() else None
                frontmatter[key.strip()] = value

    # Parse issues
    issues = []
    issue_pattern = re.compile(
        r"### Issue (\d+): (.+?)\n(.*?)(?=### Issue|\Z)",
        re.DOTALL,
    )

    for match in issue_pattern.finditer(content):
        issue_num = int(match.group(1))
        title = match.group(2).strip()
        body = match.group(3).strip()

        issue = {
            "number": issue_num,
            "title": title,
            "status": "investigating",
            "time_spent": None,
            "root_cause": None,
            "fix": None,
            "attempts": 1,
            "context": None,
            "blocker": None,
            "agent_id": None,
        }

        # Parse fields from body
        field_pattern = re.compile(r"- \*\*(.+?)\*\*: (.+)")
        for field_match in field_pattern.finditer(body):
            field_name = field_match.group(1).lower().replace(" ", "_")
            field_value = field_match.group(2).strip()

            if field_name == "status":
                issue["status"] = field_value
            elif field_name == "time_spent":
                issue["time_spent"] = field_value
            elif field_name == "root_cause":
                issue["root_cause"] = field_value
            elif field_name == "fix":
                issue["fix"] = field_value
            elif field_name == "attempts":
                issue["attempts"] = int(field_value) if field_value.isdigit() else 1
            elif field_name == "context":
                issue["context"] = field_value
            elif field_name == "blocker":
                issue["blocker"] = field_value
            elif field_name == "agent_id":
                issue["agent_id"] = field_value

        issues.append(issue)

    # Parse running agents
    agents = []
    agents_section = re.search(
        r"## Running Agents\n(.*?)(?=##|\Z)",
        content,
        re.DOTALL,
    )
    if agents_section:
        agent_pattern = re.compile(r"- Agent (\w+): (.+)")
        for match in agent_pattern.finditer(agents_section.group(1)):
            agents.append({
                "id": match.group(1),
                "task": match.group(2).strip(),
            })

    return {
        "path": str(session_path),
        "frontmatter": frontmatter,
        "issues": issues,
        "agents": agents,
    }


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
            content[:insertion_point].rstrip()
            + "\n\n"
            + "\n".join(issue_lines)
            + "\n"
            + content[insertion_point:]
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

    # Extract date for title
    date_match = re.search(r"(\d{4}-\d{2}-\d{2})", session_name)
    date_str = date_match.group(1) if date_match else "Unknown"

    # Build postmortem content
    lines = [
        f"# Debug Postmortem: {date_str}",
        "",
        "## Summary",
        f"- **Duration**: {summary['duration'] or 'Unknown'}",
        f"- **Issues found**: {summary['total_issues']}",
        f"- **Fixed**: {summary['fixed']}",
        f"- **Deferred**: {summary['deferred']}",
        f"- **Escalated**: {summary['escalated']}",
        "",
    ]

    # Fixed issues section
    if summary["fixed_issues"]:
        lines.append("## Fixed Issues")
        for i, issue in enumerate(summary["fixed_issues"], 1):
            fix_desc = issue.get("fix") or issue.get("root_cause") or "See session file"
            lines.append(f"{i}. **{issue['title']}** - {fix_desc}")
        lines.append("")

    # Deferred issues section
    if summary["deferred_issues"]:
        lines.append("## Deferred Issues")
        for i, issue in enumerate(summary["deferred_issues"], 1):
            blocker = issue.get("blocker") or issue.get("context") or "No context captured"
            lines.append(f"{i}. **{issue['title']}** - {blocker}")
        lines.append("")

    # Escalated issues section
    if summary["escalated_issues"]:
        lines.append("## Escalated Issues")
        for i, issue in enumerate(summary["escalated_issues"], 1):
            agent_id = issue.get("agent_id")
            if agent_id:
                lines.append(f"{i}. **{issue['title']}** - Agent {agent_id}: pending")
            else:
                lines.append(f"{i}. **{issue['title']}** - See session file")
        lines.append("")

    # Running agents warning
    if summary["running_agents"]:
        lines.append("## Running Agents")
        lines.append("")
        lines.append("**Note**: These agents were still running when the session ended:")
        for agent in summary["running_agents"]:
            lines.append(f"- Agent {agent['id']}: {agent['task']}")
        lines.append("")

    # Next steps
    lines.append("## Next Steps")
    if summary["deferred_issues"]:
        lines.append("- [ ] Address deferred issues when time permits")
    if summary["escalated_issues"] or summary["running_agents"]:
        lines.append("- [ ] Review agent findings for escalated issues")
    if not summary["deferred_issues"] and not summary["escalated_issues"]:
        lines.append("- All issues resolved!")
    lines.append("")

    # Link to session file
    lines.append("## Session Details")
    lines.append(f"See: [{session_path}]({session_path})")
    lines.append("")

    postmortem_path.write_text("\n".join(lines))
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
            duration_td = datetime.now(timezone.utc) - started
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
            deferred_issues.append({
                "title": match.group(1),
                "context": match.group(2),
            })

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
            escalated_issues.append({
                "title": match.group(1),
                "context": match.group(2),
            })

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
        result = subprocess.run(check_cmd, capture_output=True, text=True, check=True)
        stdout = result.stdout.strip()
        if stdout:
            labels_data = json.loads(stdout)
            if any(l.get("name") == label for l in labels_data):
                return True
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        pass  # Label doesn't exist or command failed

    # Create label
    create_cmd = ["gh", "label", "create", label, "--color", color]
    if description:
        create_cmd.extend(["--description", description])

    try:
        subprocess.run(create_cmd, capture_output=True, text=True, check=True)
        logger.info(f"Created label: {label}")
        return True
    except subprocess.CalledProcessError as e:
        # Label might already exist (race condition)
        if "already exists" in e.stderr.lower():
            return True
        logger.warning(f"Could not create label {label}: {e.stderr}")
        return False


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
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True,
        )
        # Parse issue URL to get number
        # Output is like: https://github.com/owner/repo/issues/123
        url = result.stdout.strip()
        issue_num = int(url.split("/")[-1])
        logger.info(f"Created issue #{issue_num}: {title}")
        return issue_num
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to create issue: {e.stderr}")
        return None
    except (ValueError, IndexError) as e:
        logger.error(f"Failed to parse issue number: {e}")
        return None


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
        body = f"""## Debug Session Deferred: {issue['title']}

**From session**: {data['date']}

### Context
{issue['context']}

### Related
- Session: {data['session_path']}
- Postmortem: {data['postmortem_path']}
"""
        issue_num = create_github_issue(
            title=f"Debug Deferred: {issue['title']}",
            body=body,
            labels=["debug-session", "deferred"],
            project=project,
        )
        if issue_num:
            deferred_issue_nums.append({
                "number": issue_num,
                "title": issue["title"],
            })

    # Build summary issue body
    stats = data["stats"]
    summary_body = f"""## Debug Session Summary: {data['date']}

| Status | Count |
|--------|-------|
| Fixed | {stats['fixed']} |
| Deferred | {stats['deferred']} |
| Escalated | {stats['escalated']} |

**Duration**: {stats['duration']}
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
- Session: [{data['session_path']}]({data['session_path']})
- Postmortem: [{data['postmortem_path']}]({data['postmortem_path']})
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


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Debug session management",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # create command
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

    # find command
    find_parser = subparsers.add_parser("find", help="Find active session")
    find_parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON",
    )

    # add-issue command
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

    # update-issue command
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

    # add-agent command
    add_agent_parser = subparsers.add_parser("add-agent", help="Add running agent")
    add_agent_parser.add_argument("agent_id", help="Agent ID")
    add_agent_parser.add_argument("task", help="Task description")
    add_agent_parser.add_argument(
        "--session",
        type=Path,
        help="Session file path (default: active session)",
    )

    # remove-agent command
    remove_agent_parser = subparsers.add_parser("remove-agent", help="Remove agent")
    remove_agent_parser.add_argument("agent_id", help="Agent ID")
    remove_agent_parser.add_argument(
        "--session",
        type=Path,
        help="Session file path (default: active session)",
    )

    # summary command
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

    # close command
    close_parser = subparsers.add_parser("close", help="Close session")
    close_parser.add_argument(
        "--session",
        type=Path,
        help="Session file path (default: active session)",
    )

    # postmortem command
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

    # publish command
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

    args = parser.parse_args()

    # Helper to get session path
    def get_session(args_session: Path | None) -> Path:
        if args_session:
            return args_session
        active = find_active_session()
        if not active:
            logger.error("No active session found. Run 'create' first.")
            sys.exit(1)
        return active

    # Execute command
    if args.command == "create":
        session_path = create_session(project=args.project)
        if args.json:
            print(json.dumps({"session_path": str(session_path)}))
        else:
            print(f"Session created: {session_path}")

    elif args.command == "find":
        active = find_active_session()
        if args.json:
            print(json.dumps({"session_path": str(active) if active else None}))
        elif active:
            print(f"Active session: {active}")
        else:
            print("No active session found")
            sys.exit(1)

    elif args.command == "add-issue":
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

    elif args.command == "update-issue":
        session_path = get_session(args.session)
        updates = {}
        if args.status:
            updates["status"] = args.status
        if args.time_spent:
            updates["time_spent"] = args.time_spent
        if args.root_cause:
            updates["root_cause"] = args.root_cause
        if args.fix:
            updates["fix"] = args.fix
        if args.attempts:
            updates["attempts"] = args.attempts
        if args.context:
            updates["context"] = args.context
        if args.blocker:
            updates["blocker"] = args.blocker
        if args.agent_id:
            updates["agent_id"] = args.agent_id

        if not updates:
            logger.error("No updates provided")
            sys.exit(1)

        if not update_issue(session_path, args.issue_num, updates):
            sys.exit(1)

    elif args.command == "add-agent":
        session_path = get_session(args.session)
        add_agent(session_path, args.agent_id, args.task)

    elif args.command == "remove-agent":
        session_path = get_session(args.session)
        if not remove_agent(session_path, args.agent_id):
            logger.error(f"Agent {args.agent_id} not found")
            sys.exit(1)

    elif args.command == "summary":
        session_path = get_session(args.session)
        summary = get_session_summary(session_path)
        if args.json:
            print(json.dumps(summary, indent=2))
        else:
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

    elif args.command == "close":
        session_path = get_session(args.session)
        close_session(session_path)
        print(f"Session closed: {session_path}")

    elif args.command == "postmortem":
        session_path = get_session(args.session)
        postmortem_path = generate_postmortem(session_path)
        close_session(session_path)
        if args.json:
            print(json.dumps({
                "postmortem_path": str(postmortem_path),
                "session_path": str(session_path),
            }))
        else:
            print(f"Postmortem generated: {postmortem_path}")
            print(f"Session closed: {session_path}")

    elif args.command == "publish":
        # Find postmortem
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

        result = publish_to_github(postmortem_path, project=args.project)

        if args.json:
            print(json.dumps(result, indent=2))
        else:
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


if __name__ == "__main__":
    main()
