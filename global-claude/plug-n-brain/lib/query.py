#!/usr/bin/env python3
"""
CLI tool for querying the plug-n-brain knowledge base.

Usage:
    python query.py "type annotations"
    python query.py --keyword "Any"
    python query.py --file "*.py"
    python query.py --limit 5 "error handling"
    python query.py --json "pydantic"
    python query.py --compact "validators"
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Constants
KEYWORD_PREVIEW_LIMIT = 5

# Add lib directory to path for imports
lib_dir = Path(__file__).parent
if str(lib_dir) not in sys.path:
    sys.path.insert(0, str(lib_dir))

from indexer import KnowledgeIndex  # noqa: E402 - import after sys.path modification


def format_entry_full(entry: dict, index: int) -> str:
    """Format an entry for full display.

    Args:
        entry: The knowledge entry to format.
        index: The 1-based index for display.

    Returns:
        Formatted string representation.
    """
    lines: list[str] = []

    priority = entry.get("metadata", {}).get("priority", 0)
    path = entry.get("_path", "unknown")

    lines.append(f"{index}. [Priority {priority}] {path}")

    # Rule (main description)
    rule = entry.get("rule", "")
    if rule:
        lines.append(f"   Rule: {rule}")

    # Ruff code if present
    ruff = entry.get("metadata", {}).get("ruff_code")
    if ruff:
        lines.append(f"   Ruff: {ruff}")

    # Mypy code if present
    mypy = entry.get("metadata", {}).get("mypy_code")
    if mypy:
        lines.append(f"   Mypy: {mypy}")

    # Keywords preview
    keywords = entry.get("triggers", {}).get("keywords", [])
    if keywords:
        preview = ", ".join(keywords[:KEYWORD_PREVIEW_LIMIT])
        if len(keywords) > KEYWORD_PREVIEW_LIMIT:
            preview += f" (+{len(keywords) - KEYWORD_PREVIEW_LIMIT} more)"
        lines.append(f"   Keywords: {preview}")

    return "\n".join(lines)


def format_entry_compact(entry: dict) -> str:
    """Format an entry for compact one-line display.

    Args:
        entry: The knowledge entry to format.

    Returns:
        Single-line formatted string.
    """
    priority = entry.get("metadata", {}).get("priority", 0)
    path = entry.get("_path", "unknown")
    rule = entry.get("rule", "")

    # Truncate rule if too long
    max_rule_len = 60
    if len(rule) > max_rule_len:
        rule = rule[: max_rule_len - 3] + "..."

    return f"[{priority}] {path}: {rule}"


def run_query(  # noqa: PLR0913, PLR0912, C901 - CLI function with many options
    query: str | None = None,
    keyword: str | None = None,
    file_pattern: str | None = None,
    limit: int | None = None,
    output_json: bool = False,
    compact: bool = False,
    knowledge_dir: Path | None = None,
) -> int:
    """Run a search query and print results.

    Args:
        query: General search query.
        keyword: Keyword-specific search.
        file_pattern: File pattern search.
        limit: Maximum number of results.
        output_json: Output as JSON.
        compact: Output in compact format.
        knowledge_dir: Override knowledge directory path.

    Returns:
        Exit code (0 for success, 1 for no results).
    """
    index = KnowledgeIndex(knowledge_dir)

    # Determine search type and execute
    if keyword:
        results = index.search_by_keyword(keyword)
        search_desc = f'keyword "{keyword}"'
    elif file_pattern:
        results = index.search_by_file_pattern(file_pattern)
        search_desc = f'file pattern "{file_pattern}"'
    elif query:
        results = index.search_all(query)
        search_desc = f'"{query}"'
    else:
        no_query_msg = "No search query provided"
        print(no_query_msg, file=sys.stderr)
        return 1

    # Apply limit
    if limit and limit > 0:
        results = results[:limit]

    # Handle no results
    if not results:
        if output_json:
            print(json.dumps({"query": search_desc, "count": 0, "results": []}))
        else:
            print(f"No entries found for {search_desc}")
        return 0

    # Output results
    if output_json:
        output = {
            "query": search_desc,
            "count": len(results),
            "results": results,
        }
        print(json.dumps(output, indent=2))
    elif compact:
        for entry in results:
            print(format_entry_compact(entry))
    else:
        print(f"Found {len(results)} entries for {search_desc}:\n")
        for i, entry in enumerate(results, 1):
            print(format_entry_full(entry, i))
            if i < len(results):
                print()

    return 0


def main() -> None:
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        description="Query the plug-n-brain knowledge base",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python query.py "type annotations"
  python query.py --keyword "Any"
  python query.py --file "*.py"
  python query.py --limit 5 "error handling"
  python query.py --json "pydantic"
  python query.py --compact "validators"
        """,
    )

    parser.add_argument(
        "query",
        nargs="?",
        help="General search query (searches all fields)",
    )
    parser.add_argument(
        "--keyword",
        "-k",
        help="Search by keyword only",
    )
    parser.add_argument(
        "--file",
        "-f",
        dest="file_pattern",
        help="Search by file pattern only",
    )
    parser.add_argument(
        "--limit",
        "-l",
        type=int,
        help="Maximum number of results to return",
    )
    parser.add_argument(
        "--json",
        "-j",
        action="store_true",
        dest="output_json",
        help="Output results as JSON",
    )
    parser.add_argument(
        "--compact",
        "-c",
        action="store_true",
        help="Output one line per result",
    )
    parser.add_argument(
        "--knowledge-dir",
        type=Path,
        help="Override knowledge directory path",
    )

    args = parser.parse_args()

    # Validate that at least one search parameter is provided
    if not args.query and not args.keyword and not args.file_pattern:
        parser.error("Please provide a search query, --keyword, or --file pattern")

    exit_code = run_query(
        query=args.query,
        keyword=args.keyword,
        file_pattern=args.file_pattern,
        limit=args.limit,
        output_json=args.output_json,
        compact=args.compact,
        knowledge_dir=args.knowledge_dir,
    )

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
