#!/usr/bin/env python3
"""
Plan decomposition script.

Auto-decompose plan files with "## Phase N" sections into hierarchical sub-plans.

Creates sub-plan files, updates frontmatter, and optionally syncs to Notion.
"""

import argparse
import hashlib
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from markdown_parser import MarkdownParser


# Category assignment keywords
CATEGORY_KEYWORDS = {
    "verification": ["test", "testing", "validation", "verification", "verify"],
    "approaches": ["approach", "design", "analysis", "options", "research", "evaluate"],
    "implementation": ["implement", "build", "create", "develop", "setup", "core"],
}


def detect_phases(content: str) -> list[dict]:
    """Find all '## Phase N:', '### Phase Na:', '#### Phase Na-i:' sections in markdown content.

    Supports multi-level hierarchy:
    - H2: ## Phase 1: Foundation
    - H3: ### Phase 2a: Core Feature
    - H4: #### Phase 2a-i: Subtask

    Args:
        content: Markdown content (without frontmatter)

    Returns:
        List of phase dictionaries containing:
            - number: Phase number (int)
            - subletter: Phase subletter (str or None) e.g., 'a', 'b'
            - subnum: Phase sub-number (str or None) e.g., 'i', 'ii'
            - level: Header level (int) 2=H2, 3=H3, 4=H4
            - title: Full phase title (e.g., "Phase 1: Setup")
            - description: Phase description after colon
            - content: Phase content until next Phase or EOF
            - line_start: Starting line number
            - line_end: Ending line number
            - phase_id: Unique identifier (e.g., "phase-1", "phase-2a", "phase-2a-i")
            - parent_id: Parent phase_id (None for root phases)
    """
    # Pattern matches H2/H3/H4 with Phase N[a][-i]: format
    # Examples: "## Phase 1:", "### Phase 2a:", "#### Phase 2a-i:"
    phase_pattern = r"^(?P<level>#{2,4}) Phase (?P<number>\d+)(?P<subletter>[a-z])?(?P<subnum>-[ivx]+)?[:\-]\s*(?P<desc>.+)$"

    phases = []
    lines = content.split("\n")

    for i, line in enumerate(lines):
        match = re.match(phase_pattern, line)
        if match:
            level = len(match.group("level"))
            phase_num = int(match.group("number"))
            subletter = match.group("subletter")
            subnum = match.group("subnum")
            phase_desc = match.group("desc").strip()

            # Build full title
            phase_id_parts = [f"phase-{phase_num}"]
            if subletter:
                phase_id_parts.append(subletter)
            if subnum:
                phase_id_parts.append(subnum.lstrip("-"))
            phase_id = "-".join(phase_id_parts)

            # Build title
            title_parts = [f"Phase {phase_num}"]
            if subletter:
                title_parts[0] += subletter
            if subnum:
                title_parts[0] += subnum
            full_title = f"{title_parts[0]}: {phase_desc}"

            # Find content from this phase to next phase of same or higher level
            content_start = i + 1
            content_end = len(lines)

            # Look for next header at same or higher level (fewer #s)
            for j in range(content_start, len(lines)):
                next_match = re.match(r"^(?P<next_level>#{2,4}) ", lines[j])
                if next_match:
                    next_level = len(next_match.group("next_level"))
                    if next_level <= level:
                        content_end = j
                        break

            # Extract content
            phase_content = "\n".join(lines[content_start:content_end]).strip()

            # Determine parent phase_id for hierarchy
            parent_id = None
            if level == 3:  # H3 phase
                # Find nearest parent H2 phase
                parent_id = f"phase-{phase_num}"
            elif level == 4:  # H4 phase
                # Find nearest parent H3 phase
                if subletter:
                    parent_id = f"phase-{phase_num}{subletter}"

            phases.append({
                "number": phase_num,
                "subletter": subletter,
                "subnum": subnum,
                "level": level,
                "title": full_title,
                "description": phase_desc,
                "content": phase_content,
                "line_start": i,
                "line_end": content_end,
                "phase_id": phase_id,
                "parent_id": parent_id,
            })

    return phases


