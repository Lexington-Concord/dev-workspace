#!/usr/bin/env python3
"""
Detect API changes from OpenAPI spec diff.

Analyzes git diff on specs/openapi.json to identify breaking vs non-breaking changes.
"""

import argparse
import json
import logging
import subprocess
import sys
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def run_git_diff(repo_path: Path, file_path: str = "specs/openapi.json") -> str:
    """Run git diff on OpenAPI spec file.

    Args:
        repo_path: Path to git repository
        file_path: Relative path to OpenAPI spec

    Returns:
        Git diff output as string
    """
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_path), "diff", "HEAD", file_path],
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout
    except subprocess.CalledProcessError as e:
        logging.error(f"Git diff failed: {e}")
        return ""


def parse_openapi_specs(repo_path: Path) -> tuple[dict | None, dict | None]:
    """Parse current and HEAD OpenAPI specs.

    Args:
        repo_path: Path to git repository

    Returns:
        Tuple of (current_spec, head_spec) dictionaries
    """
    spec_path = repo_path / "specs" / "openapi.json"

    # Current spec
    current_spec = None
    if spec_path.exists():
        try:
            with open(spec_path) as f:
                current_spec = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            logging.warning(f"Failed to parse current spec: {e}")

    # HEAD spec (from git)
    head_spec = None
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_path), "show", "HEAD:specs/openapi.json"],
            capture_output=True,
            text=True,
            check=True,
        )
        head_spec = json.loads(result.stdout)
    except (subprocess.CalledProcessError, json.JSONDecodeError) as e:
        logging.warning(f"Failed to get HEAD spec: {e}")

    return current_spec, head_spec


def extract_endpoints(spec: dict) -> set[str]:
    """Extract endpoint paths from OpenAPI spec.

    Args:
        spec: OpenAPI specification dictionary

    Returns:
        Set of endpoint paths (e.g., {"/users", "/users/{id}"})
    """
    if not spec or "paths" not in spec:
        return set()

    return set(spec["paths"].keys())


def classify_changes(
    current_endpoints: set[str], head_endpoints: set[str]
) -> dict:
    """Classify endpoint changes as breaking or non-breaking.

    Args:
        current_endpoints: Endpoints in current working tree
        head_endpoints: Endpoints in HEAD

    Returns:
        Dictionary with added, removed, unchanged endpoint lists
    """
    added = current_endpoints - head_endpoints
    removed = head_endpoints - current_endpoints
    unchanged = current_endpoints & head_endpoints

    return {
        "added": sorted(list(added)),
        "removed": sorted(list(removed)),
        "unchanged": sorted(list(unchanged)),
        "breaking": len(removed) > 0,  # Removed endpoints are breaking
    }


def detect_service_name(repo_path: Path) -> str:
    """Detect service name from repository directory name.

    Args:
        repo_path: Path to repository

    Returns:
        Service name (directory name)
    """
    return repo_path.name


def detect_changes(repo_path: Path) -> dict:
    """Detect API changes in repository.

    Args:
        repo_path: Path to git repository

    Returns:
        Dictionary with change metadata
    """
    logging.info(f"Detecting changes in {repo_path}...")

    # Parse specs
    current_spec, head_spec = parse_openapi_specs(repo_path)

    if not current_spec and not head_spec:
        return {
            "provider": detect_service_name(repo_path),
            "has_spec": False,
            "changes": {},
            "breaking": False,
            "error": "No OpenAPI spec found (current or HEAD)",
        }

    # Extract endpoints
    current_endpoints = extract_endpoints(current_spec) if current_spec else set()
    head_endpoints = extract_endpoints(head_spec) if head_spec else set()

    logging.info(f"Current endpoints: {len(current_endpoints)}")
    logging.info(f"HEAD endpoints: {len(head_endpoints)}")

    # Classify changes
    changes = classify_changes(current_endpoints, head_endpoints)

    # Build result
    result = {
        "provider": detect_service_name(repo_path),
        "has_spec": True,
        "changes": changes,
        "breaking": changes["breaking"],
        "affected_endpoints": changes["removed"] + changes["added"],
    }

    if changes["breaking"]:
        logging.warning(f"⚠️  Breaking changes detected: {len(changes['removed'])} endpoints removed")
    elif changes["added"]:
        logging.info(f"✓ Non-breaking changes: {len(changes['added'])} endpoints added")
    else:
        logging.info("No API changes detected")

    return result


def main():
    """CLI for API change detection."""
    parser = argparse.ArgumentParser(
        description="Detect API changes from OpenAPI spec diff"
    )
    parser.add_argument(
        "repo_path",
        nargs="?",
        default=".",
        help="Path to git repository (default: current directory)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    # Adjust logging level if verbose
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    repo_path = Path(args.repo_path).resolve()

    if not (repo_path / ".git").exists():
        print(f"❌ Not a git repository: {repo_path}", file=sys.stderr)
        sys.exit(1)

    # Detect changes
    result = detect_changes(repo_path)

    # Output
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        # Human-readable output
        print(f"\nProvider: {result['provider']}")
        print(f"Has OpenAPI spec: {result['has_spec']}")

        if "error" in result:
            print(f"Error: {result['error']}")
            sys.exit(1)

        changes = result.get("changes", {})
        print(f"\nBreaking changes: {'Yes' if result['breaking'] else 'No'}")

        if changes.get("added"):
            print(f"\nAdded endpoints ({len(changes['added'])}):")
            for endpoint in changes["added"]:
                print(f"  + {endpoint}")

        if changes.get("removed"):
            print(f"\nRemoved endpoints ({len(changes['removed'])}):")
            for endpoint in changes["removed"]:
                print(f"  - {endpoint}")

        if not changes.get("added") and not changes.get("removed"):
            print("\nNo changes detected")

    sys.exit(0)


if __name__ == "__main__":
    main()
