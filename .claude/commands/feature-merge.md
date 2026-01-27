---
description: Merge completed parallel work
argument-hint: [base-branch]
---

# Merge Parallel Feature Work

Integrate work from parallel worktrees back into the main branch with conflict resolution and testing.

## Usage

```bash
/feature-merge [base-branch]
```

## Arguments

- **base-branch**: Target branch to merge into (default: current branch in main worktree)

## What It Does

1. **Identifies completed worktrees** from parallel work
2. **Checks merge viability** (tests pass, no conflicts)
3. **Merges in safe order** (dependencies first)
4. **Resolves conflicts** if any
5. **Runs integration tests** after merge
6. **Cleans up worktrees** after successful merge

## Execution Steps

### 1. Pre-Merge Validation

For each worktree:
- ✅ All tests passing
- ✅ Linting and type checks pass
- ✅ No uncommitted changes
- ✅ Branch up to date with base

### 2. Conflict Detection

```bash
# Check for conflicts before merging
git merge-tree base-branch feature-branch
```

Identifies:
- File conflicts
- Semantic conflicts
- Integration issues

### 3. Merge Order

Merges in dependency order:
1. Database models/migrations
2. Core services/business logic
3. API endpoints
4. Tests
5. Documentation

### 4. Integration Testing

After each merge:

```bash
# Run full test suite
pytest

# Run linting
ruff check .
mypy .
```

**If any failures:** Stop, report issues, wait for fixes

### 5. Cleanup

After successful merge:
- Removes worktree directories
- Deletes feature branches (optional)
- Updates main worktree

## Conflict Resolution

If conflicts detected:
1. **Reports conflicts** with file locations
2. **Suggests resolution** based on changes
3. **Waits for manual resolution** if needed
4. **Re-validates** after resolution

## Example Output

```
## Merging Parallel Feature Work

### Pre-Merge Status
✅ auth-models: Tests passing, ready to merge
✅ auth-email: Tests passing, ready to merge
✅ auth-api: Tests passing, ready to merge
⚠️ auth-tests: 2 test failures, needs attention

Pausing merge - fixing test failures in auth-tests...

### Merge Progress
✅ Merged auth-models → main (no conflicts)
✅ Merged auth-email → main (no conflicts)
✅ Merged auth-api → main (resolved 1 conflict in routes.py)
✅ Merged auth-tests → main (no conflicts)

### Integration Test
Running full test suite...
✅ 124/124 tests passing
✅ Ruff: 0 violations
✅ MyPy: 0 type errors

### Cleanup
Removed 4 worktrees
Deleted 4 feature branches

✅ Feature merge complete!
```

## Safety Guarantees

- **No forced merges** - All conflicts must be resolved
- **Integration tested** - Full test suite after merge
- **Rollback available** - Can revert if issues found
- **Preserves history** - All feature branches merged, not rebased

## After Merge

Main branch now contains:
- All parallel work integrated
- Tests passing
- No linting violations
- Ready for deployment

---

**Tip:** Review integration carefully even if tests pass - parallel work may have semantic conflicts not caught by tests.
