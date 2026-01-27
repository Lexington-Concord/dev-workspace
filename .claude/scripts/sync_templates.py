#!/usr/bin/env python3
"""
Template configuration sync tool.

Synchronizes .claude configuration from meta-work to service repositories using
a three-tier strategy: symlink (shared), copy (service-specific), merge (JSON).
"""

import argparse
import hashlib
import json
import logging
import os
import sys
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def discover_services(workspace_dir: Path, exclude_self: bool = True) -> list[Path]:
    """Scan workspace for service repositories with .claude/ directories.

    Args:
        workspace_dir: Directory to scan (typically parent of meta-work)
        exclude_self: If True, exclude meta-work itself

    Returns:
        List of paths to service repositories
    """
    services = []
    meta_work_path = Path(__file__).resolve().parent.parent

    if not workspace_dir.exists():
        logging.warning(f"Workspace directory not found: {workspace_dir}")
        return services

    for path in workspace_dir.iterdir():
        if not path.is_dir():
            continue
        if exclude_self and path.resolve() == meta_work_path:
            continue
        claude_dir = path / ".claude"
        if claude_dir.exists() and claude_dir.is_dir():
            services.append(path)
            logging.debug(f"Found service: {path.name}")

    return services


def load_sync_strategy(meta_work_dir: Path) -> dict:
    """Load sync strategy from configuration file.

    Args:
        meta_work_dir: Path to meta-work repository

    Returns:
        Sync strategy configuration dictionary
    """
    strategy_file = meta_work_dir / ".claude" / "sync-strategy.json"

    # Default strategy if file doesn't exist
    default_strategy = {
        "symlink": ["shared", "agents", "commands"],
        "copy": ["domain", "hooks"],
        "merge": ["settings.json"],
        "exclude": ["settings.local.json", ".env", ".cache", "__pycache__"],
    }

    if not strategy_file.exists():
        logging.info("No sync-strategy.json found, using default strategy")
        return default_strategy

    try:
        with open(strategy_file) as f:
            strategy = json.load(f)
        logging.debug(f"Loaded sync strategy: {strategy}")
        return strategy
    except (json.JSONDecodeError, OSError) as e:
        logging.warning(f"Failed to load sync strategy: {e}, using default")
        return default_strategy


def file_hash(file_path: Path) -> str:
    """Calculate SHA256 hash of file.

    Args:
        file_path: Path to file

    Returns:
        Hex digest of file hash
    """
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def files_identical(source: Path, target: Path) -> bool:
    """Check if two files are identical by hash.

    Args:
        source: Source file path
        target: Target file path

    Returns:
        True if files have same hash, False otherwise
    """
    if not source.exists() or not target.exists():
        return False
    return file_hash(source) == file_hash(target)


def sync_symlinks(
    meta_work_claude: Path,
    service_claude: Path,
    dirs_to_link: list[str],
    dry_run: bool = False,
) -> dict:
    """Create symlinks for shared configuration directories.

    Args:
        meta_work_claude: Path to meta-work/.claude
        service_claude: Path to service/.claude
        dirs_to_link: List of directory names to symlink
        dry_run: If True, don't create symlinks

    Returns:
        Dictionary with created, updated, skipped counts
    """
    results = {"created": [], "updated": [], "skipped": []}

    for dir_name in dirs_to_link:
        source = meta_work_claude / dir_name
        target_link = service_claude / dir_name

        if not source.exists():
            logging.warning(f"Source directory not found: {source}")
            continue

        # Calculate relative path from service/.claude to meta-work/.claude
        try:
            relative_source = os.path.relpath(source, target_link.parent)
        except ValueError:
            logging.error(f"Cannot create relative path from {target_link.parent} to {source}")
            continue

        # Check existing symlink
        if target_link.is_symlink():
            current_target = target_link.readlink()
            if str(current_target) == relative_source:
                results["skipped"].append(dir_name)
                logging.debug(f"Symlink already correct: {dir_name}")
                continue
            else:
                # Update stale symlink
                if not dry_run:
                    target_link.unlink()
                    target_link.symlink_to(relative_source)
                results["updated"].append(dir_name)
                logging.info(f"Updated symlink: {dir_name}")
                continue

        # Create new symlink
        if target_link.exists():
            logging.warning(f"Target exists but is not symlink: {target_link}")
            continue

        if not dry_run:
            target_link.parent.mkdir(parents=True, exist_ok=True)
            target_link.symlink_to(relative_source)
        results["created"].append(dir_name)
        logging.info(f"Created symlink: {dir_name}")

    return results


