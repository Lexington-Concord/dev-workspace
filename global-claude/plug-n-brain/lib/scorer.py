"""
Priority scoring algorithm for knowledge entry relevance.

Scores entries based on multiple factors:
- Base priority from metadata
- File pattern match strength
- Keyword match count and specificity
- Context relevance
- Recency of similar violations (future: track violations)
"""

from __future__ import annotations

from fnmatch import fnmatch
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

# Scoring weights for different factors
WEIGHT_BASE_PRIORITY = 1.0
WEIGHT_FILE_PATTERN = 2.0
WEIGHT_KEYWORD_MATCH = 1.5
WEIGHT_CONTEXT_MATCH = 1.0
WEIGHT_RUFF_CODE = 2.5  # High weight for direct ruff code matches

# Bonus multipliers
EXACT_KEYWORD_BONUS = 1.5  # Bonus for exact keyword match vs partial
MULTIPLE_KEYWORD_BONUS = 0.3  # Bonus per additional keyword match

# Ruff code category prefix length (e.g., "EM" from "EM101")
RUFF_CODE_PREFIX_LEN = 2


def score_file_pattern_match(
    entry_patterns: Sequence[str],
    target_path: str | None,
) -> float:
    """Score how well entry patterns match the target file.

    Args:
        entry_patterns: Glob patterns from the entry's triggers.
        target_path: The file being edited (e.g., "app/services/user.py").

    Returns:
        Score from 0.0 (no match) to 1.0 (exact match).
    """
    if not target_path:
        return 0.0

    best_score = 0.0

    for pattern in entry_patterns:
        # Exact extension match gets high score
        if pattern.startswith("*.") and target_path.endswith(pattern[1:]):
            best_score = max(best_score, 0.8)

        # Full glob match
        if fnmatch(target_path, pattern):
            # More specific patterns (with directory components) score higher
            specificity = pattern.count("/") * 0.1
            score = min(0.9 + specificity, 1.0)
            best_score = max(best_score, score)

        # Partial path match (pattern appears in path)
        if pattern in target_path:
            best_score = max(best_score, 0.6)

    return best_score


def score_keyword_matches(
    entry_keywords: Sequence[str],
    query_keywords: Sequence[str],
) -> float:
    """Score keyword match quality.

    Args:
        entry_keywords: Keywords from the entry's triggers.
        query_keywords: Keywords from the current context.

    Returns:
        Score from 0.0 to 1.0+ (can exceed 1.0 for multiple matches).
    """
    if not entry_keywords or not query_keywords:
        return 0.0

    entry_lower = {kw.lower() for kw in entry_keywords}
    query_lower = {kw.lower() for kw in query_keywords}

    exact_matches = entry_lower & query_lower
    if not exact_matches:
        # Check partial matches
        partial_count = 0
        for entry_kw in entry_lower:
            for query_kw in query_lower:
                if entry_kw in query_kw or query_kw in entry_kw:
                    partial_count += 1
        if partial_count > 0:
            return min(0.4 * partial_count, 0.7)
        return 0.0

    # Base score for exact matches
    base_score = 0.5 * EXACT_KEYWORD_BONUS

    # Bonus for multiple matches
    extra_matches = len(exact_matches) - 1
    bonus = extra_matches * MULTIPLE_KEYWORD_BONUS

    return min(base_score + bonus, 1.0)


def score_context_match(
    entry_contexts: Sequence[str],
    current_context: str | None,
) -> float:
    """Score context relevance.

    Args:
        entry_contexts: Context strings from entry triggers.
        current_context: Current activity context (e.g., "writing tests").

    Returns:
        Score from 0.0 to 1.0.
    """
    if not current_context or not entry_contexts:
        return 0.0

    context_lower = current_context.lower()
    best_score = 0.0

    for entry_context in entry_contexts:
        entry_lower = entry_context.lower()

        # Exact match
        if entry_lower == context_lower:
            return 1.0

        # Partial match - context contains entry context
        if entry_lower in context_lower:
            score = 0.7
            best_score = max(best_score, score)
            continue

        # Word overlap
        entry_words = set(entry_lower.split())
        context_words = set(context_lower.split())
        overlap = entry_words & context_words

        if overlap:
            overlap_ratio = len(overlap) / max(len(entry_words), 1)
            score = 0.3 + (0.4 * overlap_ratio)
            best_score = max(best_score, score)

    return best_score


