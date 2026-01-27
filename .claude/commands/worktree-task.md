---
description: Run a task in a specific worktree
argument-hint: <branch-name> <task-description>
---

# Run Task in Worktree

Execute a task or command in a specific worktree without leaving current directory.

## Usage

```bash
/worktree-task <branch-name> <task-description>
```

## Arguments

- **branch-name**: Worktree to run task in (required)
- **task-description**: Task or command to execute (required)

## Examples

```bash
# Run tests in specific worktree
/worktree-task feature-1 "run tests"

# Build project in worktree
/worktree-task bugfix-2 "build the project"

# Check status in worktree
/worktree-task feature-3 "show git status and recent commits"
```

## What It Does

1. Locates the worktree for `<branch-name>`
2. Changes to that directory
3. Executes the task
4. Returns results
5. Returns to original directory

## Use Cases

- **Run tests** in parallel worktrees
- **Check build status** without switching
- **Compare implementations** across branches
- **Execute commands** in multiple worktrees

## Task Execution

Tasks are interpreted as:
- Shell commands (if starting with specific keywords)
- General instructions (delegated to appropriate tools)

## Example Workflow

```bash
# Create two worktrees for parallel features
/worktree-create feature-a
/worktree-create feature-b

# Run tests in both
/worktree-task feature-a "run pytest"
/worktree-task feature-b "run pytest"

# Compare results without switching directories
```

---

**Tip:** Combine with background execution for parallel task runs across worktrees.
