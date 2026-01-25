---
description: Start work on a GitHub Issue
argument-hint: <issue-number> [--parallel]
---

# Start Issue

Pull a GitHub Issue and set up a work session. This is the primary way to begin work in the GitHub-first workflow.

## Usage

```bash
/start-issue 42                  # Start work on issue #42
/start-issue #42                 # Also accepts # prefix
/start-issue 42 --parallel       # Parallel execution mode
```

## What It Does

1. **Fetches issue** from GitHub via `gh` CLI
2. **Parses task checklist** from issue body
3. **Displays session context** with tasks and metadata
4. **Outputs JSON context** for Claude to consume

With `--parallel`:
5. **Analyzes task independence**
6. **Creates worktrees** for parallel work
7. **Spawns agents** per independent task

## Output

```markdown
## Phase 2: Backend Integration

**Parent Plan:** #50 - User Authentication
**Phase:** 2
**URL:** https://github.com/owner/repo/issues/52

**Tasks:** 3 remaining (2/5 complete)

### Active Tasks

- [ ] Create login endpoint
- [ ] Create registration endpoint
- [ ] Implement session middleware

### Session Context

{
  "issue_number": 52,
  "title": "Phase 2: Backend Integration",
  "plan_label": "plan:user-auth",
  ...
}
```

## Parallel Mode

With `--parallel`, Claude will:

1. Identify which tasks can run independently
2. Create worktrees for isolated work
3. Spawn background agents for each task
4. Coordinate results when complete

**Good for:**
- Multiple independent API endpoints
- Frontend + backend simultaneously
- Tests + implementation together

**Not good for:**
- Sequential dependencies
- Single-file changes
- Tasks that share state

## Session Workflow

```
/start-issue 52            # Pull issue, see tasks
[Add tasks to TodoWrite]   # Track progress
[Work on tasks]            # Implement
/session-done              # Post summary to issue
```

## Arguments

| Argument | Description |
|----------|-------------|
| `<issue-number>` | GitHub Issue number (required) |
| `--parallel` | Enable parallel execution mode |
| `--repo <owner/repo>` | Target repo (defaults to git remote) |

## Examples

```bash
# Sequential work
/start-issue 52

# Parallel work on large phase
/start-issue 52 --parallel

# Specific repo
/start-issue 52 --repo myorg/myrepo
```

## Related

- `/plan-to-issues` - Create issues from plan
- `/start-phase` - Start by phase name instead of number
- `/session-done` - End session and update issue
- `/feature-parallel` - Generic parallel execution
