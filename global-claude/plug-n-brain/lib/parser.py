#!/usr/bin/env python3
"""Parser to convert PYTHON-PATTERNS.md to JSON knowledge entries.

This parser extracts coding patterns/rules from a markdown file and converts
them to structured JSON entries for the plug-n-brain knowledge base.

Usage:
    python lib/parser.py /path/to/PYTHON-PATTERNS.md

Output:
    Individual JSON files in knowledge/python/ directory
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator

# Constants
DEFAULT_PRIORITY = 5
DEFAULT_CONFIDENCE = 0.85
DEFAULT_ENFORCEMENT = "recommended"
MIN_CONTENT_LENGTH = 30  # Minimum content length for an entry

# Section parsing thresholds
MIN_SECTION_CONTENT_LENGTH = 50  # Minimum length to process a section
MAX_TOC_HEADER_COUNT = 3  # Skip sections with more headers than this (table of contents)
MIN_CODE_BLOCKS_FOR_EXAMPLES = 2  # Need at least this many code blocks to infer examples
MIN_RULE_LENGTH = 20  # Minimum length for a rule extraction
MIN_RULE_NAME_LENGTH = 10  # Minimum length for bullet point rule names
MIN_SCENARIO_ITEM_LENGTH = 15  # Minimum length for scenario items
MIN_SECURITY_ITEM_LENGTH = 5  # Minimum length for security test items
MIN_COVERAGE_ITEM_LENGTH = 10  # Minimum length for coverage requirement items
MIN_CHECK_ITEM_LENGTH = 10  # Minimum length for check pattern items
MIN_HEADER_LEVEL = 2  # Minimum header level to create entries from
ID_PATH_PARTS_MIN = 2  # Minimum parts for category extraction from ID

# Ruff code pattern - matches codes like ANN401, EM101, PLR2004
RUFF_CODE_PATTERN = re.compile(r"\b([A-Z]{1,3}\d{3,4})\b")

# Code block pattern - matches ```python and ``` blocks
CODE_BLOCK_PATTERN = re.compile(r"```(?:python)?\n(.*?)```", re.DOTALL)

# Wrong/correct markers in code comments
WRONG_MARKER_PATTERN = re.compile(r"#\s*[❌✗]\s*(?:WRONG|BAD)", re.IGNORECASE)
CORRECT_MARKER_PATTERN = re.compile(r"#\s*[✅✓]\s*(?:CORRECT|GOOD)", re.IGNORECASE)

# Numbered list item pattern for multi-rule sections
NUMBERED_ITEM_PATTERN = re.compile(r"^###?\s*(\d+)\.\s+(.+)$", re.MULTILINE)

# Bullet point rule pattern - starts with **Bold** text
BULLET_RULE_PATTERN = re.compile(r"^-\s+\*\*([^*]+)\*\*[:\s]*(.*)$", re.MULTILINE)


@dataclass
class CodeExample:
    """Represents a code example with classification."""

    code: str
    is_wrong: bool = False
    is_correct: bool = False


@dataclass
class KnowledgeEntry:
    """Represents a single knowledge entry for the knowledge base."""

    id: str
    rule: str
    reasoning: str = ""
    wrong_example: str = ""
    correct_example: str = ""
    file_patterns: list[str] = field(default_factory=lambda: ["*.py"])
    keywords: list[str] = field(default_factory=list)
    contexts: list[str] = field(default_factory=list)
    priority: int = DEFAULT_PRIORITY
    enforcement: str = DEFAULT_ENFORCEMENT
    confidence: float = DEFAULT_CONFIDENCE
    ruff_codes: list[str] = field(default_factory=list)
    source: str = "PYTHON-PATTERNS.md"

    def to_dict(self) -> dict[str, object]:
        """Convert entry to dictionary format for JSON serialization."""
        return {
            "id": self.id,
            "triggers": {
                "file_patterns": self.file_patterns,
                "keywords": self.keywords,
                "contexts": self.contexts,
            },
            "content": {
                "rule": self.rule,
                "reasoning": self.reasoning,
                "wrong_example": self.wrong_example,
                "correct_example": self.correct_example,
            },
            "metadata": {
                "priority": self.priority,
                "enforcement": self.enforcement,
                "confidence": self.confidence,
                "source": self.source,
                "ruff_codes": self.ruff_codes,
            },
        }


@dataclass
class Section:
    """Represents a parsed section from the markdown file."""

    level: int
    title: str
    content: str
    parent_title: str = ""
    code_blocks: list[CodeExample] = field(default_factory=list)
    ruff_codes: list[str] = field(default_factory=list)


def slugify(text: str) -> str:
    """Convert text to a URL-friendly slug."""
    # Remove special characters and convert to lowercase
    slug = re.sub(r"[^\w\s-]", "", text.lower())
    # Replace spaces and multiple dashes with single dash
    slug = re.sub(r"[-\s]+", "-", slug)
    return slug.strip("-")


def extract_ruff_codes(text: str) -> list[str]:
    """Extract ruff codes from text (e.g., ANN401, EM101)."""
    codes = RUFF_CODE_PATTERN.findall(text)
    # Filter to only include known ruff code prefixes
    valid_prefixes = {
        "A", "ANN", "ARG", "B", "BLE", "C", "C4", "COM", "D", "DTZ", "E",
        "EM", "ERA", "EXE", "F", "FA", "FBT", "FLY", "G", "I", "ICN", "INP",
        "INT", "ISC", "LOG", "N", "NPY", "PD", "PERF", "PGH", "PIE", "PL",
        "PLC", "PLE", "PLR", "PLW", "PT", "PTH", "PYI", "Q", "RET", "RSE",
        "RUF", "S", "SIM", "SLF", "SLOT", "T", "T10", "T20", "TCH", "TD",
        "TID", "TRY", "UP", "W", "YTT",
    }
    result = []
    for code in codes:
        # Extract prefix (letters before numbers)
        prefix_match = re.match(r"([A-Z]+)", code)
        if prefix_match and prefix_match.group(1) in valid_prefixes:
            result.append(code)
    return list(set(result))


def classify_code_block(code: str) -> CodeExample:
    """Classify a code block as wrong, correct, or unclassified."""
    is_wrong = bool(WRONG_MARKER_PATTERN.search(code))
    is_correct = bool(CORRECT_MARKER_PATTERN.search(code))
    return CodeExample(code=code, is_wrong=is_wrong, is_correct=is_correct)


def extract_code_blocks(text: str) -> list[CodeExample]:
    """Extract and classify code blocks from text."""
    blocks = CODE_BLOCK_PATTERN.findall(text)
    return [classify_code_block(block) for block in blocks]


def parse_sections(content: str) -> Iterator[Section]:
    """Parse markdown content into sections."""
    # Split by headers
    header_pattern = re.compile(r"^(#{1,4})\s+(.+)$", re.MULTILINE)

    matches = list(header_pattern.finditer(content))

    if not matches:
        return

    parent_titles: dict[int, str] = {}

    for i, match in enumerate(matches):
        level = len(match.group(1))
        title = match.group(2).strip()

        # Get content until next header
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(content)
        section_content = content[start:end].strip()

        # Track parent titles for hierarchy
        parent_titles[level] = title
        parent_title = parent_titles.get(level - 1, "")

        # Extract code blocks and ruff codes
        code_blocks = extract_code_blocks(section_content)
        ruff_codes = extract_ruff_codes(section_content)

        yield Section(
            level=level,
            title=title,
            content=section_content,
            parent_title=parent_title,
            code_blocks=code_blocks,
            ruff_codes=ruff_codes,
        )


def extract_keywords(text: str) -> list[str]:
    """Extract relevant keywords from text for triggering."""
    keywords = []

    # Technical terms grouped by domain
    tech_patterns = [
        # Async/concurrency
        r"\b(async|await|asyncio|gather|concurrent)\b",
        # Testing
        r"\b(pytest|test|fixture|mock|patch|mocker|assert)\b",
        # Pydantic/validation
        r"\b(pydantic|validator|ValidationInfo|field_validator|BaseModel)\b",
        # Database/ORM
        r"\b(sqlalchemy|session|database|db|query|orm|model|migration)\b",
        # Error handling
        r"\b(exception|error|raise|try|except|catch|traceback)\b",
        # Type system
        r"\b(type|annotation|hint|typing|Any|object|Union|Optional)\b",
        # Testing utilities
        r"\b(mock|patch|mocker|fixture|parametrize)\b",
        # Code quality
        r"\b(constant|magic|number|literal|hardcoded)\b",
        # Enums
        r"\b(enum|StrEnum|IntEnum|Enum)\b",
        # Linting/suppression
        r"\b(noqa|suppress|ignore|ruff|mypy|lint)\b",
        # JSON/data
        r"\b(JSONB|JSON|dict|list|serialize)\b",
        # Pagination
        r"\b(pagination|cursor|token|page|offset|limit)\b",
        # Database indexing
        r"\b(index|query|WHERE|SELECT|JOIN)\b",
        # Architecture layers
        r"\b(service|layer|endpoint|API|router|controller)\b",
        # Security
        r"\b(security|path|traversal|validation|sanitize|escape)\b",
        # Python specifics
        r"\b(decorator|context|manager|generator|iterator)\b",
        # HTTP
        r"\b(http|request|response|status|header)\b",
        # Dependencies
        r"\b(import|dependency|module|package|stdlib)\b",
        # Coverage/testing
        r"\b(coverage|unittest|integration|unit)\b",
    ]

    for pattern in tech_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        keywords.extend([m.lower() for m in matches])

    return list(set(keywords))


def extract_contexts(title: str, content: str) -> list[str]:
    """Extract context clues for when a rule applies."""
    contexts = []

    # Common context patterns
    context_patterns = [
        (r"when\s+(\w+(?:\s+\w+){0,5})", "when {0}"),
        (r"for\s+(\w+(?:\s+\w+){0,3})", "for {0}"),
        (r"if\s+(\w+(?:\s+\w+){0,3})", "if {0}"),
        (r"during\s+(\w+(?:\s+\w+){0,3})", "during {0}"),
        (r"in\s+(\w+\s+(?:tests?|code|functions?|methods?))", "in {0}"),
    ]

    text = f"{title} {content}".lower()

    for pattern, template in context_patterns:
        matches = re.findall(pattern, text)
        for match in matches[:2]:  # Limit to 2 per pattern
            contexts.append(template.format(match))

    # Add title-based context
    title_lower = title.lower()
    if "test" in title_lower:
        contexts.append("when writing tests")
    if "async" in title_lower:
        contexts.append("when writing async code")
    if "database" in title_lower or "db" in title_lower:
        contexts.append("when working with databases")
    if "security" in title_lower:
        contexts.append("when handling security-sensitive code")
    if "error" in title_lower or "exception" in title_lower:
        contexts.append("when handling errors")

    return list(set(contexts))[:5]  # Limit to 5 contexts


def determine_priority(title: str, content: str) -> int:
    """Determine priority based on content indicators."""
    text = f"{title} {content}".lower()

    # Critical indicators
    if any(
        indicator in text
        for indicator in ["critical", "never", "always", "must", "mandatory"]
    ):
        return 9

    # Important indicators
    if any(
        indicator in text
        for indicator in ["important", "should", "required", "security"]
    ):
        return 7

    # Standard recommendations
    if any(
        indicator in text for indicator in ["prefer", "recommend", "good practice"]
    ):
        return 5

    # Optional/style
    if any(indicator in text for indicator in ["optional", "consider", "may"]):
        return 3

    return DEFAULT_PRIORITY


def determine_enforcement(title: str, content: str) -> str:
    """Determine enforcement level based on content."""
    text = f"{title} {content}".lower()

    if any(word in text for word in ["never", "always", "must", "critical"]):
        return "strict"
    if any(word in text for word in ["should", "required", "important"]):
        return "recommended"
    return "advisory"


def extract_reasoning(content: str) -> str:
    """Extract the reasoning/why section from content."""
    # Look for explicit why sections
    why_patterns = [
        r"\*\*Why[:\s]?\*\*\s*([^\n]+(?:\n(?![\*#-]).*)*)",
        r"\*\*Why this matters[:\s]?\*\*\s*([^\n]+(?:\n(?![\*#-]).*)*)",
        r"\*\*Benefits[:\s]?\*\*\s*([^\n]+(?:\n(?![\*#-]).*)*)",
        r"\*\*Impact[:\s]?\*\*\s*([^\n]+(?:\n(?![\*#-]).*)*)",
    ]

    for pattern in why_patterns:
        match = re.search(pattern, content, re.IGNORECASE)
        if match:
            return match.group(1).strip()

    # Look for list items under "Why:"
    why_list_pattern = r"\*\*Why:\*\*\s*\n((?:\s*-\s+[^\n]+\n?)+)"
    match = re.search(why_list_pattern, content)
    if match:
        return match.group(1).strip()

    return ""


def _extract_code_examples(section: Section) -> tuple[str, str]:
    """Extract wrong and correct code examples from a section.

    Args:
        section: The parsed section.

    Returns:
        Tuple of (wrong_example, correct_example).
    """
    wrong_example = ""
    correct_example = ""

    # First try classified blocks
    for block in section.code_blocks:
        if block.is_wrong and not wrong_example:
            wrong_example = block.code
        elif block.is_correct and not correct_example:
            correct_example = block.code

    # If no classified blocks, try to infer from context
    if not wrong_example and not correct_example and len(section.code_blocks) >= MIN_CODE_BLOCKS_FOR_EXAMPLES:
        content_lower = section.content.lower()
        if "wrong" in content_lower or "bad" in content_lower:
            wrong_example = section.code_blocks[0].code
        if "correct" in content_lower or "good" in content_lower:
            correct_example = (
                section.code_blocks[1].code
                if len(section.code_blocks) > 1
                else section.code_blocks[0].code
            )

    return wrong_example, correct_example


def _extract_rule_text(section: Section) -> str:
    """Extract the rule text from a section.

    Args:
        section: The parsed section.

    Returns:
        Rule text string.
    """
    rule_patterns = [
        r"\*\*([^*]+)\*\*",  # Bold text
        r"^([^#\n*`-][^\n]+)",  # First non-special line
    ]

    for pattern in rule_patterns:
        match = re.search(pattern, section.content)
        if match:
            potential_rule = match.group(1).strip()
            if len(potential_rule) > MIN_RULE_LENGTH:
                return potential_rule

    return section.title


def create_entry_from_section(
    section: Section,
    category: str,
) -> KnowledgeEntry | None:
    """Create a knowledge entry from a parsed section."""
    # Skip sections that are just headers or too short
    if len(section.content) < MIN_SECTION_CONTENT_LENGTH:
        return None

    # Skip table-of-contents style sections
    if section.content.count("##") > MAX_TOC_HEADER_COUNT:
        return None

    entry_id = f"python/{slugify(category)}/{slugify(section.title)}"
    wrong_example, correct_example = _extract_code_examples(section)
    rule = _extract_rule_text(section)

    return KnowledgeEntry(
        id=entry_id,
        rule=rule,
        reasoning=extract_reasoning(section.content),
        wrong_example=wrong_example,
        correct_example=correct_example,
        keywords=extract_keywords(section.content),
        contexts=extract_contexts(section.title, section.content),
        priority=determine_priority(section.title, section.content),
        enforcement=determine_enforcement(section.title, section.content),
        ruff_codes=section.ruff_codes,
    )


def extract_bullet_rules(content: str, category: str, parent_title: str) -> list[KnowledgeEntry]:
    """Extract rules from bullet points with bold text."""
    entries: list[KnowledgeEntry] = []

    for match in BULLET_RULE_PATTERN.finditer(content):
        rule_name = match.group(1).strip()
        rule_detail = match.group(2).strip()

        # Skip if too short
        if len(rule_name) < MIN_RULE_NAME_LENGTH:
            continue

        entry_id = f"python/{slugify(category)}/{slugify(parent_title)}-{slugify(rule_name)}"

        # Combine rule name and detail
        full_rule = f"{rule_name}: {rule_detail}" if rule_detail else rule_name

        # Extract keywords and ruff codes from the bullet content
        keywords = extract_keywords(full_rule)
        ruff_codes = extract_ruff_codes(full_rule)

        entry = KnowledgeEntry(
            id=entry_id,
            rule=full_rule,
            keywords=keywords,
            ruff_codes=ruff_codes,
            priority=determine_priority(rule_name, rule_detail),
            enforcement=determine_enforcement(rule_name, rule_detail),
        )
        entries.append(entry)

    return entries


def extract_red_flag_entries(content: str, category: str, parent_title: str) -> list[KnowledgeEntry]:  # noqa: ARG001
    """Extract individual red flags as separate entries."""
    entries: list[KnowledgeEntry] = []

    # Pattern for red flag items: - Custom X, - Premature Y, etc.
    red_flag_pattern = re.compile(
        r"^-\s+(Custom|Premature|Adding|Creating|Using|Making|Building)\s+(.+)$", re.MULTILINE
    )

    for match in red_flag_pattern.finditer(content):
        action = match.group(1)
        detail = match.group(2).strip()

        entry_id = f"python/{slugify(category)}/red-flag-{slugify(action)}-{slugify(detail[:30])}"

        rule = f"Red flag: {action} {detail}"
        keywords = extract_keywords(f"{action} {detail}")
        keywords.append("red flag")
        keywords.append("anti-pattern")

        entry = KnowledgeEntry(
            id=entry_id,
            rule=rule,
            reasoning="This is a common anti-pattern that leads to over-engineering or maintenance issues.",
            keywords=list(set(keywords)),
            priority=7,
            enforcement="recommended",
        )
        entries.append(entry)

    return entries


def extract_scenario_entries(content: str, category: str, parent_title: str) -> list[KnowledgeEntry]:  # noqa: ARG001
    """Extract scenario-specific entries (Valid/Invalid use cases, etc.)."""
    entries: list[KnowledgeEntry] = []

    # Pattern for scenario lists
    scenario_patterns = [
        (r"\*\*Valid use cases:\*\*\s*\n((?:-\s+[^\n]+\n?)+)", "valid-use-case", "Valid use case"),
        (
            r"\*\*Invalid use cases:\*\*\s*\n((?:-\s+[^\n]+\n?)+)",
            "invalid-use-case",
            "Invalid use case (anti-pattern)",
        ),
        (r"\*\*Common valid use cases:\*\*\s*\n((?:-\s+[^\n]+\n?)+)", "valid-use-case", "Valid use case"),
    ]

    for pattern, id_prefix, rule_prefix in scenario_patterns:
        match = re.search(pattern, content, re.IGNORECASE)
        if match:
            items_text = match.group(1)
            items = re.findall(r"-\s+([^\n]+)", items_text)

            for raw_item in items:
                item = raw_item.strip()
                if len(item) < MIN_SCENARIO_ITEM_LENGTH:
                    continue

                entry_id = f"python/{slugify(category)}/{id_prefix}-{slugify(item[:40])}"
                keywords = extract_keywords(item)

                entry = KnowledgeEntry(
                    id=entry_id,
                    rule=f"{rule_prefix}: {item}",
                    keywords=keywords,
                    priority=6 if "valid" in id_prefix else 7,
                    enforcement="advisory" if "valid" in id_prefix else "recommended",
                )
                entries.append(entry)

    return entries


def extract_security_test_entries(content: str, category: str) -> list[KnowledgeEntry]:
    """Extract security validation test requirements."""
    entries: list[KnowledgeEntry] = []

    # Pattern for numbered security test categories
    security_section_pattern = re.compile(
        r"###\s*(\d+)\.\s*([\w\s]+)\s*\((\d+)\+\s*tests\)\s*\n((?:-\s+[^\n]+\n?)+)",
        re.MULTILINE,
    )

    for match in security_section_pattern.finditer(content):
        section_name = match.group(2).strip()
        test_count = match.group(3)
        items_text = match.group(4)

        # Create main entry for this security category
        entry_id = f"python/{slugify(category)}/security-test-{slugify(section_name)}"

        items = re.findall(r"-\s+([^\n]+)", items_text)
        items_list = "\n".join(f"- {item.strip()}" for item in items)

        entry = KnowledgeEntry(
            id=entry_id,
            rule=f"Security testing: {section_name} requires {test_count}+ test cases",
            reasoning=f"Test cases to cover:\n{items_list}",
            keywords=["security", "test", "validation", section_name.lower()],
            contexts=["when testing security-sensitive input validation"],
            priority=9,
            enforcement="strict",
        )
        entries.append(entry)

        # Also create individual entries for each test case type
        for raw_item in items:
            item = raw_item.strip()
            if len(item) < MIN_SECURITY_ITEM_LENGTH:
                continue

            sub_entry_id = f"python/{slugify(category)}/security-test-case-{slugify(item[:40])}"
            sub_entry = KnowledgeEntry(
                id=sub_entry_id,
                rule=f"Security test case: {item}",
                keywords=["security", "test", "validation"],
                contexts=[f"when testing {section_name.lower()}"],
                priority=8,
                enforcement="recommended",
            )
            entries.append(sub_entry)

    return entries


def extract_coverage_requirement_entries(content: str, category: str) -> list[KnowledgeEntry]:
    """Extract test coverage requirements from structured sections."""
    entries: list[KnowledgeEntry] = []

    # Pattern for coverage sections like "API Endpoints (90%+ coverage):"
    coverage_pattern = re.compile(
        r"\*\*([\w\s]+)\s*\((\d+)%\+\s*coverage\):\*\*\s*\n((?:-\s+[^\n]+\n?)+)",
        re.MULTILINE,
    )

    for match in coverage_pattern.finditer(content):
        layer_name = match.group(1).strip()
        coverage_pct = match.group(2)
        items_text = match.group(3)

        entry_id = f"python/{slugify(category)}/coverage-{slugify(layer_name)}"

        items = re.findall(r"-\s+([^\n]+)", items_text)
        requirements = [item.strip() for item in items if len(item.strip()) > MIN_COVERAGE_ITEM_LENGTH]

        entry = KnowledgeEntry(
            id=entry_id,
            rule=f"{layer_name} requires {coverage_pct}%+ test coverage",
            reasoning="Required test scenarios:\n" + "\n".join(f"- {r}" for r in requirements),
            keywords=["coverage", "test", layer_name.lower()],
            contexts=[f"when testing {layer_name.lower()}"],
            priority=8,
            enforcement="strict",
        )
        entries.append(entry)

        # Individual requirement entries
        for req in requirements:
            req_entry_id = f"python/{slugify(category)}/test-requirement-{slugify(req[:40])}"
            req_entry = KnowledgeEntry(
                id=req_entry_id,
                rule=f"Test requirement for {layer_name}: {req}",
                keywords=["test", "coverage", layer_name.lower()],
                priority=7,
                enforcement="recommended",
            )
            entries.append(req_entry)

    return entries


def extract_check_pattern_entries(content: str, category: str) -> list[KnowledgeEntry]:
    """Extract 'Check these sources first' and similar checklist patterns."""
    entries: list[KnowledgeEntry] = []

    # Pattern for numbered check lists
    check_pattern = re.compile(
        r"\*\*Check these sources first:\*\*\s*\n((?:\d+\.\s+[^\n]+\n?)+)",
        re.MULTILINE,
    )

    for match in check_pattern.finditer(content):
        items_text = match.group(1)
        items = re.findall(r"\d+\.\s+([^\n]+)", items_text)

        for i, raw_item in enumerate(items, 1):
            item = raw_item.strip()
            if len(item) < MIN_CHECK_ITEM_LENGTH:
                continue

            entry_id = f"python/{slugify(category)}/check-source-{i}-{slugify(item[:30])}"

            entry = KnowledgeEntry(
                id=entry_id,
                rule=f"Before creating constants, check: {item}",
                keywords=["constant", "stdlib", "dependency", "import"],
                contexts=["when considering creating a new constant"],
                priority=7,
                enforcement="recommended",
            )
            entries.append(entry)

    return entries


def add_entries_if_unique(
    entries: list[KnowledgeEntry],
    new_entries: list[KnowledgeEntry],
    seen_ids: set[str],
) -> None:
    """Add entries to list if their IDs haven't been seen."""
    for entry in new_entries:
        if entry.id not in seen_ids:
            entries.append(entry)
            seen_ids.add(entry.id)


