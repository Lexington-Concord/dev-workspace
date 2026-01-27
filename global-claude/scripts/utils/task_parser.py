"""Task (checkbox) parsing from markdown content.

Provides consistent task extraction across planning scripts.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class Task:
    """Represents a task extracted from markdown content."""

    description: str
    completed: bool
    section: str
    line_number: int


class TaskParser:
    """Parse tasks (checkboxes) from markdown content.

    Handles:
    - Section headers (H1-H6) for context
    - Checkbox items: - [ ] or - [x]
    - Completion markers in headers (✅, COMPLETE)
    - Strikethrough items (skipped as not applicable)

    Usage:
        parser = TaskParser(content)
        tasks = parser.parse()
        for task in tasks:
            print(f"{task.section}: {task.description} ({'done' if task.completed else 'pending'})")
    """

    HEADER_PATTERN = re.compile(r"^#{1,6}\s+(.+)$")
    CHECKBOX_PATTERN = re.compile(r"^\s*[-*+]\s+\[([xX ])\]\s+(.+)$")

    def __init__(self, content: str) -> None:
        """Initialize parser with markdown content.

        Args:
            content: Markdown content to parse (without frontmatter)
        """
        self.content = content
        self.tasks: list[Task] = []
        self.current_section = "General"

    def parse(self) -> list[Task]:
        """Parse all tasks from content.

        Returns:
            List of Task objects found in the content
        """
        self.tasks = []
        self.current_section = "General"

        for line_num, line in enumerate(self.content.split("\n"), start=1):
            self._process_line(line, line_num)

        return self.tasks

    def _process_line(self, line: str, line_num: int) -> None:
        """Process a single line, updating state and extracting tasks."""
        # Check for header
        if header := self.HEADER_PATTERN.match(line):
            self.current_section = self._clean_section(header.group(1))
            return

        # Check for checkbox
        if checkbox := self.CHECKBOX_PATTERN.match(line):
            self._extract_task(checkbox, line_num)

    def _clean_section(self, section: str) -> str:
        """Remove completion markers from section header.

        Args:
            section: Raw section header text

        Returns:
            Cleaned section name without markers
        """
        # Remove "✅ COMPLETE" suffix
        section = re.sub(r"\s*✅\s*COMPLETE\s*$", "", section)
        # Remove standalone "✅" suffix
        section = re.sub(r"\s*✅\s*$", "", section)
        return section.strip()

    def _extract_task(self, match: re.Match, line_num: int) -> None:
        """Extract task from checkbox match.

        Args:
            match: Regex match object from CHECKBOX_PATTERN
            line_num: Line number for the task
        """
        description = match.group(2).strip()

        # Skip strikethrough tasks (not applicable)
        if description.startswith("~~"):
            return

        self.tasks.append(
            Task(
                description=description,
                completed=match.group(1).lower() == "x",
                section=self.current_section,
                line_number=line_num,
            )
        )


def calculate_progress(tasks: list[Task]) -> dict[str, int | float]:
    """Calculate completion statistics from a list of tasks.

    Args:
        tasks: List of Task objects

    Returns:
        Dictionary with total, completed, pending, and progress percentage
    """
    total = len(tasks)
    completed = sum(1 for t in tasks if t.completed)
    pending = total - completed

    return {
        "total": total,
        "completed": completed,
        "pending": pending,
        "progress": round((completed / total * 100) if total > 0 else 0.0, 1),
    }
