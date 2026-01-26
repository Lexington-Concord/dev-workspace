#!/usr/bin/env python3
"""
Plan execution orchestrator.

Prepares phase execution by:
- Resolving phase from sub-plans or main plan
- Extracting parallelizable tasks
- Updating frontmatter with execution metadata
- Outputting execution plan for Claude to follow
"""

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from markdown_parser import MarkdownParser
from validate_plan_standard import PlanValidator


def resolve_phase(
    phase_name: str,
    plan_file: Path
) -> dict | None:
    """Find phase by name in sub-plans or main plan content.

    Args:
        phase_name: Phase name to search for
        plan_file: Path to main plan file

    Returns:
        Dictionary with phase info:
            - name: Phase name
            - file: Path to phase file (or main plan)
            - content: Phase markdown content
            - is_subplan: Boolean indicating if from sub-plan
            - sub_plan_id: Sub-plan ID if from sub-plan
        None if not found
    """
    parser = MarkdownParser()
    plan_dir = plan_file.parent

    # Parse main plan
    try:
        parsed = parser.parse_file(plan_file)
        frontmatter = parsed.frontmatter or {}
    except Exception as e:
        print(f"❌ Failed to parse plan file: {e}")
        return None

    # Check for sub-plans in frontmatter
    sub_plans = frontmatter.get("sub_plans", [])

    if sub_plans:
        # Search in sub-plans
        for sub_plan in sub_plans:
            title = sub_plan.get("title", "")
            path = sub_plan.get("path", "")

            # Match by title (case-insensitive partial match)
            if phase_name.lower() in title.lower():
                sub_plan_file = plan_dir / path

                if not sub_plan_file.exists():
                    print(f"⚠️  Sub-plan file not found: {sub_plan_file}")
                    continue

                try:
                    sub_parsed = parser.parse_file(sub_plan_file)
                    sub_frontmatter = sub_parsed.frontmatter or {}

                    return {
                        "name": title,
                        "file": sub_plan_file,
                        "content": sub_parsed.raw_content,
                        "is_subplan": True,
                        "sub_plan_id": sub_frontmatter.get("sub_plan_id", ""),
                        "frontmatter": sub_frontmatter,
                    }
                except Exception as e:
                    print(f"⚠️  Failed to parse sub-plan {sub_plan_file}: {e}")
                    continue

    # Fallback: Search in main plan content for "## Phase N:" sections
    phase_pattern = r"^## (Phase [^#\n]+)$"
    lines = parsed.raw_content.split("\n")

    for i, line in enumerate(lines):
        match = re.match(phase_pattern, line)
        if match:
            title = match.group(1).strip()

            # Match by name
            if phase_name.lower() in title.lower():
                # Extract content until next ## heading or EOF
                content_start = i + 1
                content_end = len(lines)

                for j in range(content_start, len(lines)):
                    if re.match(r"^## ", lines[j]):
                        content_end = j
                        break

                phase_content = "\n".join(lines[content_start:content_end]).strip()

                return {
                    "name": title,
                    "file": plan_file,
                    "content": phase_content,
                    "is_subplan": False,
                    "sub_plan_id": "",
                    "frontmatter": frontmatter,
                }

    return None


def extract_tasks(phase_content: str, max_tasks: int = 6) -> list[dict]:
    """Extract parallelizable tasks from phase content.

    Extraction priority:
    1. Unchecked checkboxes: - [ ] Task description
    2. H3 subsections: ### Task subsection
    3. Bullet points under "Tasks:" heading

    Args:
        phase_content: Phase markdown content
        max_tasks: Maximum number of tasks to extract (agent limit)

    Returns:
        List of task dictionaries:
            - description: Task description
            - type: "checkbox" | "subsection" | "bullet"
            - line: Line number (if available)
    """
    tasks = []

    # Priority 1: Extract unchecked checkboxes
    checkbox_pattern = r"- \[ \] (.+)"
    for match in re.finditer(checkbox_pattern, phase_content):
        tasks.append({
            "description": match.group(1).strip(),
            "type": "checkbox",
        })

    # Priority 2: Extract H3 subsections if not enough tasks
    if len(tasks) < 3:
        subsection_pattern = r"^### (.+)$"
        for match in re.finditer(subsection_pattern, phase_content, re.MULTILINE):
            subsection_title = match.group(1).strip()

            # Skip common non-task headings
            if subsection_title.lower() not in [
                "overview", "summary", "description", "background",
                "context", "notes", "references", "examples"
            ]:
                tasks.append({
                    "description": subsection_title,
                    "type": "subsection",
                })

    # Priority 3: Extract bullet points under "Tasks:" heading
    if len(tasks) < 2:
        tasks_section_pattern = r"^#+\s*Tasks?:?\s*$(.+?)(?=^#+|\Z)"
        match = re.search(
            tasks_section_pattern,
            phase_content,
            re.MULTILINE | re.DOTALL | re.IGNORECASE
        )

        if match:
            tasks_content = match.group(1)
            bullet_pattern = r"^\s*[-*]\s+(.+)$"
            for line_match in re.finditer(bullet_pattern, tasks_content, re.MULTILINE):
                task_desc = line_match.group(1).strip()
                # Skip if already a checkbox
                if not task_desc.startswith("[ ]") and not task_desc.startswith("[x]"):
                    tasks.append({
                        "description": task_desc,
                        "type": "bullet",
                    })

    # Deduplicate and limit to max_tasks
    seen = set()
    unique_tasks = []
    for task in tasks:
        desc = task["description"].lower()
        if desc not in seen:
            seen.add(desc)
            unique_tasks.append(task)
            if len(unique_tasks) >= max_tasks:
                break

    return unique_tasks