def determine_category(phase_title: str, content: str) -> str:
    """Assign category using keyword heuristics.

    Args:
        phase_title: Phase title (e.g., "Phase 1: Testing Strategy")
        content: Phase content

    Returns:
        Category name: 'verification', 'approaches', or 'implementation' (default)
    """
    # Combine title and first 200 chars of content for analysis
    text_to_analyze = (phase_title + " " + content[:200]).lower()

    # Count keyword matches per category
    scores = {}
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for keyword in keywords if keyword in text_to_analyze)
        scores[category] = score

    # Return category with highest score, default to implementation
    if scores["verification"] > 0 and scores["verification"] >= scores["approaches"]:
        return "verification"
    elif scores["approaches"] > 0:
        return "approaches"
    else:
        return "implementation"


def generate_filename(title: str) -> str:
    """Create kebab-case slug from phase title.

    Args:
        title: Phase title (e.g., "Phase 1: Setup Infrastructure")

    Returns:
        Filename slug (e.g., "phase-1-setup-infrastructure.md")
    """
    # Convert to lowercase
    slug = title.lower()

    # Replace non-alphanumeric with hyphens
    slug = re.sub(r"[^a-z0-9]+", "-", slug)

    # Remove consecutive hyphens
    slug = re.sub(r"-+", "-", slug)

    # Strip leading/trailing hyphens
    slug = slug.strip("-")

    # Limit length
    slug = slug[:50].rstrip("-")

    return f"{slug}.md"


def determine_subplan_path(
    phase: dict,
    category: str,
    plan_dir: Path,
) -> tuple[Path, str, Path]:
    """Determine file path and parent path for a phase based on hierarchy.

    Args:
        phase: Phase dictionary from detect_phases()
        category: Category directory (implementation, approaches, verification)
        plan_dir: Root plan directory

    Returns:
        Tuple of (file_path, parent_path_relative, category_dir)
            - file_path: Full path to sub-plan file
            - parent_path_relative: Relative path to parent plan (for frontmatter)
            - category_dir: Category directory path
    """
    level = phase["level"]
    filename = generate_filename(phase["title"])

    if level == 2:
        # H2: {category}/phase-N.md
        category_dir = plan_dir / category
        file_path = category_dir / filename
        parent_path_relative = "../../main.md"

    elif level == 3:
        # H3: {category}/phase-N/phase-Na.md
        # Parent directory is phase-{number}
        parent_dir_name = f"phase-{phase['number']}"
        category_dir = plan_dir / category / parent_dir_name
        file_path = category_dir / filename
        parent_path_relative = "../../../main.md"

    elif level == 4:
        # H4: {category}/phase-N/phase-Na/phase-Na-i.md
        # Parent directory is phase-{number}{subletter}
        parent_number = phase['number']
        parent_subletter = phase.get('subletter', '')
        parent_dir_name = f"phase-{parent_number}"
        subparent_dir_name = f"phase-{parent_number}{parent_subletter}"
        category_dir = plan_dir / category / parent_dir_name / subparent_dir_name
        file_path = category_dir / filename
        parent_path_relative = "../../../../main.md"

    else:
        # Default to root level (shouldn't happen with regex, but fallback)
        category_dir = plan_dir / category
        file_path = category_dir / filename
        parent_path_relative = "../../main.md"

    return file_path, parent_path_relative, category_dir


def create_subplan_frontmatter(
    plan_root: str,
    sub_plan_id: str,
    category: str,
    parent_path: str = "../../main.md",
    level: int = 2,
    parent_plan_id: str | None = None,
) -> dict:
    """Generate frontmatter for sub-plan file.

    Args:
        plan_root: Root plan directory name
        sub_plan_id: Unique identifier (filename without .md)
        category: Sub-plan category
        parent_path: Relative path to parent plan file
        level: Header level (2=H2, 3=H3, 4=H4)
        parent_plan_id: Parent plan's sub_plan_id (for hierarchy)

    Returns:
        Frontmatter dictionary
    """
    frontmatter = {
        "plan_root": plan_root,
        "plan_type": "sub_plan",
        "sub_plan_id": sub_plan_id,
        "sub_plan_category": category,
        "parent_path": parent_path,
        "level": level,
        "status": "not_started",
        "created": datetime.now(timezone.utc).isoformat(),
        # Notion fields (populated on first sync)
        "notion_page_id": None,
        "notion_database_id": None,
        "checksum": None,
        "last_synced": None,
        "sync_status": "not_synced",
    }

    # Add parent_plan_id for hierarchical relationships (H3, H4)
    if parent_plan_id:
        frontmatter["parent_plan_id"] = parent_plan_id

    return frontmatter


