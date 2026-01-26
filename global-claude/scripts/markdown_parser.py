#!/usr/bin/env python3
"""
Markdown parser for Claude plan files.

Parses markdown with YAML frontmatter into an AST suitable for Notion conversion.
"""

import re
import yaml
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class MarkdownNode:
    """Base class for all markdown AST nodes."""

    type: str
    content: str = ""
    level: int = 0
    children: list["MarkdownNode"] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ParsedPlan:
    """Parsed plan with frontmatter and content AST."""

    frontmatter: dict[str, Any]
    title: str
    ast: list[MarkdownNode]
    raw_content: str


class MarkdownParser:
    """Parse markdown plans into AST."""

    def __init__(self) -> None:
        self.heading_pattern = re.compile(r"^(#{1,6})\s+(.+)$")
        self.list_item_pattern = re.compile(r"^(\s*)([-*+]|\d+\.)\s+(.+)$")
        self.code_fence_pattern = re.compile(r"^```(\w*)$")
        self.checkbox_pattern = re.compile(r"^\s*([-*+]|\d+\.)\s+\[([xX ])\]\s+(.+)$")

    def parse_file(self, file_path: Path | str) -> ParsedPlan:
        """Parse a markdown file with frontmatter."""
        path = Path(file_path)
        with open(path) as f:
            content = f.read()
        return self.parse(content)

    def parse(self, content: str) -> ParsedPlan:
        """Parse markdown content string."""
        # Extract frontmatter - use simple string operations to avoid regex backtracking
        frontmatter = {}
        markdown_content = content

        if content.startswith("---\n"):
            # Find the closing --- on its own line
            lines = content.split("\n")
            if len(lines) > 2:
                # Look for closing --- in first 200 lines (frontmatter can include execution_history)
                for i in range(1, min(len(lines), 200)):
                    if lines[i] == "---":
                        # Found closing delimiter
                        frontmatter_raw = "\n".join(lines[1:i])
                        markdown_content = "\n".join(lines[i + 1:])
                        try:
                            frontmatter = yaml.safe_load(frontmatter_raw) or {}
                        except yaml.YAMLError:
                            frontmatter = {}
                        break

        # Parse markdown to AST
        ast = self._parse_markdown(markdown_content)

        # Extract title from headers or frontmatter
        title = self._extract_title(ast, frontmatter)

        return ParsedPlan(
            frontmatter=frontmatter, title=title, ast=ast, raw_content=markdown_content
        )

    def _parse_markdown(self, content: str) -> list[MarkdownNode]:
        """Parse markdown content into AST."""
        lines = content.split("\n")
        nodes: list[MarkdownNode] = []
        i = 0

        while i < len(lines):
            line = lines[i]

            # Skip empty lines at start of blocks
            if not line.strip() and not nodes:
                i += 1
                continue

            # Code fence
            code_match = self.code_fence_pattern.match(line)
            if code_match:
                code_node, lines_consumed = self._parse_code_block(lines, i)
                if code_node:
                    nodes.append(code_node)
                i += lines_consumed
                continue

            # Heading
            heading_match = self.heading_pattern.match(line)
            if heading_match:
                level = len(heading_match.group(1))
                text = heading_match.group(2)
                nodes.append(
                    MarkdownNode(type="heading", content=text, level=level)
                )
                i += 1
                continue

            # List or checkbox
            list_match = self.list_item_pattern.match(line)
            checkbox_match = self.checkbox_pattern.match(line)

            if checkbox_match or list_match:
                list_node, lines_consumed = self._parse_list(lines, i)
                if list_node:
                    nodes.append(list_node)
                i += lines_consumed
                continue

            # Paragraph (accumulate until empty line or special block)
            if line.strip():
                paragraph_node, lines_consumed = self._parse_paragraph(lines, i)
                if paragraph_node:
                    nodes.append(paragraph_node)
                i += lines_consumed
                continue

            i += 1

        return nodes

    def _parse_code_block(
        self, lines: list[str], start: int
    ) -> tuple[MarkdownNode | None, int]:
        """Parse a code block."""
        fence_match = self.code_fence_pattern.match(lines[start])
        if not fence_match:
            return None, 0

        language = fence_match.group(1) or ""
        code_lines = []
        i = start + 1

        while i < len(lines):
            if self.code_fence_pattern.match(lines[i]):
                # Found closing fence
                code_content = "\n".join(code_lines)
                return (
                    MarkdownNode(
                        type="code", content=code_content, metadata={"language": language}
                    ),
                    i + 1 - start,
                )
            code_lines.append(lines[i])
            i += 1

        # No closing fence found - consume all remaining lines as unclosed code block
        code_content = "\n".join(code_lines)
        return (
            MarkdownNode(
                type="code", content=code_content, metadata={"language": language}
            ),
            i - start,
        )

    def _parse_list(self, lines: list[str], start: int) -> tuple[MarkdownNode | None, int]:
        """Parse a list (ordered, unordered, or checklist)."""
        items: list[MarkdownNode] = []
        i = start
        base_indent = self._get_indent(lines[start])

        while i < len(lines):
            line = lines[i]

            if not line.strip():
                # Empty line ends list
                break

            indent = self._get_indent(line)

            # Check if still part of list
            if indent < base_indent and line.strip():
                break

            # Checkbox item
            checkbox_match = self.checkbox_pattern.match(line)
            if checkbox_match:
                checked = checkbox_match.group(2).lower() == "x"
                text = checkbox_match.group(3)
                items.append(
                    MarkdownNode(
                        type="checkbox",
                        content=text,
                        metadata={"checked": checked, "indent": indent},
                    )
                )
                i += 1
                continue

            # Regular list item
            list_match = self.list_item_pattern.match(line)
            if list_match:
                text = list_match.group(3)
                items.append(
                    MarkdownNode(
                        type="list_item", content=text, metadata={"indent": indent}
                    )
                )
                i += 1
                continue

            # Not a list item anymore
            break

        if not items:
            return None, 0

        # Determine list type
        first_line = lines[start]
        if self.checkbox_pattern.match(first_line):
            list_type = "checklist"
        elif re.match(r"^\s*\d+\.", first_line):
            list_type = "ordered_list"
        else:
            list_type = "unordered_list"

        list_node = MarkdownNode(type=list_type, children=items)
        return list_node, i - start

    def _parse_paragraph(self, lines: list[str], start: int) -> tuple[MarkdownNode | None, int]:
        """Parse a paragraph (text until empty line or special block)."""
        paragraph_lines = []
        i = start

        while i < len(lines):
            line = lines[i]

            # Empty line ends paragraph
            if not line.strip():
                break

            # Special blocks end paragraph
            if (
                self.heading_pattern.match(line)
                or self.code_fence_pattern.match(line)
                or self.list_item_pattern.match(line)
                or self.checkbox_pattern.match(line)
            ):
                break

            paragraph_lines.append(line)
            i += 1

        if not paragraph_lines:
            return None, 0

        content = "\n".join(paragraph_lines)
        return MarkdownNode(type="paragraph", content=content), i - start

    def _get_indent(self, line: str) -> int:
        """Get indentation level of a line."""
        return len(line) - len(line.lstrip())

    def _extract_title(self, ast: list[MarkdownNode], frontmatter: dict[str, Any] | None = None) -> str:
        """Extract title from AST or frontmatter.

        Extraction priority:
        1. First H1 header (preferred)
        2. First H2/H3/H4 header (fallback for sub-plans)
        3. Frontmatter 'title' field
        4. Frontmatter 'sub_plan_id' field (convert to title case)
        5. "Untitled Plan" (last resort)
        """
        # Try to find first H1 (preferred)
        for node in ast:
            if node.type == "heading" and node.level == 1:
                return node.content

        # Fallback: Try H2/H3/H4 headers (for sub-plans)
        for node in ast:
            if node.type == "heading" and node.level in (2, 3, 4):
                return node.content

        # Fallback: Try frontmatter fields
        if frontmatter:
            if title := frontmatter.get("title"):
                return title

            if sub_plan_id := frontmatter.get("sub_plan_id"):
                # Convert kebab-case to Title Case (e.g., "phase-2-setup" → "Phase 2 Setup")
                return sub_plan_id.replace("-", " ").title()

        return "Untitled Plan"

    def suggest_plan_name(self, parsed: ParsedPlan) -> str:
        """Suggest a descriptive plan name from content."""
        title = parsed.title

        # Extract meaningful words from title
        # Remove common prefixes
        title = re.sub(r"^Plan:\s*", "", title, flags=re.IGNORECASE)
        title = re.sub(r"^Project:\s*", "", title, flags=re.IGNORECASE)

        # Convert to kebab-case
        # Replace spaces and special chars with hyphens
        name = re.sub(r"[^\w\s-]", "", title.lower())
        name = re.sub(r"[-\s]+", "-", name)
        name = name.strip("-")

        # Simplify if too long
        if len(name) > 50:
            # Take first 3-4 meaningful words
            words = name.split("-")
            name = "-".join(words[:4])

        return name or "untitled-plan"


def main():
    """CLI for testing parser."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: markdown_parser.py <plan-file.md>")
        sys.exit(1)

    parser = MarkdownParser()
    plan = parser.parse_file(sys.argv[1])

    print(f"Title: {plan.title}")
    print(f"Suggested name: {parser.suggest_plan_name(plan)}")
    print(f"Frontmatter: {plan.frontmatter}")
    print(f"\nAST ({len(plan.ast)} top-level nodes):")

    for i, node in enumerate(plan.ast):
        print(f"  {i+1}. {node.type} - {node.content[:60]}...")
        if node.children:
            print(f"     ({len(node.children)} children)")


if __name__ == "__main__":
    main()