def score_ruff_code_match(
    entry_ruff_codes: Sequence[str],
    target_ruff_codes: Sequence[str] | None,
) -> float:
    """Score based on matching ruff codes.

    Args:
        entry_ruff_codes: Ruff codes associated with this entry.
        target_ruff_codes: Ruff codes from current context (e.g., linting errors).

    Returns:
        Score from 0.0 to 1.0.
    """
    if not entry_ruff_codes or not target_ruff_codes:
        return 0.0

    entry_codes = set(entry_ruff_codes)
    target_codes = set(target_ruff_codes)

    matches = entry_codes & target_codes
    if matches:
        # Direct ruff code match is highly relevant
        return 1.0

    # Check for same category (e.g., "EM101" and "EM102" are related)
    entry_categories = {code[:RUFF_CODE_PREFIX_LEN] for code in entry_codes if len(code) >= RUFF_CODE_PREFIX_LEN}
    target_categories = {code[:RUFF_CODE_PREFIX_LEN] for code in target_codes if len(code) >= RUFF_CODE_PREFIX_LEN}

    if entry_categories & target_categories:
        return 0.5

    return 0.0


def calculate_entry_score(
    entry: dict,
    target_path: str | None = None,
    query_keywords: Sequence[str] | None = None,
    current_context: str | None = None,
    target_ruff_codes: Sequence[str] | None = None,
) -> float:
    """Calculate overall relevance score for a knowledge entry.

    Args:
        entry: The knowledge entry dict.
        target_path: File being edited.
        query_keywords: Keywords from current context/query.
        current_context: Description of current activity.
        target_ruff_codes: Ruff codes from linting errors.

    Returns:
        Total weighted score (higher = more relevant).
    """
    triggers = entry.get("triggers", {})
    metadata = entry.get("metadata", {})

    # Base priority (1-10 scale, normalize to 0.1-1.0)
    base_priority = metadata.get("priority", 5) / 10.0

    # Calculate component scores
    file_score = score_file_pattern_match(
        triggers.get("file_patterns", []),
        target_path,
    )

    keyword_score = score_keyword_matches(
        triggers.get("keywords", []),
        query_keywords or [],
    )

    context_score = score_context_match(
        triggers.get("contexts", []),
        current_context,
    )

    ruff_score = score_ruff_code_match(
        metadata.get("ruff_codes", []),
        target_ruff_codes,
    )

    # Weighted sum
    total = (
        base_priority * WEIGHT_BASE_PRIORITY
        + file_score * WEIGHT_FILE_PATTERN
        + keyword_score * WEIGHT_KEYWORD_MATCH
        + context_score * WEIGHT_CONTEXT_MATCH
        + ruff_score * WEIGHT_RUFF_CODE
    )

    # Apply enforcement multiplier
    enforcement = metadata.get("enforcement", "recommended")
    enforcement_multiplier = {"strict": 1.2, "recommended": 1.0, "suggestion": 0.8}.get(
        enforcement, 1.0
    )

    return total * enforcement_multiplier


def rank_entries(  # noqa: PLR0913 - many optional scoring params for flexibility
    entries: Sequence[dict],
    target_path: str | None = None,
    query_keywords: Sequence[str] | None = None,
    current_context: str | None = None,
    target_ruff_codes: Sequence[str] | None = None,
    min_score: float = 0.5,
) -> list[tuple[dict, float]]:
    """Rank entries by relevance score.

    Args:
        entries: List of knowledge entries to score.
        target_path: File being edited.
        query_keywords: Keywords from current context/query.
        current_context: Description of current activity.
        target_ruff_codes: Ruff codes from linting errors.
        min_score: Minimum score threshold for inclusion.

    Returns:
        List of (entry, score) tuples sorted by score descending.
    """
    scored_entries: list[tuple[dict, float]] = []

    for entry in entries:
        score = calculate_entry_score(
            entry,
            target_path=target_path,
            query_keywords=query_keywords,
            current_context=current_context,
            target_ruff_codes=target_ruff_codes,
        )

        if score >= min_score:
            scored_entries.append((entry, score))

    # Sort by score descending
    scored_entries.sort(key=lambda x: x[1], reverse=True)

    return scored_entries
