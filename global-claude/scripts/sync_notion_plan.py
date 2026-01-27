#!/usr/bin/env python3
"""Sync plans between markdown and Notion."""

import argparse
import hashlib
import json
import os
import re
import sys
import time
import traceback
from datetime import UTC, datetime
from pathlib import Path

import requests
import yaml

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from markdown_parser import MarkdownParser
from notion_builder import NotionBlockBuilder
from notion_sanitizer import sanitize_for_notion

# Request timeout in seconds
REQUEST_TIMEOUT = 30

# Notion API rate limit: 3 requests per second
RATE_LIMIT_DELAY = 1.0 / 3.0  # ~0.333 seconds between requests

# HTTP status codes
HTTP_OK = 200

# Magic number constants
FRONTMATTER_PARTS = 3
PHASE_COMPLETION_THRESHOLD = 100
OPERATIONS_THRESHOLD = 100
UPDATE_PROGRESS_INTERVAL = 10
DELETE_PROGRESS_INTERVAL = 50
MAX_PLAN_NAME_LENGTH = 50


def load_config() -> dict:
    """Load Notion configuration."""
    config_path = Path(__file__).parent / "notion_config.json"
    with open(config_path) as f:
        return json.load(f)


def calculate_checksum(content: str) -> str:
    """Calculate MD5 checksum of content.

    Note: MD5 is used for content hashing and change detection only,
    not for security or cryptographic purposes.
    """
    return hashlib.md5(content.encode(), usedforsecurity=False).hexdigest()


def get_notion_headers(token: str) -> dict:
    """Get Notion API headers."""
    return {
        "Authorization": f"Bearer {token}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json",
    }


def find_plan_file(plan_name: str, plans_dir: Path) -> Path | None:
    """Find plan file by name (with or without .md extension)."""
    # Try exact match
    if (plans_dir / f"{plan_name}.md").exists():
        return plans_dir / f"{plan_name}.md"

    # Try without extension
    if (plans_dir / plan_name).exists():
        return plans_dir / plan_name

    # Try directory with main.md
    if (plans_dir / plan_name / "main.md").exists():
        return plans_dir / plan_name / "main.md"

    return None


def discover_sub_plans(plan_dir: Path) -> list[Path]:
    """Discover all sub-plan files in a plan directory.

    Returns all .md files recursively, excluding main.md.

    Args:
        plan_dir: Path to plan directory

    Returns:
        Sorted list of sub-plan file paths
    """
    if not plan_dir.is_dir():
        return []

    # Find all .md files recursively
    all_md_files = list(plan_dir.rglob("*.md"))

    # Filter out main.md
    sub_plans = [f for f in all_md_files if f.name != "main.md"]

    # Sort for consistent ordering
    return sorted(sub_plans)


def is_plan_directory(plan_path: Path, plans_dir: Path) -> bool:
    """Check if plan name refers to a directory-based plan.

    Args:
        plan_path: Path to potential plan directory
        plans_dir: Base plans directory

    Returns:
        True if directory exists and contains main.md
    """
    potential_dir = plans_dir / plan_path
    return potential_dir.is_dir() and (potential_dir / "main.md").exists()


def fetch_notion_page(page_id: str, token: str) -> dict[str, object]:
    """Fetch Notion page metadata and blocks.

    Args:
        page_id: Notion page ID
        token: Notion API token

    Returns:
        Dictionary with page metadata and blocks list
    """
    headers = get_notion_headers(token)
    base_url = "https://api.notion.com/v1"

    # Get page metadata
    page_response = requests.get(f"{base_url}/pages/{page_id}", headers=headers, timeout=REQUEST_TIMEOUT)
    page_response.raise_for_status()
    page_data = page_response.json()

    # Get page blocks
    blocks: list[dict[str, object]] = []
    has_more = True
    start_cursor = None

    while has_more:
        params: dict[str, object] = {"page_size": 100}
        if start_cursor:
            params["start_cursor"] = start_cursor

        blocks_response = requests.get(
            f"{base_url}/blocks/{page_id}/children",
            headers=headers,
            params=params,
            timeout=REQUEST_TIMEOUT,
        )
        blocks_response.raise_for_status()
        blocks_data = blocks_response.json()

        blocks.extend(blocks_data.get("results", []))
        has_more = blocks_data.get("has_more", False)
        start_cursor = blocks_data.get("next_cursor")

    return {
        "page": page_data,
        "blocks": blocks,
        "last_edited_time": page_data.get("last_edited_time"),
    }


def parse_notion_blocks(blocks: list[dict[str, object]]) -> str:
    """Convert Notion blocks to markdown text.

    Args:
        blocks: List of Notion block objects

    Returns:
        Markdown formatted text
    """
    markdown_lines: list[str] = []

    for block in blocks:
        block_type = block.get("type")

        if block_type in ("heading_1", "heading_2", "heading_3"):
            level = int(block_type.split("_")[1])
            heading_data = block.get(block_type, {})
            text = _extract_rich_text(heading_data.get("rich_text", []))
            markdown_lines.append(f"{'#' * level} {text}")
            markdown_lines.append("")

        elif block_type == "paragraph":
            para_data = block.get("paragraph", {})
            text = _extract_rich_text(para_data.get("rich_text", []))
            if text:
                markdown_lines.append(text)
                markdown_lines.append("")

        elif block_type == "code":
            code_data = block.get("code", {})
            text = _extract_rich_text(code_data.get("rich_text", []))
            language = code_data.get("language", "")
            markdown_lines.append(f"```{language}")
            markdown_lines.append(text)
            markdown_lines.append("```")
            markdown_lines.append("")

        elif block_type == "to_do":
            todo_data = block.get("to_do", {})
            text = _extract_rich_text(todo_data.get("rich_text", []))
            checked = todo_data.get("checked", False)
            checkbox = "[x]" if checked else "[ ]"
            markdown_lines.append(f"- {checkbox} {text}")

        elif block_type == "bulleted_list_item":
            item_data = block.get("bulleted_list_item", {})
            text = _extract_rich_text(item_data.get("rich_text", []))
            markdown_lines.append(f"- {text}")

        elif block_type == "numbered_list_item":
            item_data = block.get("numbered_list_item", {})
            text = _extract_rich_text(item_data.get("rich_text", []))
            markdown_lines.append(f"1. {text}")

    # Clean up extra blank lines
    result = "\n".join(markdown_lines)
    # Replace 3+ newlines with 2 newlines
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result.strip()