def update_phase_metadata(
    phase_file: Path,
    phase_info: dict,
    tasks: list[dict],
    status: str = "in_progress"
) -> dict:
    """Update plan frontmatter with phase execution metadata.

    Args:
        phase_file: Path to phase file (or main plan)
        phase_info: Phase information dict from resolve_phase()
        tasks: List of extracted tasks
        status: Phase status (in_progress, completed, blocked)

    Returns:
        Dictionary with update result:
            - status: "success" | "error"
            - error: Error message if status="error"
            - metadata: Updated metadata dict
    """
    parser = MarkdownParser()

    try:
        # Read current file
        parsed = parser.parse_file(phase_file)
        frontmatter = parsed.frontmatter or {}

        # Create current_phase metadata
        current_phase = {
            "name": phase_info["name"],
            "sub_plan_id": phase_info.get("sub_plan_id", ""),
            "status": status,
            "started": datetime.now(timezone.utc).isoformat(),
            "agent_ids": [],  # Will be populated when agents spawn
            "tasks_total": len(tasks),
            "tasks_completed": 0,
        }

        # Check if phase already in progress
        existing_phase = frontmatter.get("current_phase", {})
        if existing_phase.get("status") == "in_progress":
            # Phase already in progress - return warning
            return {
                "status": "error",
                "error": f"Phase already in progress: {existing_phase['name']}",
                "current_phase": existing_phase,
            }

        # Update frontmatter
        frontmatter["current_phase"] = current_phase

        # Initialize execution_history if not exists
        if "execution_history" not in frontmatter:
            frontmatter["execution_history"] = []

        # Write updated frontmatter
        frontmatter_yaml = yaml.dump(
            frontmatter,
            default_flow_style=False,
            sort_keys=False,
            allow_unicode=True
        )

        new_content = f"---\n{frontmatter_yaml}---\n\n{parsed.raw_content}"

        # Atomic write
        temp_file = phase_file.with_suffix(".tmp")
        with open(temp_file, "w", encoding="utf-8") as f:
            f.write(new_content)
        temp_file.rename(phase_file)

        return {
            "status": "success",
            "metadata": current_phase,
        }

    except Exception as e:
        return {
            "status": "error",
            "error": f"Failed to update frontmatter: {e}",
        }


def list_available_phases(plan_file: Path) -> list[dict]:
    """List all available phases in plan.

    Args:
        plan_file: Path to main plan file

    Returns:
        List of phase info dictionaries
    """
    parser = MarkdownParser()
    phases = []

    try:
        parsed = parser.parse_file(plan_file)
        frontmatter = parsed.frontmatter or {}

        # Get sub-plans from frontmatter
        sub_plans = frontmatter.get("sub_plans", [])
        for sub_plan in sub_plans:
            phases.append({
                "name": sub_plan.get("title", ""),
                "path": sub_plan.get("path", ""),
                "type": "sub-plan",
            })

        # Also find inline phases in content
        phase_pattern = r"^## (Phase [^#\n]+)$"
        for match in re.finditer(phase_pattern, parsed.raw_content, re.MULTILINE):
            title = match.group(1).strip()
            phases.append({
                "name": title,
                "path": "(inline in main.md)",
                "type": "inline",
            })

    except Exception as e:
        print(f"⚠️  Failed to list phases: {e}")

    return phases