def create_subplan_file(
    phase: dict,
    plan_dir: Path,
    plan_root: str,
    category: str,
    force: bool = False,
) -> dict | None:
    """Create sub-plan file with frontmatter and content.

    Args:
        phase: Phase dictionary from detect_phases()
        plan_dir: Plan directory path
        plan_root: Root plan directory name
        category: Sub-plan category
        force: Overwrite if file exists

    Returns:
        Metadata dictionary for parent linkage, or None on error
    """
    # Determine hierarchical file path
    file_path, parent_path_relative, category_dir = determine_subplan_path(
        phase=phase,
        category=category,
        plan_dir=plan_dir,
    )

    # Extract sub_plan_id from file path
    sub_plan_id = file_path.stem  # Filename without .md

    # Check if file exists
    if file_path.exists() and not force:
        print(f"⚠️  Sub-plan already exists: {file_path.relative_to(plan_dir)}")
        print(f"   Use --force to overwrite")
        return None

    # Create category directory (and parent directories) if needed
    category_dir.mkdir(parents=True, exist_ok=True)

    # Generate frontmatter with hierarchy metadata
    frontmatter = create_subplan_frontmatter(
        plan_root=plan_root,
        sub_plan_id=sub_plan_id,
        category=category,
        parent_path=parent_path_relative,
        level=phase["level"],
        parent_plan_id=phase.get("parent_id"),
    )

    # Construct file content with fresh-context template
    frontmatter_yaml = yaml.dump(frontmatter, default_flow_style=False, sort_keys=False)

    # Check what sections are missing
    has_background = bool(re.search(r'^#+\s*(Background|Context|Problem|Overview)', phase['content'], re.MULTILINE | re.IGNORECASE))
    has_verification = bool(re.search(r'^#+\s*(Verification|Testing|Test|Validation)', phase['content'], re.MULTILINE | re.IGNORECASE))
    has_success_criteria = bool(re.search(r'^#+\s*Success\s+Criteria', phase['content'], re.MULTILINE | re.IGNORECASE))

    # Add background context template if missing
    background_template = ""
    if not has_background:
        background_template = """
## Background Context

**Problem:** [Describe what problem this phase solves]

**Current state:** [What exists now before this phase]

**Desired state:** [What should exist after this phase completes]

**Related files:**
- `[/absolute/path/to/file.py:123]` - [Description]

---

"""

    # Add verification template at the end if missing
    verification_template = ""
    if not has_verification:
        verification_template = """

---

## Verification Steps

```bash
# Command to verify this phase
[specific test/check command]

# Expected output
[what should happen when successful]
```

"""

    # Add success criteria template at the end if missing
    success_criteria_template = ""
    if not has_success_criteria:
        success_criteria_template = """
## Success Criteria

- [ ] [Measurable criterion 1]
- [ ] [Measurable criterion 2]
- [ ] [Measurable criterion 3]
"""

    file_content = f"""---
{frontmatter_yaml}---

# {phase['title']}
{background_template}
{phase['content']}
{verification_template}
{success_criteria_template}
"""

    # Write file atomically (temp → rename)
    temp_path = file_path.with_suffix(".tmp")
    try:
        with open(temp_path, "w") as f:
            f.write(file_content)
        temp_path.rename(file_path)
    except Exception as e:
        if temp_path.exists():
            temp_path.unlink()
        print(f"❌ Failed to write {file_path.name}: {e}")
        return None

    print(f"✓ Created {file_path.relative_to(plan_dir)}")

    # Return metadata for parent linkage
    # Calculate relative path from plan_dir
    relative_path = file_path.relative_to(plan_dir)

    return {
        "path": str(relative_path),
        "title": phase["title"],
        "sub_plan_id": sub_plan_id,
        "category": category,
        "level": phase["level"],
        "parent_plan_id": phase.get("parent_id"),
    }


