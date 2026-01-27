#!/usr/bin/env python3
"""
Plan lifecycle management.

Automatically manages plan status transitions:
- Detects plan completion (100% progress)
- Advances phases when current phase completes
- Propagates completion to parent plans
- Triggers reviews on phase completion
- Syncs status changes to Notion
"""

import argparse
import logging
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import yaml

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from markdown_parser import MarkdownParser

# Constants
FRONTMATTER_PARTS_COUNT = 3
COMPLETION_THRESHOLD = 100

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s",
)


def load_frontmatter(plan_path: Path) -> dict:
    """Load frontmatter from plan file.

    Args:
        plan_path: Path to plan markdown file

    Returns:
        Frontmatter dictionary
    """
    parser = MarkdownParser()
    parsed = parser.parse_file(plan_path)
    return parsed.frontmatter or {}


def save_frontmatter(plan_path: Path, frontmatter: dict) -> None:
    """Save updated frontmatter to plan file.

    Args:
        plan_path: Path to plan markdown file
        frontmatter: Updated frontmatter dictionary
    """
    with open(plan_path) as f:
        content = f.read()

    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= FRONTMATTER_PARTS_COUNT:
            new_content = (
                "---\n" + yaml.dump(frontmatter, default_flow_style=False, sort_keys=False) + "---" + parts[2]
            )
        else:
            return  # Malformed frontmatter
    else:
        # No frontmatter, add it
        new_content = "---\n" + yaml.dump(frontmatter, default_flow_style=False, sort_keys=False) + "---\n\n" + content

    with open(plan_path, "w") as f:
        f.write(new_content)


def calculate_progress(plan_path: Path) -> dict:
    """Calculate todo progress from plan content.

    Args:
        plan_path: Path to plan markdown file

    Returns:
        Dictionary with total, completed, pending, progress
    """
    with open(plan_path) as f:
        content = f.read()

    # Remove frontmatter for counting
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= FRONTMATTER_PARTS_COUNT:
            content = parts[2]

    total = len(re.findall(r"- \[[ x]\]", content))
    completed = len(re.findall(r"- \[x\]", content))

    return {
        "total": total,
        "completed": completed,
        "pending": total - completed,
        "progress": round((completed / total * 100) if total > 0 else 0, 1),
    }


def calculate_phase_progress(plan_path: Path, phase_name: str | None) -> float:
    """Calculate progress for a specific phase.

    Args:
        plan_path: Path to plan markdown file
        phase_name: Phase name (e.g., "Phase 1: Setup")

    Returns:
        Progress percentage (0-100)
    """
    if not phase_name:
        return 0.0

    with open(plan_path) as f:
        content = f.read()

    # Remove frontmatter
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= FRONTMATTER_PARTS_COUNT:
            content = parts[2]

    # Find phase section
    # Match "## Phase N" patterns
    phase_pattern = rf"## {re.escape(phase_name)}"
    match = re.search(phase_pattern, content, re.IGNORECASE)
    if not match:
        # Try partial match
        phase_num = re.search(r"Phase (\d+)", phase_name)
        if phase_num:
            phase_pattern = rf"## Phase {phase_num.group(1)}[^\n]*"
            match = re.search(phase_pattern, content, re.IGNORECASE)

    if not match:
        return 0.0

    # Find phase content until next section
    phase_start = match.end()
    next_section = re.search(r"\n## ", content[phase_start:])
    phase_end = phase_start + next_section.start() if next_section else len(content)
    phase_content = content[phase_start:phase_end]

    # Count checkboxes in phase
    total = len(re.findall(r"- \[[ x]\]", phase_content))
    completed = len(re.findall(r"- \[x\]", phase_content))

    return (completed / total * 100) if total > 0 else 100.0