def execute_phase(
    phase_name: str,
    plan_file: Path,
    dry_run: bool = False,
    force: bool = False
) -> dict:
    """Execute phase by preparing tasks and updating metadata.

    Args:
        phase_name: Name of phase to execute
        plan_file: Path to main plan file
        dry_run: If True, don't update files (preview only)
        force: If True, override existing in-progress phase

    Returns:
        Execution result dictionary:
            - status: "success" | "error"
            - error: Error message if failed
            - phase: Phase info
            - tasks: Extracted tasks
            - metadata: Updated metadata
            - execution_plan: Instructions for Claude to follow
    """
    # Step 1: Resolve phase
    print("Step 1: Resolving phase...")
    phase_info = resolve_phase(phase_name, plan_file)

    if not phase_info:
        # Phase not found - list available phases
        print(f"❌ Phase not found: {phase_name}")
        print("\nAvailable phases:")
        phases = list_available_phases(plan_file)
        for phase in phases:
            print(f"  - {phase['name']} ({phase['path']})")

        return {
            "status": "error",
            "error": f"Phase not found: {phase_name}",
        }

    print(f"✓ Found phase: {phase_info['name']}")
    if phase_info["is_subplan"]:
        print(f"  Location: {phase_info['file'].relative_to(plan_file.parent)}")
    else:
        print(f"  Location: (inline in {plan_file.name})")

    # Step 2: Extract tasks
    print("\nStep 2: Extracting tasks...")
    tasks = extract_tasks(phase_info["content"])

    if not tasks:
        print("❌ No tasks found in phase content")
        print("   Phase must contain checkboxes, subsections, or task lists")
        return {
            "status": "error",
            "error": "No tasks found in phase",
        }

    print(f"✓ Extracted {len(tasks)} task(s):")
    for i, task in enumerate(tasks, 1):
        print(f"  {i}. {task['description']} ({task['type']})")

    # Step 3: Update metadata (if not dry-run)
    if not dry_run:
        print("\nStep 3: Updating phase metadata...")

        # Determine which file to update
        file_to_update = phase_info["file"] if phase_info["is_subplan"] else plan_file

        update_result = update_phase_metadata(
            file_to_update,
            phase_info,
            tasks,
            status="in_progress"
        )

        if update_result["status"] == "error":
            if not force:
                print(f"❌ {update_result['error']}")
                print("   Use --force to override")
                return update_result
            else:
                print(f"⚠️  {update_result['error']}")
                print("   Forcing execution anyway (--force enabled)")
        else:
            print(f"✓ Marked phase as 'in_progress'")
            print(f"  File: {file_to_update.relative_to(plan_file.parent)}")
    else:
        print("\n[DRY RUN] Skipping metadata update")
        update_result = {"status": "success", "metadata": {}}

    # Step 4: Generate execution plan for Claude
    execution_plan = {
        "phase_name": phase_info["name"],
        "tasks": tasks,
        "phase_content": phase_info["content"][:500],  # First 500 chars for context
        "agent_instructions": [
            {
                "task_description": task["description"],
                "prompt_template": f"Execute task: {task['description']}\n\nContext:\n{phase_info['content'][:300]}",
                "model": "sonnet",
                "run_in_background": True,
            }
            for task in tasks
        ]
    }

    return {
        "status": "success",
        "phase": phase_info,
        "tasks": tasks,
        "metadata": update_result.get("metadata", {}),
        "execution_plan": execution_plan,
    }


def update_agent_ids(
    plan_file: Path,
    agent_ids: list[str]
) -> dict:
    """Update frontmatter with spawned agent IDs.

    Args:
        plan_file: Path to plan file
        agent_ids: List of agent IDs

    Returns:
        Update result dictionary
    """
    parser = MarkdownParser()

    try:
        parsed = parser.parse_file(plan_file)
        frontmatter = parsed.frontmatter or {}

        current_phase = frontmatter.get("current_phase", {})
        if not current_phase:
            return {
                "status": "error",
                "error": "No current_phase in frontmatter"
            }

        current_phase["agent_ids"] = agent_ids

        frontmatter["current_phase"] = current_phase

        # Write updated frontmatter
        frontmatter_yaml = yaml.dump(
            frontmatter,
            default_flow_style=False,
            sort_keys=False,
            allow_unicode=True
        )

        new_content = f"---\n{frontmatter_yaml}---\n\n{parsed.raw_content}"

        temp_file = plan_file.with_suffix(".tmp")
        with open(temp_file, "w", encoding="utf-8") as f:
            f.write(new_content)
        temp_file.rename(plan_file)

        return {"status": "success"}

    except Exception as e:
        return {"status": "error", "error": str(e)}


