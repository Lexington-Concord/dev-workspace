---
description: Create worktree for parallel development
argument-hint: <branch-name> [base-branch]
---

# Create Worktree

Create a new git worktree for parallel development without switching branches in main directory.

## Usage

```bash
/worktree-create feature-branch-name [base-branch]
```

## Arguments

- **branch-name**: Name for the new branch/worktree (required)
- **base-branch**: Base branch to branch from (default: current branch)

## Examples

```bash
# Create worktree from current branch
/worktree-create fix-login-bug

# Create worktree from specific branch
/worktree-create add-feature main

# Create worktree from main branch
/worktree-create refactor-api main
```

## What It Does

1. Creates new branch: `<branch-name>`
2. Creates worktree directory: `../<repo>-<branch-name>/`
3. Checks out the branch in the worktree
4. Preserves main working directory state

## Worktree Location

Worktrees are created adjacent to the main repository:

```
/workspace/
├── myrepo/              # Main repository
├── myrepo-feature-1/    # Worktree 1
└── myrepo-feature-2/    # Worktree 2
```

## Benefits

- **No branch switching** in main directory
- **Parallel development** on multiple features
- **Independent builds** (node_modules, venv, etc.)
- **Easy context switching** between features

## After Creation

Navigate to the worktree:

```bash
cd ../<repo>-<branch-name>/
```

Work normally (commits, push, pull, etc.)

## Cleanup

When done, use `/worktree-remove <branch-name>` to clean up.

---

**Tip:** Use worktrees for long-running features while keeping main directory on main/develop branch.
