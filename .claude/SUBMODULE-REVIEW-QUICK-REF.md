# Submodule Review - Quick Reference

## TL;DR: Review a Submodule in 5 Steps

```bash
# 1. Check scope
cd backend-template && git diff --stat HEAD

# 2. Run pre-checks (MUST ALL PASS)
uv run ruff check .     # Zero violations
uv run mypy .           # Zero errors
uv run pytest           # 100% pass rate

# 3. See changes
git diff HEAD | less

# 4. Review by area
git diff HEAD -- app/api/
git diff HEAD -- app/services/
git diff HEAD -- app/models/

# 5. Check config changes
git diff HEAD -- Dockerfile pyproject.toml devspace.yaml
```

## Key Commands

### Status
```bash
cd backend-template
git status                  # What changed?
git diff --stat HEAD        # How much?
git log --oneline -5        # What commits?
```

### See All Code Changes
```bash
git diff HEAD                           # All changes
git diff HEAD -- app/api/               # Just API changes
git diff HEAD -- app/api/orders.py      # Specific file
git show HEAD:path/to/file.py           # See old version
```

### See New Files
```bash
git ls-files --others --exclude-standard
```

### Pre-Review Checks
```bash
uv run ruff check .         # Linting
uv run mypy .               # Type checking
uv run pytest               # Tests
uv run pytest -v            # Verbose test output
uv run pytest --tb=short    # Short error output
```

## Severity Levels

| Level | Must Fix? | Example |
|-------|-----------|---------|
| 🚨 Critical | YES | Type errors, security issues, linting violations |
| ⚠️ Major | YES | Logic errors, missing tests, architectural issues |
| ℹ️ Low | NO | Style inconsistencies, documentation gaps |

## Pre-Review Check Results

### ✅ All Pass - Ready to Review
```
✅ Ruff: 0 violations
✅ MyPy: Success: no issues found
✅ Tests: 24 passed in 1.23s
```
→ Proceed to code review

### ❌ Any Fail - STOP (Critical Blocker)
```
❌ Ruff: 5 violations found
```
→ Code must be fixed first, review cannot proceed

## File Change Categories

| Path | Review Focus |
|------|--------------|
| `app/api/*.py` | Request validation, error handling, response schemas |
| `app/models/*.py` | Pydantic validators, field constraints, relationships |
| `app/services/*.py` | Business logic, database queries, error handling |
| `app/core/*.py` | Configuration, constants, global setup |
| `app/db/*.py` | Database session, connection pooling |
| `app/tests/*.py` | Test coverage, test patterns, mocking |
| `Dockerfile` | Security (root/non-root), dependency caching |
| `pyproject.toml` | Dependencies, versions, configuration |
| `devspace.yaml` | Dev environment, container config |
| `alembic/versions/` | Database migrations, schema changes |

## When to Delegate to Agents

**Yes, use agents:**
- Complex architecture changes (5+ interdependent files)
- Performance-critical code
- Extensive test suite needing quality review
- Deployment configuration changes
- Code that spans multiple layers

**No, review directly:**
- Simple endpoint additions
- Single-file changes
- Straightforward bug fixes
- One-liner improvements
- New models/services in isolation

## Review Report Template

```markdown
# Code Review: [Feature Name]

## Pre-Review Status
- Ruff: ✅ PASS (0 violations)
- MyPy: ✅ PASS (0 errors)
- Tests: ✅ PASS (24/24)

## Summary
- Modified: N files
- Added: N files
- Deleted: N files

## 🚨 Critical Issues

#### [Title]
- File: `path/to/file.py:123`
- Problem: [What]
- Impact: [Why it matters]
- Fix: [How]

## ⚠️ Major Concerns

#### [Title]
- File: `path/to/file.py:456`
- Problem: [What]
- Impact: [Why it matters]
- Fix: [How]

## Status
- [ ] All critical issues fixed
- [ ] All major issues addressed
- [ ] Pre-checks still passing
- [ ] Ready to merge
```

## Common Issues in Submodule Reviews

| Issue | Check |
|-------|-------|
| Running root in Docker | `git diff -- Dockerfile` |
| Hardcoded secrets | `grep -r "password\|secret\|key" app/` |
| Missing error handling | `git diff -- app/api/` check for try/except |
| Type errors | `uv run mypy .` must pass |
| Linting violations | `uv run ruff check .` must pass |
| Test failures | `uv run pytest` must be 100% passing |
| N+1 queries | Review `app/services/*.py` and `app/models/*.py` |
| Unvalidated input | Check request models have validators |

## Exit Criteria ✅

Code is ready when:

```
✅ uv run ruff check .        → PASS (0 violations)
✅ uv run mypy .              → PASS (0 errors)
✅ uv run pytest              → PASS (100%)
✅ All CRITICAL issues        → FIXED
✅ All MAJOR issues           → ADDRESSED or APPROVED
✅ New tests added            → Present and passing
✅ Patterns match existing     → Code
✅ No regressions             → All old tests still pass
```

## Shortcuts

From parent repo to check submodule:
```bash
git -C backend-template diff HEAD --stat       # See changes
git -C backend-template status                 # See status
git -C backend-template diff HEAD | head -100  # See first part of diff
```

Inside submodule:
```bash
cd backend-template
git diff HEAD           # See all changes
git status -s           # Quick summary
git log --oneline -5    # See commits
```

## Need Help?

See detailed guides:
- Full workflow: [REVIEW-SUBMODULE-WORKFLOW.md](REVIEW-SUBMODULE-WORKFLOW.md)
- Troubleshooting: [SUBMODULE-REVIEW-GUIDE.md](SUBMODULE-REVIEW-GUIDE.md)
- Helper scripts: [review-commands.sh](review-commands.sh)