def find_phases(plan_path: Path) -> list[dict]:
    """Find all phases in a plan.

    Args:
        plan_path: Path to plan markdown file

    Returns:
        List of phase dicts with name, progress, total, completed
    """
    with open(plan_path) as f:
        content = f.read()

    # Remove frontmatter
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= FRONTMATTER_PARTS_COUNT:
            content = parts[2]

    phases = []
    phase_pattern = r"## (Phase \d+[^#\n]*)"

    for match in re.finditer(phase_pattern, content):
        phase_name = match.group(1).strip()
        phase_start = match.end()

        # Find next phase or end
        next_match = re.search(r"\n## Phase", content[phase_start:])
        if next_match:
            phase_end = phase_start + next_match.start()
        else:
            next_section = re.search(r"\n## ", content[phase_start:])
            phase_end = phase_start + next_section.start() if next_section else len(content)

        phase_content = content[phase_start:phase_end]

        total = len(re.findall(r"- \[[ x]\]", phase_content))
        completed = len(re.findall(r"- \[x\]", phase_content))

        phases.append(
            {
                "name": phase_name,
                "total": total,
                "completed": completed,
                "progress": (completed / total * 100) if total > 0 else 100.0,
            }
        )

    return phases


def find_next_phase(plan_path: Path, current_phase: str | None) -> str | None:
    """Find the next phase after current.

    Args:
        plan_path: Path to plan markdown file
        current_phase: Current phase name

    Returns:
        Next phase name or None if no more phases
    """
    phases = find_phases(plan_path)

    if not phases:
        return None

    if not current_phase:
        # Return first phase
        return phases[0]["name"] if phases else None

    # Find current phase index
    for i, phase in enumerate(phases):
        if phase["name"] == current_phase or current_phase in phase["name"]:
            # Return next phase if exists
            if i + 1 < len(phases):
                return phases[i + 1]["name"]
            return None

    return None


def get_subplan_status(subplan_path: Path, base_path: Path) -> str:
    """Get status of a sub-plan file.

    Args:
        subplan_path: Relative path to sub-plan
        base_path: Base path for plan directory

    Returns:
        Status string (completed, in_progress, not_started)
    """
    full_path = base_path.parent / subplan_path
    if not full_path.exists():
        return "not_started"

    frontmatter = load_frontmatter(full_path)
    return frontmatter.get("status", "not_started")


def check_plan_completion(plan_path: Path) -> bool:
    """Check if plan should be marked complete.

    Args:
        plan_path: Path to plan markdown file

    Returns:
        True if plan should be marked complete
    """
    plan_path = Path(plan_path).expanduser()
    frontmatter = load_frontmatter(plan_path)

    # Already complete? Skip
    if frontmatter.get("status") == "completed":
        return False

    # Has sub-plans? Check those instead
    sub_plans = frontmatter.get("sub_plans", [])
    if sub_plans:
        return all(
            get_subplan_status(Path(sp.get("path", "")), plan_path) == "completed"
            for sp in sub_plans
            if sp.get("path")
        )

    # No sub-plans? Check progress
    progress = calculate_progress(plan_path)
    return progress["progress"] >= COMPLETION_THRESHOLD


def detect_phase_transition(plan_path: Path) -> str | None:
    """Detect if current phase is complete, return next phase name.

    Args:
        plan_path: Path to plan markdown file

    Returns:
        Next phase name if transition needed, None otherwise
    """
    plan_path = Path(plan_path).expanduser()
    frontmatter = load_frontmatter(plan_path)
    current = frontmatter.get("current_phase")

    if isinstance(current, dict):
        current = current.get("name")
    elif not isinstance(current, str):
        # Non-string/non-dict formats (int, None) can't be used as phase names
        current = None

    if not current:
        # No current phase, find first one
        phases = find_phases(plan_path)
        if phases:
            return phases[0]["name"]
        return None

    # Calculate phase-specific progress
    phase_progress = calculate_phase_progress(plan_path, current)

    if phase_progress >= COMPLETION_THRESHOLD:
        return find_next_phase(plan_path, current)
    return None


