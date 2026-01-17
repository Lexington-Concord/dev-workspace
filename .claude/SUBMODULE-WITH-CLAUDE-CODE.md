# Using Submodule Reviews with Claude Code Skills

Guide to using Claude Code's review skills (`/review-standard`, `/review-thorough`) with git submodules.

## Problem

The default `/review-standard` and `/review-thorough` skills work with the main repository but don't show actual code changes inside submodules - they only show commit hash changes.

## Solution

Use these enhanced commands BEFORE invoking review skills:

## Step-by-Step Workflow

### 1. Pre-Review Preparation (Before Calling `/review-standard`)

```bash
# Navigate to submodule
cd backend-template

# Step A: Run quality checks (these MUST all pass)
uv run ruff check .     # Must have 0 violations
uv run mypy .           # Must have 0 errors
uv run pytest           # Must have 100% pass rate

# Step B: Get the scope
git status -s           # See which files changed
git diff --stat HEAD    # See line counts by file
git diff HEAD > /tmp/review.diff  # Save diff for reference

# Step C: Document the changes
git log --oneline -1    # See the commit
```

**If any quality check fails:** STOP. This is a blocker. Fix before asking Claude Code to review.

### 2. Prepare Context for Claude Code

When invoking `/review-standard`:

**Option A: Ask Claude to review inside the submodule**

Tell Claude explicitly:
```
I want to review code in backend-template submodule.
Here are the changes:
- Modified files: 12
- Added files: 23
- Test status: All passing

Please review using /review-standard.
When reading files, use paths like: backend-template/app/api/orders.py
```

**Option B: Copy specific changes to share**

```bash
cd backend-template

# Get the diff for a specific area
git diff HEAD -- app/api/ > /tmp/api-changes.diff

# Get file list
git diff HEAD --name-only | tee /tmp/changed-files.txt
```

Then ask Claude:
```
Review these API changes (see attached diff):
- 3 new endpoints: orders, documents, activity_logs
- Modified health endpoint with logging
- Updated route registration

Focus on: error handling, validation, consistency with existing patterns
```

### 3. Invoke Claude Code Review

After preparation, invoke:

```bash
# For submodule review - must specify the path
/review-standard

# Claude will ask for clarification or access to files
# Make sure to direct it to the submodule directory
```

### 4. When Claude Reads Files

Claude may ask to read specific files. Direct it properly:

**Wrong:**
```
"Read app/api/orders.py"
```

**Right:**
```
"Read /home/matthew/workspace/interviews/genhealth/backend-template/app/api/orders.py"
```

Or tell Claude:
```
The files are in the backend-template submodule.
When you read files, use this pattern:
/home/matthew/workspace/interviews/genhealth/backend-template/[path]

Example: /home/matthew/workspace/interviews/genhealth/backend-template/app/api/orders.py
```

## Recommended Approach: Hybrid Manual + Claude

Since submodule support in Claude's tools is limited, here's the most effective workflow:

### Phase 1: You Review Infrastructure & Config (2-5 min)
```bash
cd backend-template

# These you should review directly
git diff HEAD -- Dockerfile pyproject.toml devspace.yaml

# Check for:
# - Security issues (hardcoded secrets, root user, etc.)
# - Dependency changes (major versions?)
# - Configuration consistency
```

### Phase 2: You Run Pre-Checks (2 min)
```bash
cd backend-template
uv run ruff check .
uv run mypy .
uv run pytest
```

### Phase 3: Claude Reviews Code Quality (5-10 min)

Tell Claude:
```
I have a backend-template submodule with these changes:
✅ Ruff: 0 violations
✅ MyPy: 0 type errors
✅ Tests: 100% passing (24/24)

Files:
- Modified: app/api/health.py, app/api/routes.py, app/core/config.py, etc.
- Added: app/api/orders.py, app/api/documents.py, app/services/order_service.py, etc.

Please review using /review-standard.
Focus on:
1. API endpoint patterns and validation
2. Service layer architecture
3. Model definitions and validators
4. Test coverage for new features

File references should use: backend-template/[path]
When reading files, use absolute paths in /home/matthew/workspace/interviews/genhealth/
```

Then invoke: `/review-standard`

### Phase 4: Address Findings (Variable)

Claude will provide findings. You implement fixes:

```bash
cd backend-template

# Read the finding
cat <<EOF
File: backend-template/app/api/orders.py:42
Issue: Missing error handling on database call
Fix: Wrap in try/except and return 500 on failure
EOF

# Fix it
# Then re-run checks
uv run ruff check .
uv run mypy .
uv run pytest

# Commit
git add -A
git commit -m "Fix: Add error handling to orders API"
```

