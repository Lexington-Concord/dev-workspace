# Submodule Code Review Guide

Complete guide for reviewing git submodules (like `fastapi-template`, `react-template`).

**Quick reference:** [SUBMODULE-REVIEW-QUICK-REF.md](SUBMODULE-REVIEW-QUICK-REF.md)

---

## Quick Start

```bash
# 1. Navigate to submodule
uv --directory /home/matthew/workspace/meta-work/fastapi-template run ruff check .
uv --directory /home/matthew/workspace/meta-work/fastapi-template run mypy .
uv --directory /home/matthew/workspace/meta-work/fastapi-template run pytest

# 2. Check scope
git -C /home/matthew/workspace/meta-work/fastapi-template diff --stat HEAD

# 3. Review by category
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- app/api/
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- app/services/
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- app/models/
```

---

## Why Standard Git Doesn't Work

```bash
# Standard git diff shows only commit hashes, not code:
git diff
# Output: "Subproject commit 9cc320f...a519927-dirty"
```

The `-dirty` suffix means the submodule has uncommitted changes.

---

## Pre-Review Checks (MANDATORY)

**These MUST pass before code review. Run from workspace root:**

```bash
# Backend (FastAPI)
uv --directory /home/matthew/workspace/meta-work/fastapi-template run ruff check .   # 0 violations
uv --directory /home/matthew/workspace/meta-work/fastapi-template run mypy .         # 0 errors
uv --directory /home/matthew/workspace/meta-work/fastapi-template run pytest         # 100% passing

# Frontend (React)
npm --prefix /home/matthew/workspace/meta-work/react-template run lint
npm --prefix /home/matthew/workspace/meta-work/react-template run typecheck
npm --prefix /home/matthew/workspace/meta-work/react-template run test
```

**If ANY check fails: STOP - This is a CRITICAL BLOCKER. Fix before proceeding.**

### Parallel Checking (Multiple Submodules)

```bash
# Check all submodules in parallel
for submodule in fastapi-template react-template; do
  (
    echo "=== $submodule ==="
    if [[ "$submodule" == *"template"* ]] && [[ -f "$submodule/pyproject.toml" ]]; then
      uv --directory /home/matthew/workspace/meta-work/$submodule run ruff check . && \
      uv --directory /home/matthew/workspace/meta-work/$submodule run mypy . && \
      uv --directory /home/matthew/workspace/meta-work/$submodule run pytest
    elif [[ -f "$submodule/package.json" ]]; then
      npm --prefix /home/matthew/workspace/meta-work/$submodule run lint && \
      npm --prefix /home/matthew/workspace/meta-work/$submodule test
    fi
  ) &
done
wait
```

---

## Review Workflow

### Step 1: Determine Scope

```bash
git -C /home/matthew/workspace/meta-work/fastapi-template status --short
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD --stat
git -C /home/matthew/workspace/meta-work/fastapi-template log --oneline -3
```

**Key questions:**
- Files changed? (Aim for <20 for standard review)
- Lines changed? (Aim for <1000 for standard review)
- Which areas? (API, models, services, config?)
- New tests included?

**If scope is large (20+ files, 1000+ lines):** Use `/review-thorough`

### Step 2: Review by Category

```bash
# API endpoints
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- app/api/

# Business logic
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- app/services/

# Data models
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- app/models/

# Database layer
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- app/db/

# Configuration & infrastructure
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- Dockerfile pyproject.toml devspace.yaml app/core/

# New files
git -C /home/matthew/workspace/meta-work/fastapi-template ls-files --others --exclude-standard
```

### Step 3: Category-Specific Review Checklist

**API Changes:**
- Request/response schemas match FastAPI patterns
- Error handling covers all status codes
- Route parameters validated
- Authentication/authorization present
- Type hints complete

**Model Changes:**
- Pydantic validators present
- Field validations match business rules
- Type annotations correct
- Database relationships defined
- Constraints documented

**Service Layer:**
- Single responsibility principle
- Error handling in all paths
- Database calls properly scoped
- Async/await patterns correct
- No N+1 queries

**Configuration:**
- Security implications considered
- No hardcoded secrets
- Environment variables used
- Health checks present

### Step 4: Determine If Agents Needed

**Use agents ONLY for:**
- **Architecture complexity**: Multiple interdependent changes → `architecture-reviewer`
- **Performance concerns**: Database queries, caching → `performance-reviewer`
- **Test quality**: Complex mocking, coverage → `test-reviewer`
- **Deployment configs**: K8s, Docker, CI/CD → `deployment-reviewer`

**Don't use agents for:**
- Simple endpoint additions
- Straightforward model changes
- One-liner fixes
- Issues you can spot in 2 minutes

### Step 5: Consolidate Findings

