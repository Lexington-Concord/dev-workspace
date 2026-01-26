#!/usr/bin/env python3
"""
Session completion handler.

Updates plan frontmatter with session metadata:
- Last session date/time
- Completed todos count
- Current phase
- Session summary
- Handoff document path
"""

import argparse
import json
import logging
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from markdown_parser import MarkdownParser
from plan_lifecycle import update_lifecycle

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s'
)


def read_todowrite_state() -> dict[str, int]:
    """Read current TodoWrite state from most recent todo file.

    Returns:
        Dictionary with total, completed, pending, in_progress counts
    """
    todos_dir = Path.home() / ".claude" / "todos"
    if not todos_dir.exists():
        logging.debug("TodoWrite directory not found")
        return {"total": 0, "completed": 0, "pending": 0, "in_progress": 0}

    # Find most recent todo file
    todo_files = sorted(
        todos_dir.glob("*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not todo_files:
        logging.debug("No TodoWrite files found")
        return {"total": 0, "completed": 0, "pending": 0, "in_progress": 0}

    latest_file = todo_files[0]
    logging.debug(f"Reading TodoWrite state from: {latest_file}")

    try:
        with open(latest_file) as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        logging.warning(f"Failed to read TodoWrite file: {e}")
        return {"total": 0, "completed": 0, "pending": 0, "in_progress": 0}

    # Handle both array format and {todos: []} format
    if isinstance(data, list):
        todos = data
    elif isinstance(data, dict):
        todos = data.get("todos", [])
    else:
        todos = []

    total = len(todos)
    completed = sum(1 for t in todos if t.get("status") == "completed")
    in_progress = sum(1 for t in todos if t.get("status") == "in_progress")
    pending = sum(1 for t in todos if t.get("status") == "pending")

    logging.debug(
        f"TodoWrite state: {completed}/{total} completed, "
        f"{in_progress} in progress, {pending} pending"
    )

    return {
        "total": total,
        "completed": completed,
        "pending": pending,
        "in_progress": in_progress,
    }


def calculate_todo_progress(plan_content: str) -> dict[str, int]:
    """Calculate todo completion statistics from plan content.

    Args:
        plan_content: Plan markdown content (without frontmatter)

    Returns:
        Dictionary with total, completed, pending todo counts
    """
    # Count all checkboxes (must be at start of line to avoid matching inline code)
    total = len(re.findall(r"^- \[[ x]\]", plan_content, re.MULTILINE))
    completed = len(re.findall(r"^- \[x\]", plan_content, re.MULTILINE))

    # Count strikethrough unchecked items as "not applicable" (effectively done)
    # Pattern: - [ ] ~~text~~ (cancelled/not-needed items)
    not_applicable = len(re.findall(r"^- \[ \] ~~[^~]+~~", plan_content, re.MULTILINE))
    completed += not_applicable

    pending = total - completed

    return {
        "total": total,
        "completed": completed,
        "pending": pending,
        "progress": round((completed / total * 100) if total > 0 else 0, 1),
    }


def detect_current_phase(
    plan_content: str,
    frontmatter: dict,
) -> tuple[str | None, dict[str, float]]:
    """Detect which phase is currently in progress.

    Args:
        plan_content: Plan markdown content
        frontmatter: Plan frontmatter

    Returns:
        Tuple of (phase_name, phase_progress_dict)
        phase_progress_dict maps phase names to their progress percentage
    """
    # Check for Phase sections (supports both ## and ### headers)
    # Captures: "Phase N: Name" or "Phase N: Name ✅ COMPLETE"
    phase_pattern = r"^#{2,3} (Phase \d+[^#\n]*)"
    phases = []

    for match in re.finditer(phase_pattern, plan_content, re.MULTILINE):
        full_phase_header = match.group(1).strip()
        phase_start = match.end()

        # Check if phase header contains completion marker (✅, COMPLETE, etc.)
        header_marked_complete = bool(
            re.search(r"✅|COMPLETE|complete|Done|done", full_phase_header)
        )

        # Extract clean phase name (without completion markers)
        phase_name = re.sub(r"\s*✅\s*COMPLETE\s*$", "", full_phase_header).strip()
        phase_name = re.sub(r"\s*✅\s*$", "", phase_name).strip()

        # Find next phase or end of file
        next_phase_match = re.search(r"\n#{2,3} Phase", plan_content[phase_start:])
        if next_phase_match:
            phase_end = phase_start + next_phase_match.start()
        else:
            # Fall back to next H2/H3 section
            next_section = re.search(r"\n#{2,3} ", plan_content[phase_start:])
            phase_end = phase_start + next_section.start() if next_section else len(plan_content)

        phase_content = plan_content[phase_start:phase_end]

        # Count checkboxes in this phase (line-anchored to avoid inline code matches)
        total = len(re.findall(r"^- \[[ x]\]", phase_content, re.MULTILINE))
        completed = len(re.findall(r"^- \[x\]", phase_content, re.MULTILINE))

        # Count strikethrough unchecked items as "not applicable" (effectively done)
        not_applicable = len(re.findall(r"^- \[ \] ~~[^~]+~~", phase_content, re.MULTILINE))
        completed += not_applicable

        # If header is marked complete, treat as 100% even if no checkboxes
        if header_marked_complete:
            progress = 100.0
        elif total > 0:
            progress = completed / total * 100
        else:
            # No checkboxes and not marked complete - treat as 0%
            progress = 0.0

        phases.append({
            "name": phase_name,
            "total": total,
            "completed": completed,
            "progress": progress,
            "header_marked_complete": header_marked_complete,
        })

    # Build phase progress dict
    phase_progress = {p["name"]: p["progress"] for p in phases}

    # Find first phase that's NOT complete (progress < 100)
    for phase in phases:
        if phase["progress"] < 100:
            return phase["name"], phase_progress

    # If all phases complete, return last phase
    if phases:
        last_phase = phases[-1]["name"]
        return last_phase, phase_progress

    return None, phase_progress


def detect_phase_execution(frontmatter: dict) -> dict | None:
    """Extract phase execution info from current_phase frontmatter.

    Args:
        frontmatter: Plan frontmatter

    Returns:
        Phase execution metadata dict if phase is in progress, None otherwise
    """
    current_phase = frontmatter.get("current_phase")
    # Handle non-dict formats (str, int, None) - only dicts have execution metadata
    if not isinstance(current_phase, dict):
        return None
    if current_phase.get("status") == "in_progress":
        return {
            "phase": current_phase.get("name", "Unknown"),
            "started": current_phase.get("started", ""),
            "agents": current_phase.get("agent_ids", []),
            "tasks_completed": current_phase.get("tasks_completed", 0),
            "tasks_total": current_phase.get("tasks_total", 0),
        }
    return None


def generate_session_summary(
    plan_file: Path,
    frontmatter: dict,
    todo_stats: dict,
    current_phase: str | None,
    todowrite_stats: dict | None = None,
) -> str:
    """Generate brief session summary.

    Args:
        plan_file: Path to plan file
        frontmatter: Plan frontmatter
        todo_stats: Todo statistics from calculate_todo_progress (plan checkboxes)
        current_phase: Current phase name
        todowrite_stats: Optional TodoWrite state for session-level counts

    Returns:
        Summary string
    """
    # Check for phase execution first
    phase_exec = detect_phase_execution(frontmatter)
    if phase_exec:
        parts = []
        parts.append(f"Executing: {phase_exec['phase']}")
        if phase_exec['agents']:
            parts.append(f"{len(phase_exec['agents'])} agents spawned")
        if phase_exec['tasks_total'] > 0:
            progress = (phase_exec['tasks_completed'] / phase_exec['tasks_total']) * 100
            parts.append(f"{progress:.0f}% tasks complete")
        return ", ".join(parts)

    # Hybrid approach: Use TodoWrite for session counts, plan checkboxes for progress
    parts = []

    # Session-level counts from TodoWrite (if available)
    if todowrite_stats and todowrite_stats["total"] > 0:
        completed = todowrite_stats["completed"]
        in_progress = todowrite_stats["in_progress"]
        if completed > 0:
            parts.append(f"Completed {completed} todos this session")
        if in_progress > 0:
            parts.append(f"{in_progress} in progress")
    else:
        # Fall back to plan-based calculation
        last_session = frontmatter.get("last_session")
        prev_completed = (
            last_session.get("completed_todos", 0)
            if isinstance(last_session, dict)
            else 0
        )
        todos_this_session = todo_stats["completed"] - prev_completed
        if todos_this_session > 0:
            parts.append(f"Completed {todos_this_session} todos")

    # Current phase and overall progress from plan checkboxes
    if current_phase:
        # Check if phase appears complete (use phase_stats if available)
        phase_progress = todo_stats.get("phase_progress", {}).get(current_phase, None)
        if phase_progress is not None and phase_progress >= 100:
            parts.append(f"Completed {current_phase}")
        else:
            parts.append(f"Working on {current_phase}")
    if todo_stats["progress"] > 0:
        parts.append(f"{todo_stats['progress']:.0f}% complete")

    return ", ".join(parts) if parts else "Session in progress"


def update_session_metadata(
    plan_file: Path,
    dry_run: bool = False,
    explicit_summary: str | None = None,
) -> dict:
    """Update plan frontmatter with session metadata.

    Args:
        plan_file: Path to plan markdown file
        dry_run: If True, don't write changes (for testing)
        explicit_summary: If provided, use this summary instead of auto-generating

    Returns:
        Dictionary with session metadata
    """
    try:
        plan_file = Path(plan_file).expanduser()
        logging.info(f"Processing plan: {plan_file}")

        if not plan_file.exists():
            error_msg = f"Plan file not found: {plan_file}"
            logging.error(error_msg)
            print(f"❌ {error_msg}")
            return {"status": "error", "error": error_msg}

        # Parse plan
        logging.info("Parsing plan file...")
        parser = MarkdownParser()
        parsed = parser.parse_file(plan_file)
        logging.info(f"✓ Parsed plan ({len(parsed.raw_content)} chars)")
    except Exception as e:
        error_msg = f"Failed to parse plan file: {e}"
        logging.error(error_msg, exc_info=True)
        print(f"❌ {error_msg}")
        return {"status": "error", "error": error_msg}

    try:
        frontmatter = parsed.frontmatter or {}
        logging.info(f"Frontmatter keys: {list(frontmatter.keys())}")

        # Skip session tracking for completed plans
        if frontmatter.get("status") == "completed":
            logging.info("Plan is already completed, skipping session update")
            print(f"✓ Plan {plan_file.name} is already completed")
            return {
                "status": "already_completed",
                "plan_file": str(plan_file),
                "message": "Plan already completed, no session update needed",
            }

        # Calculate todo progress
        logging.info("Calculating todo progress...")
        todo_stats = calculate_todo_progress(parsed.raw_content)

        # If execution_history exists, use it for better progress calculation
        execution_history = frontmatter.get("execution_history", [])
        if execution_history:
            completed_phases = sum(
                1 for p in execution_history
                if isinstance(p, dict) and p.get("status") == "completed"
            )
            total_phases = len(execution_history)
            if total_phases > 0:
                # Override progress with execution_history data
                todo_stats["progress"] = round((completed_phases / total_phases) * 100, 1)
                todo_stats["total"] = total_phases
                todo_stats["completed"] = completed_phases
                todo_stats["pending"] = total_phases - completed_phases
                logging.info(f"✓ Using execution_history: {completed_phases}/{total_phases} phases complete")

        logging.info(f"✓ Todo stats: {todo_stats['completed']}/{todo_stats['total']} complete ({todo_stats['progress']:.0f}%)")

        # Detect current phase and per-phase progress
        logging.info("Detecting current phase...")
        current_phase, phase_progress = detect_current_phase(parsed.raw_content, frontmatter)
        todo_stats["phase_progress"] = phase_progress
        logging.info(f"✓ Current phase: {current_phase or 'N/A'}")
        if current_phase and current_phase in phase_progress:
            logging.info(f"✓ Phase progress: {phase_progress[current_phase]:.0f}%")

        # Read TodoWrite state for session-level counts
        logging.info("Reading TodoWrite state...")
        todowrite_stats = read_todowrite_state()
        if todowrite_stats["total"] > 0:
            logging.info(
                f"✓ TodoWrite: {todowrite_stats['completed']}/{todowrite_stats['total']} "
                f"completed, {todowrite_stats['in_progress']} in progress"
            )
        else:
            logging.info("✓ No active TodoWrite state")

        # Generate summary (use explicit if provided)
        logging.info("Generating session summary...")
        if explicit_summary:
            summary = explicit_summary
            logging.info(f"✓ Using explicit summary: {summary}")
        else:
            summary = generate_session_summary(
                plan_file, frontmatter, todo_stats, current_phase, todowrite_stats
            )
            logging.info(f"✓ Summary: {summary}")
    except Exception as e:
        error_msg = f"Failed to process plan content: {e}"
        logging.error(error_msg, exc_info=True)
        print(f"❌ {error_msg}")
        return {"status": "error", "error": error_msg}

    # Determine handoff path
    plan_dir = plan_file.parent
    handoffs_dir = plan_dir / ".handoffs"
    session_timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d-%H%M")
    handoff_filename = f"session-{session_timestamp}.md"
    handoff_path = handoffs_dir / handoff_filename

    # Calculate todos_this_session: prefer TodoWrite for session counts
    if todowrite_stats["total"] > 0:
        todos_this_session = todowrite_stats["completed"]
    else:
        prev_completed = frontmatter.get("last_session", {}).get("completed_todos", 0)
        todos_this_session = todo_stats["completed"] - prev_completed

    # Create session metadata
    session_metadata = {
        "date": datetime.now(timezone.utc).isoformat(),
        "completed_todos": todo_stats["completed"],
        "todos_this_session": todos_this_session,
        "todowrite_state": todowrite_stats if todowrite_stats["total"] > 0 else None,
        "current_phase": current_phase,
        "summary": summary,
        "handoff_path": f".handoffs/{handoff_filename}",
    }

    # Update frontmatter
    new_frontmatter = {
        **frontmatter,
        "last_session": session_metadata,
        "progress": {
            "overall": todo_stats["progress"],
            "total_todos": todo_stats["total"],
            "completed_todos": todo_stats["completed"],
            "pending_todos": todo_stats["pending"],
        },
    }

    if not dry_run:
        try:
            # Write updated frontmatter
            logging.info("Reading plan file for update...")
            with open(plan_file) as f:
                content = f.read()

            # Replace or add frontmatter
            logging.info("Updating frontmatter...")
            if content.startswith("---"):
                parts = content.split("---", 2)
                if len(parts) >= 3:
                    new_content = (
                        "---\n"
                        + yaml.dump(new_frontmatter, default_flow_style=False, sort_keys=False)
                        + "---"
                        + parts[2]
                    )
                else:
                    new_content = content
                    logging.warning("Malformed frontmatter detected, keeping original content")
            else:
                # No frontmatter, add it
                logging.info("No frontmatter found, adding new frontmatter")
                new_content = (
                    "---\n"
                    + yaml.dump(new_frontmatter, default_flow_style=False, sort_keys=False)
                    + "---\n\n"
                    + content
                )

            logging.info(f"Writing updated content to {plan_file}...")
            with open(plan_file, "w") as f:
                f.write(new_content)

            logging.info(f"✓ Successfully updated {plan_file.name}")
            print(f"✓ Updated session metadata in {plan_file.name}")

            # Check and update plan lifecycle (auto-complete, phase transitions)
            logging.info("Checking plan lifecycle...")
            lifecycle_actions = update_lifecycle(
                plan_file,
                auto_review=True,
                auto_sync=True,
                dry_run=False,
            )
            if lifecycle_actions.get("plan_completed"):
                print(f"✓ Plan auto-marked complete (100% progress)")
            if lifecycle_actions.get("phase_transitioned"):
                print(f"✓ Advanced to phase: {lifecycle_actions.get('new_phase')}")
            if lifecycle_actions.get("notion_synced"):
                print(f"✓ Status synced to Notion")

        except Exception as e:
            error_msg = f"Failed to write updated frontmatter: {e}"
            logging.error(error_msg, exc_info=True)
            print(f"❌ {error_msg}")
            return {"status": "error", "error": error_msg}
    else:
        print("Dry run - would update:")

    # Print session info
    print(f"\nSession Summary:")
    print(f"  Date: {session_metadata['date']}")
    print(f"  Completed todos: {session_metadata['todos_this_session']} this session ({todo_stats['completed']} total)")
    print(f"  Current phase: {current_phase or 'N/A'}")
    print(f"  Progress: {todo_stats['progress']:.0f}%")
    print(f"  Summary: {summary}")
    print(f"  Handoff: {handoff_path.relative_to(plan_dir)}")

    return {
        "status": "success",
        "session_metadata": session_metadata,
        "plan_file": str(plan_file),
        "handoff_path": str(handoff_path),
        "todo_stats": todo_stats,
        "current_phase": current_phase,
    }


def main():
    """CLI for session completion."""
    parser = argparse.ArgumentParser(
        description="Update plan with session completion metadata"
    )
    # Accept plan_file as positional (optional) or via --plan flag
    parser.add_argument(
        "plan_file_positional",
        nargs="?",
        default=None,
        metavar="PLAN_FILE",
        help="Path to plan markdown file (positional)",
    )
    parser.add_argument(
        "--plan",
        dest="plan_file_named",
        help="Path to plan markdown file (named flag)",
    )
    parser.add_argument(
        "--summary",
        help="Explicit session summary text (overrides auto-generated summary)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be updated without writing",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    # Resolve plan_file from positional or named argument
    plan_file = args.plan_file_named or args.plan_file_positional
    if not plan_file:
        parser.error("Plan file required: provide as positional argument or via --plan")

    # Adjust logging level if verbose
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logging.debug("Verbose logging enabled")

    result = update_session_metadata(
        plan_file,
        dry_run=args.dry_run,
        explicit_summary=args.summary,
    )

    if result["status"] == "error":
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()
