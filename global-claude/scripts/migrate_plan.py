#!/usr/bin/env python3
"""Migrate a plan from markdown to Notion."""

import argparse
import json
import os
import sys
from pathlib import Path

import requests

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from notion_sanitizer import sanitize_for_notion
from notion_sync import NotionSyncHelper


def migrate_plan_to_notion(
    plan_path: str,
    database_id: str,
    token: str,
    max_blocks: int | None = None,
) -> dict:
    """Migrate a plan to Notion.

    Args:
        plan_path: Path to markdown plan file
        database_id: Notion database ID
        token: Notion API token
        max_blocks: Maximum blocks to migrate (None = all)

    Returns:
        dict with page_id, url, blocks_added
    """
    helper = NotionSyncHelper()

    # Prepare migration data
    print(f"Preparing migration for {plan_path}...")
    migration_data = helper.prepare_migration(plan_path)

    print(f"  Suggested name: {migration_data['suggested_name']}")
    print(f"  Title: {migration_data['title']}")
    print(f"  Total blocks: {len(migration_data['blocks'])}")

    # Create page in database
    print("\nCreating Notion page...")
    headers = {
        "Authorization": f"Bearer {token}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json",
    }

    page_payload = {
        "parent": {"database_id": database_id},
        "properties": {
            "Name": {
                "title": [{"text": {"content": migration_data["title"][:100]}}]
            },
            "Status": {"select": {"name": "Planning"}},
            "Priority": {"select": {"name": "High"}},
            "Workspace": {"select": {"name": "meta-work"}},
            "Markdown Path": {
                "rich_text": [
                    {
                        "text": {
                            "content": f"~/.claude/plans/{migration_data['suggested_name']}/main.md"
                        }
                    }
                ]
            },
            "Phase": {"select": {"name": "Planning"}},
        },
    }

    response = requests.post(
        "https://api.notion.com/v1/pages",
        headers=headers,
        json=page_payload,
    )
    response.raise_for_status()
    page_data = response.json()
    page_id = page_data["id"]
    page_url = page_data["url"]

    print(f"  Created page: {page_url}")
    print(f"  Page ID: {page_id}")

    # Add blocks in batches (max 100 per request)
    blocks = migration_data["blocks"]
    if max_blocks:
        blocks = blocks[:max_blocks]

    # Sanitize blocks for Notion API (remove unsupported Unicode chars)
    blocks = sanitize_for_notion(blocks)

    batch_size = 100
    total_added = 0

    print(f"\nAdding {len(blocks)} blocks in batches of {batch_size}...")

    for i in range(0, len(blocks), batch_size):
        batch = blocks[i:i + batch_size]
        batch_num = (i // batch_size) + 1
        total_batches = (len(blocks) + batch_size - 1) // batch_size

        print(f"  Batch {batch_num}/{total_batches}: {len(batch)} blocks...", end=" ")

        response = requests.patch(
            f"https://api.notion.com/v1/blocks/{page_id}/children",
            headers=headers,
            json={"children": batch},
        )
        response.raise_for_status()
        total_added += len(batch)
        print("✓")

    print(f"\n✓ Migration complete!")
    print(f"  Page URL: {page_url}")
    print(f"  Blocks added: {total_added}")

    return {
        "page_id": page_id,
        "url": page_url,
        "blocks_added": total_added,
        "suggested_name": migration_data["suggested_name"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate plan to Notion")
    parser.add_argument("plan_path", help="Path to markdown plan file")
    parser.add_argument("database_id", help="Notion database ID")
    parser.add_argument(
        "--max-blocks",
        type=int,
        help="Maximum blocks to migrate (default: all)",
    )

    args = parser.parse_args()

    token = os.environ.get("NOTION_TOKEN")
    if not token:
        print("Error: NOTION_TOKEN environment variable not set")
        sys.exit(1)

    result = migrate_plan_to_notion(
        args.plan_path,
        args.database_id,
        token,
        args.max_blocks,
    )

    print("\nMigration result:")
    print(json.dumps(result, indent=2))