def propagate_to_parent(plan_path: Path, dry_run: bool = False) -> bool:
    """Update parent plan when sub-plan completes.

    Args:
        plan_path: Path to sub-plan markdown file
        dry_run: If True, don't make changes

    Returns:
        True if parent was updated
    """
    plan_path = Path(plan_path).expanduser()
    frontmatter = load_frontmatter(plan_path)

    parent_path = frontmatter.get("parent_path")
    if not parent_path:
        return False

    # Resolve parent path
    parent_full = (plan_path.parent / parent_path).resolve()
    if not parent_full.exists():
        logging.warning(f"Parent plan not found: {parent_full}")
        return False

    logging.info(f"Propagating to parent: {parent_full}")

    # Check if parent should also complete
    if check_plan_completion(parent_full):
        if not dry_run:
            mark_complete(parent_full)
            logging.info(f"✓ Marked parent complete: {parent_full.name}")
        else:
            logging.info(f"Would mark parent complete: {parent_full.name}")
        return True

    return False


def mark_complete(plan_path: Path, dry_run: bool = False) -> None:
    """Mark a plan as complete.

    Args:
        plan_path: Path to plan markdown file
        dry_run: If True, don't make changes
    """
    plan_path = Path(plan_path).expanduser()
    frontmatter = load_frontmatter(plan_path)

    frontmatter["status"] = "completed"
    frontmatter["completed"] = datetime.now(UTC).isoformat()

    if not dry_run:
        save_frontmatter(plan_path, frontmatter)
        logging.info(f"✓ Marked complete: {plan_path.name}")
    else:
        logging.info(f"Would mark complete: {plan_path.name}")


def update_phase(plan_path: Path, new_phase: str, dry_run: bool = False) -> None:
    """Update current phase in frontmatter.

    Args:
        plan_path: Path to plan markdown file
        new_phase: New phase name
        dry_run: If True, don't make changes
    """
    plan_path = Path(plan_path).expanduser()
    frontmatter = load_frontmatter(plan_path)

    old_phase = frontmatter.get("current_phase")
    if isinstance(old_phase, dict):
        old_phase = old_phase.get("name")

    frontmatter["current_phase"] = new_phase

    if not dry_run:
        save_frontmatter(plan_path, frontmatter)
        logging.info(f"✓ Phase transition: {old_phase} → {new_phase}")
    else:
        logging.info(f"Would transition: {old_phase} → {new_phase}")


def trigger_phase_review(
    plan_path: Path,  # noqa: ARG001 - Reserved for future workspace detection
    phase_name: str,
    dry_run: bool = False,
) -> bool:
    """Trigger code review for completed phase.

    Args:
        plan_path: Path to plan markdown file
        phase_name: Completed phase name
        dry_run: If True, don't run review

    Returns:
        True if review was triggered
    """
    if dry_run:
        logging.info(f"Would trigger review for: {phase_name}")
        return True

    logging.info(f"Triggering review for: {phase_name}")

    # Build review command
    # Use /review-quick for phase completion (lighter than thorough)
    review_msg = f"Phase completed: {phase_name}. Review changes before advancing."

    try:
        # Log the review request - actual review invocation should be done
        # by the calling context (session_complete or hook) since this script
        # may run in a context without Claude Code access
        logging.info(f"Review requested: {review_msg}")
        logging.info("→ Run '/review-quick' to review phase changes")
    except Exception as e:
        logging.warning(f"Could not trigger review: {e}")
        return False
    else:
        return True