def _extract_rich_text(rich_text: list[dict[str, object]]) -> str:
    """Extract plain text from Notion rich_text array.

    Args:
        rich_text: Notion rich_text array

    Returns:
        Plain text string
    """
    parts: list[str] = []
    for item in rich_text:
        text_data = item.get("text", {})
        if isinstance(text_data, dict):
            content = text_data.get("content", "")
            if isinstance(content, str):
                parts.append(content)
    return "".join(parts)


def _extract_page_title(page_data: dict[str, object]) -> str:
    """Extract page title from Notion page data.

    Args:
        page_data: Notion page object

    Returns:
        Page title string
    """
    properties = page_data.get("properties", {})

    # Try "Name" property first (database pages)
    name_prop = properties.get("Name", {})
    if isinstance(name_prop, dict):
        title_array = name_prop.get("title", [])
        if isinstance(title_array, list) and title_array:
            return _extract_rich_text(title_array)

    # Try "title" property (regular pages)
    title_prop = properties.get("title", {})
    if isinstance(title_prop, dict):
        title_array = title_prop.get("title", [])
        if isinstance(title_array, list) and title_array:
            return _extract_rich_text(title_array)

    return "Untitled"


def sync_from_notion(
    plan_path: Path,
    token: str,
    _config: dict,
    force: bool = False,
) -> dict:
    """Sync a plan from Notion to markdown.

    Args:
        plan_path: Path to markdown plan file
        token: Notion API token
        config: Notion configuration
        force: Force update even if no changes detected

    Returns:
        Sync result with status, checksum
    """
    # Parse current plan
    parser = MarkdownParser()
    parsed = parser.parse_file(plan_path)

    frontmatter = parsed.frontmatter or {}
    notion_page_id = frontmatter.get("notion_page_id")

    if not notion_page_id:
        error_msg = "No notion_page_id in frontmatter - cannot pull from Notion"
        print(f"  ❌ {error_msg}")
        return {"status": "error", "error": error_msg}

    # Fetch Notion page
    print("  Fetching from Notion...")
    notion_data = fetch_notion_page(notion_page_id, token)

    # Check if Notion has changes
    last_synced = frontmatter.get("last_synced")
    last_edited_time = notion_data.get("last_edited_time")

    if not force and last_synced and last_edited_time:
        # Parse ISO timestamps
        synced_dt = datetime.fromisoformat(last_synced.replace("Z", "+00:00"))
        edited_dt = datetime.fromisoformat(last_edited_time.replace("Z", "+00:00"))

        if edited_dt <= synced_dt:
            print(f"  No changes in Notion (last edited: {last_edited_time})")
            return {
                "status": "unchanged",
                "last_edited": last_edited_time,
                "last_synced": last_synced,
            }

    # Convert Notion blocks to markdown
    print(f"  Converting {len(notion_data['blocks'])} Notion blocks to markdown...")

    # Extract page title and add as H1
    page_data = notion_data.get("page", {})
    page_title = _extract_page_title(page_data)

    # Build markdown with title
    markdown_parts = []
    if page_title:
        markdown_parts.append(f"# {page_title}")
        markdown_parts.append("")

    markdown_parts.append(parse_notion_blocks(notion_data["blocks"]))
    markdown_content = "\n".join(markdown_parts)

    # Calculate new checksum
    new_checksum = calculate_checksum(markdown_content)

    # Update frontmatter
    new_frontmatter = {
        **frontmatter,
        "last_synced": datetime.now(UTC).isoformat(),
        "sync_status": "synced",
        "checksum": new_checksum,
    }

    # Write updated file
    new_content = "---\n" + yaml.dump(new_frontmatter, default_flow_style=False) + "---\n\n" + markdown_content

    with open(plan_path, "w") as f:
        f.write(new_content)

    print("  ✓ Pulled from Notion and updated markdown")

    return {
        "status": "synced",
        "checksum": new_checksum,
        "blocks": len(notion_data["blocks"]),
        "last_edited": last_edited_time,
    }


def _blocks_equal(block1: dict, block2: dict) -> bool:
    """Compare two Notion blocks for equality (ignoring IDs and metadata).

    Args:
        block1: First block (from Notion API)
        block2: Second block (new block to create)

    Returns:
        True if blocks have same type and content
    """
    # Compare block types
    if block1.get("type") != block2.get("type"):
        return False

    block_type = block1.get("type")

    # Compare content based on block type
    if block_type in ("heading_1", "heading_2", "heading_3", "paragraph"):
        # Compare rich_text content
        existing_text = block1.get(block_type, {}).get("rich_text", [])
        new_text = block2.get(block_type, {}).get("rich_text", [])
        return _rich_text_equal(existing_text, new_text)

    if block_type == "code":
        existing_code = block1.get("code", {})
        new_code = block2.get("code", {})
        return _rich_text_equal(
            existing_code.get("rich_text", []), new_code.get("rich_text", [])
        ) and existing_code.get("language") == new_code.get("language")

    if block_type == "to_do":
        existing_todo = block1.get("to_do", {})
        new_todo = block2.get("to_do", {})
        return _rich_text_equal(
            existing_todo.get("rich_text", []), new_todo.get("rich_text", [])
        ) and existing_todo.get("checked") == new_todo.get("checked")

    if block_type in ("bulleted_list_item", "numbered_list_item"):
        existing_item = block1.get(block_type, {})
        new_item = block2.get(block_type, {})
        return _rich_text_equal(existing_item.get("rich_text", []), new_item.get("rich_text", []))

    # Unknown block type - assume not equal
    return False


def _rich_text_equal(text1: list, text2: list) -> bool:
    """Compare two rich_text arrays for equality.

    Args:
        text1: First rich_text array
        text2: Second rich_text array

    Returns:
        True if text content is the same
    """
    # Extract plain text from both
    plain1 = "".join(item.get("text", {}).get("content", "") for item in text1 if isinstance(item, dict))
    plain2 = "".join(item.get("text", {}).get("content", "") for item in text2 if isinstance(item, dict))
    return plain1 == plain2


