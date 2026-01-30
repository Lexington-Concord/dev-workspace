# Workspace E2E Tests

Full-stack end-to-end tests covering the entire system:
- React frontend
- FastAPI backend
- PostgreSQL database
- Ory Kratos (authentication)
- Ory Oathkeeper (authorization)

## Test Scope

These tests validate:
- Complete authentication flows (login, logout, session management)
- CRUD operations across all entities (users, organizations, documents)
- Multi-tenant isolation
- Authorization rules (RBAC)
- Browser compatibility

## Prerequisites

Full stack must be deployed:
```bash
cd /home/matthew/workspace/meta-work
devspace dev
```

## Running Tests

**Via DevSpace (recommended)**:
```bash
devspace run e2e-tests
```

**Directly (requires deployed stack)**:
```bash
npm run test:e2e
```

## CI Integration

Tests run automatically in CI after deployment.

**Exit Codes**:
- 0: All tests passed
- 1: Test failures

## Test Data

Tests use fixtures in `fixtures/test-data.ts` for:
- Test users
- Test organizations
- Test documents

**Database cleanup**: Tests clean up after themselves using transaction rollback or explicit cleanup.
