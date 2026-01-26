#!/usr/bin/env python3
"""
Plan hierarchy manager.

Handles directory-based plan structure, frontmatter, and sub-plans.
"""

import re
import yaml
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class SubPlanRef:
    """Reference to a sub-plan."""

    path: str
    title: str
    notion_page_id: str | None = None


@dataclass
class PlanMetadata:
    """Plan metadata from frontmatter."""

    plan_id: str
    plan_type: str  # "root" or "sub_plan"
    notion_page_id: str | None = None
    notion_database_row_id: str | None = None
    sync_status: str = "not_synced"
    last_synced: str | None = None
    sub_plans: list[SubPlanRef] | None = None
    parent_path: str | None = None
    created: str | None = None
    workspace: str = "meta-work"
    status: str = "not_started"


class PlanHierarchy:
    """Manage plan directory structure and frontmatter."""

    def __init__(self, plans_dir: Path | str = "~/.claude/plans") -> None:
        self.plans_dir = Path(plans_dir).expanduser()
        self.plans_dir.mkdir(parents=True, exist_ok=True)

    def read_frontmatter(self, file_path: Path | str) -> dict[str, Any]:
        """Read YAML frontmatter from file."""
        path = Path(file_path)
        if not path.exists():
            return {}

        with open(path) as f:
            content = f.read()

        match = re.match(r"^---\n(.+?)\n---\n", content, re.DOTALL)
        if not match:
            return {}

        try:
            return yaml.safe_load(match.group(1)) or {}
        except yaml.YAMLError:
            return {}

    def update_frontmatter(self, file_path: Path | str, updates: dict[str, Any]) -> None:
        """Update frontmatter in file."""
        path = Path(file_path)

        with open(path) as f:
            content = f.read()

        # Extract existing frontmatter and body
        match = re.match(r"^---\n(.+?)\n---\n(.+)", content, re.DOTALL)
        if match:
            existing_fm = yaml.safe_load(match.group(1)) or {}
            body = match.group(2)
        else:
            existing_fm = {}
            body = content

        # Merge updates
        existing_fm.update(updates)

        # Write back
        new_content = f"---\n{yaml.dump(existing_fm, default_flow_style=False, sort_keys=False)}---\n{body}"
        with open(path, "w") as f:
            f.write(new_content)

    def create_plan_directory(
        self, plan_name: str, workspace: str = "meta-work"
    ) -> Path:
        """Create directory structure for a new plan."""
        plan_dir = self.plans_dir / plan_name
        plan_dir.mkdir(parents=True, exist_ok=True)

        # Create subdirectories
        (plan_dir / "approaches").mkdir(exist_ok=True)
        (plan_dir / "implementation").mkdir(exist_ok=True)

        # Create main.md with frontmatter template
        main_file = plan_dir / "main.md"
        if not main_file.exists():
            frontmatter = {
                "plan_id": plan_name,
                "plan_type": "root",
                "created": datetime.now(timezone.utc).isoformat(),
                "workspace": workspace,
                "status": "not_started",
                "sync_status": "not_synced",
                "sub_plans": [],
            }
            content = f"---\n{yaml.dump(frontmatter, default_flow_style=False, sort_keys=False)}---\n\n# Plan: {plan_name.replace('-', ' ').title()}\n\n## Overview\n\nTODO: Add plan overview\n"
            main_file.write_text(content)

        return plan_dir

    def split_plan(
        self, single_file_path: Path | str, suggested_name: str
    ) -> Path:
        """
        Split single-file plan into directory structure.

        Creates:
        - plan-name/main.md (overview + links)
        - plan-name/implementation/phase-N.md (per phase)
        - plan-name/verification.md (if exists)
        """
        from markdown_parser import MarkdownParser

        source_file = Path(single_file_path)
        parser = MarkdownParser()
        parsed = parser.parse_file(source_file)

        # Create plan directory
        plan_dir = self.create_plan_directory(suggested_name)

        # Group AST nodes by H2 sections
        sections = self._group_by_sections(parsed.ast)

        # Determine which sections become sub-plans
        sub_plan_refs: list[SubPlanRef] = []

        for section_title, section_nodes in sections.items():
            # Convert section title to filename
            slug = re.sub(r"[^\w\s-]", "", section_title.lower())
            slug = re.sub(r"[-\s]+", "-", slug).strip("-")

            # Determine category and path
            if "phase" in section_title.lower() or "implementation" in section_title.lower():
                category = "implementation"
                sub_plan_path = f"{category}/{slug}.md"
            elif "verification" in section_title.lower() or "testing" in section_title.lower():
                sub_plan_path = "verification.md"
            elif "approach" in section_title.lower():
                category = "approaches"
                sub_plan_path = f"{category}/{slug}.md"
            else:
                # Keep in main.md
                continue

            # Create sub-plan file
            sub_file = plan_dir / sub_plan_path
            sub_file.parent.mkdir(parents=True, exist_ok=True)

            # Build sub-plan content
            sub_frontmatter = {
                "plan_id": suggested_name,
                "plan_type": "sub_plan",
                "sub_plan_id": slug,
                "parent_path": "../main.md" if "/" in sub_plan_path else "../main.md",
                "plan_root": suggested_name,
                "created": datetime.now(timezone.utc).isoformat(),
                "status": "not_started",
            }

            sub_content = f"---\n{yaml.dump(sub_frontmatter, default_flow_style=False, sort_keys=False)}---\n\n"
            sub_content += f"# {section_title}\n\n"

            # Add section content (skip first heading since we added it)
            for node in section_nodes[1:]:
                sub_content += self._node_to_markdown(node)

            sub_file.write_text(sub_content)

            # Track sub-plan reference
            sub_plan_refs.append(SubPlanRef(path=sub_plan_path, title=section_title))

        # Update main.md with sub-plan references
        main_file = plan_dir / "main.md"
        self.update_frontmatter(
            main_file,
            {
                "sub_plans": [{"path": ref.path, "title": ref.title} for ref in sub_plan_refs],
                "original_filename": source_file.name,
                "renamed_on": datetime.now(timezone.utc).isoformat(),
            },
        )

        # Update main.md content with overview + links
        main_content = f"# Plan: {parsed.title}\n\n## Overview\n\n"

        # Add sections that stay in main (e.g., Current State, Requirements)
        for section_title, section_nodes in sections.items():
            slug = re.sub(r"[^\w\s-]", "", section_title.lower())
            if (
                "phase" not in slug
                and "implementation" not in slug
                and "verification" not in slug
                and "approach" not in slug
            ):
                for node in section_nodes:
                    main_content += self._node_to_markdown(node)

        # Add links to sub-plans
        if sub_plan_refs:
            main_content += "\n## Sub-Plans\n\n"
            for ref in sub_plan_refs:
                main_content += f"- [{ref.title}]({ref.path})\n"

        # Update main.md content (preserve frontmatter)
        with open(main_file) as f:
            existing = f.read()
        match = re.match(r"^(---\n.+?\n---\n)", existing, re.DOTALL)
        if match:
            frontmatter_block = match.group(1)
            main_file.write_text(frontmatter_block + main_content)

        return plan_dir

    def _group_by_sections(self, ast: list) -> dict[str, list]:
        """Group AST nodes by H2 section headers."""
        from markdown_parser import MarkdownNode

        sections: dict[str, list[MarkdownNode]] = {}
        current_section = "Introduction"
        current_nodes: list[MarkdownNode] = []

        for node in ast:
            if node.type == "heading" and node.level == 2:
                # Save previous section
                if current_nodes:
                    sections[current_section] = current_nodes
                # Start new section
                current_section = node.content
                current_nodes = [node]
            else:
                current_nodes.append(node)

        # Save last section
        if current_nodes:
            sections[current_section] = current_nodes

        return sections

    def _node_to_markdown(self, node) -> str:
        """Convert AST node back to markdown."""
        from markdown_parser import MarkdownNode

        if node.type == "heading":
            return f"{'#' * node.level} {node.content}\n\n"
        elif node.type == "paragraph":
            return f"{node.content}\n\n"
        elif node.type == "code":
            lang = node.metadata.get("language", "")
            return f"```{lang}\n{node.content}\n```\n\n"
        elif node.type in ("unordered_list", "ordered_list", "checklist"):
            result = ""
            for child in node.children:
                if child.type == "checkbox":
                    checked = "x" if child.metadata.get("checked") else " "
                    result += f"- [{checked}] {child.content}\n"
                elif child.type == "list_item":
                    marker = "-" if node.type == "unordered_list" else "1."
                    result += f"{marker} {child.content}\n"
            return result + "\n"
        else:
            return ""


def main():
    """CLI for testing hierarchy manager."""
    import sys

    if len(sys.argv) < 3:
        print("Usage: plan_hierarchy.py split <plan-file.md> <new-name>")
        sys.exit(1)

    command = sys.argv[1]
    hierarchy = PlanHierarchy()

    if command == "split":
        source_file = sys.argv[2]
        suggested_name = sys.argv[3]

        print(f"Splitting {source_file} into {suggested_name}/")
        plan_dir = hierarchy.split_plan(source_file, suggested_name)
        print(f"Created plan directory: {plan_dir}")

        # List created files
        print("\nCreated files:")
        for file in sorted(plan_dir.rglob("*.md")):
            print(f"  {file.relative_to(plan_dir.parent)}")


if __name__ == "__main__":
    main()