class NotionSyncManager:
    """Manages syncing a plan from markdown to Notion using differential sync."""

    def __init__(
        self,
        plan_path: Path,
        token: str,
        config: dict,
        force: bool = False,
    ) -> None:
        """Initialize the sync manager.

        Args:
            plan_path: Path to markdown plan file
            token: Notion API token
            config: Notion configuration
            force: Force update even if no changes detected
        """
        self.plan_path = plan_path
        self.token = token
        self.config = config
        self.force = force
        self.headers = get_notion_headers(token)

        # Parsed data (populated during sync)
        self.parser = MarkdownParser()
        self.parsed = self.parser.parse_file(plan_path)
        self.frontmatter = self.parsed.frontmatter or {}
        self.notion_page_id = self.frontmatter.get("notion_page_id")
        self.current_checksum = calculate_checksum(self.parsed.raw_content)

        # Build blocks
        builder = NotionBlockBuilder()
        self.blocks = builder.build_blocks(self.parsed.ast, page_title=self.parsed.title)
        self.blocks = sanitize_for_notion(self.blocks)

    def _check_changes_needed(self) -> bool:
        """Check if sync is needed by comparing checksums.

        Returns:
            True if changes need to be synced, False otherwise
        """
        last_checksum = self.frontmatter.get("checksum")
        if not self.force and last_checksum == self.current_checksum:
            print("  No changes detected (checksum match)")
            return False
        return True

    def _fetch_existing_blocks(self) -> list[dict]:
        """Fetch all existing blocks from Notion page with pagination.

        Returns:
            List of existing Notion blocks
        """
        existing_blocks: list[dict] = []
        has_more = True
        start_cursor = None

        while has_more:
            params: dict[str, object] = {"page_size": 100}
            if start_cursor:
                params["start_cursor"] = start_cursor

            response = requests.get(
                f"https://api.notion.com/v1/blocks/{self.notion_page_id}/children",
                headers=self.headers,
                params=params,
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            data = response.json()
            existing_blocks.extend(data.get("results", []))
            has_more = data.get("has_more", False)
            start_cursor = data.get("next_cursor")

        return existing_blocks

    def _compare_blocks(
        self,
        existing: list[dict],
        new: list[dict],
    ) -> list[tuple[str, int, dict | None]]:
        """Identify operations needed to sync blocks.

        Args:
            existing: Existing Notion blocks
            new: New blocks to sync

        Returns:
            List of (operation_type, index, block_data) tuples
        """
        operations: list[tuple[str, int, dict | None]] = []

        for i in range(max(len(existing), len(new))):
            if i < len(existing) and i < len(new):
                if not _blocks_equal(existing[i], new[i]):
                    operations.append(("update", i, new[i]))
            elif i >= len(new):
                operations.append(("delete", i, None))
            else:
                operations.append(("insert", i, new[i]))

        return operations

    def _apply_updates(
        self,
        operations: list[tuple[str, int, dict | None]],
        existing_blocks: list[dict],
    ) -> None:
        """Apply update operations to existing blocks.

        Args:
            operations: List of operations
            existing_blocks: Existing Notion blocks
        """
        updates = sum(1 for op in operations if op[0] == "update")
        update_count = 0

        for op_type, idx, new_block_data in operations:
            if op_type != "update" or new_block_data is None:
                continue

            block_id = existing_blocks[idx]["id"]
            block_type = new_block_data.get("type")
            update_payload = {block_type: new_block_data.get(block_type, {})}

            requests.patch(
                f"https://api.notion.com/v1/blocks/{block_id}",
                headers=self.headers,
                json=update_payload,
                timeout=REQUEST_TIMEOUT,
            )
            time.sleep(RATE_LIMIT_DELAY)

            update_count += 1
            if update_count % UPDATE_PROGRESS_INTERVAL == 0:
                print(f"  Progress: {update_count}/{updates} updates completed")

    def _apply_deletes(
        self,
        operations: list[tuple[str, int, dict | None]],
        existing_blocks: list[dict],
    ) -> None:
        """Apply delete operations (from end to start to preserve indices).

        Args:
            operations: List of operations
            existing_blocks: Existing Notion blocks
        """
        deletes = sum(1 for op in operations if op[0] == "delete")
        delete_ops = [op for op in operations if op[0] == "delete"]

        for delete_count, (_, block_idx, _) in enumerate(reversed(delete_ops), start=1):
            block_id = existing_blocks[block_idx]["id"]
            requests.delete(
                f"https://api.notion.com/v1/blocks/{block_id}",
                headers=self.headers,
                timeout=REQUEST_TIMEOUT,
            )
            time.sleep(RATE_LIMIT_DELAY)

            if delete_count % DELETE_PROGRESS_INTERVAL == 0:
                print(f"  Progress: {delete_count}/{deletes} deletes completed")

    def _apply_inserts(
        self,
        operations: list[tuple[str, int, dict | None]],
        existing_blocks: list[dict],
    ) -> None:
        """Apply insert operations at correct positions.

        Args:
            operations: List of operations
            existing_blocks: Existing Notion blocks (modified in place)
        """
        for op_type, idx, new_block_data in operations:
            if op_type != "insert" or new_block_data is None:
                continue

            after_id = None
            if idx > 0 and idx - 1 < len(existing_blocks):
                after_id = existing_blocks[idx - 1]["id"]

            insert_payload: dict[str, object] = {"children": [new_block_data]}
            if after_id:
                insert_payload["after"] = after_id

            response = requests.patch(
                f"https://api.notion.com/v1/blocks/{self.notion_page_id}/children",
                headers=self.headers,
                json=insert_payload,
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            time.sleep(RATE_LIMIT_DELAY)

            if response.json().get("results"):
                new_block = response.json()["results"][0]
                existing_blocks.insert(idx, new_block)

    def _create_new_page(self) -> tuple[str, str]:
        """Create a new Notion page with blocks.

        Returns:
            Tuple of (page_id, page_url)
        """
        print("  Creating new Notion page...")

        suggested_name = self.parser.suggest_plan_name(self.parsed)

        page_payload = {
            "parent": {"database_id": self.config["database_id"]},
            "properties": {
                "Name": {"title": [{"text": {"content": self.parsed.title[:100]}}]},
                "Status": {"select": {"name": "Planning"}},
                "Priority": {"select": {"name": "High"}},
                "Workspace": {"select": {"name": "meta-work"}},
                "Markdown Path": {"rich_text": [{"text": {"content": f"~/.claude/plans/{suggested_name}/main.md"}}]},
                "Phase": {"select": {"name": "Planning"}},
            },
        }

        response = requests.post(
            "https://api.notion.com/v1/pages",
            headers=self.headers,
            json=page_payload,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        page_data = response.json()
        page_id = page_data["id"]
        page_url = page_data["url"]

        # Add blocks in batches
        batch_size = 100
        for i in range(0, len(self.blocks), batch_size):
            batch = self.blocks[i : i + batch_size]
            response = requests.patch(
                f"https://api.notion.com/v1/blocks/{page_id}/children",
                headers=self.headers,
                json={"children": batch},
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()

        return page_id, page_url

    def _update_frontmatter(self, page_id: str, page_url: str) -> None:
        """Update the markdown file frontmatter with sync metadata.

        Args:
            page_id: Notion page ID
            page_url: Notion page URL
        """
        new_frontmatter = {
            **self.frontmatter,
            "notion_page_id": page_id,
            "notion_database_id": self.config["database_id"],
            "last_synced": datetime.now(UTC).isoformat(),
            "sync_status": "synced",
            "checksum": self.current_checksum,
        }

        with open(self.plan_path) as f:
            content = f.read()

        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= FRONTMATTER_PARTS:
                new_content = "---\n" + yaml.dump(new_frontmatter, default_flow_style=False) + "\n---" + parts[2]
            else:
                new_content = content
        else:
            new_content = "---\n" + yaml.dump(new_frontmatter, default_flow_style=False) + "---\n\n" + content

        with open(self.plan_path, "w") as f:
            f.write(new_content)

        print(f"  ✓ Synced to Notion: {page_url}")

    def _update_existing_page(self) -> str:
        """Update an existing Notion page with differential sync.

        Returns:
            Page URL
        """
        print("  Updating existing Notion page with differential sync...")

        existing_blocks = self._fetch_existing_blocks()
        operations = self._compare_blocks(existing_blocks, self.blocks)

        updates = sum(1 for op in operations if op[0] == "update")
        deletes = sum(1 for op in operations if op[0] == "delete")
        inserts = sum(1 for op in operations if op[0] == "insert")
        total_ops = updates + deletes + inserts

        if total_ops == 0:
            print("  No changes needed")
        else:
            print(f"  Syncing {total_ops} changes ({updates} updates, {deletes} deletes, {inserts} inserts)")
            if total_ops > OPERATIONS_THRESHOLD:
                est_time = total_ops * RATE_LIMIT_DELAY
                print(f"  Estimated time: {est_time / 60:.1f} minutes")

        self._apply_updates(operations, existing_blocks)
        self._apply_deletes(operations, existing_blocks)
        self._apply_inserts(operations, existing_blocks)

        return f"https://www.notion.so/{self.notion_page_id.replace('-', '')}"

    def sync(self) -> dict:
        """Main sync orchestrator.

        Returns:
            Sync result with status, page_id, url, checksum, blocks
        """
        if not self._check_changes_needed():
            return {
                "status": "unchanged",
                "page_id": self.notion_page_id,
                "checksum": self.current_checksum,
            }

        if self.notion_page_id:
            page_url = self._update_existing_page()
            page_id = self.notion_page_id
        else:
            page_id, page_url = self._create_new_page()
            self.notion_page_id = page_id

        self._update_frontmatter(page_id, page_url)

        return {
            "status": "synced",
            "page_id": page_id,
            "url": page_url,
            "checksum": self.current_checksum,
            "blocks": len(self.blocks),
        }


def sync_plan_to_notion(
    plan_path: Path,
    token: str,
    config: dict,
    force: bool = False,
) -> dict:
    """Sync a plan from markdown to Notion using differential sync.

    Args:
        plan_path: Path to markdown plan file
        token: Notion API token
        config: Notion configuration
        force: Force update even if no changes detected

    Returns:
        Sync result with status, page_id, url
    """
    manager = NotionSyncManager(plan_path, token, config, force)
    return manager.sync()


def normalize_text(text: str) -> str:
    """Normalize text for fuzzy matching.

    Args:
        text: Text to normalize

    Returns:
        Normalized text (lowercase, whitespace collapsed)
    """
    # Convert to lowercase
    normalized = text.lower()
    # Collapse whitespace
    return " ".join(normalized.split())


def extract_block_text(block: dict) -> str:
    """Extract plain text from a Notion block.

    Args:
        block: Notion block object

    Returns:
        Plain text content
    """
    block_type = block.get("type")

    if block_type == "to_do":
        rich_text = block.get("to_do", {}).get("rich_text", [])
        return _extract_rich_text(rich_text)
    if block_type in (
        "paragraph",
        "bulleted_list_item",
        "numbered_list_item",
        "heading_1",
        "heading_2",
        "heading_3",
    ):
        rich_text = block.get(block_type, {}).get("rich_text", [])
        return _extract_rich_text(rich_text)

    return ""


def query_notion_database(
    database_id: str,
    token: str,
    filter_pattern: dict | None = None,
) -> list[dict]:
    """Query Notion database with pagination.

    Args:
        database_id: Notion database ID
        token: Notion API token
        filter_pattern: Optional filter dict for query

    Returns:
        List of page objects from database
    """
    url = f"https://api.notion.com/v1/databases/{database_id}/query"
    headers = {
        "Authorization": f"Bearer {token}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json",
    }

    all_results = []
    start_cursor = None

    while True:
        payload = {"page_size": 100}
        if start_cursor:
            payload["start_cursor"] = start_cursor
        if filter_pattern:
            payload["filter"] = filter_pattern

        response = requests.post(url, headers=headers, json=payload, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        time.sleep(RATE_LIMIT_DELAY)  # 3 req/sec rate limit

        data = response.json()
        all_results.extend(data.get("results", []))

        if not data.get("has_more"):
            break
        start_cursor = data.get("next_cursor")

    return all_results


def get_local_notion_page_ids(plans_dir: Path) -> set[str]:
    """Extract all notion_page_ids from local markdown files.

    Args:
        plans_dir: Path to plans directory

    Returns:
        Set of notion_page_ids found in local files
    """
    page_ids = set()
    parser = MarkdownParser()

    for md_file in plans_dir.rglob("*.md"):
        if md_file.name.startswith("."):
            continue  # Skip hidden files

        try:
            parsed = parser.parse_file(str(md_file))
            frontmatter = parsed.frontmatter or {}
            if notion_page_id := frontmatter.get("notion_page_id"):
                page_ids.add(notion_page_id)
        except Exception as e:
            # Skip files with invalid frontmatter - log for debugging if needed
            print(f"  Warning: Could not parse {md_file}: {e}", file=sys.stderr)
            continue

    return page_ids


def discover_notion_only_plans(token: str, config: dict) -> list[dict]:
    """Find plans in Notion that don't have markdown files yet.

    Args:
        token: Notion API token
        config: Configuration dict with database_id and plans_dir

    Returns:
        List of page objects for new plans
    """
    plans_dir = Path(config.get("plans_dir", "~/.claude/plans")).expanduser()
    database_id = config["database_id"]

    # Get all pages from Notion database
    all_pages = query_notion_database(database_id, token)

    # Get all local notion_page_ids
    local_page_ids = get_local_notion_page_ids(plans_dir)

    # Filter to pages without local markdown
    new_plans = []
    for page in all_pages:
        page_id = page["id"]
        if page_id not in local_page_ids:
            new_plans.append(page)

    return new_plans


def suggest_plan_directory(page_title: str) -> str:
    """Suggest directory name from page title.

    Args:
        page_title: Page title from Notion

    Returns:
        Suggested directory name (kebab-case)
    """
    # Convert to lowercase, replace spaces/special chars with hyphens
    name = page_title.lower()
    name = re.sub(r"[^a-z0-9]+", "-", name)
    name = name.strip("-")

    # Limit length
    if len(name) > MAX_PLAN_NAME_LENGTH:
        name = name[:MAX_PLAN_NAME_LENGTH].rstrip("-")

    return name or "untitled-plan"


def create_markdown_from_notion(page_data: dict, blocks: list[dict], plans_dir: Path) -> Path:
    """Create markdown file from Notion page.

    Args:
        page_data: Page metadata from Notion
        blocks: Page blocks from Notion
        plans_dir: Path to plans directory

    Returns:
        Path to created markdown file
    """
    # Extract title using existing helper
    page_title = _extract_page_title(page_data)

    # Suggest directory name
    dir_name = suggest_plan_directory(page_title)
    plan_dir = plans_dir / dir_name
    plan_dir.mkdir(parents=True, exist_ok=True)

    # Convert Notion blocks to markdown using existing function
    markdown_content = parse_notion_blocks(blocks)

    # Build frontmatter
    # Note: MD5 is used for content hashing only, not for security
    frontmatter = {
        "notion_page_id": page_data["id"],
        "notion_database_id": page_data["parent"]["database_id"],
        "last_synced": datetime.now(UTC).isoformat(),
        "sync_status": "synced",
        "checksum": hashlib.md5(markdown_content.encode(), usedforsecurity=False).hexdigest(),
    }

    # Write main.md
    main_file = plan_dir / "main.md"
    content = (
        "---\n"
        + yaml.dump(frontmatter, default_flow_style=False)
        + "---\n\n"
        + f"# {page_title}\n\n"
        + markdown_content
    )

    with open(main_file, "w") as f:
        f.write(content)

    return main_file


def create_subplan_notion_page(
    subplan_file: Path,
    parent_page_id: str,
    category: str,
    token: str,
    config: dict,
) -> dict:
    """Create Notion page for a sub-plan.

    Args:
        subplan_file: Path to sub-plan markdown file
        parent_page_id: Parent Notion page ID
        category: Sub-plan category (implementation/approaches/verification)
        token: Notion API token
        config: Notion configuration

    Returns:
        Dictionary with page_id, url, and status
    """
    # Parse sub-plan
    parser = MarkdownParser()
    parsed = parser.parse_file(subplan_file)

    # Build Notion blocks
    builder = NotionBlockBuilder()
    blocks = builder.build_blocks(parsed.ast, page_title=parsed.title)
    blocks = sanitize_for_notion(blocks)

    headers = get_notion_headers(token)

    # Create page with parent PAGE (not database)
    page_payload = {
        "parent": {"page_id": parent_page_id},  # Parent page, not database!
        "properties": {
            "title": {"title": [{"text": {"content": parsed.title[:100]}}]},
        },
        "children": blocks,
    }

    time.sleep(RATE_LIMIT_DELAY)
    response = requests.post(
        "https://api.notion.com/v1/pages",
        headers=headers,
        json=page_payload,
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    page_data = response.json()

    # Also add to database for tracking
    database_payload = {
        "parent": {"database_id": config["database_id"]},
        "properties": {
            "Name": {"title": [{"text": {"content": parsed.title[:100]}}]},
            "Status": {"select": {"name": "Planning"}},
            "Category": {"select": {"name": category.capitalize()}},
            "Type": {"select": {"name": "Sub-Plan"}},
            "Workspace": {"select": {"name": "meta-work"}},
            "Markdown Path": {"rich_text": [{"text": {"content": str(subplan_file.relative_to(Path.home()))}}]},
        },
    }

    # Create database entry (separate from page hierarchy)
    time.sleep(RATE_LIMIT_DELAY)
    db_response = requests.post(
        "https://api.notion.com/v1/pages",
        headers=headers,
        json=database_payload,
        timeout=REQUEST_TIMEOUT,
    )
    # Ignore database creation errors (optional tracking)
    db_page_id = None
    if db_response.status_code == HTTP_OK:
        db_page_id = db_response.json()["id"]

    # Update sub-plan frontmatter
    frontmatter = parsed.frontmatter or {}
    frontmatter["notion_page_id"] = page_data["id"]
    frontmatter["notion_database_id"] = db_page_id or config["database_id"]
    frontmatter["checksum"] = calculate_checksum(parsed.raw_content)
    frontmatter["last_synced"] = datetime.now(UTC).isoformat()
    frontmatter["sync_status"] = "synced"

    # Write updated frontmatter
    with open(subplan_file) as f:
        content = f.read()

    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= FRONTMATTER_PARTS:
            new_content = (
                "---\n" + yaml.dump(frontmatter, default_flow_style=False, sort_keys=False) + "---" + parts[2]
            )
            with open(subplan_file, "w") as f:
                f.write(new_content)

    return {
        "page_id": page_data["id"],
        "url": page_data["url"],
        "status": "synced",
    }


def generate_navigation_section(
    subplan_refs: list[dict],
) -> str:
    """Generate markdown navigation section for sub-plans.

    Args:
        subplan_refs: List of sub-plan metadata with title, url, category

    Returns:
        Markdown navigation section
    """
    # Group by category
    by_category = {}
    for ref in subplan_refs:
        category = ref.get("category", "implementation")
        if category not in by_category:
            by_category[category] = []
        by_category[category].append(ref)

    # Build navigation markdown
    nav_lines = ["## Sub-Plans", ""]

    for category in sorted(by_category.keys()):
        nav_lines.append(f"### {category.capitalize()}")
        for ref in by_category[category]:
            title = ref["title"]
            url = ref.get("url", "#")
            nav_lines.append(f"- [{title}]({url})")
        nav_lines.append("")

    return "\n".join(nav_lines)


def _sync_main_plan(
    plan_dir: Path,
    token: str,
    config: dict,
) -> str | None:
    """Sync main.md and return parent page ID.

    Args:
        plan_dir: Path to plan directory
        token: Notion API token
        config: Notion configuration

    Returns:
        Parent page ID if successful, None otherwise
    """
    main_file = plan_dir / "main.md"
    print("Step 1: Syncing main plan...")

    try:
        main_result = sync_plan_to_notion(main_file, token, config, force=False)
        parent_page_id = main_result.get("page_id")
    except Exception:
        error_msg = traceback.format_exc()
        print(f"Failed to sync main plan: {error_msg}")
        return None
    else:
        if not parent_page_id:
            print("Failed to get parent page ID")
            return None

        print(f"Main plan synced (page_id: {parent_page_id[:8]}...)")
        return parent_page_id


def _sync_subplans(
    plan_dir: Path,
    subplan_metadata: list[dict],
    parent_page_id: str,
    token: str,
    config: dict,
) -> tuple[list[dict], list[str]]:
    """Sync all sub-plans to Notion.

    Args:
        plan_dir: Path to plan directory
        subplan_metadata: List of sub-plan metadata
        parent_page_id: Parent Notion page ID
        token: Notion API token
        config: Notion configuration

    Returns:
        Tuple of (synced_subplans, errors)
    """
    print("\nStep 2: Syncing sub-plans...")
    synced_subplans: list[dict] = []
    errors: list[str] = []

    for metadata in subplan_metadata:
        subplan_path = plan_dir / metadata["path"]

        if not subplan_path.exists():
            print(f"  Sub-plan not found: {metadata['path']}")
            errors.append(f"File not found: {metadata['path']}")
            continue

        try:
            print(f"  Syncing {metadata['title']}...")
            result = create_subplan_notion_page(
                subplan_file=subplan_path,
                parent_page_id=parent_page_id,
                category=metadata.get("category", "implementation"),
                token=token,
                config=config,
            )

            synced_subplans.append(
                {
                    **metadata,
                    "page_id": result["page_id"],
                    "url": result["url"],
                }
            )

            print("    Synced to Notion")

        except Exception:
            error_msg = traceback.format_exc()
            print(f"    Failed: {error_msg}")
            errors.append(f"{metadata['title']}: {error_msg}")

    return synced_subplans, errors


def _update_navigation(
    main_file: Path,
    synced_subplans: list[dict],
    token: str,
    config: dict,
) -> list[str]:
    """Update navigation section in main.md.

    Args:
        main_file: Path to main.md
        synced_subplans: List of synced sub-plan metadata
        token: Notion API token
        config: Notion configuration

    Returns:
        List of error messages (empty if successful)
    """
    if not synced_subplans:
        return []

    print("\nStep 3: Updating navigation section...")
    errors: list[str] = []

    try:
        nav_section = generate_navigation_section(synced_subplans)

        with open(main_file) as f:
            content = f.read()

        if "## Sub-Plans" in content:
            pattern = r"## Sub-Plans.*?(?=\n## [^#]|\Z)"
            content = re.sub(pattern, nav_section, content, flags=re.DOTALL)
        else:
            content += f"\n\n{nav_section}\n"

        with open(main_file, "w") as f:
            f.write(content)

        sync_plan_to_notion(main_file, token, config, force=True)
        print("Navigation section updated")

    except Exception:
        error_msg = traceback.format_exc()
        print(f"  Failed to update navigation: {error_msg}")
        errors.append(f"Navigation update: {error_msg}")

    return errors


def _print_decomposed_sync_summary(
    synced_subplans: list[dict],
    subplan_metadata: list[dict],
    errors: list[str],
) -> None:
    """Print summary of decomposed plan sync.

    Args:
        synced_subplans: List of successfully synced sub-plans
        subplan_metadata: Original list of sub-plan metadata
        errors: List of error messages
    """
    print(f"\n{'=' * 60}")
    if errors:
        print(f"Partial success: {len(synced_subplans)}/{len(subplan_metadata)} synced")
        print(f"Errors ({len(errors)}):")
        for error in errors:
            print(f"  - {error}")
    else:
        print(f"All {len(synced_subplans)} sub-plans synced successfully!")
    print(f"{'=' * 60}\n")


def sync_decomposed_plan(
    plan_dir: Path,
    subplan_metadata: list[dict],
    token: str,
    config: dict,
) -> dict:
    """Sync decomposed plan hierarchy to Notion.

    Args:
        plan_dir: Path to plan directory
        subplan_metadata: List of sub-plan metadata from decomposition
        token: Notion API token
        config: Notion configuration

    Returns:
        Sync results with synced sub-plans and errors
    """
    print(f"\n{'=' * 60}")
    print("Syncing decomposed plan to Notion")
    print(f"{'=' * 60}\n")

    # Step 1: Sync main plan
    parent_page_id = _sync_main_plan(plan_dir, token, config)
    if not parent_page_id:
        return {"status": "error", "error": "Main plan sync failed"}

    # Step 2: Sync sub-plans
    synced_subplans, errors = _sync_subplans(plan_dir, subplan_metadata, parent_page_id, token, config)

    # Step 3: Update navigation
    main_file = plan_dir / "main.md"
    nav_errors = _update_navigation(main_file, synced_subplans, token, config)
    errors.extend(nav_errors)

    # Print summary
    _print_decomposed_sync_summary(synced_subplans, subplan_metadata, errors)

    return {
        "status": "success" if not errors else "partial",
        "synced_subplans": synced_subplans,
        "errors": errors,
    }


def find_todo_block(page_id: str, todo_text: str, token: str) -> str | None:
    """Find Notion to_do block matching todo text.

    Args:
        page_id: Notion page ID
        todo_text: Todo text to match
        token: Notion API token

    Returns:
        Block ID if found, None otherwise
    """
    # Fetch all blocks from page
    notion_data = fetch_notion_page(page_id, token)
    blocks = notion_data.get("blocks", [])

    # Normalize todo text for matching
    normalized_todo = normalize_text(todo_text)

    for block in blocks:
        if block.get("type") != "to_do":
            continue

        block_text = extract_block_text(block)
        normalized_block = normalize_text(block_text)

        # Match first 50 chars (handles truncation)
        match_length = min(50, len(normalized_todo), len(normalized_block))
        if normalized_todo[:match_length] == normalized_block[:match_length]:
            return block["id"]

    return None


def update_notion_checkbox(page_id: str, todo_text: str, token: str, checked: bool = True) -> bool:
    """Update Notion checkbox based on todo completion.

    Args:
        page_id: Notion page ID
        todo_text: Todo text to find and update
        token: Notion API token
        checked: Whether to check or uncheck the box

    Returns:
        True if successful, False otherwise
    """
    block_id = find_todo_block(page_id, todo_text, token)

    if not block_id:
        print(f"  ⚠️  Could not find Notion block for todo: {todo_text[:50]}...")
        return False

    url = f"https://api.notion.com/v1/blocks/{block_id}"
    headers = get_notion_headers(token)

    payload = {"to_do": {"checked": checked}}

    try:
        response = requests.patch(url, headers=headers, json=payload, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
    except Exception:
        error_msg = traceback.format_exc()
        print(f"  ✗ Failed to update checkbox: {error_msg}")
        return False
    else:
        check_mark = "✓" if checked else "○"
        print(f"  {check_mark} Updated Notion checkbox: {todo_text[:50]}...")
        return True


def calculate_phase_completion(plan_file: Path) -> dict[str, float]:
    """Calculate completion percentage per phase.

    Args:
        plan_file: Path to plan markdown file

    Returns:
        Dictionary mapping phase name to completion percentage
    """
    with open(plan_file) as f:
        content = f.read()

    # Skip frontmatter
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= FRONTMATTER_PARTS:
            content = parts[2]

    # Find all phase sections
    phase_pattern = r"## (Phase \d+[^#\n]*)"
    phases = {}

    for match in re.finditer(phase_pattern, content):
        phase_name = match.group(1).strip()
        phase_start = match.end()

        # Find next phase or end of file
        next_phase = content.find("\n## Phase", phase_start)
        if next_phase == -1:
            # Try to find next H2 heading
            next_phase = content.find("\n## ", phase_start)

        phase_end = next_phase if next_phase != -1 else len(content)
        phase_content = content[phase_start:phase_end]

        # Count checkboxes
        total = len(re.findall(r"- \[[ x]\]", phase_content))
        checked = len(re.findall(r"- \[x\]", phase_content))

        phases[phase_name] = (checked / total * 100) if total > 0 else 0

    return phases


def update_database_status(page_id: str, status: str, progress: float, token: str) -> bool:
    """Update database row's Status and Progress properties.

    Args:
        page_id: Notion page ID
        status: Status value (e.g., "In Progress", "Complete")
        progress: Progress percentage (0-100)
        token: Notion API token

    Returns:
        True if successful, False otherwise
    """
    url = f"https://api.notion.com/v1/pages/{page_id}"
    headers = get_notion_headers(token)

    payload = {"properties": {"Status": {"select": {"name": status}}, "Progress": {"number": progress}}}

    try:
        response = requests.patch(url, headers=headers, json=payload, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
    except Exception:
        error_msg = traceback.format_exc()
        print(f"  ✗ Failed to update database: {error_msg}")
        return False
    else:
        print(f"  ✓ Updated database: {status} ({progress:.0f}%)")
        return True


def generate_navigation_links(_main_file: Path, sub_plan_refs: list[dict]) -> str:
    """Generate markdown navigation section with Notion links.

    Args:
        main_file: Path to main.md
        sub_plan_refs: List of dicts with 'path', 'title', 'notion_page_id'

    Returns:
        Markdown string with navigation section
    """
    nav = "\n## Sub-Plans\n\n"
    nav += "Detailed design and implementation documentation:\n\n"

    # Group by category
    by_category: dict[str, list[dict]] = {}
    for ref in sub_plan_refs:
        path_parts = Path(ref["path"]).parts
        category = path_parts[0] if len(path_parts) > 1 else "Other"
        by_category.setdefault(category, []).append(ref)

    # Generate links by category
    for category in sorted(by_category.keys()):
        nav += f"### {category.title()}\n"
        for ref in by_category[category]:
            title = ref["title"]

            # Only use Notion link (file path links don't work in Notion)
            if ref.get("notion_page_id"):
                page_id = ref["notion_page_id"].replace("-", "")
                notion_url = f"https://www.notion.so/{page_id}"
                nav += f"- [{title}]({notion_url})\n"
            else:
                # If no Notion page yet, show as plain text
                nav += f"- {title} _(not synced yet)_\n"
        nav += "\n"

    return nav


def _handle_update_checkbox(args: argparse.Namespace, token: str) -> int:
    """Handle --update-checkbox command.

    Args:
        args: Parsed command line arguments
        token: Notion API token

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    page_id, todo_text = args.update_checkbox
    success = update_notion_checkbox(page_id, todo_text, token, checked=True)
    return 0 if success else 1


def _determine_progress_status(phases: dict[str, float]) -> tuple[str, float]:
    """Determine overall status and progress from phase completion.

    Args:
        phases: Dictionary mapping phase name to completion percentage

    Returns:
        Tuple of (status, total_progress)
    """
    if not phases:
        return "Not Started", 0.0

    if all(p == PHASE_COMPLETION_THRESHOLD for p in phases.values()):
        return "Complete", 100.0

    if any(p > 0 for p in phases.values()):
        return "In Progress", sum(phases.values()) / len(phases)

    return "Not Started", 0.0


def _handle_update_progress(args: argparse.Namespace, token: str) -> int:
    """Handle --update-progress command.

    Args:
        args: Parsed command line arguments
        token: Notion API token

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    plan_file = Path(args.update_progress).expanduser()

    if not plan_file.exists():
        print(f"Error: Plan file not found: {plan_file}")
        return 1

    parser_obj = MarkdownParser()
    parsed = parser_obj.parse_file(plan_file)
    frontmatter = parsed.frontmatter or {}
    page_id = frontmatter.get("notion_page_id")

    if not page_id:
        print(f"Error: Plan has no notion_page_id: {plan_file}")
        return 1

    phases = calculate_phase_completion(plan_file)
    status, total_progress = _determine_progress_status(phases)
    success = update_database_status(page_id, status, total_progress, token)
    return 0 if success else 1


def _handle_discover_new(
    token: str,
    config: dict,
    plans_dir: Path,
) -> None:
    """Handle --discover-new command (or --all --pull discovery phase).

    Args:
        token: Notion API token
        config: Notion configuration
        plans_dir: Path to plans directory
    """
    print("\nDiscovering new plans from Notion...")
    new_plans = discover_notion_only_plans(token, config)

    if not new_plans:
        print("No new plans found in Notion")
        return

    print(f"Found {len(new_plans)} new plan(s) in Notion:")
    for page in new_plans:
        title = _extract_page_title(page)
        print(f"  - {title}")

    print("\nCreating markdown files...")
    for page in new_plans:
        page_id = page["id"]
        notion_data = fetch_notion_page(page_id, token)

        try:
            plan_file = create_markdown_from_notion(notion_data["page"], notion_data["blocks"], plans_dir)
            print(f"  Created: {plan_file.relative_to(plans_dir)}")
        except Exception:
            error_msg = traceback.format_exc()
            print(f"  Error creating {_extract_page_title(page)}: {error_msg}")


def _collect_plan_files(
    plans_dir: Path,
    include_subplans: bool,
) -> list[Path]:
    """Collect all plan files to sync.

    Args:
        plans_dir: Path to plans directory
        include_subplans: Whether to include sub-plans

    Returns:
        List of plan file paths
    """
    plan_files: list[Path] = []

    # Find single-file plans
    single_files = [f for f in plans_dir.glob("*.md") if f.is_file()]
    plan_files.extend(single_files)

    # Find directory-based plans
    for item in plans_dir.iterdir():
        if item.is_dir() and (item / "main.md").exists():
            plan_files.append(item / "main.md")
            if include_subplans:
                plan_files.extend(discover_sub_plans(item))

    return plan_files


def _handle_sync_all(
    args: argparse.Namespace,
    token: str,
    config: dict,
    plans_dir: Path,
    sync_direction: str,
) -> None:
    """Handle --all sync command.

    Args:
        args: Parsed command line arguments
        token: Notion API token
        config: Notion configuration
        plans_dir: Path to plans directory
        sync_direction: "push" or "pull"
    """
    plan_files = _collect_plan_files(plans_dir, args.include_subplans)

    direction_label = "from Notion" if sync_direction == "pull" else "to Notion"
    print(f"Syncing {len(plan_files)} plans {direction_label}...\n")

    results: list[dict] = []
    for plan_file in plan_files:
        print(f"Syncing: {plan_file.stem}")
        try:
            if sync_direction == "pull":
                result = sync_from_notion(plan_file, token, config, args.force)
            else:
                result = sync_plan_to_notion(plan_file, token, config, args.force)
            results.append({"plan": plan_file.stem, **result})
        except Exception:
            error_msg = traceback.format_exc()
            print(f"  Error: {error_msg}")
            results.append({"plan": plan_file.stem, "status": "error", "error": error_msg})

    print(f"\n{'=' * 60}")
    print("Summary:")
    for r in results:
        status_icon = "+" if r["status"] in ["synced", "unchanged"] else "-"
        print(f"  {status_icon} {r['plan']}: {r['status']}")


def _handle_sync_single(
    args: argparse.Namespace,
    token: str,
    config: dict,
    plans_dir: Path,
    sync_direction: str,
) -> int:
    """Handle single plan sync command.

    Args:
        args: Parsed command line arguments
        token: Notion API token
        config: Notion configuration
        plans_dir: Path to plans directory
        sync_direction: "push" or "pull"

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    plan_file = find_plan_file(args.plan_name, plans_dir)
    if not plan_file:
        print(f"Error: Plan '{args.plan_name}' not found in {plans_dir}")
        return 1

    direction_label = "from Notion" if sync_direction == "pull" else "to Notion"
    print(f"Syncing {direction_label}: {plan_file.name}")

    try:
        if sync_direction == "pull":
            result = sync_from_notion(plan_file, token, config, args.force)
        else:
            result = sync_plan_to_notion(plan_file, token, config, args.force)
    except Exception:
        error_msg = traceback.format_exc()
        print(f"\n{'=' * 60}")
        print(f"Error: {error_msg}")
        return 1
    else:
        print(f"\n{'=' * 60}")
        print(f"Status: {result['status']}")
        if result.get("url"):
            print(f"Notion URL: {result['url']}")
        if result.get("checksum"):
            print(f"Checksum: {result['checksum']}")
        return 0


def _get_notion_token() -> str | None:
    """Get Notion token from environment or settings.json.

    Returns:
        Notion API token or None if not found
    """
    token = os.environ.get("NOTION_TOKEN")
    if token:
        return token

    try:
        settings_path = Path.home() / ".claude" / "settings.json"
        if settings_path.exists():
            with open(settings_path) as f:
                settings = json.load(f)
                return settings.get("env", {}).get("NOTION_TOKEN")
    except Exception as e:
        print(f"  Warning: Could not read settings.json: {e}", file=sys.stderr)

    return None


def _create_argument_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser.

    Returns:
        Configured ArgumentParser instance
    """
    parser = argparse.ArgumentParser(description="Sync plans with Notion")
    parser.add_argument("plan_name", nargs="?", help="Plan name to sync")
    parser.add_argument("--all", action="store_true", help="Sync all plans")
    parser.add_argument("--push", action="store_true", help="Push to Notion only (no pull)")
    parser.add_argument("--pull", action="store_true", help="Pull from Notion only (no push)")
    parser.add_argument("--force", action="store_true", help="Force sync even if unchanged")
    parser.add_argument(
        "--include-subplans",
        action="store_true",
        help="When using --all with directory plans, also sync all sub-plans",
    )
    parser.add_argument(
        "--update-checkbox",
        nargs=2,
        metavar=("PAGE_ID", "TODO_TEXT"),
        help="Update a Notion checkbox based on todo completion",
    )
    parser.add_argument(
        "--update-progress", metavar="PLAN_FILE", help="Calculate and update database progress for a plan"
    )
    parser.add_argument(
        "--discover-new", action="store_true", help="Discover and create markdown files for Notion-only plans"
    )
    return parser


def main() -> None:
    """Main sync command."""
    parser = _create_argument_parser()
    args = parser.parse_args()

    # Validate mutually exclusive flags
    if args.push and args.pull:
        print("Error: --push and --pull are mutually exclusive")
        sys.exit(1)

    # Determine sync direction (default to push)
    sync_direction = "pull" if args.pull else "push"

    # Load config and token
    config = load_config()
    token = _get_notion_token()
    if not token:
        print("Error: NOTION_TOKEN not found in environment or ~/.claude/settings.json")
        sys.exit(1)

    plans_dir = Path(config["plans_directory"]).expanduser()

    # Dispatch to appropriate handler
    if args.update_checkbox:
        sys.exit(_handle_update_checkbox(args, token))

    if args.update_progress:
        sys.exit(_handle_update_progress(args, token))

    if args.discover_new or (args.all and sync_direction == "pull"):
        _handle_discover_new(token, config, plans_dir)
        if args.discover_new and not args.all:
            sys.exit(0)

    if args.all:
        _handle_sync_all(args, token, config, plans_dir, sync_direction)
    elif args.plan_name:
        sys.exit(_handle_sync_single(args, token, config, plans_dir, sync_direction))
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
