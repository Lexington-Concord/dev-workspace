---
description: Check status of all worktrees
---

# Worktree Status

Display detailed status of all git worktrees including git status, branch info, and recent commits.

## Usage

```bash
/worktree-status
```

## What It Shows

For each worktree:
- **Path** and **branch name**
- **Git status** (clean, uncommitted changes, untracked files)
- **Branch relationship** (ahead/behind remote)
- **Recent commits** (last 3 commits)
- **Working directory state**

## Example Output

```
## Worktree: /workspace/myrepo (main)
Branch: main
Status: Clean
Remote: origin/main (up to date)
Recent commits:
  - abc1234 Fix login bug (2 hours ago)
  - def5678 Add user validation (1 day ago)
  - ghi9012 Update dependencies (2 days ago)

## Worktree: /workspace/myrepo-feature-1 (feature-1)
Branch: feature-1
Status: 3 files changed, 2 untracked
Remote: origin/feature-1 (ahead by 2 commits)
Recent commits:
  - jkl3456 WIP: Add feature (10 min ago)
  - mno7890 Start feature implementation (1 hour ago)
```

## Use Cases

- **Check all work in progress** across worktrees
- **Identify worktrees needing attention** (uncommitted changes, behind remote)
- **Review recent activity** in each worktree
- **Find forgotten worktrees** with stale branches

## Status Indicators

- **Clean**: No uncommitted changes
- **Dirty**: Uncommitted changes present
- **Untracked**: New files not added to git
- **Ahead/Behind**: Comparison with remote branch

---

**Tip:** Run this before creating new worktrees to check for existing work.