def update_main_frontmatter(
    main_file: Path,
    subplan_refs: list[dict],
    dry_run: bool = False,
) -> bool:
    """Update main.md frontmatter with sub_plans array.

    Args:
        main_file: Path to main.md
        subplan_refs: List of sub-plan metadata dictionaries
        dry_run: If True, don't write changes

    Returns:
        True on success, False on error
    """
    if not main_file.exists():
        print(f"❌ Main plan file not found: {main_file}")
        return False

    try:
        # Parse existing file
        with open(main_file) as f:
            content = f.read()

        # Parse frontmatter
        parser = MarkdownParser()
        parsed = parser.parse_file(main_file)
        frontmatter = parsed.frontmatter or {}

        # Set plan_type to root
        frontmatter["plan_type"] = "root"

        # Merge sub_plans (preserve existing, add new)
        existing_subplans = frontmatter.get("sub_plans", [])
        existing_paths = {sp["path"] for sp in existing_subplans if isinstance(sp, dict) and "path" in sp}

        # Add only new sub-plans with hierarchy metadata
        new_subplans = []
        for ref in subplan_refs:
            if ref["path"] not in existing_paths:
                subplan_entry = {
                    "path": ref["path"],
                    "title": ref["title"],
                }
                # Add hierarchy metadata if present (for multi-level plans)
                if "level" in ref:
                    subplan_entry["level"] = ref["level"]
                if "parent_plan_id" in ref and ref["parent_plan_id"]:
                    subplan_entry["parent_plan_id"] = ref["parent_plan_id"]
                new_subplans.append(subplan_entry)

        # Combine and sort
        all_subplans = existing_subplans + new_subplans
        all_subplans.sort(key=lambda x: (x.get("path", ""), x.get("title", "")))

        frontmatter["sub_plans"] = all_subplans

        if dry_run:
            print(f"\nDry run - would add {len(new_subplans)} sub-plans to frontmatter")
            for ref in new_subplans:
                print(f"  - {ref['title']}")
            return True

        # Write updated file atomically
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                new_content = (
                    "---\n"
                    + yaml.dump(frontmatter, default_flow_style=False, sort_keys=False)
                    + "---"
                    + parts[2]
                )
            else:
                print(f"❌ Malformed frontmatter in {main_file.name}")
                return False
        else:
            # No frontmatter, add it
            new_content = (
                "---\n"
                + yaml.dump(frontmatter, default_flow_style=False, sort_keys=False)
                + "---\n\n"
                + content
            )

        # Atomic write (temp → rename)
        temp_path = main_file.with_suffix(".tmp")
        try:
            with open(temp_path, "w") as f:
                f.write(new_content)
            temp_path.rename(main_file)
        except Exception as e:
            if temp_path.exists():
                temp_path.unlink()
            raise e

        print(f"✓ Updated {main_file.name} frontmatter ({len(new_subplans)} new sub-plans)")
        return True

    except Exception as e:
        print(f"❌ Failed to update frontmatter: {e}")
        return False


