#!/usr/bin/env python3
"""
Validate plan files against format specification.

Usage:
    python3 validate_plan_format.py <plan_file> [--json] [--strict]

    # Validate single plan
    python3 validate_plan_format.py ~/.claude/plans/my-project/main.md

    # Get JSON output
    python3 validate_plan_format.py plan.md --json

    # Strict mode (stricter validation)
    python3 validate_plan_format.py plan.md --strict

    # Validate all plans
    find ~/.claude/plans -name "main.md" -exec python3 validate_plan_format.py {} \\;
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

# Constants
MAX_FRONTMATTER_LINES = 200
MIN_FRONTMATTER_LINES = 2  # Minimum lines for valid frontmatter (open + close delimiters)
VALID_STATUS_VALUES = {"draft", "in_progress", "blocked", "completed", "abandoned"}
VALID_PLAN_TYPES = {"implementation", "sub_plan"}


class ValidationError:
    """Represents a single validation error."""

    def __init__(
        self,
        line: int | None,
        column: int | None,
        rule: str,
        message: str,
        severity: str = "error",
    ) -> None:
        self.line = line
        self.column = column
        self.rule = rule
        self.message = message
        self.severity = severity

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON output."""
        return {
            "line": self.line,
            "column": self.column,
            "rule": self.rule,
            "message": self.message,
            "severity": self.severity,
        }