def parse_markdown_to_entries(content: str) -> list[KnowledgeEntry]:
    """Parse markdown content and extract all knowledge entries."""
    entries: list[KnowledgeEntry] = []
    current_category = "general"
    seen_ids: set[str] = set()

    for section in parse_sections(content):
        # Update category based on level 1 headers
        if section.level == 1:
            current_category = section.title
            continue

        # Create entries for level 2-4 headers with content
        if section.level >= MIN_HEADER_LEVEL:
            entry = create_entry_from_section(section, current_category)
            if entry and entry.id not in seen_ids:
                entries.append(entry)
                seen_ids.add(entry.id)

            # Also extract granular entries from bullet points
            bullet_entries = extract_bullet_rules(
                section.content, current_category, section.title
            )
            add_entries_if_unique(entries, bullet_entries, seen_ids)

            # Extract red flags
            if "red flag" in section.content.lower():
                red_flag_entries = extract_red_flag_entries(
                    section.content, current_category, section.title
                )
                add_entries_if_unique(entries, red_flag_entries, seen_ids)

            # Extract valid/invalid use cases
            scenario_entries = extract_scenario_entries(
                section.content, current_category, section.title
            )
            add_entries_if_unique(entries, scenario_entries, seen_ids)

            # Extract security test entries
            if "security" in section.title.lower() or "security" in section.content.lower():
                security_entries = extract_security_test_entries(
                    section.content, current_category
                )
                add_entries_if_unique(entries, security_entries, seen_ids)

            # Extract coverage requirements
            if "coverage" in section.content.lower():
                coverage_entries = extract_coverage_requirement_entries(
                    section.content, current_category
                )
                add_entries_if_unique(entries, coverage_entries, seen_ids)

            # Extract check source patterns
            if "check these" in section.content.lower():
                check_entries = extract_check_pattern_entries(
                    section.content, current_category
                )
                add_entries_if_unique(entries, check_entries, seen_ids)

    return entries


