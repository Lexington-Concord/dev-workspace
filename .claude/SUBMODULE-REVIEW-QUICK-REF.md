# Submodule Review - Quick Reference

## TL;DR: Review a Submodule in 5 Steps

```bash
# 1. Check scope (from workspace root - NO cd!)
git -C /home/matthew/workspace/meta-work/fastapi-template diff --stat HEAD

# 2. Run pre-checks (MUST ALL PASS)
uv --directory /home/matthew/workspace/meta-work/fastapi-template run ruff check .
uv --directory /home/matthew/workspace/meta-work/fastapi-template run mypy .
uv --directory /home/matthew/workspace/meta-work/fastapi-template run pytest

# 3. See changes
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD | less

# 4. Review by area
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- app/api/
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- app/services/
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- app/models/

# 5. Check config changes
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- Dockerfile pyproject.toml devspace.yaml
```

## Key Commands

### Status (using git -C from workspace root)
```bash
git -C /home/matthew/workspace/meta-work/fastapi-template status
git -C /home/matthew/workspace/meta-work/fastapi-template diff --stat HEAD
git -C /home/matthew/workspace/meta-work/fastapi-template log --oneline -5
```

### See All Code Changes
```bash
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- app/api/
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- app/api/orders.py
git -C /home/matthew/workspace/meta-work/fastapi-template show HEAD:path/to/file.py
```

### See New Files
```bash
git -C /home/matthew/workspace/meta-work/fastapi-template ls-files --others --exclude-standard
```

### Pre-Review Checks (using uv --directory)
```bash
uv --directory /home/matthew/workspace/meta-work/fastapi-template run ruff check .
uv --directory /home/matthew/workspace/meta-work/fastapi-template run mypy .
uv --directory /home/matthew/workspace/meta-work/fastapi-template run pytest
uv --directory /home/matthew/workspace/meta-work/fastapi-template run pytest -v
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
- File: `fastapi-template/path/to/file.py:123`
- Problem: [What]
- Impact: [Why it matters]
- Fix: [How]

## ⚠️ Major Concerns

#### [Title]
- File: `fastapi-template/path/to/file.py:456`
- Problem: [What]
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
| Running root in Docker | `git -C fastapi-template diff -- Dockerfile` |
| Hardcoded secrets | Look for password/secret/key in diffs |
| Missing error handling | Check app/api/ for try/except |
| Type errors | `mypy` must pass |
| Linting violations | `ruff check` must pass |
| Test failures | `pytest` must be 100% passing |
| N+1 queries | Review services and models |
| Unvalidated input | Check request models have validators |

## Exit Criteria ✅

Code is ready when:

```
✅ ruff check .         → PASS (0 violations)
✅ mypy .               → PASS (0 errors)
✅ pytest               → PASS (100%)
✅ CRITICAL issues      → FIXED
✅ MAJOR issues         → ADDRESSED or APPROVED
✅ New tests added      → Present and passing
✅ Patterns match       → Existing code
✅ No regressions       → All old tests pass
```

## Need Help?

See detailed guide: [SUBMODULE-REVIEW.md](SUBMODULE-REVIEW.md)