def sync_copies(
    meta_work_claude: Path,
    service_claude: Path,
    dirs_to_copy: list[str],
    dry_run: bool = False,
) -> dict:
    """Copy service-specific configuration directories.

    Args:
        meta_work_claude: Path to meta-work/.claude
        service_claude: Path to service/.claude
        dirs_to_copy: List of directory names to copy
        dry_run: If True, don't copy files

    Returns:
        Dictionary with copied, skipped files and line change counts
    """
    results = {"copied": [], "skipped": [], "line_changes": {}}

    for dir_name in dirs_to_copy:
        source_dir = meta_work_claude / dir_name
        target_dir = service_claude / dir_name

        if not source_dir.exists():
            logging.debug(f"Source directory not found: {source_dir}")
            continue

        # Copy all files in directory
        for source_file in source_dir.rglob("*"):
            if not source_file.is_file():
                continue

            relative_path = source_file.relative_to(source_dir)
            target_file = target_dir / relative_path

            # Check if files are identical
            if files_identical(source_file, target_file):
                results["skipped"].append(str(relative_path))
                continue

            # Calculate line changes for reporting
            if target_file.exists():
                try:
                    with open(source_file) as f:
                        source_lines = len(f.readlines())
                    with open(target_file) as f:
                        target_lines = len(f.readlines())
                    line_diff = abs(source_lines - target_lines)
                    results["line_changes"][str(relative_path)] = line_diff
                except OSError:
                    pass

            # Copy file
            if not dry_run:
                target_file.parent.mkdir(parents=True, exist_ok=True)
                import shutil
                shutil.copy2(source_file, target_file)

            results["copied"].append(str(relative_path))
            logging.info(f"Copied: {dir_name}/{relative_path}")

    return results


def merge_json_settings(
    meta_work_settings: dict, service_settings: dict
) -> dict:
    """Merge JSON settings with service overrides.

    Args:
        meta_work_settings: Settings from meta-work
        service_settings: Settings from service (overrides)

    Returns:
        Merged settings dictionary
    """
    # Deep merge logic: service settings override meta-work
    merged = {**meta_work_settings}

    # Special handling for arrays (like mcpServers, permissions)
    for key, service_value in service_settings.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(service_value, dict):
            # Recursively merge dicts
            merged[key] = {**merged[key], **service_value}
        else:
            # Override with service value
            merged[key] = service_value

    return merged


def sync_merge_files(
    meta_work_claude: Path,
    service_claude: Path,
    files_to_merge: list[str],
    dry_run: bool = False,
) -> dict:
    """Merge JSON configuration files.

    Args:
        meta_work_claude: Path to meta-work/.claude
        service_claude: Path to service/.claude
        files_to_merge: List of filenames to merge
        dry_run: If True, don't write merged files

    Returns:
        Dictionary with merged file paths
    """
    results = {"merged": [], "errors": []}

    for filename in files_to_merge:
        meta_work_file = meta_work_claude / filename
        service_file = service_claude / filename

        if not meta_work_file.exists():
            logging.debug(f"Meta-work file not found: {meta_work_file}")
            continue

        try:
            # Load meta-work settings
            with open(meta_work_file) as f:
                meta_work_data = json.load(f)

            # Load service settings (if exists)
            if service_file.exists():
                with open(service_file) as f:
                    service_data = json.load(f)
            else:
                service_data = {}

            # Merge
            merged_data = merge_json_settings(meta_work_data, service_data)

            # Write merged file
            if not dry_run:
                service_file.parent.mkdir(parents=True, exist_ok=True)
                with open(service_file, "w") as f:
                    json.dump(merged_data, f, indent=2)
                    f.write("\n")  # Trailing newline

            results["merged"].append(filename)
            logging.info(f"Merged: {filename}")

        except (json.JSONDecodeError, OSError) as e:
            logging.error(f"Failed to merge {filename}: {e}")
            results["errors"].append({"file": filename, "error": str(e)})

    return results


def validate_sync(service_claude: Path, strategy: dict) -> dict:
    """Validate synced configurations.

    Args:
        service_claude: Path to service/.claude
        strategy: Sync strategy configuration

    Returns:
        Dictionary with validation results
    """
    results = {"symlinks_ok": True, "json_ok": True, "errors": []}

    # Validate symlinks
    for dir_name in strategy.get("symlink", []):
        link_path = service_claude / dir_name
        if not link_path.is_symlink():
            results["symlinks_ok"] = False
            results["errors"].append(f"Not a symlink: {dir_name}")
            continue
        if not link_path.exists():
            results["symlinks_ok"] = False
            results["errors"].append(f"Broken symlink: {dir_name}")

    # Validate JSON files
    for filename in strategy.get("merge", []):
        json_file = service_claude / filename
        if json_file.exists():
            try:
                with open(json_file) as f:
                    json.load(f)
            except json.JSONDecodeError as e:
                results["json_ok"] = False
                results["errors"].append(f"Invalid JSON in {filename}: {e}")

    return results


