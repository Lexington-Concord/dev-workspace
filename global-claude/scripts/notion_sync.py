#!/usr/bin/env python3
"""
Notion sync orchestration helper.

Prepares migration data and outputs instructions for Claude to execute.
This script does NOT call Notion MCP directly - that's done by Claude Code.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from markdown_parser import MarkdownParser
from notion_builder import NotionBlockBuilder
from plan_hierarchy import PlanHierarchy


class NotionSyncHelper:
    """Helper for Notion sync operations."""

    def __init__(self, plans_dir: Path | str = "~/.claude/plans") -> None:
        self.plans_dir = Path(plans_dir).expanduser()
        self.parser = MarkdownParser()
        self.builder = NotionBlockBuilder()
        self.hierarchy = PlanHierarchy(plans_dir)

    def prepare_migration(self, plan_file: Path | str) -> dict:
        """
        Prepare plan migration data.

        Returns JSON with:
        - suggested_name: Recommended plan name
        - title: Plan title
        - blocks: Notion blocks to create
        - frontmatter_updates: Updates needed after page created
        """
        plan_path = Path(plan_file)

        # Parse plan
        parsed = self.parser.parse_file(plan_path)
        suggested_name = self.parser.suggest_plan_name(parsed)

        # Build Notion blocks (limit to prevent overwhelming API)
        # Full sync will happen after migration
        blocks = self.builder.build_blocks(parsed.ast[:50])  # First 50 nodes

        return {
            "source_file": str(plan_path),
            "suggested_name": suggested_name,
            "title": parsed.title,
            "blocks": blocks,
            "frontmatter_updates": {
                "plan_id": suggested_name,
                "created": datetime.now(timezone.utc).isoformat(),
                "workspace": "meta-work",
                "status": "not_started",
                "sync_status": "pending",
            },
        }

    def list_plans_to_migrate(self) -> list[str]:
        """List all single-file plans (not already migrated)."""
        plans = []
        for file in self.plans_dir.glob("*.md"):
            # Skip if directory with same name exists (already migrated)
            dir_name = file.stem
            if not (self.plans_dir / dir_name).exists():
                plans.append(str(file))
        return plans

    def update_plan_frontmatter(
        self, plan_dir: Path | str, notion_page_id: str, database_row_id: str
    ) -> None:
        """Update plan frontmatter with Notion IDs after page created."""
        plan_path = Path(plan_dir) / "main.md"

        updates = {
            "notion_page_id": notion_page_id,
            "notion_database_row_id": database_row_id,
            "last_synced": datetime.now(timezone.utc).isoformat(),
            "sync_status": "synced",
        }

        self.hierarchy.update_frontmatter(plan_path, updates)

    def archive_original(self, source_file: Path | str) -> None:
        """Move original file to .archived/."""
        source = Path(source_file)
        archive_dir = self.plans_dir / ".archived"
        archive_dir.mkdir(exist_ok=True)

        dest = archive_dir / source.name
        source.rename(dest)


def main():
    """CLI for sync operations."""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  notion_sync.py list-plans")
        print("  notion_sync.py prepare-migration <plan-file.md>")
        print("  notion_sync.py update-frontmatter <plan-dir> <notion-page-id> <db-row-id>")
        print("  notion_sync.py archive <source-file.md>")
        sys.exit(1)

    command = sys.argv[1]
    helper = NotionSyncHelper()

    if command == "list-plans":
        plans = helper.list_plans_to_migrate()
        print(json.dumps(plans, indent=2))

    elif command == "prepare-migration":
        if len(sys.argv) < 3:
            print("Error: Missing plan file")
            sys.exit(1)

        plan_file = sys.argv[2]
        data = helper.prepare_migration(plan_file)
        print(json.dumps(data, indent=2))

    elif command == "update-frontmatter":
        if len(sys.argv) < 5:
            print("Error: Missing arguments")
            sys.exit(1)

        plan_dir = sys.argv[2]
        notion_page_id = sys.argv[3]
        db_row_id = sys.argv[4]
        helper.update_plan_frontmatter(plan_dir, notion_page_id, db_row_id)
        print(f"Updated frontmatter for {plan_dir}")

    elif command == "archive":
        if len(sys.argv) < 3:
            print("Error: Missing source file")
            sys.exit(1)

        source_file = sys.argv[2]
        helper.archive_original(source_file)
        print(f"Archived {source_file}")

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
