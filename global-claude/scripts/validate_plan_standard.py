#!/usr/bin/env python3
"""
Validate plan files against fresh-context execution standard.

Usage:
    python3 validate_plan_standard.py <plan_file> [--json] [--verbose]

    # Validate single plan
    python3 validate_plan_standard.py ~/.claude/plans/my-project/main.md

    # Get JSON output
    python3 validate_plan_standard.py plan.md --json

    # Verbose output with details
    python3 validate_plan_standard.py plan.md --verbose

    # Validate all plans
    find ~/.claude/plans -name "main.md" -exec python3 validate_plan_standard.py {} \\;
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, ClassVar

# Score thresholds
SCORE_EXCELLENT = 90
SCORE_GOOD = 70
SCORE_ACCEPTABLE = 50

# Validation limits
MAX_VIOLATIONS_DISPLAY = 3
MAX_UNIQUE_PATH_VIOLATIONS = 5


class PlanValidator:
    """Validates plan files against fresh-context execution standard."""

    # Critical checks (20 points each)
    CRITICAL_CHECKS: ClassVar[dict[str, int]] = {
        "has_background": 20,
        "no_context_references": 20,
        "has_verification": 20,
        "has_success_criteria": 20,
    }

    # Important checks (10 points each)
    IMPORTANT_CHECKS: ClassVar[dict[str, int]] = {
        "absolute_paths": 10,
        "dependencies_listed": 10,
    }

    # Context-dependent phrases to detect
    CONTEXT_PHRASES: ClassVar[list[str]] = [
        r"\bas\s+discussed\b",
        r"\bmentioned\s+above\b",
        r"\btalked\s+about\b",
        r"\bearlier\b.*\bsection\b",
        r"\bprevious\s+section\b",
        r"\babove\s+section\b",
        r"\bwe\s+discussed\b",
        r"\bfrom\s+our\s+conversation\b",
    ]

    # Background section headers
    BACKGROUND_HEADERS: ClassVar[list[str]] = [
        r"^#+\s*Background",
        r"^#+\s*Context",
        r"^#+\s*Problem",
        r"^#+\s*Overview",
    ]

    # Verification section headers
    VERIFICATION_HEADERS: ClassVar[list[str]] = [
        r"^#+\s*Verification",
        r"^#+\s*Testing",
        r"^#+\s*Test",
        r"^#+\s*Validation",
    ]

    # Success criteria patterns
    SUCCESS_PATTERNS: ClassVar[list[str]] = [
        r"^#+\s*Success\s+Criteria",
        r"^\s*-\s*\[[ x]\]",  # Checkbox items
    ]

    def __init__(self, plan_path: str, verbose: bool = False) -> None:
        """Initialize validator."""
        self.plan_path = Path(plan_path).expanduser()
        self.verbose = verbose
        self.content = ""
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.score = 0

    def validate(self) -> dict[str, Any]:
        """Run all validation checks and return results."""
        # Read plan file
        if not self._read_plan():
            return self._format_results()

        # Strip frontmatter for content checks
        content_without_frontmatter = self._strip_frontmatter(self.content)

        # Run all checks
        points = 0

        # Critical checks (20 points each)
        if self._check_has_background(content_without_frontmatter):
            points += self.CRITICAL_CHECKS["has_background"]

        if self._check_no_context_references(content_without_frontmatter):
            points += self.CRITICAL_CHECKS["no_context_references"]

        if self._check_has_verification(content_without_frontmatter):
            points += self.CRITICAL_CHECKS["has_verification"]

        if self._check_has_success_criteria(content_without_frontmatter):
            points += self.CRITICAL_CHECKS["has_success_criteria"]

        # Important checks (10 points each)
        if self._check_absolute_paths(content_without_frontmatter):
            points += self.IMPORTANT_CHECKS["absolute_paths"]

        if self._check_dependencies_listed(content_without_frontmatter):
            points += self.IMPORTANT_CHECKS["dependencies_listed"]

        self.score = points
        return self._format_results()

    def _read_plan(self) -> bool:
        """Read plan file content."""
        if not self.plan_path.exists():
            self.errors.append(f"Plan file not found: {self.plan_path}")
            return False

        try:
            self.content = self.plan_path.read_text(encoding="utf-8")
        except Exception as e:
            self.errors.append(f"Error reading plan file: {e}")
            return False
        else:
            if self.verbose:
                print(f"Read plan file: {self.plan_path} ({len(self.content)} chars)")
            return True

    def _strip_frontmatter(self, content: str) -> str:
        """Remove YAML frontmatter from content."""
        # Match frontmatter: ---\n...\n---
        frontmatter_pattern = r"^---\n.*?\n---\n"
        return re.sub(frontmatter_pattern, "", content, flags=re.DOTALL)

    def _check_has_background(self, content: str) -> bool:
        """Check if plan has background/context section."""
        for pattern in self.BACKGROUND_HEADERS:
            if re.search(pattern, content, re.MULTILINE | re.IGNORECASE):
                if self.verbose:
                    print("✓ Has background section")
                return True

        self.errors.append(
            "Missing background section. Add a 'Background', 'Context', or 'Problem' section "
            "explaining why this work is needed and what problem it solves."
        )
        return False

    def _check_no_context_references(self, content: str) -> bool:
        """Check for context-dependent phrases."""
        violations = []

        for pattern in self.CONTEXT_PHRASES:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                # Get line number
                line_num = content[: match.start()].count("\n") + 1
                # Get context (20 chars before and after)
                start = max(0, match.start() - 20)
                end = min(len(content), match.end() + 20)
                context = content[start:end].replace("\n", " ")
                violations.append(f"Line {line_num}: ...{context}...")

        if violations:
            self.errors.append(
                f"Found {len(violations)} context-dependent phrase(s). "
                "Replace with specific file references:\n  " + "\n  ".join(violations[:MAX_VIOLATIONS_DISPLAY])
            )
            if len(violations) > MAX_VIOLATIONS_DISPLAY:
                self.warnings.append(f"... and {len(violations) - MAX_VIOLATIONS_DISPLAY} more violations")
            return False

        if self.verbose:
            print("✓ No context-dependent phrases found")
        return True

    def _check_has_verification(self, content: str) -> bool:
        """Check if plan has verification steps."""
        for pattern in self.VERIFICATION_HEADERS:
            if re.search(pattern, content, re.MULTILINE | re.IGNORECASE):
                if self.verbose:
                    print("✓ Has verification section")
                return True

        # Also check for code blocks with commands (bash, sh, etc.)
        if re.search(r"```(bash|sh|shell|python)\n", content, re.IGNORECASE):
            if self.verbose:
                print("✓ Has verification commands in code blocks")
            return True

        self.warnings.append(
            "Missing verification section. Add verification steps, test commands, "
            "or expected output to verify the work."
        )
        return False

    def _check_has_success_criteria(self, content: str) -> bool:
        """Check if plan has measurable success criteria."""
        # Check for success criteria header
        for pattern in self.SUCCESS_PATTERNS[:1]:  # Header pattern
            has_header = re.search(pattern, content, re.MULTILINE | re.IGNORECASE)
            has_checkboxes = re.search(self.SUCCESS_PATTERNS[1], content, re.MULTILINE)
            if has_header and has_checkboxes:
                if self.verbose:
                    print("✓ Has success criteria with checkboxes")
                return True

        self.errors.append(
            "Missing success criteria section. Add a 'Success Criteria' section "
            "with measurable, testable criteria as checkbox items."
        )
        return False

    def _check_absolute_paths(self, content: str) -> bool:
        """Check if file references use absolute paths."""
        # Find file-like references
        # Pattern: word.ext or path/to/file.ext
        file_pattern = r"`([a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_.-]+)*\.[a-z]{2,5})`"

        violations = []
        for match in re.finditer(file_pattern, content):
            filepath = match.group(1)
            # Check if it's a relative path (not starting with / or ~)
            if not filepath.startswith("/") and not filepath.startswith("~"):
                # Skip common non-file references
                if filepath in ["package.json", "README.md", "main.py"]:
                    continue
                violations.append(filepath)

        if violations:
            unique_violations = list(set(violations))[:MAX_UNIQUE_PATH_VIOLATIONS]
            self.warnings.append(
                f"Found {len(violations)} relative path reference(s). "
                f"Use absolute paths: {', '.join(unique_violations)}"
            )
            return False

        if self.verbose:
            print("✓ File paths use absolute references")
        return True

    def _check_dependencies_listed(self, content: str) -> bool:
        """Check if dependencies are explicitly listed."""
        # Look for dependency-related keywords
        dependency_patterns = [
            r"(?i)^#+\s*Dependencies",
            r"(?i)^#+\s*Requirements",
            r"(?i)dependencies:\s*\n\s*-",
            r"(?i)requires?:\s*\n\s*-",
            r"(?i)install\s+",
            r"(?i)pip\s+install",
            r"(?i)npm\s+install",
            r"(?i)apt\s+install",
        ]

        for pattern in dependency_patterns:
            if re.search(pattern, content, re.MULTILINE):
                if self.verbose:
                    print("✓ Dependencies listed")
                return True

        # Not a hard error, just a warning
        if self.verbose:
            print("⚠ No explicit dependencies section found")
        return True  # Don't penalize if plan has no dependencies

    def _format_results(self) -> dict[str, Any]:
        """Format validation results."""
        return {
            "valid": self.score >= SCORE_GOOD,
            "score": self.score,
            "errors": self.errors,
            "warnings": self.warnings,
            "plan_path": str(self.plan_path),
            "rating": self._get_rating(self.score),
        }

    def _get_rating(self, score: int) -> str:
        """Get rating based on score."""
        if score >= SCORE_EXCELLENT:
            return "Excellent"
        if score >= SCORE_GOOD:
            return "Good"
        if score >= SCORE_ACCEPTABLE:
            return "Acceptable"
        return "Poor"


def print_human_readable(results: dict[str, Any], _verbose: bool = False) -> None:
    """Print results in human-readable format."""
    plan_name = Path(results["plan_path"]).name
    score = results["score"]
    rating = results["rating"]

    # Color codes
    if score >= SCORE_EXCELLENT:
        color = "\033[92m"  # Green
    elif score >= SCORE_GOOD:
        color = "\033[93m"  # Yellow
    else:
        color = "\033[91m"  # Red
    reset = "\033[0m"

    print(f"\n{'=' * 70}")
    print(f"Plan Validation: {plan_name}")
    print(f"{'=' * 70}")
    print(f"\nScore: {color}{score}/100{reset} ({rating})")

    if results["errors"]:
        print(f"\n{color}✗{reset} Errors ({len(results['errors'])}):")
        for i, error in enumerate(results["errors"], 1):
            print(f"  {i}. {error}")

    if results["warnings"]:
        print(f"\n⚠ Warnings ({len(results['warnings'])}):")
        for i, warning in enumerate(results["warnings"], 1):
            print(f"  {i}. {warning}")

    if not results["errors"] and not results["warnings"]:
        print(f"\n{color}✓{reset} All checks passed!")

    print(f"\n{'=' * 70}\n")


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Validate plan files against fresh-context execution standard",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("plan_file", help="Path to plan file to validate")
    parser.add_argument("--json", action="store_true", help="Output results as JSON")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")

    args = parser.parse_args()

    # Validate plan
    validator = PlanValidator(args.plan_file, verbose=args.verbose)
    results = validator.validate()

    # Output results
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print_human_readable(results, _verbose=args.verbose)

    # Exit code based on validation
    return 0 if results["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
