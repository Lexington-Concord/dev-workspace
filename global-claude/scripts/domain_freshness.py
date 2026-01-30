#!/usr/bin/env python3
"""
Check freshness of domain context files.

Usage:
    python3 domain_freshness.py [directory] [--json] [--stale-days N]

    # Check default .claude/domain/ in current directory
    python3 domain_freshness.py

    # Check specific directory
    python3 domain_freshness.py /path/to/.claude/domain

    # JSON output for programmatic use
    python3 domain_freshness.py --json

    # Custom staleness threshold (default: 30 days)
    python3 domain_freshness.py --stale-days 14

Exit codes:
    0 - Success, all files fresh
    1 - Success, but some files are stale
    2 - Error (directory not found, no files, etc.)
"""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# Time constants (in days)
DAYS_IN_WEEK = 7
DAYS_IN_TWO_WEEKS = 14
DAYS_IN_MONTH = 30
DAYS_IN_TWO_MONTHS = 60
DEFAULT_STALE_DAYS = 30


def get_file_info(file_path: Path, stale_days: int) -> dict[str, Any]:
    """Get freshness info for a single file."""
    stat = file_path.stat()
    mtime = datetime.fromtimestamp(stat.st_mtime, tz=UTC)
    now = datetime.now(tz=UTC)
    age_days = (now - mtime).days

    return {
        "name": file_path.name,
        "path": str(file_path),
        "modified_date": mtime.strftime("%Y-%m-%d"),
        "age_days": age_days,
        "age_human": format_age(age_days),
        "is_stale": age_days > stale_days,
        "size_bytes": stat.st_size,
    }


def format_age(days: int) -> str:
    """Format age in human-readable form."""
    if days == 0:
        return "today"
    if days == 1:
        return "1 day ago"
    if days < DAYS_IN_WEEK:
        return f"{days} days ago"
    if days < DAYS_IN_TWO_WEEKS:
        return "1 week ago"
    if days < DAYS_IN_MONTH:
        return f"{days // DAYS_IN_WEEK} weeks ago"
    # 30+ days: show months
    months = days // DAYS_IN_MONTH
    return "1 month ago" if months == 1 else f"{months} months ago"


def check_domain_freshness(directory: Path, stale_days: int) -> tuple[list[dict[str, Any]], list[str]]:
    """Check freshness of all markdown files in directory."""
    errors: list[str] = []
    files: list[dict[str, Any]] = []

    if not directory.exists():
        errors.append(f"Directory not found: {directory}")
        return files, errors

    if not directory.is_dir():
        errors.append(f"Not a directory: {directory}")
        return files, errors

    md_files = sorted(directory.glob("*.md"))

    if not md_files:
        errors.append(f"No markdown files found in: {directory}")
        return files, errors

    for file_path in md_files:
        try:
            info = get_file_info(file_path, stale_days)
            files.append(info)
        except OSError as e:
            errors.append(f"Error reading {file_path.name}: {e}")

    return files, errors


def print_human_output(
    files: list[dict[str, Any]],
    errors: list[str],
    stale_days: int,
    directory: Path,
) -> None:
    """Print human-readable output."""
    if errors:
        for error in errors:
            print(f"Error: {error}", file=sys.stderr)
        return

    stale_files = [f for f in files if f["is_stale"]]
    fresh_files = [f for f in files if not f["is_stale"]]

    print(f"Domain Context: {directory.parent.name}")
    print()

    # Print fresh files first
    for f in fresh_files:
        print(f"  {f['name']}: {f['modified_date']} ({f['age_human']})")

    # Print stale files with warning
    for f in stale_files:
        print(f"  {f['name']}: {f['modified_date']} ({f['age_human']}) ⚠️  STALE")

    print()
    print(f"Total files: {len(files)}")
    if stale_files:
        print(f"Stale files (>{stale_days} days): {len(stale_files)}")
    else:
        print("All files are fresh")


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Check freshness of domain context files")
    parser.add_argument(
        "directory",
        nargs="?",
        default=".claude/domain",
        help="Directory to check (default: .claude/domain)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON",
    )
    parser.add_argument(
        "--stale-days",
        type=int,
        default=DEFAULT_STALE_DAYS,
        help=f"Days before a file is considered stale (default: {DEFAULT_STALE_DAYS})",
    )

    args = parser.parse_args()
    directory = Path(args.directory).expanduser().resolve()

    files, errors = check_domain_freshness(directory, args.stale_days)

    if args.json:
        output = {
            "directory": str(directory),
            "stale_threshold_days": args.stale_days,
            "files": files,
            "summary": {
                "total": len(files),
                "fresh": len([f for f in files if not f["is_stale"]]),
                "stale": len([f for f in files if f["is_stale"]]),
            },
            "errors": errors,
        }
        print(json.dumps(output, indent=2))
    else:
        print_human_output(files, errors, args.stale_days, directory)

    # Exit codes
    if errors:
        return 2
    if any(f["is_stale"] for f in files):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
