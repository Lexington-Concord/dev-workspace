#!/usr/bin/env python3
"""Update markdown plan frontmatter with Notion page IDs."""

import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml


def calculate_checksum(content: str) -> str:
    """Calculate MD5 checksum of content."""
    return hashlib.md5(content.encode()).hexdigest()


def update_plan_frontmatter():
    """Update all migrated plans with their Notion page IDs."""
    # Map of plan files to their Notion page IDs (from migration)
    plan_mappings = {
        "snuggly-squishing-waffle.md": "2ec59b27-0a42-810c-90b5-f443a4a5ab01",
        "dapper-sprouting-crescent.md": "2ec59b27-0a42-81d3-b866-f3271b4c3e99",
        "ancient-scribbling-snail.md": "2ec59b27-0a42-8132-ab00-ef1083b5c323",
        "ticklish-pondering-hopper.md": "2ec59b27-0a42-816c-9caf-dc577cc96027",
        "snappy-riding-falcon.md": "2ec59b27-0a42-81a6-9f13-df10869269f7",
        "memoized-purring-koala.md": "2ec59b27-0a42-81cf-816d-f1fd36ee70ba",
        "pure-dazzling-journal.md": "2ec59b27-0a42-81ad-bbe5-fcadfe334a46",
        "fizzy-frolicking-conway.md": "2ec59b27-0a42-8119-b24f-e955acc2baeb",
    }

    database_id = "2ec59b27-0a42-81cf-86d7-d6f59b1d9c75"
    plans_dir = Path("~/.claude/plans").expanduser()

    for plan_file, page_id in plan_mappings.items():
        plan_path = plans_dir / plan_file
        if not plan_path.exists():
            print(f"❌ {plan_file}: File not found")
            continue

        # Read plan
        with open(plan_path) as f:
            content = f.read()

        # Calculate checksum (excluding frontmatter)
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                body = parts[2]
            else:
                body = content
        else:
            body = content

        checksum = calculate_checksum(body.strip())

        # Create frontmatter
        frontmatter = {
            "notion_page_id": page_id,
            "notion_database_id": database_id,
            "last_synced": datetime.now(timezone.utc).isoformat(),
            "sync_status": "synced",
            "checksum": checksum,
        }

        # Update file
        if content.startswith("---"):
            # Has frontmatter, replace it
            parts = content.split("---", 2)
            if len(parts) >= 3:
                new_content = (
                    "---\n"
                    + yaml.dump(frontmatter, default_flow_style=False)
                    + "---"
                    + parts[2]
                )
            else:
                new_content = content
        else:
            # No frontmatter, add it
            new_content = (
                "---\n"
                + yaml.dump(frontmatter, default_flow_style=False)
                + "---\n\n"
                + content
            )

        with open(plan_path, "w") as f:
            f.write(new_content)

        print(f"✓ {plan_file}: Updated frontmatter")

    print(f"\n✓ Updated {len(plan_mappings)} plans")


if __name__ == "__main__":
    update_plan_frontmatter()