def sync_status_to_notion(plan_path: Path, dry_run: bool = False) -> bool:
    """Sync plan status to Notion database.

    Args:
        plan_path: Path to plan markdown file
        dry_run: If True, don't sync

    Returns:
        True if sync was successful
    """
    plan_path = Path(plan_path).expanduser()
    frontmatter = load_frontmatter(plan_path)

    notion_page_id = frontmatter.get("notion_page_id")
    if not notion_page_id or notion_page_id == "null":
        logging.debug("No Notion page ID, skipping sync")
        return False

    if dry_run:
        logging.info(f"Would sync status to Notion: {notion_page_id}")
        return True

    logging.info("Syncing status to Notion...")

    try:
        # Use existing sync script
        # S603/S607: subprocess call is safe - only calling trusted sync_notion_plan.py script
        result = subprocess.run(  # noqa: S603
            [  # noqa: S607
                "python3",
                str(Path(__file__).parent / "sync_notion_plan.py"),
                "--update-progress",
                str(plan_path),
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,  # We check returncode manually
        )

        if result.returncode == 0:
            logging.info("✓ Synced to Notion")
            return True
        logging.warning(f"Notion sync failed: {result.stderr}")
    except subprocess.TimeoutExpired:
        logging.warning("Notion sync timed out")
    except Exception as e:
        logging.warning(f"Notion sync error: {e}")

    return False


def update_lifecycle(
    plan_path: Path,
    auto_review: bool = True,
    auto_sync: bool = True,
    dry_run: bool = False,
) -> dict:
    """Check and update plan lifecycle.

    Orchestrates all lifecycle checks:
    1. Check if plan should be marked complete
    2. Check for phase transitions
    3. Propagate to parent plans
    4. Trigger review if phase completed
    5. Sync to Notion

    Args:
        plan_path: Path to plan markdown file
        auto_review: Trigger review on phase completion
        auto_sync: Auto-sync status to Notion
        dry_run: If True, don't make changes

    Returns:
        Dictionary with actions taken
    """
    plan_path = Path(plan_path).expanduser()
    actions = {
        "plan_completed": False,
        "phase_transitioned": False,
        "parent_updated": False,
        "review_triggered": False,
        "notion_synced": False,
        "new_phase": None,
    }

    if not plan_path.exists():
        logging.error(f"Plan not found: {plan_path}")
        return actions

    logging.info(f"Checking lifecycle: {plan_path.name}")

    # Check for phase transition first
    next_phase = detect_phase_transition(plan_path)
    if next_phase:
        frontmatter = load_frontmatter(plan_path)
        old_phase = frontmatter.get("current_phase")
        if isinstance(old_phase, dict):
            old_phase = old_phase.get("name")

        update_phase(plan_path, next_phase, dry_run=dry_run)
        actions["phase_transitioned"] = True
        actions["new_phase"] = next_phase

        # Trigger review for completed phase
        if auto_review and old_phase:
            actions["review_triggered"] = trigger_phase_review(plan_path, old_phase, dry_run=dry_run)

    # Check for plan completion
    if check_plan_completion(plan_path):
        mark_complete(plan_path, dry_run=dry_run)
        actions["plan_completed"] = True

        # Propagate to parent
        actions["parent_updated"] = propagate_to_parent(plan_path, dry_run=dry_run)

    # Sync to Notion
    if auto_sync and (actions["plan_completed"] or actions["phase_transitioned"]):
        actions["notion_synced"] = sync_status_to_notion(plan_path, dry_run=dry_run)

    return actions


def scan_plans(plans_dir: Path) -> list[dict]:
    """Scan all plans for stale status.

    Args:
        plans_dir: Path to plans directory

    Returns:
        List of plans with status issues
    """
    plans_dir = Path(plans_dir).expanduser()
    issues = []

    for md_file in plans_dir.rglob("*.md"):
        # Skip hidden files, handoffs, backups, and archived plans
        if (
            md_file.name.startswith(".")
            or ".handoffs" in str(md_file)
            or ".backups" in str(md_file)
            or ".archived" in str(md_file)
        ):
            continue

        try:
            frontmatter = load_frontmatter(md_file)
            status = frontmatter.get("status", "unknown")
            progress = calculate_progress(md_file)

            # Check for mismatches
            if progress["progress"] >= COMPLETION_THRESHOLD and status != "completed":
                issues.append(
                    {
                        "file": str(md_file),
                        "issue": "progress_status_mismatch",
                        "details": f"Progress: {progress['progress']:.0f}%, Status: {status}",
                        "suggested_action": "mark_complete",
                    }
                )
            elif status == "completed" and progress["progress"] < COMPLETION_THRESHOLD:
                issues.append(
                    {
                        "file": str(md_file),
                        "issue": "premature_completion",
                        "details": f"Status: completed, Progress: {progress['progress']:.0f}%",
                        "suggested_action": "revert_to_in_progress",
                    }
                )

        except Exception as e:
            logging.debug(f"Skipping {md_file}: {e}")
            continue

    return issues


def _create_argument_parser() -> argparse.ArgumentParser:
    """Create and configure argument parser."""
    parser = argparse.ArgumentParser(description="Manage plan lifecycle (completion, phase transitions, etc.)")
    parser.add_argument("plan_file", nargs="?", help="Path to plan markdown file")
    parser.add_argument("--check", action="store_true", help="Check plan status without making changes")
    parser.add_argument("--update", action="store_true", help="Update lifecycle (completion, phase transitions)")
    parser.add_argument("--scan", type=str, metavar="DIR", help="Scan directory for plans with stale status")
    parser.add_argument("--no-review", action="store_true", help="Don't trigger review on phase completion")
    parser.add_argument("--no-sync", action="store_true", help="Don't auto-sync to Notion")
    parser.add_argument("--dry-run", action="store_true", help="Show what would change without making changes")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    return parser


def _handle_scan(scan_dir: str) -> int:
    """Handle --scan mode."""
    issues = scan_plans(scan_dir)
    if not issues:
        print("✓ No stale plans found")
        return 0

    print(f"Found {len(issues)} plan(s) with status issues:\n")
    for issue in issues:
        print(f"  {issue['file']}")
        print(f"    Issue: {issue['issue']}")
        print(f"    Details: {issue['details']}")
        print(f"    Suggested: {issue['suggested_action']}")
        print()
    return 1


def _handle_check(plan_path: Path) -> int:
    """Handle --check mode."""
    frontmatter = load_frontmatter(plan_path)
    progress = calculate_progress(plan_path)
    status = frontmatter.get("status", "unknown")
    current_phase = frontmatter.get("current_phase")

    print(f"Plan: {plan_path.name}")
    print(f"  Status: {status}")
    print(f"  Progress: {progress['progress']:.0f}% ({progress['completed']}/{progress['total']} todos)")
    if current_phase:
        phase_name = current_phase if isinstance(current_phase, str) else current_phase.get("name")
        print(f"  Current Phase: {phase_name}")

    # Check what would happen
    should_complete = check_plan_completion(plan_path)
    next_phase = detect_phase_transition(plan_path)

    if should_complete:
        print("\n  → Plan should be marked COMPLETE")
    if next_phase:
        print(f"\n  → Ready to advance to: {next_phase}")
    return 0


def _handle_update(plan_path: Path, no_review: bool, no_sync: bool, dry_run: bool) -> int:
    """Handle --update mode."""
    actions = update_lifecycle(
        plan_path,
        auto_review=not no_review,
        auto_sync=not no_sync,
        dry_run=dry_run,
    )

    if not any(actions.values()):
        print("✓ No lifecycle changes needed")
        return 0

    print("\nLifecycle actions:")
    if actions["phase_transitioned"]:
        print(f"  ✓ Advanced to phase: {actions['new_phase']}")
    if actions["plan_completed"]:
        print("  ✓ Plan marked complete")
    if actions["parent_updated"]:
        print("  ✓ Parent plan updated")
    if actions["review_triggered"]:
        print("  ✓ Review triggered")
    if actions["notion_synced"]:
        print("  ✓ Synced to Notion")
    return 0


def main() -> None:
    """CLI for plan lifecycle management."""
    parser = _create_argument_parser()
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Scan mode
    if args.scan:
        sys.exit(_handle_scan(args.scan))

    # Require plan file for other modes
    if not args.plan_file:
        parser.error("plan_file is required for --check or --update")

    plan_path = Path(args.plan_file).expanduser()

    # Check mode
    if args.check:
        sys.exit(_handle_check(plan_path))

    # Update mode
    if args.update:
        sys.exit(_handle_update(plan_path, args.no_review, args.no_sync, args.dry_run))

    # Default: show help
    parser.print_help()


if __name__ == "__main__":
    main()
