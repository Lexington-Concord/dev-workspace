---
description: Remove a worktree
argument-hint: <branch-name>
---

# Remove Worktree

Safely remove a git worktree and optionally its branch.

## Usage

```bash
/worktree-remove <branch-name>
```

## Arguments

- **branch-name**: Name of the worktree/branch to remove (required)

## Examples

```bash
# Remove worktree (keeps branch)
/worktree-remove feature-branch

# Remove worktree after merging feature
/worktree-remove merged-feature
```

## What It Does

1. **Checks if worktree has uncommitted changes** → Warns if dirty
2. **Removes worktree directory** (if confirmed)
3. **Asks about deleting branch** (optional)
4. **Cleans up git worktree tracking**

## Safety Checks

- **Uncommitted changes**: Warns and asks for confirmation
- **Unmerged branch**: Warns before deletion
- **Branch deletion**: Asks separately from worktree removal

## Force Removal

If worktree directory was manually deleted:

```bash
# Clean up git tracking
git worktree prune
```

## After Removal

- Worktree directory deleted
- Branch optionally deleted
- Main repository unaffected

---

**Warning:** This deletes the worktree directory. Commit or stash changes first.
