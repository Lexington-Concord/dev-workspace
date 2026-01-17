# Submodule Code Review Workflow

Enhanced `/review-standard` workflow adapted for git submodules.

## Pre-Review Checks (MANDATORY)

These must pass before code review can proceed. Run inside the submodule:

```bash
cd backend-template

# Step 1: Linting check (ZERO violations required)
uv run ruff check .
# Must exit with code 0 and show "0 violations"

# Step 2: Type checking (ZERO errors required)
uv run mypy .
# Must exit with code 0 and show "Success: no issues found"

# Step 3: Test suite (100% pass rate required)
uv run pytest --cov=app
# Must exit with code 0 and show all tests passing

# If ANY fail: STOP - This is a CRITICAL BLOCKER
# Fix before proceeding to code review
```

**Parallel approach** (if multiple submodules):
```bash
# Check all submodules in parallel
for submodule in backend-template other-service; do
  (
    cd "$submodule"
    echo "=== $submodule ==="
    uv run ruff check . && uv run mypy . && uv run pytest
  ) &
done
wait
```

## Code Review Execution Steps

### 1. Determine Scope

**Inside the submodule, check what changed:**

```bash
cd backend-template
git status --short                    # Modified and untracked files
git diff HEAD --stat                  # Change summary
git log --oneline -3                  # Recent commits
```

**Key questions:**
- How many files changed? (Aim for <20 for standard review)
- How many lines? (Aim for <1000 for standard review)
- Which areas changed? (API, models, services, config, etc.)
- Are there new tests?

**If scope is too large (20+ files, 1000+ lines):** Switch to `/review-thorough`

### 2. Direct Code Review

Review these categories **directly** (no agents needed for most):

#### API Changes
```bash
git diff HEAD -- app/api/
```
**Review for:**
- Request/response schemas match FastAPI patterns
- Error handling covers all status codes
- Route parameters properly validated
- Authentication/authorization present where needed
- Type hints complete on all endpoints

#### Model Changes
```bash
git diff HEAD -- app/models/
```
**Review for:**
- Pydantic validators present
- Field validations match business rules
- Type annotations correct
- Database relationships properly defined
- Constraints documented

#### Service Layer
```bash
git diff HEAD -- app/services/
```
**Review for:**
- Single responsibility principle
- Error handling in all paths
- Database calls properly scoped
- Async/await patterns correct
- No N+1 queries

#### Configuration & Infrastructure
```bash
git diff HEAD -- Dockerfile pyproject.toml devspace.yaml app/core/
```
**Review for:**
- Security implications (env vars, permissions)
- Environment consistency
- Performance settings reasonable
- Logging configured
- Health checks present

#### New Files
```bash
git ls-files --others --exclude-standard
```
**Review for:**
- Pattern consistency with existing code
- Test coverage included
- No duplicated logic
- Clear separation of concerns

### 3. Determine If Agents Needed

**Spawn agents ONLY for:**

- **Architecture complexity**: Multiple interdependent changes across models/services/API
  - Use: `architecture-reviewer` agent

- **Performance concerns**: Database queries, async operations, caching
  - Use: `performance-reviewer` agent

- **Test quality**: Extensive new tests, complex mocking
  - Use: `test-reviewer` agent

- **Deployment configs**: Kubernetes manifests, Docker builds, CI/CD
  - Use: `deployment-reviewer` agent

**Don't use agents for:**
- Simple endpoint additions
- Straightforward model changes
- One-liner fixes or obvious bugs
- Issues you can spot in 2 minutes

### 4. Consolidate Findings