def sync_service(
    meta_work_dir: Path,
    service_dir: Path,
    strategy: dict,
    dry_run: bool = False,
) -> dict:
    """Sync configurations to a single service.

    Args:
        meta_work_dir: Path to meta-work repository
        service_dir: Path to service repository
        strategy: Sync strategy configuration
        dry_run: If True, don't make changes

    Returns:
        Dictionary with sync results
    """
    meta_work_claude = meta_work_dir / ".claude"
    service_claude = service_dir / ".claude"

    results = {
        "service": service_dir.name,
        "symlinks": {},
        "copies": {},
        "merges": {},
        "validation": {},
    }

    # Sync symlinks
    logging.info(f"Syncing symlinks to {service_dir.name}...")
    results["symlinks"] = sync_symlinks(
        meta_work_claude, service_claude, strategy.get("symlink", []), dry_run
    )

    # Sync copies
    logging.info(f"Copying service-specific configs to {service_dir.name}...")
    results["copies"] = sync_copies(
        meta_work_claude, service_claude, strategy.get("copy", []), dry_run
    )

    # Sync merges
    logging.info(f"Merging JSON configs for {service_dir.name}...")
    results["merges"] = sync_merge_files(
        meta_work_claude, service_claude, strategy.get("merge", []), dry_run
    )

    # Validate (if not dry run)
    if not dry_run:
        logging.info(f"Validating synced configs for {service_dir.name}...")
        results["validation"] = validate_sync(service_claude, strategy)

    return results


def print_report(services_results: list[dict], dry_run: bool = False):
    """Print sync report to console.

    Args:
        services_results: List of sync results for each service
        dry_run: If True, indicate this was a dry run
    """
    print("\n" + "━" * 60)
    print("Template Sync Report")
    if dry_run:
        print("(DRY RUN - no changes made)")
    print("━" * 60)

    total_services = len(services_results)
    total_files = 0
    total_symlinks = 0
    total_merges = 0

    for result in services_results:
        service_name = result["service"]
        print(f"\n{service_name}:")

        # Symlinks
        symlinks = result["symlinks"]
        created = len(symlinks.get("created", []))
        updated = len(symlinks.get("updated", []))
        if created + updated > 0:
            print(f"  Symlinks: {created} created, {updated} updated")
            total_symlinks += created + updated

        # Copies
        copies = result["copies"]
        copied = len(copies.get("copied", []))
        if copied > 0:
            print(f"  Copied: {copied} files")
            for file_path, lines in copies.get("line_changes", {}).items():
                print(f"    - {file_path} ({lines} lines changed)")
            total_files += copied

        # Merges
        merges = result["merges"]
        merged = len(merges.get("merged", []))
        if merged > 0:
            print(f"  Merged: {', '.join(merges.get('merged', []))}")
            total_merges += merged

        # Validation
        if not dry_run:
            validation = result.get("validation", {})
            if validation.get("errors"):
                print(f"  ⚠️  Validation errors: {len(validation['errors'])}")
                for error in validation["errors"]:
                    print(f"    - {error}")

    print("\n" + "━" * 60)
    print("Summary")
    print("━" * 60)
    print(f"Services synced: {total_services}")
    print(f"Symlinks: {total_symlinks}")
    print(f"Files copied: {total_files}")
    print(f"Settings merged: {total_merges}")

    if not dry_run:
        print("\nNext steps:")
        print("  - Review changes in each service repo")
        print("  - Test with /domain-context in each service")
        print("  - Commit if satisfied")


def main():
    """CLI for template sync."""
    parser = argparse.ArgumentParser(
        description="Sync .claude configurations from meta-work to service repos"
    )
    parser.add_argument(
        "--scan",
        action="store_true",
        help="Discover services only (no sync)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without applying",
    )
    parser.add_argument(
        "--service",
        help="Sync specific service only (default: all)",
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

    # Determine meta-work directory
    # Script is at: meta-work/.claude/scripts/sync_templates.py
    # So parent.parent.parent = meta-work/
    meta_work_dir = Path(__file__).resolve().parent.parent.parent
    workspace_dir = meta_work_dir.parent

    logging.info(f"Meta-work directory: {meta_work_dir}")
    logging.info(f"Workspace directory: {workspace_dir}")

    # Discover services
    logging.info("Discovering services...")
    services = discover_services(workspace_dir)

    if not services:
        print("❌ No services found in workspace")
        print(f"   Searched in: {workspace_dir}")
        print("   Looking for directories with .claude/ subdirectory")
        sys.exit(1)

    print(f"\n✓ Found {len(services)} service(s):")
    for service in services:
        print(f"  - {service.name}")

    # If --scan only, exit here
    if args.scan:
        sys.exit(0)

    # Filter by --service if specified
    if args.service:
        services = [s for s in services if s.name == args.service]
        if not services:
            print(f"❌ Service not found: {args.service}")
            sys.exit(1)

    # Load sync strategy
    strategy = load_sync_strategy(meta_work_dir)

    # Sync each service
    results = []
    for service_dir in services:
        result = sync_service(meta_work_dir, service_dir, strategy, args.dry_run)
        results.append(result)

    # Print report
    print_report(results, args.dry_run)

    sys.exit(0)


if __name__ == "__main__":
    main()
