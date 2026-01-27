#!/usr/bin/env python3
"""
Plan decomposition script.

Auto-decompose plan files with "## Phase N" sections into hierarchical sub-plans.

Creates sub-plan files, updates frontmatter, and optionally syncs to Notion.
"""

import argparse
import json
import os
import re
import shutil
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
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

# Header level constants
HEADER_LEVEL_H2 = 2
HEADER_LEVEL_H3 = 3
HEADER_LEVEL_H4 = 4

# Plan quality score thresholds
MIN_PLAN_QUALITY_SCORE = 50
RECOMMENDED_PLAN_QUALITY_SCORE = 70

# Frontmatter parsing constants
MIN_FRONTMATTER_PARTS = 3


def _build_phase_id(phase_num: int, subletter: str | None, subnum: str | None) -> str:
    """Build unique phase identifier from components."""
    parts = [f"phase-{phase_num}"]
    if subletter:
        parts.append(subletter)
    if subnum:
        parts.append(subnum.lstrip("-"))
    return "-".join(parts)


def _build_phase_title(phase_num: int, subletter: str | None, subnum: str | None, desc: str) -> str:
    """Build full phase title from components."""
    title = f"Phase {phase_num}"
    if subletter:
        title += subletter
    if subnum:
        title += subnum
    return f"{title}: {desc}"


def _get_parent_phase_id(level: int, phase_num: int, subletter: str | None) -> str | None:
    """Determine parent phase ID based on hierarchy level."""
    if level == HEADER_LEVEL_H3:
        return f"phase-{phase_num}"
    if level == HEADER_LEVEL_H4 and subletter:
        return f"phase-{phase_num}{subletter}"
    return None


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
    phase_pattern = (
        r"^(?P<level>#{2,4}) Phase (?P<number>\d+)"
        r"(?P<subletter>[a-z])?(?P<subnum>-[ivx]+)?[:\-]\s*(?P<desc>.+)$"
    )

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

            # Build identifiers using helpers
            phase_id = _build_phase_id(phase_num, subletter, subnum)
            full_title = _build_phase_title(phase_num, subletter, subnum, phase_desc)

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
            parent_id = _get_parent_phase_id(level, phase_num, subletter)

            phases.append(
                {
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
                }
            )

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
    if scores["approaches"] > 0:
        return "approaches"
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

    if level == HEADER_LEVEL_H2:
        # H2: {category}/phase-N.md
        category_dir = plan_dir / category
        file_path = category_dir / filename
        parent_path_relative = "../../main.md"

    elif level == HEADER_LEVEL_H3:
        # H3: {category}/phase-N/phase-Na.md
        # Parent directory is phase-{number}
        parent_dir_name = f"phase-{phase['number']}"
        category_dir = plan_dir / category / parent_dir_name
        file_path = category_dir / filename
        parent_path_relative = "../../../main.md"

    elif level == HEADER_LEVEL_H4:
        # H4: {category}/phase-N/phase-Na/phase-Na-i.md
        # Parent directory is phase-{number}{subletter}
        parent_number = phase["number"]
        parent_subletter = phase.get("subletter", "")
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


@dataclass
class SubplanConfig:
    """Configuration for creating a sub-plan's frontmatter."""

    plan_root: str
    sub_plan_id: str
    category: str
    parent_path: str = "../../main.md"
    level: int = 2
    parent_plan_id: str | None = None


def create_subplan_frontmatter(config: SubplanConfig) -> dict:
    """Generate frontmatter for sub-plan file.

    Args:
        config: SubplanConfig with plan_root, sub_plan_id, category,
                parent_path, level, and optional parent_plan_id

    Returns:
        Frontmatter dictionary
    """
    frontmatter = {
        "plan_root": config.plan_root,
        "plan_type": "sub_plan",
        "sub_plan_id": config.sub_plan_id,
        "sub_plan_category": config.category,
        "parent_path": config.parent_path,
        "level": config.level,
        "status": "not_started",
        "created": datetime.now(UTC).isoformat(),
        # Notion fields (populated on first sync)
        "notion_page_id": None,
        "notion_database_id": None,
        "checksum": None,
        "last_synced": None,
        "sync_status": "not_synced",
    }

    # Add parent_plan_id for hierarchical relationships (H3, H4)
    if config.parent_plan_id:
        frontmatter["parent_plan_id"] = config.parent_plan_id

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
        print("   Use --force to overwrite")
        return None

    # Create category directory (and parent directories) if needed
    category_dir.mkdir(parents=True, exist_ok=True)

    # Generate frontmatter with hierarchy metadata
    config = SubplanConfig(
        plan_root=plan_root,
        sub_plan_id=sub_plan_id,
        category=category,
        parent_path=parent_path_relative,
        level=phase["level"],
        parent_plan_id=phase.get("parent_id"),
    )
    frontmatter = create_subplan_frontmatter(config)

    # Construct file content with fresh-context template
    frontmatter_yaml = yaml.dump(frontmatter, default_flow_style=False, sort_keys=False)

    # Check what sections are missing
    background_pattern = r"^#+\s*(Background|Context|Problem|Overview)"
    has_background = bool(re.search(background_pattern, phase["content"], re.MULTILINE | re.IGNORECASE))
    verification_pattern = r"^#+\s*(Verification|Testing|Test|Validation)"
    has_verification = bool(re.search(verification_pattern, phase["content"], re.MULTILINE | re.IGNORECASE))
    success_criteria_pattern = r"^#+\s*Success\s+Criteria"
    has_success_criteria = bool(re.search(success_criteria_pattern, phase["content"], re.MULTILINE | re.IGNORECASE))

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

