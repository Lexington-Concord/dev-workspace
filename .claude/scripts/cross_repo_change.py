#!/usr/bin/env python3
"""
Cross-repo change orchestration.

Coordinates breaking API changes across multiple microservices with linked PRs.
"""

import argparse
import json
import logging
import subprocess
import sys
from datetime import date
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

# State file for tracking active coordinated changes
STATE_FILE = Path.home() / ".claude" / ".cross-repo-state.json"


def load_state() -> dict:
    """Load cross-repo change state.

    Returns:
        State dictionary or empty dict if no state file
    """
    if not STATE_FILE.exists():
        return {}

    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        logging.warning(f"Failed to load state: {e}")
        return {}


def save_state(state: dict):
    """Save cross-repo change state.

    Args:
        state: State dictionary to save
    """
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(STATE_FILE, "w") as f:
            json.dump(state, f, indent=2)
    except OSError as e:
        logging.error(f"Failed to save state: {e}")


def clear_state():
    """Clear cross-repo change state."""
    if STATE_FILE.exists():
        STATE_FILE.unlink()


def run_command(cmd: list[str], cwd: Path | None = None) -> tuple[bool, str]:
    """Run shell command and return success status and output.

    Args:
        cmd: Command and arguments as list
        cwd: Working directory (optional)

    Returns:
        Tuple of (success, output)
    """
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True,
            cwd=cwd,
        )
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        return False, e.stderr


def detect_changes(provider_path: Path) -> dict:
    """Detect API changes in provider service.

    Args:
        provider_path: Path to provider repository

    Returns:
        Change detection results
    """
    detect_script = Path(__file__).parent / "detect_api_changes.py"

    success, output = run_command(
        [str(detect_script), str(provider_path), "--json"]
    )

    if not success:
        logging.error(f"Change detection failed: {output}")
        return {}

    try:
        return json.loads(output)
    except json.JSONDecodeError as e:
        logging.error(f"Failed to parse change detection output: {e}")
        return {}


def find_affected_services(provider: str, meta_work_dir: Path) -> list[str]:
    """Find services affected by provider changes.

    Args:
        provider: Provider service name
        meta_work_dir: Path to meta-work repository

    Returns:
        List of affected service names
    """
    dependency_script = meta_work_dir / "mcp-servers" / "dependency-graph-mcp" / "dependency-graph.sh"

    if not dependency_script.exists():
        logging.error(f"Dependency graph script not found: {dependency_script}")
        return []

    success, output = run_command(
        [str(dependency_script), "get_downstream", provider]
    )

    if not success:
        logging.warning(f"Failed to get downstream services: {output}")
        return []

    # Parse output (JSON format expected)
    try:
        result = json.loads(output)
        return result.get("downstream", [])
    except json.JSONDecodeError:
        # Fall back to line-based parsing
        return [line.strip() for line in output.split("\n") if line.strip()]


def create_worktree(
    service_path: Path, branch_name: str, workspace_dir: Path
) -> Path | None:
    """Create git worktree for service.

    Args:
        service_path: Path to service repository
        branch_name: Branch name to create
        workspace_dir: Parent directory for worktrees

    Returns:
        Path to created worktree or None on failure
    """
    worktree_path = workspace_dir / f"{service_path.name}-{branch_name}"

    # Check if worktree already exists
    if worktree_path.exists():
        logging.warning(f"Worktree already exists: {worktree_path}")
        return worktree_path

    # Create worktree
    success, output = run_command(
        ["git", "worktree", "add", str(worktree_path), "-b", branch_name],
        cwd=service_path,
    )

    if not success:
        logging.error(f"Failed to create worktree: {output}")
        return None

    logging.info(f"✓ Created worktree: {worktree_path}")
    return worktree_path


def remove_worktree(service_path: Path, worktree_path: Path, delete_branch: bool = False):
    """Remove git worktree.

    Args:
        service_path: Path to service repository
        worktree_path: Path to worktree to remove
        delete_branch: If True, also delete the branch
    """
    if not worktree_path.exists():
        return

    # Remove worktree
    success, output = run_command(
        ["git", "worktree", "remove", str(worktree_path)],
        cwd=service_path,
    )

    if not success:
        logging.warning(f"Failed to remove worktree: {output}")
        return

    logging.info(f"✓ Removed worktree: {worktree_path}")

    # Optionally delete branch
    if delete_branch:
        branch_name = worktree_path.name.replace(f"{service_path.name}-", "")
        run_command(
            ["git", "branch", "-D", branch_name],
            cwd=service_path,
        )


def generate_change_id(change_description: str) -> str:
    """Generate change ID from description.

    Args:
        change_description: Human-readable change description

    Returns:
        Slugified change ID
    """
    # Simple slugification
    slug = change_description.lower()
    slug = slug.replace(" ", "-")
    slug = "".join(c for c in slug if c.isalnum() or c == "-")
    return slug[:50]  # Limit length