def complete_phase(
    plan_file: Path,
    status: str = "completed",
    test_results: dict | None = None
) -> dict:
    """Mark phase as complete and update execution history.

    Args:
        plan_file: Path to plan file
        status: Final status (completed, blocked, failed)
        test_results: Optional test results dict

    Returns:
        Update result dictionary
    """
    parser = MarkdownParser()

    try:
        parsed = parser.parse_file(plan_file)
        frontmatter = parsed.frontmatter or {}

        current_phase = frontmatter.get("current_phase", {})
        if not current_phase:
            return {
                "status": "error",
                "error": "No current_phase to complete"
            }

        # Update status and completion time
        current_phase["status"] = status
        current_phase["completed"] = datetime.now(timezone.utc).isoformat()

        if test_results:
            current_phase["test_results"] = test_results

        # Add to execution history
        execution_history = frontmatter.get("execution_history", [])
        execution_history.append(dict(current_phase))
        frontmatter["execution_history"] = execution_history

        # Clear current_phase
        frontmatter["current_phase"] = {}

        # Write updated frontmatter
        frontmatter_yaml = yaml.dump(
            frontmatter,
            default_flow_style=False,
            sort_keys=False,
            allow_unicode=True
        )

        new_content = f"---\n{frontmatter_yaml}---\n\n{parsed.raw_content}"

        temp_file = plan_file.with_suffix(".tmp")
        with open(temp_file, "w", encoding="utf-8") as f:
            f.write(new_content)
        temp_file.rename(plan_file)

        return {
            "status": "success",
            "phase": current_phase
        }

    except Exception as e:
        return {"status": "error", "error": str(e)}


def main():
    parser = argparse.ArgumentParser(
        description="Execute plan phase with agent spawning"
    )
    parser.add_argument(
        "plan_file",
        help="Path to main plan file"
    )
    parser.add_argument(
        "phase_name",
        nargs="?",
        default="",
        help="Phase name to execute (auto-detects first pending if not specified)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview execution without updating files"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Override existing in-progress phase"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available phases and exit"
    )
    parser.add_argument(
        "--update-agents",
        help="Update current_phase with agent IDs (comma-separated)"
    )
    parser.add_argument(
        "--complete",
        choices=["completed", "blocked", "failed"],
        help="Mark current phase as complete with given status"
    )

    args = parser.parse_args()

    # Expand path
    plan_file = Path(args.plan_file).expanduser().resolve()

    if not plan_file.exists():
        print(f"❌ Plan file not found: {plan_file}")
        sys.exit(1)

    # Validate plan against fresh-context execution standard
    validator = PlanValidator(str(plan_file), verbose=False)
    validation_results = validator.validate()

    if validation_results['score'] < 70:
        print()
        print("⚠️  Plan validation warning:")
        print(f"   Score: {validation_results['score']}/100 ({validation_results['rating']})")
        print("   This plan may not be executable in a fresh context.")
        if validation_results['errors']:
            print(f"   Errors: {len(validation_results['errors'])}")
            for error in validation_results['errors'][:2]:
                print(f"     - {error}")
        print()
        print("   Run: python3 ~/.claude/scripts/validate_plan_standard.py \\")
        print(f"        {plan_file}")
        print("   to see full validation report.")
        print()

    # Handle helper commands
    if args.update_agents:
        print("Updating agent IDs in frontmatter...")
        agent_ids = [aid.strip() for aid in args.update_agents.split(",")]
        result = update_agent_ids(plan_file, agent_ids)
        if result["status"] == "error":
            print(f"❌ Failed to update agent IDs: {result['error']}")
            sys.exit(1)
        print(f"✓ Updated current_phase with {len(agent_ids)} agent IDs")
        sys.exit(0)

    if args.complete:
        print(f"Marking phase as {args.complete}...")
        result = complete_phase(plan_file, status=args.complete)
        if result["status"] == "error":
            print(f"❌ Failed to complete phase: {result['error']}")
            sys.exit(1)
        print(f"✓ Phase marked as {args.complete}")
        print(f"  Added to execution_history")
        sys.exit(0)

    # List phases if requested
    if args.list:
        print(f"\nAvailable phases in {plan_file.name}:\n")
        phases = list_available_phases(plan_file)
        for phase in phases:
            print(f"  - {phase['name']}")
            print(f"    Path: {phase['path']}")
            print(f"    Type: {phase['type']}")
            print()
        sys.exit(0)

    # Auto-detect first pending phase if not specified
    phase_name = args.phase_name
    if not phase_name:
        print("Auto-detecting first pending phase...")
        phases = list_available_phases(plan_file)
        if phases:
            phase_name = phases[0]["name"]
            print(f"✓ Selected: {phase_name}")
        else:
            print("❌ No phases found in plan")
            sys.exit(1)

    # Execute phase
    print("=" * 60)
    print(f"Phase Execution: {phase_name}")
    print("=" * 60)
    print()

    result = execute_phase(
        phase_name,
        plan_file,
        dry_run=args.dry_run,
        force=args.force
    )

    if result["status"] == "error":
        print()
        print("=" * 60)
        print("❌ Execution failed")
        print("=" * 60)
        sys.exit(1)

    # Output execution plan as JSON for Claude to process
    print()
    print("=" * 60)
    print("✅ Phase prepared for execution")
    print("=" * 60)
    print()
    print("Execution plan:")
    print(json.dumps(result["execution_plan"], indent=2))

    sys.exit(0)


if __name__ == "__main__":
    main()