# {phase["title"]}
{background_template}
{phase["content"]}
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


def _build_subplan_entry(ref: dict) -> dict:
    """Build a subplan entry dict from reference metadata."""
    entry = {
        "path": ref["path"],
        "title": ref["title"],
    }
    if "level" in ref:
        entry["level"] = ref["level"]
    if ref.get("parent_plan_id"):
        entry["parent_plan_id"] = ref["parent_plan_id"]
    return entry


def _merge_subplans(existing: list[dict], refs: list[dict]) -> tuple[list[dict], list[dict]]:
    """Merge new subplan refs with existing, returning (all_subplans, new_only)."""
    existing_paths = {sp["path"] for sp in existing if isinstance(sp, dict) and "path" in sp}
    new_subplans = [_build_subplan_entry(ref) for ref in refs if ref["path"] not in existing_paths]
    all_subplans = existing + new_subplans
    all_subplans.sort(key=lambda x: (x.get("path", ""), x.get("title", "")))
    return all_subplans, new_subplans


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
        all_subplans, new_subplans = _merge_subplans(existing_subplans, subplan_refs)

        frontmatter["sub_plans"] = all_subplans

        if dry_run:
            print(f"\nDry run - would add {len(new_subplans)} sub-plans to frontmatter")
            for ref in new_subplans:
                print(f"  - {ref['title']}")
            return True

        # Write updated file atomically
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= MIN_FRONTMATTER_PARTS:
                new_content = (
                    "---\n" + yaml.dump(frontmatter, default_flow_style=False, sort_keys=False) + "---" + parts[2]
                )
            else:
                print(f"❌ Malformed frontmatter in {main_file.name}")
                return False
        else:
            # No frontmatter, add it
            new_content = (
                "---\n" + yaml.dump(frontmatter, default_flow_style=False, sort_keys=False) + "---\n\n" + content
            )

        # Atomic write (temp → rename)
        temp_path = main_file.with_suffix(".tmp")
        try:
            with open(temp_path, "w") as f:
                f.write(new_content)
            temp_path.rename(main_file)
        except Exception:
            if temp_path.exists():
                temp_path.unlink()
            raise
        else:
            print(f"✓ Updated {main_file.name} frontmatter ({len(new_subplans)} new sub-plans)")
            return True

    except Exception as e:
        print(f"❌ Failed to update frontmatter: {e}")
        return False


def _check_plan_quality(main_file: Path) -> tuple[bool, str]:
    """Check plan quality against fresh-context standard.

    Args:
        main_file: Path to plan file

    Returns:
        Tuple of (passes_minimum, error_message)
    """
    try:
        from validate_plan_standard import PlanValidator  # noqa: PLC0415

        validator = PlanValidator(str(main_file), verbose=False)
        results = validator.validate()
        score = results["score"]
        rating = results["rating"]

        if score < MIN_PLAN_QUALITY_SCORE:
            return False, (
                f"Plan quality too low (score: {score}/100 - {rating}). "
                f"Add background context, verification steps, and success criteria before decomposing."
            )
        if score < RECOMMENDED_PLAN_QUALITY_SCORE:
            print(f"⚠️  Warning: Plan quality is below recommended threshold (score: {score}/100 - {rating})")
            print("   Consider improving before decomposition:")
            for error in results["errors"][:3]:
                print(f"   - {error}")
        else:
            print(f"✓ Plan quality check passed (score: {score}/100 - {rating})")
    except ImportError:
        print("⚠️  Could not import validate_plan_standard - skipping quality check")
    except Exception as e:
        print(f"⚠️  Plan quality check failed: {e}")

    return True, ""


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
    except Exception as e:
        return False, f"Failed to parse plan: {e}"
    else:
        if parsed.frontmatter is None:
            print("⚠️  Warning: Plan has no frontmatter (will be added)")

    # Validate against fresh-context standard
    return _check_plan_quality(main_file)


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

    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    backup_name = f"main-{timestamp}.md"
    backup_path = backups_dir / backup_name

    try:
        shutil.copy2(main_file, backup_path)
    except Exception as e:
        print(f"⚠️  Failed to create backup: {e}")
        return None
    else:
        print(f"✓ Created backup: {backup_path.relative_to(plan_dir)}")
        return backup_path