def group_entries_by_category(
    entries: list[KnowledgeEntry],
) -> dict[str, list[KnowledgeEntry]]:
    """Group entries by their category (first path segment after 'python/')."""
    groups: dict[str, list[KnowledgeEntry]] = {}

    for entry in entries:
        # Extract category from ID: python/category/rule-name
        parts = entry.id.split("/")
        category = parts[1] if len(parts) >= ID_PATH_PARTS_MIN else "general"

        if category not in groups:
            groups[category] = []
        groups[category].append(entry)

    return groups


def write_knowledge_files(
    entries: list[KnowledgeEntry],
    output_dir: Path,
) -> dict[str, int]:
    """Write knowledge entries to JSON files organized by category."""
    output_dir.mkdir(parents=True, exist_ok=True)

    groups = group_entries_by_category(entries)
    stats: dict[str, int] = {}

    for category, category_entries in groups.items():
        output_file = output_dir / f"{category}.json"

        # Convert entries to dict format
        data = {
            "category": category,
            "source": "PYTHON-PATTERNS.md",
            "entries": [entry.to_dict() for entry in category_entries],
        }

        with output_file.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        stats[category] = len(category_entries)

    return stats


def main() -> int:
    """Main entry point for the parser."""
    parser = argparse.ArgumentParser(
        description="Parse PYTHON-PATTERNS.md to JSON knowledge entries",
    )
    parser.add_argument(
        "markdown_file",
        type=Path,
        help="Path to the markdown file to parse",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Output directory for JSON files (default: knowledge/python/)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse and show stats without writing files",
    )

    args = parser.parse_args()

    # Validate input file
    if not args.markdown_file.exists():
        msg = f"File not found: {args.markdown_file}"
        print(msg, file=sys.stderr)
        return 1

    # Set default output directory relative to script location
    if args.output_dir is None:
        script_dir = Path(__file__).parent.parent
        args.output_dir = script_dir / "knowledge" / "python"

    # Read and parse markdown
    content = args.markdown_file.read_text(encoding="utf-8")
    entries = parse_markdown_to_entries(content)

    print(f"Parsed {len(entries)} knowledge entries from {args.markdown_file.name}")

    if args.dry_run:
        # Show summary
        groups = group_entries_by_category(entries)
        print("\nEntries by category:")
        for category, category_entries in sorted(groups.items()):
            print(f"  {category}: {len(category_entries)}")

        print("\nSample entries:")
        for entry in entries[:3]:
            print(f"\n  ID: {entry.id}")
            print(f"  Rule: {entry.rule[:80]}...")
            print(f"  Keywords: {entry.keywords[:5]}")
            print(f"  Ruff codes: {entry.ruff_codes}")
    else:
        # Write files
        stats = write_knowledge_files(entries, args.output_dir)
        print(f"\nWrote {len(stats)} category files to {args.output_dir}")
        for category, count in sorted(stats.items()):
            print(f"  {category}.json: {count} entries")

    return 0


if __name__ == "__main__":
    sys.exit(main())