def coordinate_change(
    provider_path: Path,
    change_description: str | None,
    meta_work_dir: Path,
    dry_run: bool = False,
) -> dict:
    """Coordinate breaking API change across services.

    Args:
        provider_path: Path to provider repository
        change_description: Manual change description (optional)
        meta_work_dir: Path to meta-work repository
        dry_run: If True, don't create worktrees

    Returns:
        Dictionary with coordination results
    """
    # Detect changes
    logging.info("Detecting API changes...")
    changes = detect_changes(provider_path)

    if not changes.get("has_spec"):
        return {
            "status": "error",
            "error": "No OpenAPI spec found in provider",
        }

    if not changes.get("breaking") and not change_description:
        return {
            "status": "no_changes",
            "message": "No breaking changes detected",
        }

    provider_name = changes["provider"]
    logging.info(f"Provider: {provider_name}")

    # Find affected services
    logging.info("Finding affected services...")
    affected = find_affected_services(provider_name, meta_work_dir)
    logging.info(f"Affected services: {len(affected)}")

    if not affected:
        return {
            "status": "no_affected",
            "message": "No affected services found",
        }

    # Generate branch name
    if change_description:
        change_id = generate_change_id(change_description)
    else:
        endpoints = ", ".join(changes.get("affected_endpoints", [])[:2])
        change_id = generate_change_id(f"api-change-{endpoints}")

    branch_name = f"{change_id}-{date.today()}"
    logging.info(f"Branch name: {branch_name}")

    # Create worktrees
    workspace_dir = provider_path.parent
    worktrees = {}

    if not dry_run:
        # Provider worktree
        provider_worktree = create_worktree(provider_path, branch_name, workspace_dir)
        if provider_worktree:
            worktrees[provider_name] = str(provider_worktree)

        # Consumer worktrees
        for service_name in affected:
            service_path = workspace_dir / service_name
            if not service_path.exists():
                logging.warning(f"Service path not found: {service_path}")
                continue

            worktree = create_worktree(service_path, branch_name, workspace_dir)
            if worktree:
                worktrees[service_name] = str(worktree)

        # Save state
        state = {
            "provider": provider_name,
            "change_description": change_description or "API changes",
            "branch_name": branch_name,
            "affected_services": affected,
            "worktrees": worktrees,
            "agents": {},  # Populated by caller
        }
        save_state(state)

    return {
        "status": "success",
        "provider": provider_name,
        "affected_services": affected,
        "branch_name": branch_name,
        "worktrees": worktrees if not dry_run else {},
        "changes": changes,
    }


def cancel_workflow() -> dict:
    """Cancel active cross-repo workflow and cleanup.

    Returns:
        Dictionary with cleanup results
    """
    logging.info("Canceling cross-repo workflow...")

    # Load state
    state = load_state()

    if not state:
        return {
            "status": "no_active_workflow",
            "message": "No active cross-repo workflow found",
        }

    # Remove worktrees
    provider = state.get("provider")
    worktrees = state.get("worktrees", {})
    workspace_dir = Path.cwd().parent

    removed_count = 0
    for service_name, worktree_path_str in worktrees.items():
        worktree_path = Path(worktree_path_str)
        service_path = workspace_dir / service_name

        if service_path.exists():
            remove_worktree(service_path, worktree_path, delete_branch=False)
            removed_count += 1

    # Clear state
    clear_state()

    logging.info(f"✓ Cleaned up {removed_count} worktrees")

    return {
        "status": "success",
        "removed_worktrees": removed_count,
        "message": "Workflow canceled, worktrees removed",
    }


def main():
    """CLI for cross-repo change coordination."""
    parser = argparse.ArgumentParser(
        description="Coordinate breaking API changes across repos"
    )
    parser.add_argument(
        "--provider",
        help="Provider service name (auto-detects if omitted)",
    )
    parser.add_argument(
        "--change",
        help="Manual change description",
    )
    parser.add_argument(
        "--create-prs",
        action="store_true",
        help="Generate linked PRs (requires agents complete)",
    )
    parser.add_argument(
        "--cancel",
        action="store_true",
        help="Cancel workflow and cleanup worktrees",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Detect changes and impact without creating worktrees",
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

    # Handle --cancel
    if args.cancel:
        result = cancel_workflow()
        print(json.dumps(result, indent=2))
        sys.exit(0 if result["status"] == "success" else 1)

    # Handle --create-prs
    if args.create_prs:
        print("❌ PR creation not yet implemented")
        print("   Use gh CLI manually to create linked PRs")
        sys.exit(1)

    # Determine provider path
    if args.provider:
        provider_path = Path.cwd().parent / args.provider
    else:
        provider_path = Path.cwd()

    if not provider_path.exists():
        print(f"❌ Provider path not found: {provider_path}", file=sys.stderr)
        sys.exit(1)

    # Determine meta-work directory
    meta_work_dir = Path(__file__).resolve().parent.parent

    # Coordinate change
    result = coordinate_change(
        provider_path,
        args.change,
        meta_work_dir,
        dry_run=args.dry_run,
    )

    # Output
    print(json.dumps(result, indent=2))

    sys.exit(0 if result.get("status") == "success" else 1)


if __name__ == "__main__":
    main()
