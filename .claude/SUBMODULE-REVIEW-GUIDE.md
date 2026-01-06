# Submodule Review Guide

When working with git submodules (like `backend-template`), standard review commands don't show code changes - they only show commit hash changes. This guide provides tools and workflows for comprehensive submodule reviews.

## Problem: Standard Git Doesn't Show Submodule Changes

```bash
# Standard git diff - doesn't show actual code changes
git diff
# Output: "Subproject commit 9cc320f...a519927-dirty"

# This is useless for code review!
```

## Solution: Use Enhanced Review Commands

### 1. View Changes in a Submodule

**Show all changes in a specific submodule:**
```bash
cd backend-template && git diff HEAD
```

**Show stat summary (file counts and line changes):**
```bash
cd backend-template && git diff --stat HEAD
```

**Show status of modified and untracked files:**
```bash
cd backend-template && git status
```

### 2. Pre-Review Checks (Mandatory for Code Review)

Before reviewing code, check that it passes all quality gates:

**In the submodule directory:**
```bash
cd backend-template

# Linting must pass (zero violations)
uv run ruff check .

# Type checking must pass (zero errors)
uv run mypy .

# Tests must pass (100% pass rate)
uv run pytest
```

**Or use the helper functions** (after sourcing the script):
```bash
source .claude/review-commands.sh

# These check all submodules or a specific one
review_lint backend-template
review_types backend-template
review_tests backend-template
```

### 3. View All Changes Summary

From the parent repository:
```bash
# See which submodules have changes
git status

# See high-level summary of what changed in all submodules
git diff --stat --submodule=short

# See actual code changes in submodules (not just commit hashes)
git diff --submodule=diff | head -500
```

## Submodule Review Workflow

When you need to review code in a submodule (e.g., `backend-template`):

### Step 1: Check What Changed
```bash
cd backend-template
git status -s                    # See modified files
git log --oneline -5             # See recent commits
```

### Step 2: Run Pre-Review Checks
```bash
# Must have ZERO violations/errors
uv run ruff check .
uv run mypy .
uv run pytest
```

**If any checks fail:**
- This is a CRITICAL BLOCKER for code review
- Code must be fixed before review proceeds
- Do not proceed to code review with failing checks

### Step 3: Review Code Changes
```bash
# See all changes since HEAD
git diff HEAD

# See stats (files changed, line counts)
git diff --stat HEAD

# See changes to specific file
git diff HEAD -- path/to/file.py
```

### Step 4: Examine New Files
```bash
# See untracked files (new endpoints, services, etc.)
git ls-files --others --exclude-standard

# See specific new file content
git show :0:<path/to/new/file.py>
```

### Step 5: Review by Category
```bash
# Check API changes
git diff HEAD -- app/api/

# Check model/database changes
git diff HEAD -- app/models/ app/db/

# Check service layer
git diff HEAD -- app/services/

# Check configuration
git diff HEAD -- app/core/ devspace.yaml Dockerfile
```

## Common Review Scenarios

### Scenario 1: Quick Status Check
```bash
cd backend-template
git status
git diff --stat HEAD
```

### Scenario 2: Full Code Review
```bash
cd backend-template

# 1. Verify quality gates
uv run ruff check . && uv run mypy . && uv run pytest

# 2. See all changes
git diff HEAD | less

# 3. Review by area
git diff HEAD -- app/api/
git diff HEAD -- app/models/
git diff HEAD -- app/services/

# 4. Check configuration changes
git diff HEAD -- Dockerfile pyproject.toml devspace.yaml

# 5. Examine new files
git ls-files --others --exclude-standard
```

### Scenario 3: Review Specific Files
```bash
cd backend-template

# See changes to health endpoint
git diff HEAD -- app/api/health.py

# See new order service
git show HEAD:app/services/order_service.py

# Compare before/after
git diff HEAD -- app/db/session.py
```

## Important Notes

### The `-dirty` Marker
```
Subproject commit a519927-dirty
                           ^^^^^
```

The `-dirty` suffix means the submodule has uncommitted changes. Use `git status` inside the submodule to see them.

### Staged vs Unstaged in Submodules
```bash
cd backend-template

# See unstaged (working directory) changes
git diff HEAD

# See staged changes (if any)
git diff --cached HEAD

# See both
git diff HEAD
```

### Viewing from Parent Repo
```bash
# From parent directory, see submodule's detailed status
git -C backend-template status

# See submodule's diff
git -C backend-template diff HEAD

# Check submodule's lint/types
git -C backend-template -C . uv run ruff check .
```

## For Code Review Documentation

When writing a code review for submodule changes:

```markdown
## Findings

### Critical Issues (Must Fix)

#### Issue Name
- **File**: `backend-template/app/api/health.py:25`
- **Problem**: [What's wrong]
- **Impact**: [Why it matters]
- **Fix**: [How to fix it]

### Files Changed Summary
- Modified: 12 files
- Added: 23 files
- Deleted: 1 file
- Test pass rate: 100%
- Linting: ✅ Pass (0 violations)
- Type checking: ✅ Pass (0 errors)
```

## Automation for Multiple Submodules

If you have many submodules, you can check them in parallel:

```bash
# Check all submodules
for submodule in $(git config --file .gitmodules --get-regexp path | awk '{print $2}'); do
  echo "Checking $submodule..."
  (cd "$submodule" && uv run ruff check . && uv run mypy . && uv run pytest) && echo "✅ PASS" || echo "❌ FAIL"
done
```

## Integration with Claude Code Reviews

When using Claude Code's `/review-standard` or `/review-thorough` commands with submodules:

1. Claude will detect the submodule changes
2. You may need to manually navigate into submodule directories for file reads
3. File references should include the submodule path: `backend-template/app/api/health.py:25`
4. Pre-review checks should be run inside the submodule directories

## Troubleshooting

### "fatal: not a git repository"
You're trying to run git commands outside the submodule. Use `cd backend-template` first.

### "No such file or directory"
The submodule may not be initialized. Run from parent:
```bash
git submodule update --init --recursive
```

### Submodule stuck at old commit
```bash
cd backend-template
git fetch origin
git checkout <desired-branch>
cd ..
git add backend-template
git commit -m "Update backend-template to latest"
```

### Changes not showing in parent repo view
Use `git diff --submodule=diff` from parent directory to see actual code changes.