class PlanFormatValidator:
    """Validates plan files against format specification."""

    # Phase header pattern (H2 only)
    PHASE_PATTERN = re.compile(r"^##\s+Phase\s+(\d+)[\.:]\s*(.+)$", re.MULTILINE)

    # Checkbox patterns
    CHECKBOX_PATTERN = re.compile(r"^\s*[-*+]\s+\[([ xX])\]\s+(.+)$", re.MULTILINE)
    ORDERED_CHECKBOX_PATTERN = re.compile(r"^\s*\d+\.\s+\[([ xX])\]\s+(.+)$", re.MULTILINE)

    # Invalid checkbox patterns (numbered lists as checkboxes)
    INVALID_CHECKBOX_PATTERN = re.compile(r"^\s*\d+\.\s+\[([ xX])\]\s+", re.MULTILINE)

    # Deprecated patterns
    DEPRECATED_STRIKETHROUGH_PATTERN = re.compile(r"^- \[ \] ~~[^~]+~~", re.MULTILINE)
    DEPRECATED_SUBSECTION_PATTERN = re.compile(r"^#{4,}\s+\d+\.\d+\s+", re.MULTILINE)

    def __init__(self, plan_path: str | Path, strict: bool = False) -> None:
        """Initialize validator."""
        self.plan_path = Path(plan_path).expanduser()
        self.strict = strict
        self.content = ""
        self.errors: list[ValidationError] = []
        self.warnings: list[ValidationError] = []

    def validate(self) -> dict[str, Any]:
        """Run all validation checks and return results."""
        # Read plan file
        if not self._read_plan():
            return self._format_results()

        # Detect plan type
        is_epic = self._is_epic_plan()
        has_frontmatter = self.content.startswith("---\n")

        # Parse frontmatter if present
        frontmatter: dict[str, Any] = {}
        content_without_frontmatter = self.content

        if has_frontmatter:
            frontmatter, content_without_frontmatter = self._parse_frontmatter()

        # Run appropriate validations
        if has_frontmatter and not is_epic:
            # Implementation plan validations
            self._validate_frontmatter_structure(frontmatter)
            self._validate_frontmatter_required_fields(frontmatter)
            self._validate_status_field(frontmatter)
            self._validate_plan_type_field(frontmatter)
            self._validate_current_phase_field(frontmatter)
        elif is_epic and not has_frontmatter:
            # Epic plan validations
            self._validate_epic_inline_metadata(content_without_frontmatter)
        elif has_frontmatter and is_epic:
            # Epic with frontmatter (warning)
            self.warnings.append(
                ValidationError(
                    line=1,
                    column=1,
                    rule="epic_with_frontmatter",
                    message="Epic plans should use inline metadata, not frontmatter",
                    severity="warning",
                )
            )

        # Content validations (apply to both types)
        self._validate_phase_headers(content_without_frontmatter)
        self._validate_checkboxes(content_without_frontmatter)
        self._validate_directory_structure(is_epic)

        # Deprecated pattern warnings (always check)
        self._validate_deprecated_patterns(content_without_frontmatter)

        return self._format_results()

    def _read_plan(self) -> bool:
        """Read plan file content."""
        if not self.plan_path.exists():
            self.errors.append(
                ValidationError(
                    line=None,
                    column=None,
                    rule="file_not_found",
                    message=f"Plan file not found: {self.plan_path}",
                )
            )
            return False

        try:
            self.content = self.plan_path.read_text(encoding="utf-8")
        except Exception as e:
            self.errors.append(
                ValidationError(
                    line=None,
                    column=None,
                    rule="read_error",
                    message=f"Error reading plan file: {e}",
                )
            )
            return False
        else:
            return True

    def _is_epic_plan(self) -> bool:
        """Detect if this is an epic plan (loose file, no directory)."""
        # Epic plans are loose files (plan-name.md), not in directories (plan-name/main.md)
        return self.plan_path.name != "main.md"

    def _parse_frontmatter(self) -> tuple[dict[str, Any], str]:
        """Extract and parse frontmatter."""
        frontmatter: dict[str, Any] = {}
        content_without_frontmatter = self.content

        if not self.content.startswith("---\n"):
            return frontmatter, content_without_frontmatter

        lines = self.content.split("\n")
        if len(lines) < MIN_FRONTMATTER_LINES:
            return frontmatter, content_without_frontmatter

        # Find closing --- delimiter
        closing_line = None
        for i in range(1, min(len(lines), MAX_FRONTMATTER_LINES)):
            if lines[i] == "---":
                closing_line = i
                break

        if closing_line is None:
            self.errors.append(
                ValidationError(
                    line=1,
                    column=1,
                    rule="frontmatter",
                    message="Frontmatter opening delimiter found but no closing delimiter",
                )
            )
            return frontmatter, content_without_frontmatter

        # Parse YAML
        frontmatter_raw = "\n".join(lines[1:closing_line])
        content_without_frontmatter = "\n".join(lines[closing_line + 1 :])

        try:
            frontmatter = yaml.safe_load(frontmatter_raw) or {}
        except yaml.YAMLError as e:
            self.errors.append(
                ValidationError(
                    line=1,
                    column=1,
                    rule="frontmatter",
                    message=f"Invalid YAML in frontmatter: {e}",
                )
            )
            return {}, content_without_frontmatter

        return frontmatter, content_without_frontmatter

    def _validate_frontmatter_structure(self, frontmatter: dict[str, Any]) -> None:
        """Validate frontmatter is present and valid."""
        if not frontmatter:
            self.errors.append(
                ValidationError(
                    line=1,
                    column=1,
                    rule="frontmatter",
                    message="Implementation plans must have YAML frontmatter",
                )
            )

    def _validate_frontmatter_required_fields(self, frontmatter: dict[str, Any]) -> None:
        """Validate required frontmatter fields."""
        required_fields = ["plan_type", "status", "created"]

        for field in required_fields:
            if field not in frontmatter:
                self.errors.append(
                    ValidationError(
                        line=1,
                        column=1,
                        rule="frontmatter",
                        message=f"Missing required frontmatter field: {field}",
                    )
                )

    def _validate_status_field(self, frontmatter: dict[str, Any]) -> None:
        """Validate status field has valid value."""
        status = frontmatter.get("status")
        if status and status not in VALID_STATUS_VALUES:
            self.errors.append(
                ValidationError(
                    line=1,
                    column=1,
                    rule="frontmatter",
                    message=f"Invalid status value: {status}. Must be one of: {', '.join(VALID_STATUS_VALUES)}",
                )
            )

    def _validate_plan_type_field(self, frontmatter: dict[str, Any]) -> None:
        """Validate plan_type field has valid value."""
        plan_type = frontmatter.get("plan_type")
        if plan_type and plan_type not in VALID_PLAN_TYPES:
            self.errors.append(
                ValidationError(
                    line=1,
                    column=1,
                    rule="frontmatter",
                    message=f"Invalid plan_type value: {plan_type}. Must be one of: {', '.join(VALID_PLAN_TYPES)}",
                )
            )

    def _validate_current_phase_field(self, frontmatter: dict[str, Any]) -> None:
        """Validate current_phase field type (string or object)."""
        current_phase = frontmatter.get("current_phase")
        if current_phase is None:
            return

        # current_phase can be string OR object
        if isinstance(current_phase, str):
            # Valid: simple string
            pass
        elif isinstance(current_phase, dict):
            # Valid: object with metadata
            # Check required fields if object
            if "name" not in current_phase:
                self.warnings.append(
                    ValidationError(
                        line=1,
                        column=1,
                        rule="frontmatter",
                        message="current_phase object missing 'name' field",
                        severity="warning",
                    )
                )
        else:
            self.errors.append(
                ValidationError(
                    line=1,
                    column=1,
                    rule="frontmatter",
                    message=f"current_phase must be string or object, got {type(current_phase).__name__}",
                )
            )

    def _validate_epic_inline_metadata(self, content: str) -> None:
        """Validate epic plan inline metadata."""
        # Check for Status and Created inline metadata
        status_pattern = re.compile(r"^\*\*Status\*\*:\s*\S+", re.MULTILINE | re.IGNORECASE)
        created_pattern = re.compile(r"^\*\*Created\*\*:\s*\d{4}-\d{2}-\d{2}", re.MULTILINE | re.IGNORECASE)

        if not status_pattern.search(content):
            self.warnings.append(
                ValidationError(
                    line=None,
                    column=None,
                    rule="epic_metadata",
                    message="Epic plan should have **Status**: metadata",
                    severity="warning",
                )
            )

        if not created_pattern.search(content):
            self.warnings.append(
                ValidationError(
                    line=None,
                    column=None,
                    rule="epic_metadata",
                    message="Epic plan should have **Created**: metadata",
                    severity="warning",
                )
            )

    def _validate_phase_headers(self, content: str) -> None:
        """Validate phase headers are H2 only."""
        lines = content.split("\n")

        # Check for valid Phase headers
        valid_phases = list(self.PHASE_PATTERN.finditer(content))

        # Check for invalid Phase headers (wrong level)
        for line_num, line in enumerate(lines, start=1):
            # Skip H2 (valid)
            if line.startswith("## Phase"):
                continue

            # Check for Phase headers at wrong levels
            if re.match(r"^#{1}\s+Phase\s+\d+", line):
                self.errors.append(
                    ValidationError(
                        line=line_num,
                        column=1,
                        rule="phase_header",
                        message="Phase headers must be H2 (##), not H1 (#)",
                    )
                )
            elif re.match(r"^#{3,}\s+Phase\s+\d+", line):
                self.errors.append(
                    ValidationError(
                        line=line_num,
                        column=1,
                        rule="phase_header",
                        message="Phase headers must be H2 (##), not H3+ (###). Use sub-plan files for sub-phases.",
                    )
                )

        # Warn if no phases found (not always required for sub-plans)
        if not valid_phases and not self.strict:
            self.warnings.append(
                ValidationError(
                    line=None,
                    column=None,
                    rule="phase_header",
                    message="No phase headers found (## Phase N: Name)",
                    severity="warning",
                )
            )

    def _validate_checkboxes(self, content: str) -> None:
        """Validate checkbox format."""
        lines = content.split("\n")

        for line_num, line in enumerate(lines, start=1):
            # Check for invalid numbered list checkboxes
            if self.INVALID_CHECKBOX_PATTERN.match(line):
                self.errors.append(
                    ValidationError(
                        line=line_num,
                        column=1,
                        rule="checkbox",
                        message="Use standard checkbox format: - [ ] or - [x], not numbered lists (1. [ ])",
                    )
                )

            # Check for non-standard checkbox markers
            non_standard_match = re.match(r"^\s*[-*+]\s+\[([^xX ])\]\s+", line)
            if non_standard_match:
                marker = non_standard_match.group(1)
                self.errors.append(
                    ValidationError(
                        line=line_num,
                        column=1,
                        rule="checkbox",
                        message=f"Invalid checkbox marker: [{marker}]. Use [ ] for pending, [x] for completed.",
                    )
                )

    def _validate_directory_structure(self, is_epic: bool) -> None:
        """Validate plan follows correct directory structure."""
        if is_epic:
            # Epic plans should be loose files
            if self.plan_path.name == "main.md":
                self.warnings.append(
                    ValidationError(
                        line=None,
                        column=None,
                        rule="directory_structure",
                        message="Epic plans should be loose files (plan-name.md), not directories (plan-name/main.md)",
                        severity="warning",
                    )
                )
        # Implementation plans should be in directories
        elif self.plan_path.name != "main.md":
            self.warnings.append(
                ValidationError(
                    line=None,
                    column=None,
                    rule="directory_structure",
                    message="Implementation plans should use directory structure (plan-name/main.md)",
                    severity="warning",
                )
            )

    def _validate_deprecated_patterns(self, content: str) -> None:
        """Validate deprecated patterns are not used."""
        lines = content.split("\n")

        # Check for strikethrough unchecked tasks
        for line_num, line in enumerate(lines, start=1):
            if self.DEPRECATED_STRIKETHROUGH_PATTERN.match(line):
                self.warnings.append(
                    ValidationError(
                        line=line_num,
                        column=1,
                        rule="deprecated",
                        message=(
                            "Strikethrough completion is deprecated (will be removed in format v3.0). "
                            "Use - [x] task (cancelled: reason) instead of - [ ] ~~task~~"
                        ),
                        severity="warning",
                    )
                )

            # Check for subsection tasks (only in strict mode)
            if self.strict and self.DEPRECATED_SUBSECTION_PATTERN.match(line):
                self.warnings.append(
                    ValidationError(
                        line=line_num,
                        column=1,
                        rule="deprecated",
                        message=(
                            "Subsection-as-task is deprecated (will be removed in format v3.0). "
                            "Use standard checkboxes: - [ ] Task description"
                        ),
                        severity="warning",
                    )
                )

    def _format_results(self) -> dict[str, Any]:
        """Format validation results."""
        return {
            "valid": len(self.errors) == 0,
            "file": str(self.plan_path),
            "errors": [e.to_dict() for e in self.errors],
            "warnings": [w.to_dict() for w in self.warnings],
        }


