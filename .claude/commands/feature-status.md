---
description: Check status of parallel feature work
---

# Feature Status

Monitor progress of parallel feature development across multiple worktrees and agents.

## Usage

```bash
/feature-status
```

## What It Shows

For each parallel task:
- **Worktree** and **branch name**
- **Agent status** (running, completed, blocked)
- **Progress indicators** (files changed, commits, tests)
- **Recent activity** (last commit, agent actions)
- **Blockers** (failures, conflicts, dependencies)

## Example Output

```
## Parallel Feature: User Authentication System

### Task 1: Auth Models (auth-models)
Status: ✅ Completed
Agent: Finished 15 minutes ago
Progress:
  - 3 files changed (user.py, session.py, token.py)
  - 2 commits pushed
  - Tests: 12/12 passing
  - Linting: ✅ Clean

### Task 2: Email Service (auth-email)
Status: 🔄 In Progress
Agent: Currently working (started 20 min ago)
Progress:
  - 2 files changed (email_service.py, templates/)
  - 1 commit
  - Tests: 5/7 passing (2 WIP)
  - Linting: ⚠️ 3 violations

### Task 3: API Endpoints (auth-api)
Status: ⏳ Waiting
Agent: Blocked - waiting for auth-models merge
Dependencies:
  - Needs: auth-models (completed, ready to merge)

### Task 4: Tests (auth-tests)
Status: ❌ Failed
Agent: Stopped with errors
Blocker:
  - ImportError: cannot import UserModel
  - Requires auth-models to be available

## Summary

- ✅ 1 completed
- 🔄 1 in progress
- ⏳ 1 waiting
- ❌ 1 blocked

**Next Action**: Merge auth-models to unblock dependent tasks
```

## Status Indicators

- ✅ **Completed** - Task finished successfully
- 🔄 **In Progress** - Agent actively working
- ⏳ **Waiting** - Blocked on dependencies
- ❌ **Failed** - Encountered errors/blockers
- ⚪ **Pending** - Not yet started

## Use Cases

- **Monitor parallel work** without switching branches
- **Identify blockers** early
- **Coordinate merges** based on dependencies
- **Track overall progress** of complex features

## Integration with Other Commands

```bash
# Check status
/feature-status

# If a task is blocked, investigate
/worktree-task auth-tests "check test failures"

# If tasks complete, merge
/feature-merge main
```

---

**Tip:** Run this periodically when using `/feature-parallel` to track progress and identify issues.
