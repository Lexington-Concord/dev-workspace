"""
Knowledge base indexer for plug-n-brain.

Scans knowledge/ directory for JSON files and builds an in-memory index
for fast keyword, file pattern, and context searches.
"""

from __future__ import annotations

import json
from fnmatch import fnmatch
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator

# Base path for knowledge directory
KNOWLEDGE_DIR = Path(__file__).parent.parent / "knowledge"


class KnowledgeIndex:
    """In-memory index of knowledge entries for fast searching."""

    def __init__(self, knowledge_dir: Path | None = None) -> None:
        """Initialize the index.

        Args:
            knowledge_dir: Path to knowledge directory. Defaults to
                           the standard knowledge/ location.
        """
        self.knowledge_dir = knowledge_dir or KNOWLEDGE_DIR
        self._entries: list[dict] = []
        self._keyword_index: dict[str, list[int]] = {}
        self._file_pattern_index: dict[str, list[int]] = {}
        self._context_index: dict[str, list[int]] = {}
        self._loaded = False

    def _load_entries(self) -> None:
        """Load all JSON files from knowledge directory."""
        if self._loaded:
            return

        self._entries = []
        self._keyword_index = {}
        self._file_pattern_index = {}
        self._context_index = {}

        if not self.knowledge_dir.exists():
            self._loaded = True
            return

        for json_file in self._iter_json_files():
            try:
                entries = self._load_entry(json_file)
                for entry in entries:
                    self._add_to_index(entry)
            except (json.JSONDecodeError, OSError) as e:
                error_msg = f"Failed to load {json_file}: {e}"
                print(error_msg)

        self._loaded = True

    def _iter_json_files(self) -> Iterator[Path]:
        """Iterate over all JSON files in knowledge directory."""
        yield from self.knowledge_dir.rglob("*.json")

    def _load_entry(self, json_file: Path) -> list[dict]:
        """Load entries from a JSON file.

        Handles both single-entry files and category files with multiple entries.

        Args:
            json_file: Path to the JSON file.

        Returns:
            List of entry dicts with added _path field.
        """
        content = json_file.read_text()
        data = json.loads(content)

        # Add relative path identifier
        rel_path = json_file.relative_to(self.knowledge_dir)
        base_path = str(rel_path.with_suffix(""))

        # Check if this is a category file with an entries array
        if "entries" in data and isinstance(data["entries"], list):
            entries: list[dict] = []
            for entry in data["entries"]:
                entry["_path"] = entry.get("id", base_path)
                entry["_full_path"] = str(json_file)
                entry["_category"] = data.get("category", "")
                entries.append(entry)
            return entries

        # Check if this is an index file (skip it)
        if "categories" in data or "total_entries" in data:
            return []

        # Single entry file
        data["_path"] = base_path
        data["_full_path"] = str(json_file)
        return [data]

    def _add_to_index(self, entry: dict) -> None:
        """Add entry to all indexes.

        Args:
            entry: The knowledge entry to index.
        """
        idx = len(self._entries)
        self._entries.append(entry)

        triggers = entry.get("triggers", {})

        # Index keywords (case-insensitive)
        for keyword in triggers.get("keywords", []):
            key = keyword.lower()
            if key not in self._keyword_index:
                self._keyword_index[key] = []
            self._keyword_index[key].append(idx)

        # Index file patterns
        for pattern in triggers.get("file_patterns", []):
            if pattern not in self._file_pattern_index:
                self._file_pattern_index[pattern] = []
            self._file_pattern_index[pattern].append(idx)

        # Index contexts (case-insensitive)
        for context in triggers.get("contexts", []):
            key = context.lower()
            if key not in self._context_index:
                self._context_index[key] = []
            self._context_index[key].append(idx)

    def _sort_by_priority(self, entries: list[dict]) -> list[dict]:
        """Sort entries by metadata.priority (descending).

        Args:
            entries: List of entries to sort.

        Returns:
            Sorted list with highest priority first.
        """
        return sorted(
            entries,
            key=lambda e: e.get("metadata", {}).get("priority", 0),
            reverse=True,
        )

    def _deduplicate(self, indices: list[int]) -> list[dict]:
        """Convert indices to unique entries.

        Args:
            indices: List of entry indices (may contain duplicates).

        Returns:
            List of unique entries.
        """
        seen: set[int] = set()
        result: list[dict] = []
        for idx in indices:
            if idx not in seen:
                seen.add(idx)
                result.append(self._entries[idx])
        return result

    def search_by_keyword(self, keyword: str) -> list[dict]:
        """Search entries by keyword with partial matching.

        Args:
            keyword: The keyword to search for (case-insensitive).

        Returns:
            List of matching entries sorted by priority.
        """
        self._load_entries()

        keyword_lower = keyword.lower()
        matching_indices: list[int] = []

        for indexed_keyword, indices in self._keyword_index.items():
            # Partial match: query is substring of indexed keyword
            # or indexed keyword is substring of query
            if keyword_lower in indexed_keyword or indexed_keyword in keyword_lower:
                matching_indices.extend(indices)

        entries = self._deduplicate(matching_indices)
        return self._sort_by_priority(entries)

    def search_by_file_pattern(self, pattern: str) -> list[dict]:
        """Search entries by file pattern.

        Matches if the query pattern matches any indexed pattern,
        or if any indexed pattern would match the query as a filename.

        Args:
            pattern: File pattern or filename to match (e.g., "*.py").

        Returns:
            List of matching entries sorted by priority.
        """
        self._load_entries()

        matching_indices: list[int] = []

        for indexed_pattern, indices in self._file_pattern_index.items():
            # Check if patterns match or if indexed pattern matches query as file
            if pattern == indexed_pattern or fnmatch(pattern, indexed_pattern) or fnmatch(indexed_pattern, pattern):
                matching_indices.extend(indices)

        entries = self._deduplicate(matching_indices)
        return self._sort_by_priority(entries)

    def search_by_context(self, context: str) -> list[dict]:
        """Search entries by context with partial matching.

        Args:
            context: The context to search for (case-insensitive).

        Returns:
            List of matching entries sorted by priority.
        """
        self._load_entries()

        context_lower = context.lower()
        matching_indices: list[int] = []

        for indexed_context, indices in self._context_index.items():
            if context_lower in indexed_context or indexed_context in context_lower:
                matching_indices.extend(indices)

        entries = self._deduplicate(matching_indices)
        return self._sort_by_priority(entries)

    def search_all(self, query: str) -> list[dict]:
        """Search across all indexed fields.

        Searches keywords, file patterns, contexts, and also does
        full-text search on rule and content fields.

        Args:
            query: The search query (case-insensitive for text fields).

        Returns:
            List of matching entries sorted by priority.
        """
        self._load_entries()

        query_lower = query.lower()
        matching_indices: list[int] = []

        # Search keywords
        for indexed_keyword, indices in self._keyword_index.items():
            if query_lower in indexed_keyword or indexed_keyword in query_lower:
                matching_indices.extend(indices)

        # Search contexts
        for indexed_context, indices in self._context_index.items():
            if query_lower in indexed_context or indexed_context in query_lower:
                matching_indices.extend(indices)

        # Search file patterns (exact or glob match)
        for indexed_pattern, indices in self._file_pattern_index.items():
            if query_lower in indexed_pattern.lower():
                matching_indices.extend(indices)

        # Full-text search on entry content
        self._search_entry_content(query_lower, matching_indices)

        entries = self._deduplicate(matching_indices)
        return self._sort_by_priority(entries)

    def _search_entry_content(self, query_lower: str, matching_indices: list[int]) -> None:
        """Search entry content for query matches.

        Args:
            query_lower: Lowercase search query.
            matching_indices: List to append matching indices to (mutated).
        """
        for idx, entry in enumerate(self._entries):
            if idx in matching_indices:
                continue

            # Search in rule field
            rule = entry.get("rule", "")
            if query_lower in rule.lower():
                matching_indices.append(idx)
                continue

            # Search in content sections
            content = entry.get("content", {})
            for section_text in content.values():
                if isinstance(section_text, str) and query_lower in section_text.lower():
                    matching_indices.append(idx)
                    break

    def get_all_entries(self) -> list[dict]:
        """Get all indexed entries.

        Returns:
            List of all entries sorted by priority.
        """
        self._load_entries()
        return self._sort_by_priority(list(self._entries))

    def reload(self) -> None:
        """Force reload of all entries from disk."""
        self._loaded = False
        self._load_entries()


# Module-level convenience functions using a default index
_default_index: KnowledgeIndex | None = None


def _get_default_index() -> KnowledgeIndex:
    """Get or create the default index instance."""
    global _default_index  # noqa: PLW0603 - singleton pattern for module-level convenience
    if _default_index is None:
        _default_index = KnowledgeIndex()
    return _default_index


def search_by_keyword(keyword: str) -> list[dict]:
    """Search entries by keyword.

    Args:
        keyword: The keyword to search for.

    Returns:
        List of matching entries sorted by priority.
    """
    return _get_default_index().search_by_keyword(keyword)


def search_by_file_pattern(pattern: str) -> list[dict]:
    """Search entries by file pattern.

    Args:
        pattern: The file pattern to search for.

    Returns:
        List of matching entries sorted by priority.
    """
    return _get_default_index().search_by_file_pattern(pattern)


def search_all(query: str) -> list[dict]:
    """Search across all indexed fields.

    Args:
        query: The search query.

    Returns:
        List of matching entries sorted by priority.
    """
    return _get_default_index().search_all(query)