## Complete Example: Real Submodule Review

```bash
# SETUP
cd /home/matthew/workspace/interviews/genhealth/backend-template

# PRE-CHECKS
echo "=== Running quality checks ==="
uv run ruff check . || exit 1
uv run mypy . || exit 1
uv run pytest || exit 1

# SCOPE
echo "=== Changes summary ==="
git diff --stat HEAD

echo "=== Files changed ==="
git diff HEAD --name-only

echo "=== Commits ==="
git log --oneline -3

# CONFIG/INFRA REVIEW (you)
echo "=== Infrastructure changes ==="
git diff HEAD -- Dockerfile pyproject.toml devspace.yaml

# Prepare for Claude
echo "=== Saving context ==="
git diff HEAD > /tmp/submodule-changes.diff
git diff HEAD --stat > /tmp/submodule-summary.txt
git ls-files --others --exclude-standard > /tmp/new-files.txt

# INVOKE CLAUDE
echo "Ready for /review-standard"
echo "Tell Claude:"
echo "  - Submodule: backend-template"
echo "  - Pre-checks: ✅ All passing"
echo "  - See summary in /tmp/submodule-summary.txt"
```

## Key Points for Claude

When sharing context with Claude:

1. **Always mention pre-check status:**
   ```
   Pre-review checks:
   ✅ Ruff: 0 violations
   ✅ MyPy: 0 type errors
   ✅ Pytest: 100% passing (24 tests)
   ```

2. **Use full paths for file reading:**
   ```
   /home/matthew/workspace/interviews/genhealth/backend-template/app/api/orders.py
   ```

3. **Reference submodule in file discussions:**
   ```
   File: backend-template/app/api/orders.py:42
   Problem: Missing validation
   Fix: Add OrderValidator
   ```

4. **Mention architecture context:**
   ```
   This adds new GenHealth.ai v1 API endpoints for:
   - Orders (OrderService)
   - Documents (DocumentService, PDFExtractor)
   - Activity Logs (ActivityLogService)
   ```

## Automated Pre-Check Script

Create a shell alias:

```bash
# Add to ~/.bashrc or ~/.zshrc
alias review-prep='
  cd backend-template && \
  echo "=== Ruff ===" && uv run ruff check . && \
  echo "=== MyPy ===" && uv run mypy . && \
  echo "=== Pytest ===" && uv run pytest && \
  echo "=== Summary ===" && \
  git diff --stat HEAD && \
  git log --oneline -1
'
```

Then use:
```bash
cd /path/to/genhealth
review-prep
```

## When Using `/review-thorough`

For larger submodule reviews:

1. **Run the same pre-checks**
2. **Tell Claude the scope is larger:**
   ```
   This is a substantial backend feature for GenHealth.ai.
   Pre-checks passing. Ready for thorough review with agents.
   Using /review-thorough for comprehensive analysis.
   ```
3. **Let Claude delegate to specialized agents** (architecture, performance, etc.)

## Integration Checklist

Before asking Claude to review:

- [ ] Navigated to submodule directory
- [ ] Ran `uv run ruff check .` - PASSED
- [ ] Ran `uv run mypy .` - PASSED
- [ ] Ran `uv run pytest` - PASSED (100%)
- [ ] Documented scope (files changed, line counts)
- [ ] Have context about what features were added
- [ ] Will reference files with full paths or `backend-template/[path]`
- [ ] Pre-check results documented to share

## Troubleshooting

### "Claude can't find the file"
Make sure you're providing absolute paths:
```
❌ app/api/orders.py
✅ /home/matthew/workspace/interviews/genhealth/backend-template/app/api/orders.py
```

### "Claude doesn't see submodule changes"
Use `git diff --submodule=diff` from parent to show Claude:
```bash
cd /home/matthew/workspace/interviews/genhealth
git diff --submodule=diff backend-template | head -200
```

### "Tests are failing"
Don't proceed to code review. Fix tests first:
```bash
cd backend-template
uv run pytest --tb=short
# Fix issues
# Re-run
```

### "Multiple submodules"
Create a multi-submodule review script:
```bash
for submodule in backend-template frontend-template; do
  echo "=== Checking $submodule ==="
  (cd "$submodule" && uv run ruff check . && uv run mypy . && uv run pytest) && echo "✅ PASS" || echo "❌ FAIL"
done
```

## Summary

Best practice workflow:

```
1. cd backend-template
2. Run pre-checks (ruff, mypy, pytest)
3. Document scope and context
4. Share with Claude Code
5. Use full paths when Claude reads files
6. Implement findings
7. Re-run pre-checks
8. Commit
```

This ensures Claude has the context needed to provide accurate reviews despite submodule limitations.
