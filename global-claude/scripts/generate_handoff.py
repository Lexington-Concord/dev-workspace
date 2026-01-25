#!/usr/bin/env python3
"""
Session handoff document generator.

Creates handoff documents with:
- Session summary
- Progress status
- Next actions
- Resumption prompt
"""

import argparse
import logging
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import yaml

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from markdown_parser import MarkdownParser

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s'
)


def get_git_diff_summary(plan_dir: Path) -> str | None:
    """Get git diff summary for changes in plan directory.

    Args:
        plan_dir: Plan directory path

    Returns:
        Git diff summary or None if not a git repo
    """
    try:
        # Check if in git repo
        result = subprocess.run(
            ["git", "rev-parse", "--git-dir"],
            cwd=plan_dir,
            capture_output=True,
            text=True,
            check=False,
        )

        if result.returncode != 0:
            return None

        # Get diff stat for plan directory
        result = subprocess.run(
            ["git", "diff", "--stat", "--", str(plan_dir)],
            cwd=plan_dir,
            capture_output=True,
            text=True,
            check=False,
        )

        if result.stdout.strip():
            return result.stdout.strip()

        # Try staged changes
        result = subprocess.run(
            ["git", "diff", "--cached", "--stat", "--", str(plan_dir)],
            cwd=plan_dir,
            capture_output=True,
            text=True,
            check=False,
        )

        if result.stdout.strip():
            return result.stdout.strip()

        return None

    except (subprocess.SubprocessError, FileNotFoundError):
        return None


def extract_next_actions(plan_content: str, current_phase: str | None) -> list[str]:
    """Extract next actions from plan content.

    Args:
        plan_content: Plan markdown content
        current_phase: Current phase name

    Returns:
        List of next action strings
    """
    actions = []

    # Find unchecked todos (line-anchored to avoid inline code matches)
    unchecked_pattern = r"^- \[ \] (.+)"
    unchecked_todos = re.findall(unchecked_pattern, plan_content, re.MULTILINE)

    # Filter out strikethrough items (cancelled/not-needed)
    active_todos = [t for t in unchecked_todos if not t.startswith("~~")]

    if active_todos:
        # Take first 3-5 unchecked todos as next actions
        actions.extend(active_todos[:5])

    return actions


def include_phase_execution_context(frontmatter: dict) -> str:
    """Include active phase execution details in handoff.

    Args:
        frontmatter: Plan frontmatter

    Returns:
        Markdown section with phase execution context or empty string
    """
    # Import here to avoid circular dependency
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from session_complete import detect_phase_execution

    phase_exec = detect_phase_execution(frontmatter)
    if not phase_exec:
        return ""

    section = f"""## Active Phase Execution

- **Phase**: {phase_exec['phase']}
- **Started**: {phase_exec['started']}
- **Agents spawned**: {len(phase_exec['agents'])}
- **Progress**: {phase_exec['tasks_completed']}/{phase_exec['tasks_total']} tasks complete

"""

    if phase_exec['agents']:
        section += "**Agent IDs**: " + ", ".join(phase_exec['agents']) + "\n"

    section += "\n"
    return section


def generate_resumption_prompt(
    plan_file: Path,
    frontmatter: dict,
    session_metadata: dict,
    current_phase: str | None,
) -> str:
    """Generate resumption prompt for next session.

    Args:
        plan_file: Path to plan file
        frontmatter: Plan frontmatter
        session_metadata: Session metadata dict
        current_phase: Current phase name

    Returns:
        Resumption prompt text
    """
    plan_name = plan_file.parent.name if plan_file.parent.name != "plans" else plan_file.stem

    # Handle progress as int (legacy) or dict (new format)
    raw_progress = frontmatter.get("progress", 0)
    if isinstance(raw_progress, dict):
        progress_pct = raw_progress.get("overall", 0)
    else:
        progress_pct = raw_progress

    prompt_parts = [
        f"Continuing work on the plan at {plan_file}",
        "",
        "Context:",
    ]

    if current_phase:
        prompt_parts.append(f"- Current phase: {current_phase}")

    prompt_parts.append(f"- Progress: {progress_pct:.0f}% complete")

    summary = session_metadata.get("summary", "")
    if summary:
        prompt_parts.append(f"- Last session: {summary}")

    handoff_rel = session_metadata.get("handoff_path", "")
    if handoff_rel:
        handoff_full = plan_file.parent / handoff_rel
        prompt_parts.append(f"- Handoff doc: {handoff_full}")

    prompt_parts.extend([
        "",
        "Read the plan file first to understand the full scope.",
    ])

    return "\n".join(prompt_parts)


