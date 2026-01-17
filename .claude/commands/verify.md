---
name: verify
description: End-to-end application verification before deployment
user_invocable: true
---

# Verify Application

Comprehensive end-to-end verification that the full application stack works correctly.

## Usage

```
/verify
```

Run before creating PRs or deploying to production.

## What It Does

Spawns verify-app agent to run comprehensive verification:

1. **Test Suite** - Run all tests (unit, integration, e2e) with coverage
2. **Type Checking** - Run mypy on entire codebase
3. **Linting** - Run ruff check (validation only, no auto-fix)
4. **Database Migrations** - Verify migrations match models
5. **API Health** - Start API and verify health endpoint responds
6. **Smoke Tests** - Run critical user flows end-to-end
7. **K8s Manifests** - Validate Kubernetes configuration
8. **Documentation** - Build Sphinx docs without errors

## Exit Criteria

ALL checks must pass:

- ✅ 100% test pass rate
- ✅ Zero mypy errors
- ✅ Zero ruff violations
- ✅ No pending database migrations
- ✅ API responds to health checks (200 OK)
- ✅ All smoke tests pass
- ✅ K8s manifests valid
- ✅ Documentation builds successfully

If ANY check fails → Verification FAILS → DO NOT DEPLOY

## Example Output (Success)

```
Running comprehensive verification...

Verification Report

Date: 2026-01-15 14:30 UTC
Branch: feature/user-auth
Commit: abc123def

Results Summary:

| Check           | Status      | Details                     |
|-----------------|-------------|-----------------------------|
| Tests           | ✅ PASS     | 47/47 passing (100%)        |
| Coverage        | ✅ PASS     | 87.3% overall, 94.2% critical|
| MyPy            | ✅ PASS     | 0 errors                    |
| Ruff            | ✅ PASS     | 0 violations                |
| Migrations      | ✅ PASS     | No pending changes          |
| API Health      | ✅ PASS     | Responds 200 OK             |
| Smoke Tests     | ✅ PASS     | All flows working           |
| K8s Manifests   | ✅ PASS     | Valid configuration         |
| Documentation   | ✅ PASS     | Builds without errors       |

Overall Status: ✅ READY FOR DEPLOYMENT

Test Coverage Details:
- Services: 94.2% (critical path coverage)
- API Routes: 91.5%
- Models: 88.7%
- Utils: 79.3%

Smoke Test Results:
1. ✅ User registration (POST /api/v1/users)
2. ✅ User authentication (POST /api/v1/auth/login)
3. ✅ Protected endpoint access (GET /api/v1/users/me)
4. ✅ User update (PUT /api/v1/users/{id})
5. ✅ User deletion (DELETE /api/v1/users/{id})

Deployment Readiness:
- [x] All tests passing
- [x] Type checking clean
- [x] Linting clean
- [x] Database migrations ready
- [x] API functional
- [x] Smoke tests passing
- [x] K8s config valid
- [x] Documentation up to date

Recommendation: Proceed with deployment
```

## Example Output (Failure)

```
Running comprehensive verification...

Verification Report

Date: 2026-01-15 14:30 UTC
Branch: feature/user-auth
Commit: abc123def

Results Summary:

| Check           | Status      | Details                     |
|-----------------|-------------|-----------------------------|
| Tests           | ❌ FAIL     | 45/47 passing (95.7%) - 2 failures|
| Coverage        | ⚠️  WARN    | 78.1% overall (below 80%)   |
| MyPy            | ✅ PASS     | 0 errors                    |
| Ruff            | ✅ PASS     | 0 violations                |
| Migrations      | ❌ FAIL     | Pending model changes       |
| API Health      | ✅ PASS     | Responds 200 OK             |
| Smoke Tests     | ❌ FAIL     | Authentication flow broken  |
| K8s Manifests   | ✅ PASS     | Valid configuration         |
| Documentation   | ✅ PASS     | Builds without errors       |

Overall Status: ❌ NOT READY - REQUIRES FIXES

Critical Issues:

1. Test Failures (2)

tests/integration/api/test_users.py::test_create_user_duplicate
AssertionError: Expected 409 Conflict, got 500 Internal Server Error

tests/unit/services/test_auth.py::test_authenticate_invalid_password
AttributeError: 'NoneType' object has no attribute 'verify_password'

2. Database Migration Issues

Pending model changes detected:
- User.last_login field added but no migration created
- UserRole.permissions column type changed but no migration

Run: uv run alembic revision --autogenerate -m "Update user schema"

3. Smoke Test Failures

Authentication Flow:
- POST /api/v1/auth/login returns 500 (expected 200)
- Error: "NoneType has no attribute verify_password"
- Related to test failure in test_auth.py

Coverage Gaps:

Files below 80% coverage threshold:
- app/services/auth.py: 72.3% (missing error handling branches)
- app/utils/validators.py: 65.8% (missing edge case tests)

Recommendations:

1. Fix authentication bug (verify_password on None)
2. Create database migration for User.last_login
3. Add tests for auth error cases (increase coverage)
4. Re-run verification after fixes

Status: DO NOT DEPLOY
```

## When to Use

**Before:**
- Creating pull requests
- Deploying to staging/production
- Merging feature branches
- Tagging releases

**After:**
- Running `/simplify`
- Completing code review fixes
- Major refactoring

## Integration with Workflow

Standard commit workflow:

```
1. Feature implementation
2. /simplify (reduce complexity)
3. /verify (comprehensive validation)
4. Create PR
```

## Workflow

```mermaid
graph TD
    A[User runs /verify] --> B[Spawn verify-app agent]
    B --> C[Run test suite]
    C --> D[Run mypy]
    D --> E[Run ruff check]
    E --> F[Check migrations]
    F --> G[Start API]
    G --> H[Run smoke tests]
    H --> I[Validate K8s]
    I --> J[Build docs]
    J --> K{All pass?}
    K -->|Yes| L[Report SUCCESS]
    K -->|No| M[Report FAILURES]
    L --> N[Ready for deployment]
    M --> O[Fix issues and re-verify]
```

## Notes

- Verification is comprehensive - may take 2-5 minutes depending on test suite size
- Agent runs in foreground (blocking) to ensure completion before proceeding
- Failed verification blocks deployment (by design - prevents shipping broken code)
- Coverage thresholds: 80%+ overall, 90%+ critical paths

---

Reference `.claude/agents/verify-app.md` for detailed verification checks.
Reference `PYTHON-PATTERNS.md` for code quality standards.