def validate_plan(main_file: Path) -> tuple[bool, str]:
    """Validate plan file before decomposition.

    Args:
        main_file: Path to main plan file

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not main_file.exists():
        return False, f"Plan file not found: {main_file}"

    if not main_file.is_file():
        return False, f"Path is not a file: {main_file}"

    # Check if writable
    if not os.access(main_file, os.W_OK):
        return False, f"Plan file is not writable: {main_file}"

    # Try to parse frontmatter
    try:
        parser = MarkdownParser()
        parsed = parser.parse_file(main_file)
        if parsed.frontmatter is None:
            print("⚠️  Warning: Plan has no frontmatter (will be added)")
    except Exception as e:
        return False, f"Failed to parse plan: {e}"

    # Validate against fresh-context standard
    try:
        from validate_plan_standard import PlanValidator

        validator = PlanValidator(str(main_file), verbose=False)
        results = validator.validate()

        score = results['score']
        rating = results['rating']

        if score < 50:
            return False, (
                f"Plan quality too low (score: {score}/100 - {rating}). "
                f"Add background context, verification steps, and success criteria before decomposing."
            )
        elif score < 70:
            print(f"⚠️  Warning: Plan quality is below recommended threshold (score: {score}/100 - {rating})")
            print("   Consider improving before decomposition:")
            for error in results['errors'][:3]:
                print(f"   - {error}")
        else:
            print(f"✓ Plan quality check passed (score: {score}/100 - {rating})")
    except ImportError:
        print("⚠️  Could not import validate_plan_standard - skipping quality check")
    except Exception as e:
        print(f"⚠️  Plan quality check failed: {e}")

    return True, ""


def create_backup(main_file: Path) -> Path | None:
    """Create backup of main plan file.

    Args:
        main_file: Path to main plan file

    Returns:
        Path to backup file, or None on error
    """
    plan_dir = main_file.parent
    backups_dir = plan_dir / ".backups"
    backups_dir.mkdir(exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    backup_name = f"main-{timestamp}.md"
    backup_path = backups_dir / backup_name

    try:
        import shutil
        shutil.copy2(main_file, backup_path)
        print(f"✓ Created backup: {backup_path.relative_to(plan_dir)}")
        return backup_path
    except Exception as e:
        print(f"⚠️  Failed to create backup: {e}")
        return None


def decompose_plan(
    main_file: Path,
    dry_run: bool = False,
    force: bool = False,
    category_override: str | None = None,
    sync_notion: bool = False,
) -> dict:
    """Main decomposition workflow.

    Args:
        main_file: Path to main plan file
        dry_run: Preview without creating files
        force: Overwrite existing sub-plans
        category_override: Force all phases to this category

    Returns:
        Result dictionary with created_files, errors, etc.
    """
    main_file = Path(main_file).expanduser()
    plan_dir = main_file.parent
    plan_root = plan_dir.name if plan_dir.name != "plans" else "plan"

    print(f"\n{'='*60}")
    print(f"Plan Decomposition: {main_file.name}")
    print(f"{'='*60}\n")

    # Validate plan
    is_valid, error_msg = validate_plan(main_file)
    if not is_valid:
        print(f"❌ Validation failed: {error_msg}")
        return {"status": "error", "error": error_msg}

    # Create backup (unless dry run)
    if not dry_run:
        create_backup(main_file)

    # Parse plan content
    parser = MarkdownParser()
    parsed = parser.parse_file(main_file)
    content = parsed.raw_content

    # Detect phases
    print("Step 1: Detecting decomposable sections...")
    phases = detect_phases(content)

    if not phases:
        print("❌ No decomposable sections found")
        print("   Looking for '## Phase N:' or '## Phase N -' headers")
        return {
            "status": "error",
            "error": "No decomposable sections found",
        }

    print(f"✓ Found {len(phases)} phase(s):\n")

    # Display detected phases with hierarchy
    for phase in phases:
        category = category_override or determine_category(phase["title"], phase["content"])

        # Get hierarchical file path
        file_path, _, _ = determine_subplan_path(phase, category, plan_dir)
        relative_path = file_path.relative_to(plan_dir)

        # Count todos and subsections
        todo_count = len(re.findall(r"- \[[ x]\]", phase["content"]))
        subsection_count = len(re.findall(r"^###", phase["content"], re.MULTILINE))
        line_count = len(phase["content"].split("\n"))

        # Indent based on hierarchy level (H2=0, H3=2, H4=4 spaces)
        indent = "  " * (phase["level"] - 2)
        level_indicator = "##" * phase["level"]

        print(f"{indent}{level_indicator} {phase['title']}")
        print(f"{indent}   Path: {relative_path}")
        if phase.get("parent_id"):
            print(f"{indent}   Parent: {phase['parent_id']}")
        print(f"{indent}   Stats: {todo_count} todos, {subsection_count} subsections, ~{line_count} lines")
        print()

    if dry_run:
        print(f"{'='*60}")
        print(f"Dry run complete - would create {len(phases)} sub-plan(s)")
        print(f"{'='*60}\n")
        return {
            "status": "success",
            "dry_run": True,
            "phases_detected": len(phases),
        }

    # Create sub-plan files
    print("Step 2: Creating sub-plan files...")
    created_files = []
    subplan_refs = []

    for phase in phases:
        category = category_override or determine_category(phase["title"], phase["content"])

        metadata = create_subplan_file(
            phase=phase,
            plan_dir=plan_dir,
            plan_root=plan_root,
            category=category,
            force=force,
        )

        if metadata:
            created_files.append(metadata["path"])
            subplan_refs.append(metadata)

    if not created_files:
        print("❌ No sub-plans created")
        return {
            "status": "error",
            "error": "Failed to create any sub-plans",
        }

    print()

    # Update main.md frontmatter
    print("Step 3: Updating main.md frontmatter...")
    success = update_main_frontmatter(main_file, subplan_refs, dry_run=False)

    if not success:
        print("⚠️  Sub-plans created but frontmatter update failed")
        print("   You may need to manually add sub_plans to frontmatter")

    print(f"\n{'='*60}")
    print(f"✅ Decomposition complete!")
    print(f"{'='*60}\n")
    print(f"Created {len(created_files)} sub-plan(s):")
    for path in created_files:
        print(f"  - {path}")

    # Step 4: Sync to Notion (if requested)
    notion_result = None
    if sync_notion:
        print(f"\nStep 4: Syncing to Notion...")
        try:
            # Import sync function
            from sync_notion_plan import sync_decomposed_plan, load_config

            token = os.environ.get("NOTION_TOKEN")
            if not token:
                # Fallback: read from settings.json
                try:
                    import json
                    settings_path = Path.home() / ".claude" / "settings.json"
                    if settings_path.exists():
                        with open(settings_path) as f:
                            settings = json.load(f)
                            token = settings.get("env", {}).get("NOTION_TOKEN")
                except Exception:
                    pass  # Continue to warning below

            if not token:
                print("⚠️  NOTION_TOKEN not found in environment or settings.json")
                print("   Skipping Notion sync")
            else:
                config = load_config()
                notion_result = sync_decomposed_plan(
                    plan_dir=plan_dir,
                    subplan_metadata=subplan_refs,
                    token=token,
                    config=config,
                )
        except Exception as e:
            print(f"⚠️  Notion sync failed: {e}")
            print(f"   Sub-plans created successfully - you can sync later with /sync-notion")

    print(f"\nNext steps:")
    print(f"  - Review sub-plan files in {plan_dir}")
    print(f"  - Run /session-done to capture decomposition in handoff")
    if not sync_notion:
        print(f"  - (Optional) Run /sync-notion to sync to Notion")

    return {
        "status": "success",
        "created_files": created_files,
        "updated_frontmatter": success,
        "plan_dir": str(plan_dir),
        "notion_result": notion_result,
    }


def main():
    """CLI for plan decomposition."""
    parser = argparse.ArgumentParser(
        description="Decompose plan into hierarchical sub-plans"
    )
    parser.add_argument(
        "plan_file",
        help="Path to main plan markdown file",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview decomposition without creating files",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing sub-plan files",
    )
    parser.add_argument(
        "--category",
        choices=["implementation", "approaches", "verification"],
        help="Override category assignment for all phases",
    )
    parser.add_argument(
        "--sync",
        action="store_true",
        help="Sync to Notion after decomposition",
    )

    args = parser.parse_args()

    result = decompose_plan(
        main_file=args.plan_file,
        dry_run=args.dry_run,
        force=args.force,
        category_override=args.category,
        sync_notion=args.sync,
    )

    if result["status"] == "error":
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    import os  # Import here for validate_plan

    main()