```markdown
# Code Review: [Feature Name]

## Pre-Review Status
- Ruff: ✅ 0 violations
- MyPy: ✅ 0 type errors
- Tests: ✅ 100% passing

## Findings by Severity

### 🚨 Critical Issues (Must Fix)

#### [Issue Title]
- **File**: `fastapi-template/app/api/health.py:25`
- **Problem**: [What is wrong]
- **Impact**: [Why it matters]
- **Fix**: [How to resolve]

### ⚠️ Major Concerns (Should Fix)

#### [Issue Title]
- **File**: `fastapi-template/Dockerfile:8`
- **Problem**: [What is wrong]
- **Fix**: [How to resolve]

### ℹ️ Low Priority (Nice to Fix)

- [Minor issues, style, docs]
```

---

## Claude Code Integration

### Preparing Context for Review

When using `/review-standard` or `/review-thorough`:

```
I want to review code in fastapi-template submodule.

Pre-checks:
✅ Ruff: 0 violations
✅ MyPy: 0 errors
✅ Pytest: 100% passing (24/24)

Changes:
- Modified: 12 files
- Added: 23 files
- Deleted: 1 file

Please review using /review-standard.
File references use: fastapi-template/app/api/orders.py
```

### File Path Conventions

**Use absolute paths when Claude reads files:**
```
✅ /home/matthew/workspace/meta-work/fastapi-template/app/api/orders.py
❌ app/api/orders.py
```

**Use submodule-prefixed paths in findings:**
```
File: fastapi-template/app/api/orders.py:42
```

### Hybrid Review Approach

**Phase 1: You Review Infrastructure (2-5 min)**
```bash
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- Dockerfile pyproject.toml devspace.yaml
```

Check for:
- Security issues (hardcoded secrets, root user)
- Dependency changes
- Configuration consistency

**Phase 2: You Run Pre-Checks (2 min)**
```bash
uv --directory /home/matthew/workspace/meta-work/fastapi-template run ruff check .
uv --directory /home/matthew/workspace/meta-work/fastapi-template run mypy .
uv --directory /home/matthew/workspace/meta-work/fastapi-template run pytest
```

**Phase 3: Claude Reviews Code (5-10 min)**

Invoke `/review-standard` with context about:
- API patterns and validation
- Service layer architecture
- Model definitions
- Test coverage

---

## Command Reference

### View Changes (Using git -C from workspace root)

```bash
# Status
git -C /home/matthew/workspace/meta-work/fastapi-template status -s

# All changes
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD

# Stats
git -C /home/matthew/workspace/meta-work/fastapi-template diff --stat HEAD

# Specific area
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- app/api/

# Specific file
git -C /home/matthew/workspace/meta-work/fastapi-template diff HEAD -- app/api/orders.py

# Recent commits
git -C /home/matthew/workspace/meta-work/fastapi-template log --oneline -5

# New files
git -C /home/matthew/workspace/meta-work/fastapi-template ls-files --others --exclude-standard
```

### From Parent Repo

```bash
# See which submodules have changes
git status

# High-level summary
git diff --stat --submodule=short

# Actual code changes (not just commit hashes)
git diff --submodule=diff | head -500
```

---

## Exit Criteria: Ready to Merge

All of these must be true:
- ✅ `ruff check` returns 0 violations
- ✅ `mypy` returns 0 type errors
- ✅ `pytest` shows 100% pass rate
- ✅ All CRITICAL findings resolved
- ✅ All MAJOR findings addressed or approved
- ✅ New code follows project patterns
- ✅ Tests added for new functionality
- ✅ No regressions in existing tests

---

## Troubleshooting

### "fatal: not a git repository"
You're running git outside the submodule. Use `git -C` with the submodule path.

### "No such file or directory"
Submodule may not be initialized:
```bash
git submodule update --init --recursive
```

### Submodule stuck at old commit
```bash
git -C /home/matthew/workspace/meta-work/fastapi-template fetch origin
git -C /home/matthew/workspace/meta-work/fastapi-template checkout main
git add fastapi-template
git commit -m "Update fastapi-template to latest"
```

### Changes not showing in parent repo
Use `git diff --submodule=diff` from parent to see actual code changes.

### Claude can't find file
Use absolute paths:
```
❌ app/api/orders.py
✅ /home/matthew/workspace/meta-work/fastapi-template/app/api/orders.py
```

---

## FAQs

**Q: Can I review before running tests?**
A: No. If tests fail, the review is BLOCKED. Fix first.

**Q: How long does a review take?**
- Quick check: 5-10 min
- Standard review: 15-30 min
- Thorough review: 30-60 min (with agents)

**Q: What if scope is too large?**
A: Switch to `/review-thorough` with specialized agents.

**Q: How do I handle database migrations?**
A: Check `alembic/versions/` for new migrations. Review for backward compatibility, data safety, index performance.

---

**Last Updated**: 2026-01-23