def _format_location(item: dict[str, Any]) -> str:
    """Format location string for an error/warning item."""
    if item["line"] is None:
        return ""
    location = f"Line {item['line']}"
    if item["column"] is not None:
        location += f", Col {item['column']}"
    return location + ": "


def _print_items(items: list[dict[str, Any]], color: str, label: str, reset: str) -> None:
    """Print a list of errors or warnings."""
    print(f"\n{color}{label} ({len(items)}){reset}:")
    for item in items:
        location = _format_location(item)
        print(f"  [{item['rule']}] {location}{item['message']}")


def print_human_readable(results: dict[str, Any]) -> None:
    """Print results in human-readable format."""
    file_name = Path(results["file"]).name
    valid = results["valid"]

    # Color codes
    color = "\033[92m" if valid else "\033[91m"  # Green or Red
    yellow = "\033[93m"
    reset = "\033[0m"

    print(f"\n{'=' * 70}")
    print(f"Plan Format Validation: {file_name}")
    print(f"{'=' * 70}")

    status = f"\n{color}✓ Valid{reset}" if valid else f"\n{color}✗ Invalid{reset}"
    print(status)

    if results["errors"]:
        _print_items(results["errors"], color, "Errors", reset)

    if results["warnings"]:
        _print_items(results["warnings"], yellow, "Warnings", reset)

    if not results["errors"] and not results["warnings"]:
        print(f"\n{color}✓ All checks passed!{reset}")

    print(f"\n{'=' * 70}\n")


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Validate plan files against format specification",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("plan_file", help="Path to plan file to validate")
    parser.add_argument("--json", action="store_true", help="Output results as JSON")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Strict mode (check for deprecated patterns)",
    )

    args = parser.parse_args()

    # Validate plan
    validator = PlanFormatValidator(args.plan_file, strict=args.strict)
    results = validator.validate()

    # Output results
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print_human_readable(results)

    # Exit code based on validation
    return 0 if results["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
