#!/usr/bin/env python3
"""
Notion block builder.

Converts markdown AST to Notion block structures.
"""

import re
from typing import Any
from markdown_parser import MarkdownNode


class NotionBlockBuilder:
    """Build Notion blocks from markdown AST."""

    # Notion API limit: 2000 characters per rich_text content
    MAX_RICH_TEXT_LENGTH = 2000

    def __init__(self) -> None:
        pass

    def _split_text_content(self, text: str) -> list[dict[str, Any]]:
        """Split long text into multiple rich_text objects respecting 2000 char limit.

        Args:
            text: Text content that may exceed 2000 characters

        Returns:
            List of rich_text objects, each ≤2000 characters
        """
        if len(text) <= self.MAX_RICH_TEXT_LENGTH:
            return [{"type": "text", "text": {"content": text}}]

        # Split into chunks at newlines when possible to preserve formatting
        chunks = []
        remaining = text

        while remaining:
            if len(remaining) <= self.MAX_RICH_TEXT_LENGTH:
                chunks.append({"type": "text", "text": {"content": remaining}})
                break

            # Try to split at a newline within the limit
            chunk = remaining[:self.MAX_RICH_TEXT_LENGTH]
            last_newline = chunk.rfind('\n')

            if last_newline > 0:
                # Split at newline
                chunks.append({"type": "text", "text": {"content": remaining[:last_newline + 1]}})
                remaining = remaining[last_newline + 1:]
            else:
                # No newline found, split at character boundary
                chunks.append({"type": "text", "text": {"content": chunk}})
                remaining = remaining[self.MAX_RICH_TEXT_LENGTH:]

        return chunks

    def build_blocks(self, ast: list[MarkdownNode], page_title: str | None = None) -> list[dict[str, Any]]:
        """Convert markdown AST to Notion blocks.

        Args:
            ast: List of markdown AST nodes
            page_title: Optional page title - if provided, skip first H1 that matches it
                       (Notion stores page title in properties, not as a block)
        """
        blocks = []
        skip_first_h1 = False

        # Check if we should skip the first H1 (title block)
        if page_title and ast:
            first_node = ast[0]
            if (first_node.type == "heading"
                and first_node.level == 1
                and first_node.content.strip() == page_title.strip()):
                skip_first_h1 = True

        for i, node in enumerate(ast):
            # Skip first H1 if it matches page title
            if i == 0 and skip_first_h1:
                continue

            notion_block = self._convert_node(node)
            if notion_block:
                if isinstance(notion_block, list):
                    blocks.extend(notion_block)
                else:
                    blocks.append(notion_block)

        return blocks

    def _convert_node(self, node: MarkdownNode) -> dict[str, Any] | list[dict[str, Any]] | None:
        """Convert a single AST node to Notion block(s)."""
        if node.type == "heading":
            return self._build_heading(node)
        elif node.type == "paragraph":
            return self._build_paragraph(node)
        elif node.type == "code":
            return self._build_code(node)
        elif node.type in ("unordered_list", "ordered_list", "checklist"):
            return self._build_list(node)
        else:
            return None

    def _parse_markdown_links(self, text: str) -> list[dict[str, Any]]:
        """Parse markdown links in text and return Notion rich_text array.

        Converts [text](url) to Notion rich_text objects with links.
        Splits long text segments to respect 2000 character limit.

        Args:
            text: Text that may contain markdown links

        Returns:
            List of Notion rich_text objects
        """
        rich_text = []

        # Pattern for markdown links: [text](url)
        link_pattern = r'\[([^\]]+)\]\(([^)]+)\)'

        last_end = 0
        for match in re.finditer(link_pattern, text):
            # Add text before the link (split if needed)
            if match.start() > last_end:
                plain_text = text[last_end:match.start()]
                if plain_text:
                    rich_text.extend(self._split_text_content(plain_text))

            # Add the link (links are typically short, but check anyway)
            link_text = match.group(1)
            link_url = match.group(2)
            if len(link_text) > self.MAX_RICH_TEXT_LENGTH:
                # Link text too long - split it (but this breaks the link)
                # Better to just truncate or skip the link
                rich_text.extend(self._split_text_content(link_text))
            else:
                rich_text.append({
                    "type": "text",
                    "text": {
                        "content": link_text,
                        "link": {"url": link_url}
                    }
                })

            last_end = match.end()

        # Add remaining text after last link (split if needed)
        if last_end < len(text):
            remaining = text[last_end:]
            if remaining:
                rich_text.extend(self._split_text_content(remaining))

        # If no links found, return split text
        if not rich_text:
            rich_text = self._split_text_content(text)

        return rich_text

    def _build_heading(self, node: MarkdownNode) -> dict[str, Any]:
        """Build heading block."""
        # Notion supports heading_1, heading_2, heading_3
        level = min(node.level, 3)
        heading_type = f"heading_{level}"

        return {
            "type": heading_type,
            heading_type: {"rich_text": self._split_text_content(node.content)},
        }

    def _build_paragraph(self, node: MarkdownNode) -> dict[str, Any]:
        """Build paragraph block."""
        return {
            "type": "paragraph",
            "paragraph": {"rich_text": self._parse_markdown_links(node.content)},
        }

    def _build_code(self, node: MarkdownNode) -> dict[str, Any]:
        """Build code block."""
        language = node.metadata.get("language", "plain text")

        return {
            "type": "code",
            "code": {
                "rich_text": self._split_text_content(node.content),
                "language": language or "plain text",
            },
        }

    def _build_list(self, node: MarkdownNode) -> list[dict[str, Any]]:
        """Build list items."""
        blocks = []

        for child in node.children:
            if child.type == "checkbox":
                blocks.append(self._build_checkbox(child))
            elif child.type == "list_item":
                if node.type == "ordered_list":
                    blocks.append(self._build_numbered_list_item(child))
                else:
                    blocks.append(self._build_bulleted_list_item(child))

        return blocks

    def _build_checkbox(self, node: MarkdownNode) -> dict[str, Any]:
        """Build to-do checkbox block."""
        checked = node.metadata.get("checked", False)

        return {
            "type": "to_do",
            "to_do": {
                "rich_text": self._split_text_content(node.content),
                "checked": checked,
            },
        }

    def _build_bulleted_list_item(self, node: MarkdownNode) -> dict[str, Any]:
        """Build bulleted list item block."""
        return {
            "type": "bulleted_list_item",
            "bulleted_list_item": {"rich_text": self._parse_markdown_links(node.content)},
        }

    def _build_numbered_list_item(self, node: MarkdownNode) -> dict[str, Any]:
        """Build numbered list item block."""
        return {
            "type": "numbered_list_item",
            "numbered_list_item": {"rich_text": self._parse_markdown_links(node.content)},
        }


def main():
    """CLI for testing builder."""
    import sys
    import json
    from markdown_parser import MarkdownParser

    if len(sys.argv) < 2:
        print("Usage: notion_builder.py <plan-file.md>")
        sys.exit(1)

    parser = MarkdownParser()
    plan = parser.parse_file(sys.argv[1])

    builder = NotionBlockBuilder()
    blocks = builder.build_blocks(plan.ast[:10])  # First 10 nodes only

    print(f"Generated {len(blocks)} Notion blocks from first 10 AST nodes:")
    print(json.dumps(blocks, indent=2))


if __name__ == "__main__":
    main()
