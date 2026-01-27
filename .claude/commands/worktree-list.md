---
description: List worktrees for current repo
---

# List Worktrees

Display all git worktrees for the current repository.

## Usage

```bash
/worktree-list
```

## What It Does

Shows:
- Worktree path
- Branch name
- Commit hash
- Status (if dirty/clean)

## Example Output

```
/workspace/myrepo              main     abc1234 [main]
/workspace/myrepo-feature-1    feature-1 def5678
/workspace/myrepo-bugfix-2     bugfix-2  ghi9012 +
```

## Status Indicators

- `[main]` - Main working directory
- `+` - Has uncommitted changes
- No indicator - Clean worktree

## Use Cases

- **Check active worktrees** before creating new ones
- **Find worktree locations** for navigation
- **Identify stale worktrees** for cleanup

---

**Tip:** Combine with `/worktree-status` for detailed status of each worktree.