Organize all findings (yours + agents') by severity:

```markdown
# Code Review: Backend GenHealth Integration

## Pre-Review Status
- Ruff: ✅ Pass (0 violations)
- MyPy: ✅ Pass (0 type errors)
- Tests: ✅ 24/24 passing
- Scope: 12 modified, 23 added, 1 deleted

## Findings by Severity

### 🚨 Critical Issues (Must Fix)

#### [Issue 1]
- **File**: `backend-template/app/api/health.py:25`
- **Problem**: Logging f-string not using proper formatting
- **Impact**: Security: f-strings execute code, use formatted strings
- **Fix**: Change `f"Health check timeout: {exc}"` to `"Health check timeout: %s", exc` in logger call

### ⚠️ Major Concerns (Should Fix)

#### [Issue 2]
- **File**: `backend-template/Dockerfile:8`
- **Problem**: USER instruction removed, running as root
- **Impact**: Security: container runs with root privileges
- **Fix**: Restore `USER app` and `chown` instructions

### ℹ️ Low Priority (Nice to Fix)

- **Imports organization**: Some imports not sorted alphabetically in routes.py
- **Documentation**: New endpoints lack docstring examples

## Summary

- **Files reviewed**: 35 (12 modified, 23 new)
- **Findings**: 2 critical, 1 major, 2 low
- **Status**: 🚨 BLOCKED - Critical issues must be fixed
```

## Common Submodule Review Issues

### Issue: Untracked Files Are New Features
```bash
cd backend-template
git ls-files --others --exclude-standard
# Shows: app/api/documents.py, app/services/document_service.py, etc.

# These are NEW, not modified - review them for first-time patterns
```

### Issue: Modified Files Include Config
```bash
# Check for dangerous config changes
git diff HEAD -- app/core/config.py devspace.yaml Dockerfile

# Security checklist:
# - No hardcoded secrets
# - Environment variables used
# - Database credentials not in code
# - Debug mode disabled in production
```

### Issue: Database Migrations Added
```bash
ls -la alembic/versions/
# New migration files = schema changes
# Review for:
# - Backward compatibility
# - Data loss risks
# - Performance impact of new indexes
```

## Review Commands Reference

**From parent repo:**
```bash
# See submodule status
git status                              # Shows backend-template is dirty
git diff --stat --submodule=short      # High-level summary
git diff --submodule=diff              # Actual code diffs
```

**From inside submodule:**
```bash
# Most detailed view for review
cd backend-template
git diff HEAD                   # All unstaged changes
git diff HEAD -- app/api/      # Specific area
git log --oneline -5            # Commit history
git status -s                   # Quick file list
```

## Exit Criteria: Ready for Merge

Code is ready to merge when ALL of these are true:

- ✅ `ruff check` returns 0 violations
- ✅ `mypy` returns 0 type errors
- ✅ `pytest` shows 100% pass rate
- ✅ All CRITICAL findings resolved
- ✅ All MAJOR findings addressed or approved
- ✅ New code follows project patterns
- ✅ Tests added for new functionality
- ✅ No regressions in existing tests

## Example: Real Review Scenario

You have `backend-template` with changes. Here's the full process:

```bash
# 1. Check scope
cd backend-template
git status                          # See what changed
git diff --stat HEAD                # Line counts

# 2. Run pre-checks
uv run ruff check .                 # Must pass
uv run mypy .                       # Must pass
uv run pytest                       # Must pass

# 3. Review by category
git diff HEAD -- app/api/           # New endpoints: orders, documents
git diff HEAD -- app/models/        # New models: Order, Document, APIKey
git diff HEAD -- app/services/      # New services: OrderService, DocumentService
git diff HEAD -- app/core/config.py # Config changes
git diff HEAD -- Dockerfile         # Docker changes
git diff HEAD -- app/tests/         # Test changes

# 4. Create review findings
# (See "Consolidate Findings" example above)

# 5. If agent needed for performance/architecture:
# Delegate with full context about the new endpoints

# 6. Track fixes and re-verify
# (All fixes done, tests still 100% passing)

# 7. Ready to commit/merge
```

## For Using with Claude Code

When working with Claude Code's tools on submodule code:

**File references should include submodule path:**
```
backend-template/app/api/orders.py:42
```

**When reading files:**
```bash
# Tell Claude to read with full path
read /full/path/to/genhealth/backend-template/app/api/orders.py
```

**When checking status:**
```bash
cd backend-template && git status
```

## Checklist for Submodule Code Reviews

- [ ] Pre-review checks pass (ruff, mypy, pytest)
- [ ] Scope determined (file/line counts reasonable for standard review)
- [ ] Changes reviewed by category (API, models, services, config, tests)
- [ ] New files reviewed for pattern consistency
- [ ] Test coverage adequate for changes
- [ ] Database migrations reviewed (if present)
- [ ] Configuration/secrets reviewed
- [ ] Architecture decisions documented
- [ ] No duplicate logic with existing code
- [ ] Performance implications considered
- [ ] All findings consolidated and formatted
- [ ] CRITICAL issues resolved before merge
- [ ] Full test suite passes