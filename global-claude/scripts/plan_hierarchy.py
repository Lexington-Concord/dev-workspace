#!/usr/bin/env python3
"""
Plan hierarchy manager.

Handles directory-based plan structure, frontmatter, and sub-plans.
"""

import re
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from markdown_parser import MarkdownNode, MarkdownParser

# Constants
HEADING_LEVEL_SECTION = 2
MIN_CLI_ARGS = 3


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

    def create_plan_directory(self, plan_name: str, workspace: str = "meta-work") -> Path:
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
                "created": datetime.now(UTC).isoformat(),
                "workspace": workspace,
                "status": "not_started",
                "sync_status": "not_synced",
                "sub_plans": [],
            }
            fm_text = yaml.dump(frontmatter, default_flow_style=False, sort_keys=False)
            title = plan_name.replace("-", " ").title()
            content = f"---\n{fm_text}---\n\n# Plan: {title}\n\n## Overview\n\nTODO: Add plan overview\n"
            main_file.write_text(content)

        return plan_dir

    def _determine_section_path(self, section_title: str) -> str | None:
        """Determine the sub-plan path for a section, or None to keep in main.md."""
        slug = re.sub(r"[^\w\s-]", "", section_title.lower())
        slug = re.sub(r"[-\s]+", "-", slug).strip("-")

        if "phase" in section_title.lower() or "implementation" in section_title.lower():
            return f"implementation/{slug}.md"
        if "verification" in section_title.lower() or "testing" in section_title.lower():
            return "verification.md"
        if "approach" in section_title.lower():
            return f"approaches/{slug}.md"
        return None

    def _create_section_sub_plan(
        self,
        plan_dir: Path,
        suggested_name: str,
        section_title: str,
        section_nodes: list[MarkdownNode],
        sub_plan_path: str,
    ) -> SubPlanRef:
        """Create a sub-plan file from a section and return its reference."""
        slug = re.sub(r"[^\w\s-]", "", section_title.lower())
        slug = re.sub(r"[-\s]+", "-", slug).strip("-")

        sub_file = plan_dir / sub_plan_path
        sub_file.parent.mkdir(parents=True, exist_ok=True)

        sub_frontmatter = {
            "plan_id": suggested_name,
            "plan_type": "sub_plan",
            "sub_plan_id": slug,
            "parent_path": "../main.md",
            "plan_root": suggested_name,
            "created": datetime.now(UTC).isoformat(),
            "status": "not_started",
        }

        sub_content = f"---\n{yaml.dump(sub_frontmatter, default_flow_style=False, sort_keys=False)}---\n\n"
        sub_content += f"# {section_title}\n\n"

        for node in section_nodes[1:]:
            sub_content += self._node_to_markdown(node)

        sub_file.write_text(sub_content)

        return SubPlanRef(path=sub_plan_path, title=section_title)

    def _is_main_section(self, section_title: str) -> bool:
        """Check if a section should stay in main.md (not become a sub-plan)."""
        slug = re.sub(r"[^\w\s-]", "", section_title.lower())
        return not any(kw in slug for kw in ("phase", "implementation", "verification", "approach"))

    def split_plan(self, single_file_path: Path | str, suggested_name: str) -> Path:
        """
        Split single-file plan into directory structure.

        Creates:
        - plan-name/main.md (overview + links)
        - plan-name/implementation/phase-N.md (per phase)
        - plan-name/verification.md (if exists)
        """
        source_file = Path(single_file_path)
        parser = MarkdownParser()
        parsed = parser.parse_file(source_file)

        plan_dir = self.create_plan_directory(suggested_name)
        sections = self._group_by_sections(parsed.ast)
        sub_plan_refs: list[SubPlanRef] = []

        # Create sub-plans for relevant sections
        for section_title, section_nodes in sections.items():
            sub_plan_path = self._determine_section_path(section_title)
            if sub_plan_path:
                ref = self._create_section_sub_plan(
                    plan_dir, suggested_name, section_title, section_nodes, sub_plan_path
                )
                sub_plan_refs.append(ref)

        # Update main.md frontmatter
        main_file = plan_dir / "main.md"
        self.update_frontmatter(
            main_file,
            {
                "sub_plans": [{"path": ref.path, "title": ref.title} for ref in sub_plan_refs],
                "original_filename": source_file.name,
                "renamed_on": datetime.now(UTC).isoformat(),
            },
        )

        # Build main.md content
        main_content = f"# Plan: {parsed.title}\n\n## Overview\n\n"

        for section_title, section_nodes in sections.items():
            if self._is_main_section(section_title):
                for node in section_nodes:
                    main_content += self._node_to_markdown(node)

        if sub_plan_refs:
            main_content += "\n## Sub-Plans\n\n"
            for ref in sub_plan_refs:
                main_content += f"- [{ref.title}]({ref.path})\n"

        # Preserve frontmatter when updating content
        with open(main_file) as f:
            existing = f.read()
        match = re.match(r"^(---\n.+?\n---\n)", existing, re.DOTALL)
        if match:
            main_file.write_text(match.group(1) + main_content)

        return plan_dir

    def _group_by_sections(self, ast: list) -> dict[str, list]:
        """Group AST nodes by H2 section headers."""
        sections: dict[str, list[MarkdownNode]] = {}
        current_section = "Introduction"
        current_nodes: list[MarkdownNode] = []

        for node in ast:
            if node.type == "heading" and node.level == HEADING_LEVEL_SECTION:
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

    def _node_to_markdown(self, node: MarkdownNode) -> str:
        """Convert AST node back to markdown."""

        if node.type == "heading":
            return f"{'#' * node.level} {node.content}\n\n"
        if node.type == "paragraph":
            return f"{node.content}\n\n"
        if node.type == "code":
            lang = node.metadata.get("language", "")
            return f"```{lang}\n{node.content}\n```\n\n"
        if node.type in ("unordered_list", "ordered_list", "checklist"):
            result = ""
            for child in node.children:
                if child.type == "checkbox":
                    checked = "x" if child.metadata.get("checked") else " "
                    result += f"- [{checked}] {child.content}\n"
                elif child.type == "list_item":
                    marker = "-" if node.type == "unordered_list" else "1."
                    result += f"{marker} {child.content}\n"
            return result + "\n"
        return ""


def main():
    """CLI for testing hierarchy manager."""
    if len(sys.argv) < MIN_CLI_ARGS:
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
