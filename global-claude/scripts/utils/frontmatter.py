"""Frontmatter parsing utilities for markdown files.

Provides consistent YAML frontmatter extraction and updating across
all planning scripts.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

import yaml

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)

# Safety limit for parsing frontmatter (prevents runaway parsing on malformed files)
MAX_FRONTMATTER_LINES = 200


def extract_frontmatter(content: str) -> tuple[dict, str]:
    """Extract YAML frontmatter from markdown content.

    Parses content that starts with '---' delimiter, extracting the YAML
    frontmatter and returning both the parsed dict and remaining content.

    Args:
        content: Full markdown content including frontmatter

    Returns:
        Tuple of (frontmatter_dict, remaining_content)
        - frontmatter_dict: Parsed YAML as dict, empty dict if no frontmatter
        - remaining_content: Content after the closing '---' delimiter
    """
    if not content.startswith("---\n"):
        return {}, content

    lines = content.split("\n", MAX_FRONTMATTER_LINES)
    for i in range(1, len(lines)):
        if lines[i] == "---":
            frontmatter_raw = "\n".join(lines[1:i])
            # Rejoin remaining lines (need to handle case where we split at limit)
            if i + 1 < len(lines):
                # Get content after the closing delimiter
                # We need to find the actual position in original content
                delimiter_pos = content.find("\n---\n", 4)  # Skip initial "---\n"
                markdown_content = (
                    content[delimiter_pos + 5 :]  # Skip "\n---\n"
                    if delimiter_pos != -1
                    else "\n".join(lines[i + 1 :])
                )
            else:
                markdown_content = ""

            try:
                parsed = yaml.safe_load(frontmatter_raw)
            except yaml.YAMLError as e:
                logger.warning(f"Failed to parse frontmatter YAML: {e}")
                return {}, content
            else:
                return parsed or {}, markdown_content

    return {}, content


def update_frontmatter(plan_path: Path, updates: dict) -> bool:
    """Update frontmatter in a plan file, preserving content.

    Reads the file, merges updates into existing frontmatter, and writes
    back atomically.

    Args:
        plan_path: Path to the plan markdown file
        updates: Dictionary of frontmatter fields to update (merged with existing)

    Returns:
        True on success, False on error
    """
    try:
        content = plan_path.read_text()
        frontmatter, body = extract_frontmatter(content)
        frontmatter.update(updates)

        new_content = f"---\n{yaml.dump(frontmatter, sort_keys=False)}---\n{body}"

        # Atomic write via temp file
        temp_path = plan_path.with_suffix(".tmp")
        temp_path.write_text(new_content)
        temp_path.rename(plan_path)
    except Exception:
        logger.exception(f"Failed to update frontmatter in {plan_path}")
        return False
    else:
        return True
