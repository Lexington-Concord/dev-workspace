#!/usr/bin/env python3
"""
Injection engine for plug-n-brain.

Queries the knowledge base and formats relevant patterns for injection
into Claude Code conversations via hooks.

Usage:
    # From hook script
    echo '{"tool_name": "Edit", "tool_input": {"file_path": "/path/to/file.py"}}' | python injector.py

    # Direct CLI
    python injector.py --file /path/to/file.py --context "writing validators"
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

# Add lib directory to path for imports
lib_dir = Path(__file__).parent
if str(lib_dir) not in sys.path:
    sys.path.insert(0, str(lib_dir))

from indexer import KnowledgeIndex  # noqa: E402 - import after sys.path modification
from scorer import rank_entries  # noqa: E402

# Constants
DEFAULT_MAX_ENTRIES = 5
DEFAULT_MIN_SCORE = 0.5
COMPACT_RULE_MAX_LENGTH = 80


def extract_keywords_from_path(file_path: str) -> list[str]:
    """Extract contextual keywords from a file path.

    Args:
        file_path: Path to the file being edited.

    Returns:
        List of keywords derived from the path.
    """
    keywords: list[str] = []
    path = Path(file_path)

    # File extension implies language/type
    ext = path.suffix.lower()
    extension_keywords = {
        ".py": ["python", "type", "annotation"],
        ".ts": ["typescript", "type"],
        ".tsx": ["typescript", "react", "component"],
        ".js": ["javascript"],
        ".jsx": ["javascript", "react", "component"],
    }
    keywords.extend(extension_keywords.get(ext, []))

    # Directory names provide context
    parts = path.parts
    dir_keywords = {
        "tests": ["test", "pytest", "fixture", "mock"],
        "test": ["test", "pytest", "fixture", "mock"],
        "models": ["model", "pydantic", "sqlalchemy", "orm"],
        "schemas": ["schema", "pydantic", "validation"],
        "services": ["service", "business logic"],
        "api": ["api", "endpoint", "http"],
        "routers": ["router", "endpoint", "api", "http"],
        "validators": ["validator", "validation", "pydantic"],
    }

    for part in parts:
        part_lower = part.lower()
        if part_lower in dir_keywords:
            keywords.extend(dir_keywords[part_lower])

    # Filename patterns
    filename = path.stem.lower()
    if filename.startswith("test_") or filename.endswith("_test"):
        keywords.extend(["test", "pytest", "fixture"])

    return list(set(keywords))


def infer_context_from_path(file_path: str) -> str:
    """Infer activity context from file path.

    Args:
        file_path: Path to the file being edited.

    Returns:
        Context description string.
    """
    path = Path(file_path)
    parts = [p.lower() for p in path.parts]
    filename = path.stem.lower()

    # Test files
    if (
        "test" in parts
        or "tests" in parts
        or filename.startswith("test_")
        or filename.endswith("_test")
    ):
        return "when writing tests"

    # Models/schemas
    if "models" in parts or "schemas" in parts:
        return "when defining models"

    # Services
    if "services" in parts:
        return "when writing business logic"

    # API/routers
    if "api" in parts or "routers" in parts:
        return "when writing API endpoints"

    # Validators
    if "validators" in parts or "validation" in parts:
        return "when writing validators"

    return "when writing code"


def format_entry_compact(entry: dict) -> str:
    """Format entry as a single compact line.

    Args:
        entry: Knowledge entry dict.

    Returns:
        Compact formatted string.
    """
    content = entry.get("content", {})
    metadata = entry.get("metadata", {})

    rule = content.get("rule", "")
    ruff_codes = metadata.get("ruff_codes", [])

    # Truncate long rules
    if len(rule) > COMPACT_RULE_MAX_LENGTH:
        rule = rule[: COMPACT_RULE_MAX_LENGTH - 3] + "..."

    # Add ruff codes if present
    code_suffix = ""
    if ruff_codes:
        code_suffix = f" ({', '.join(ruff_codes)})"

    return f"- {rule}{code_suffix}"


def format_entry_detailed(entry: dict) -> str:
    """Format entry with examples for critical rules.

    Args:
        entry: Knowledge entry dict.

    Returns:
        Detailed formatted string with examples.
    """
    content = entry.get("content", {})
    metadata = entry.get("metadata", {})

    rule = content.get("rule", "")
    wrong_example = content.get("wrong_example", "")
    correct_example = content.get("correct_example", "")
    ruff_codes = metadata.get("ruff_codes", [])

    lines = [f"**{rule}**"]

    if ruff_codes:
        lines.append(f"Ruff: {', '.join(ruff_codes)}")

    if wrong_example:
        lines.append("")
        lines.append("❌ Wrong:")
        lines.append("```python")
        lines.append(wrong_example.strip())
        lines.append("```")

    if correct_example:
        lines.append("")
        lines.append("✅ Correct:")
        lines.append("```python")
        lines.append(correct_example.strip())
        lines.append("```")

    return "\n".join(lines)


def format_injection(
    entries: Sequence[tuple[dict, float]],
    detailed_threshold: int = 9,
) -> str:
    """Format entries for injection into conversation.

    Args:
        entries: List of (entry, score) tuples.
        detailed_threshold: Priority threshold for detailed format.

    Returns:
        Formatted injection string.
    """
    if not entries:
        return ""

    lines = ["📌 Quick Reminders:"]

    # Separate high-priority entries that get detailed treatment
    high_priority = []
    normal_entries = []

    for entry, score in entries:
        priority = entry.get("metadata", {}).get("priority", 5)
        if priority >= detailed_threshold:
            high_priority.append((entry, score))
        else:
            normal_entries.append((entry, score))

    # Add compact entries first
    for entry, _ in normal_entries:
        lines.append(format_entry_compact(entry))

    # Add detailed entries for critical rules
    if high_priority:
        lines.append("")
        lines.append("📌 Important Patterns:")
        for entry, _ in high_priority:
            lines.append("")
            lines.append(format_entry_detailed(entry))

    return "\n".join(lines)


def get_relevant_patterns(  # noqa: PLR0913 - many optional params for flexibility
    file_path: str | None = None,
    keywords: Sequence[str] | None = None,
    context: str | None = None,
    ruff_codes: Sequence[str] | None = None,
    max_entries: int = DEFAULT_MAX_ENTRIES,
    min_score: float = DEFAULT_MIN_SCORE,
    knowledge_dir: Path | None = None,
) -> str:
    """Get formatted injection text for relevant patterns.

    Args:
        file_path: Path to file being edited.
        keywords: Additional keywords to search for.
        context: Current activity context.
        ruff_codes: Ruff codes from linting errors.
        max_entries: Maximum entries to include.
        min_score: Minimum relevance score.
        knowledge_dir: Override knowledge directory.

    Returns:
        Formatted injection string.
    """
    # Build search parameters
    search_keywords = list(keywords) if keywords else []
    search_context = context

    if file_path:
        # Extract additional context from path
        path_keywords = extract_keywords_from_path(file_path)
        search_keywords.extend(path_keywords)

        if not search_context:
            search_context = infer_context_from_path(file_path)

    # Get all entries
    index = KnowledgeIndex(knowledge_dir)
    all_entries = index.get_all_entries()

    if not all_entries:
        return ""

    # Score and rank entries
    ranked = rank_entries(
        all_entries,
        target_path=file_path,
        query_keywords=search_keywords,
        current_context=search_context,
        target_ruff_codes=ruff_codes,
        min_score=min_score,
    )

    # Limit to max entries
    top_entries = ranked[:max_entries]

    if not top_entries:
        return ""

    return format_injection(top_entries)


def process_hook_input(input_json: str) -> str:
    """Process hook input and return injection text.

    Args:
        input_json: JSON string from hook stdin.

    Returns:
        Injection text to print.
    """
    try:
        data = json.loads(input_json)
    except json.JSONDecodeError:
        return ""

    tool_name = data.get("tool_name", "")
    tool_input = data.get("tool_input", {})

    # Only process Edit and Write tools
    if tool_name not in ("Edit", "Write"):
        return ""

    file_path = tool_input.get("file_path", "")
    if not file_path:
        return ""

    # Only process Python files for now
    if not file_path.endswith(".py"):
        return ""

    return get_relevant_patterns(file_path=file_path)


def main() -> int:
    """Main entry point for CLI and hook usage."""
    parser = argparse.ArgumentParser(
        description="Inject relevant coding patterns before Edit/Write operations",
    )

    parser.add_argument(
        "--file",
        "-f",
        help="File path being edited",
    )
    parser.add_argument(
        "--context",
        "-c",
        help="Current activity context",
    )
    parser.add_argument(
        "--keywords",
        "-k",
        nargs="+",
        help="Additional keywords to search for",
    )
    parser.add_argument(
        "--ruff-codes",
        "-r",
        nargs="+",
        help="Ruff codes from linting errors",
    )
    parser.add_argument(
        "--max-entries",
        "-m",
        type=int,
        default=DEFAULT_MAX_ENTRIES,
        help=f"Maximum entries to show (default: {DEFAULT_MAX_ENTRIES})",
    )
    parser.add_argument(
        "--min-score",
        type=float,
        default=DEFAULT_MIN_SCORE,
        help=f"Minimum relevance score (default: {DEFAULT_MIN_SCORE})",
    )
    parser.add_argument(
        "--json",
        "-j",
        action="store_true",
        help="Read JSON from stdin (hook mode)",
    )
    parser.add_argument(
        "--knowledge-dir",
        type=Path,
        help="Override knowledge directory path",
    )

    args = parser.parse_args()

    # Hook mode: read from stdin
    if args.json:
        input_data = sys.stdin.read().strip()
        if input_data:
            output = process_hook_input(input_data)
            if output:
                # Print to stderr so it appears in conversation
                print(output, file=sys.stderr)
                return 0
        return 0

    # CLI mode: use arguments
    if not args.file and not args.keywords:
        parser.error("Please provide --file or --keywords")

    output = get_relevant_patterns(
        file_path=args.file,
        keywords=args.keywords,
        context=args.context,
        ruff_codes=args.ruff_codes,
        max_entries=args.max_entries,
        min_score=args.min_score,
        knowledge_dir=args.knowledge_dir,
    )

    if output:
        print(output)
        return 0

    print("No relevant patterns found", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