def _display_phases(phases: list[dict], category_override: str | None, plan_dir: Path) -> None:
    """Display detected phases with hierarchy information."""
    for phase in phases:
        category = category_override or determine_category(phase["title"], phase["content"])
        file_path, _, _ = determine_subplan_path(phase, category, plan_dir)
        relative_path = file_path.relative_to(plan_dir)

        todo_count = len(re.findall(r"- \[[ x]\]", phase["content"]))
        subsection_count = len(re.findall(r"^###", phase["content"], re.MULTILINE))
        line_count = len(phase["content"].split("\n"))

        indent = "  " * (phase["level"] - 2)
        level_indicator = "##" * phase["level"]

        print(f"{indent}{level_indicator} {phase['title']}")
        print(f"{indent}   Path: {relative_path}")
        if phase.get("parent_id"):
            print(f"{indent}   Parent: {phase['parent_id']}")
        print(f"{indent}   Stats: {todo_count} todos, {subsection_count} subsections, ~{line_count} lines")
        print()


def _create_subplan_files(
    phases: list[dict],
    plan_dir: Path,
    plan_root: str,
    category_override: str | None,
    force: bool,
) -> tuple[list[str], list[dict]]:
    """Create subplan files for all phases.

    Returns:
        Tuple of (created_file_paths, subplan_refs)
    """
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

    return created_files, subplan_refs


def _sync_to_notion_if_requested(
    sync_notion: bool,
    plan_dir: Path,
    subplan_refs: list[dict],
) -> dict | None:
    """Sync to Notion if requested, returning result or None."""
    if not sync_notion:
        return None

    print("\nStep 4: Syncing to Notion...")
    try:
        from sync_notion_plan import (  # noqa: PLC0415
            load_config,
            sync_decomposed_plan,
        )

        token = os.environ.get("NOTION_TOKEN")
        if not token:
            try:
                settings_path = Path.home() / ".claude" / "settings.json"
                if settings_path.exists():
                    with open(settings_path) as f:
                        settings = json.load(f)
                        token = settings.get("env", {}).get("NOTION_TOKEN")
            except Exception as e:
                print(f"⚠️  Could not read settings.json: {e}")

        if not token:
            print("⚠️  NOTION_TOKEN not found in environment or settings.json")
            print("   Skipping Notion sync")
            return None

        config = load_config()
        return sync_decomposed_plan(
            plan_dir=plan_dir,
            subplan_metadata=subplan_refs,
            token=token,
            config=config,
        )
    except Exception as e:
        print(f"⚠️  Notion sync failed: {e}")
        print("   Sub-plans created successfully - you can sync later with /sync-notion")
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

    print(f"\n{'=' * 60}")
    print(f"Plan Decomposition: {main_file.name}")
    print(f"{'=' * 60}\n")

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
    _display_phases(phases, category_override, plan_dir)

    if dry_run:
        print(f"{'=' * 60}")
        print(f"Dry run complete - would create {len(phases)} sub-plan(s)")
        print(f"{'=' * 60}\n")
        return {
            "status": "success",
            "dry_run": True,
            "phases_detected": len(phases),
        }

    # Create sub-plan files
    print("Step 2: Creating sub-plan files...")
    created_files, subplan_refs = _create_subplan_files(phases, plan_dir, plan_root, category_override, force)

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

    print(f"\n{'=' * 60}")
    print("✅ Decomposition complete!")
    print(f"{'=' * 60}\n")
    print(f"Created {len(created_files)} sub-plan(s):")
    for path in created_files:
        print(f"  - {path}")

    # Step 4: Sync to Notion (if requested)
    notion_result = _sync_to_notion_if_requested(sync_notion, plan_dir, subplan_refs)

    print("\nNext steps:")
    print(f"  - Review sub-plan files in {plan_dir}")
    print("  - Run /session-done to capture decomposition in handoff")
    if not sync_notion:
        print("  - (Optional) Run /sync-notion to sync to Notion")

    return {
        "status": "success",
        "created_files": created_files,
        "updated_frontmatter": success,
        "plan_dir": str(plan_dir),
        "notion_result": notion_result,
    }


def main():
    """CLI for plan decomposition."""
    parser = argparse.ArgumentParser(description="Decompose plan into hierarchical sub-plans")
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
    main()