def generate_handoff_document(
    plan_file: Path,
    session_metadata: dict,
    handoff_path: Path,
) -> dict:
    """Generate session handoff document.

    Args:
        plan_file: Path to plan file
        session_metadata: Session metadata dict
        handoff_path: Where to save handoff document

    Returns:
        Result dict with status
    """
    import re

    try:
        plan_file = Path(plan_file).expanduser()
        handoff_path = Path(handoff_path).expanduser()
        logging.info(f"Generating handoff: {handoff_path}")

        if not plan_file.exists():
            error_msg = f"Plan file not found: {plan_file}"
            logging.error(error_msg)
            return {"status": "error", "error": error_msg}

        # Parse plan
        logging.info(f"Parsing plan file: {plan_file}")
        parser = MarkdownParser()
        parsed = parser.parse_file(plan_file)
        frontmatter = parsed.frontmatter or {}
        logging.info(f"✓ Parsed plan ({len(parsed.raw_content)} chars)")
    except Exception as e:
        error_msg = f"Failed to parse plan file: {e}"
        logging.error(error_msg, exc_info=True)
        return {"status": "error", "error": error_msg}

    try:
        # Extract components
        logging.info("Extracting session components...")
        current_phase = session_metadata.get("current_phase")
        summary = session_metadata.get("summary", "Session completed")
        todos_this_session = session_metadata.get("todos_this_session", 0)

        # Handle progress as int (legacy) or dict (new format)
        raw_progress = frontmatter.get("progress", 0)
        if isinstance(raw_progress, dict):
            progress = raw_progress
        else:
            # Legacy format: progress is an integer percentage
            progress = {"overall": raw_progress, "completed_todos": 0, "total_todos": 0}
        logging.info(f"✓ Phase: {current_phase or 'N/A'}, Progress: {progress.get('overall', 0):.0f}%")

        # Get next actions
        logging.info("Extracting next actions...")
        next_actions = extract_next_actions(parsed.raw_content, current_phase)
        logging.info(f"✓ Found {len(next_actions)} next actions")

        # Get git diff
        logging.info("Getting git diff summary...")
        plan_dir = plan_file.parent
        git_diff = get_git_diff_summary(plan_dir)
        if git_diff:
            logging.info(f"✓ Git changes detected ({len(git_diff)} chars)")
        else:
            logging.info("✓ No git changes in plan directory")

        # Generate resumption prompt
        logging.info("Generating resumption prompt...")
        resumption_prompt = generate_resumption_prompt(
            plan_file, frontmatter, session_metadata, current_phase
        )
        logging.info(f"✓ Resumption prompt ready ({len(resumption_prompt)} chars)")
    except Exception as e:
        error_msg = f"Failed to extract handoff components: {e}"
        logging.error(error_msg, exc_info=True)
        return {"status": "error", "error": error_msg}

    # Build handoff document
    session_date = datetime.fromisoformat(session_metadata["date"]).strftime("%Y-%m-%d %H:%M UTC")

    handoff_content = f"""# Session Handoff: {session_date}

## Summary

{summary}

## Progress

- **Overall**: {progress.get('overall', 0):.0f}%
- **Todos completed this session**: {todos_this_session}
- **Total completed**: {progress.get('completed_todos', 0)}/{progress.get('total_todos', 0)}
"""

    if current_phase:
        handoff_content += f"- **Current phase**: {current_phase}\n"

    handoff_content += "\n"

    # Add phase execution context if available
    phase_exec_context = include_phase_execution_context(frontmatter)
    if phase_exec_context:
        handoff_content += phase_exec_context

    # Add next actions if available
    if next_actions:
        handoff_content += "## Next Actions\n\n"
        for action in next_actions:
            handoff_content += f"- [ ] {action}\n"
        handoff_content += "\n"

    # Add git changes if available
    if git_diff:
        handoff_content += "## Changes This Session\n\n```\n"
        handoff_content += git_diff
        handoff_content += "\n```\n\n"

    # Add resumption prompt
    handoff_content += "## Resumption Prompt\n\n"
    handoff_content += "Copy and paste this into your next session:\n\n"
    handoff_content += "```\n"
    handoff_content += resumption_prompt
    handoff_content += "\n```\n"

    try:
        # Create handoffs directory
        logging.info(f"Creating handoffs directory: {handoff_path.parent}")
        handoff_path.parent.mkdir(parents=True, exist_ok=True)

        # Write handoff document
        logging.info(f"Writing handoff document ({len(handoff_content)} chars)...")
        with open(handoff_path, "w") as f:
            f.write(handoff_content)

        logging.info(f"✓ Successfully wrote handoff to {handoff_path}")
        print(f"✓ Generated handoff document: {handoff_path.relative_to(plan_dir)}")

        return {
            "status": "success",
            "handoff_path": str(handoff_path),
            "handoff_content": handoff_content,
        }
    except Exception as e:
        error_msg = f"Failed to write handoff document: {e}"
        logging.error(error_msg, exc_info=True)
        return {"status": "error", "error": error_msg}


def main():
    """CLI for handoff generation."""
    parser = argparse.ArgumentParser(
        description="Generate session handoff document"
    )
    parser.add_argument("plan_file", help="Path to plan markdown file")
    parser.add_argument("--handoff-path", help="Path to handoff document (optional)")
    parser.add_argument(
        "--session-metadata",
        help="Session metadata JSON file (from session_complete.py)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    # Adjust logging level if verbose
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logging.debug("Verbose logging enabled")

    plan_file = Path(args.plan_file).expanduser()

    # Load session metadata from plan frontmatter
    parser_obj = MarkdownParser()
    parsed = parser_obj.parse_file(plan_file)
    frontmatter = parsed.frontmatter or {}
    session_metadata = frontmatter.get("last_session", {})

    if not session_metadata:
        print("❌ No session metadata found in plan frontmatter")
        print("   Run session_complete.py first to update session metadata")
        sys.exit(1)

    # Determine handoff path
    if args.handoff_path:
        handoff_path = Path(args.handoff_path).expanduser()
    else:
        # Use path from session metadata
        handoff_rel = session_metadata.get("handoff_path", ".handoffs/session-latest.md")
        handoff_path = plan_file.parent / handoff_rel

    # Generate handoff
    result = generate_handoff_document(plan_file, session_metadata, handoff_path)

    if result["status"] == "error":
        print(f"❌ {result['error']}")
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()
