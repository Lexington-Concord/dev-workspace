"""Subprocess utilities for CLI tools.

Security Note: These functions call external CLI tools (gh, git) with
validated arguments. The S603/S607 warnings are acknowledged but not
applicable because:
1. We only call known-safe binaries (gh, git)
2. Arguments are constructed programmatically, not from user input
3. shell=False prevents injection attacks

All subprocess calls in this module use:
- Explicit check parameter (PLW1510 compliance)
- Full path arrays (no shell expansion)
- capture_output for safe output handling
"""

from __future__ import annotations

import logging
import re
import subprocess

logger = logging.getLogger(__name__)

# Default timeout for commands (30 seconds)
DEFAULT_TIMEOUT = 30


def run_gh_command(
    args: list[str],
    *,
    check: bool = False,
    timeout: int = DEFAULT_TIMEOUT,
    capture_output: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Run a GitHub CLI command safely.

    Args:
        args: Command arguments (without 'gh' prefix)
        check: Raise CalledProcessError on non-zero exit
        timeout: Command timeout in seconds
        capture_output: Capture stdout/stderr

    Returns:
        CompletedProcess result with stdout/stderr as strings

    Example:
        result = run_gh_command(["issue", "list", "--repo", "owner/repo"])
        if result.returncode == 0:
            issues = json.loads(result.stdout)
    """
    cmd = ["gh", *args]
    logger.debug(f"Running gh command: {' '.join(cmd)}")

    # S603: gh is a trusted GitHub CLI tool, arguments are programmatic
    return subprocess.run(  # noqa: S603
        cmd,
        capture_output=capture_output,
        text=True,
        check=check,
        timeout=timeout,
    )


def run_git_command(
    args: list[str],
    *,
    cwd: str | None = None,
    check: bool = False,
    timeout: int = DEFAULT_TIMEOUT,
    capture_output: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Run a git command safely.

    Args:
        args: Command arguments (without 'git' prefix)
        cwd: Working directory for the command
        check: Raise CalledProcessError on non-zero exit
        timeout: Command timeout in seconds
        capture_output: Capture stdout/stderr

    Returns:
        CompletedProcess result with stdout/stderr as strings

    Example:
        result = run_git_command(["status", "--porcelain"], cwd="/path/to/repo")
        if result.returncode == 0:
            modified_files = result.stdout.strip().split("\\n")
    """
    cmd = ["git", *args]
    logger.debug(f"Running git command: {' '.join(cmd)}")

    # S603: git is a trusted version control tool, arguments are programmatic
    return subprocess.run(  # noqa: S603
        cmd,
        capture_output=capture_output,
        text=True,
        cwd=cwd,
        check=check,
        timeout=timeout,
    )


def check_gh_auth() -> bool:
    """Check if GitHub CLI is authenticated.

    Returns:
        True if authenticated, False otherwise
    """
    result = run_gh_command(["auth", "status"], check=False)
    return result.returncode == 0


def get_repo_from_remote(cwd: str | None = None) -> str | None:
    """Extract owner/repo from git remote origin.

    Args:
        cwd: Working directory to run git command in

    Returns:
        Repository string in 'owner/repo' format, or None if not found
    """
    result = run_git_command(["remote", "get-url", "origin"], cwd=cwd, check=False)
    if result.returncode != 0:
        return None

    url = result.stdout.strip()
    # Handle SSH and HTTPS URLs:
    # git@github.com:owner/repo.git
    # https://github.com/owner/repo.git
    match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", url)
    if match:
        return match.group(1)
    return None
