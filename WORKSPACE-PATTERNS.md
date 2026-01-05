# Workspace Organization Patterns

Generic patterns for organizing multi-repository workspaces for microservice development.

---

# Multi-Repository Workspace Layout

## Pattern: Pristine Reference Copy

**Structure:**
```
/workspace/
├── project-clean/      # Pristine main branch (read-only reference)
├── project-dev/        # Active development (modify here)
├── project-frontend/   # Frontend development
└── project-docs/       # Documentation
```

## Repository Roles

**Clean/Pristine Repository (`project-clean/`):**
- **NEVER modify, NEVER branch, NEVER commit**
- Purpose: Pristine reference for diffing against main
- Usage: `git -C ../project-clean pull` (keep synced with origin/main)
- Useful for comparing your changes against a known-good state

**Active Development Repository (`project-dev/`):**
- Active backend/service development
- Branch, modify, commit, PR here
- This is where you spend most of your time

**Frontend Repository (`project-frontend/`):**
- Frontend application development
- Separate repo allows independent deployment

**Documentation Repository (`project-docs/`):**
- Project documentation, ADRs, runbooks

## Common Operations

```bash
# Working in active development repo most of the time
cd /workspace/project-dev

# Compare against pristine main
git diff ../project-clean/path/to/file.py path/to/file.py

# Update pristine to latest main
git -C ../project-clean pull

# Run tests in active repo
pytest

# Run tests with absolute paths (works from anywhere)
pytest /workspace/project-dev/tests/

# Cross-repo git operations
git -C ../project-clean status
git -C ../project-frontend diff main
```

## Anti-Patterns to Avoid

```bash
# ❌ WRONG - Defeats the purpose of pristine reference
cd ../project-clean
git checkout -b feature-branch
# Edit files here
```

**Note:** The clean repository may occasionally be on a non-main branch for CI testing purposes. Check with: `git -C project-clean branch --show-current`

---

# Microservice API Development Workflow

## Test-Driven Development Cycle

```bash
# 1. Run tests (full suite)
pytest

# 2. Run tests with coverage
pytest --cov

# 3. Run specific test file
pytest tests/api/test_endpoint.py

# 4. Run tests matching pattern
pytest -k "test_authentication"

# 5. Run linter
ruff check .

# 6. Run type checker
mypy .

# 7. Run formatter
ruff format .

# 8. Run pre-commit hooks
pre-commit run --all-files
```

## API Development Commands

### Development Server
```bash
# Start local development server
python -m uvicorn app.main:app --reload

# Start with specific host/port
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Start with debugging
python -m debugpy --listen 5678 -m uvicorn app.main:app --reload
```

### Database Management
```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# View migration history
alembic history

# View current revision
alembic current
```

### Container/Orchestration Development
```bash
# Build container image
docker build -t myservice:latest .

# Run container locally
docker run -p 8000:8000 myservice:latest

# Docker Compose for local stack
docker-compose up -d

# View logs
docker-compose logs -f servicename

# Rebuild and restart
docker-compose up -d --build servicename

# Kubernetes development (if using)
kubectl get pods
kubectl describe pod <pod-name>
kubectl logs <pod-name> -f
kubectl port-forward <pod-name> 8000:8000
```

### Package Management
```bash
# Python - pip
pip install -r requirements.txt
pip install -r requirements-dev.txt
pip freeze > requirements.txt

# Python - poetry
poetry install
poetry add <package>
poetry add --group dev <package>
poetry update

# Python - uv (fast pip replacement)
uv pip install -r requirements.txt
uv pip list
uv pip show <package>
uv tree

# Node/TypeScript - pnpm
pnpm install
pnpm add <package>
pnpm add -D <package>
pnpm test
pnpm lint
pnpm build
```

## CI/CD Verification

### Pre-Commit Checks
```bash
# Run all checks that CI will run
ruff check .
mypy .
pytest
```

### Build Verification
```bash
# Verify package builds
python -m build

# Verify container builds
docker build -t test:latest .

# Verify frontend builds
cd frontend && pnpm build
```

---

# GitHub CLI Patterns

**Use `gh` command for ALL GitHub operations:**

```bash
# View PR
gh pr view 123
gh pr view --web  # Open in browser

# List PRs
gh pr list
gh pr list --author @me

# Check PR status and CI checks
gh pr status
gh pr checks

# View PR diff
gh pr diff 123

# Issues
gh issue list
gh issue view 456
gh issue create

# Repository info
gh repo view
gh repo view --web

# Releases
gh release list
gh release view v1.0.0

# Workflow runs
gh run list
gh run view 789
gh workflow list
```

---

# Testing Patterns

## Test Organization

```
tests/
├── unit/              # Fast, isolated unit tests
│   ├── models/
│   ├── services/
│   └── utils/
├── integration/       # Tests with database, external services
│   ├── api/
│   └── database/
├── e2e/              # End-to-end tests
│   └── workflows/
└── conftest.py       # Shared fixtures
```

## Running Tests by Category

```bash
# Unit tests only (fast)
pytest tests/unit

# Integration tests (slower, need database)
pytest tests/integration

# E2E tests (slowest, full stack)
pytest tests/e2e

# Run tests in parallel
pytest -n auto

# Run with coverage report
pytest --cov=app --cov-report=html

# Run specific marker
pytest -m "not slow"
pytest -m "integration"
```

## Test Database Setup

```bash
# Create test database
createdb myservice_test

# Run migrations on test database
DATABASE_URL=postgresql://localhost/myservice_test alembic upgrade head

# Tear down test database
dropdb myservice_test
```

---

# Environment Management

## Local Development Environments

```bash
# Python virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows

# Environment variables
cp .env.example .env
# Edit .env with local values

# Load environment variables
export $(cat .env | xargs)  # Linux/Mac
set -a; source .env; set +a  # Bash alternative
```

## Multi-Environment Configuration

```
config/
├── local.env          # Local development
├── test.env           # Test environment
├── staging.env        # Staging environment
└── production.env     # Production (secrets in vault/secrets manager)
```

---

# API Testing Tools

```bash
# HTTPie - User-friendly HTTP client
http GET localhost:8000/api/v1/users
http POST localhost:8000/api/v1/users name=John email=john@example.com
http PUT localhost:8000/api/v1/users/123 name=Jane
http DELETE localhost:8000/api/v1/users/123

# cURL alternatives
curl -X GET localhost:8000/api/v1/users
curl -X POST localhost:8000/api/v1/users -H "Content-Type: application/json" -d '{"name":"John"}'

# Interactive API testing
# 1. OpenAPI/Swagger UI: http://localhost:8000/docs
# 2. ReDoc: http://localhost:8000/redoc
```

---

# Code Quality Checks

## Pre-Merge Checklist

```bash
# 1. Format code
ruff format .

# 2. Lint code
ruff check . --fix

# 3. Type check
mypy .

# 4. Run tests
pytest

# 5. Check coverage
pytest --cov --cov-fail-under=90

# 6. Security scan (if applicable)
bandit -r app/
safety check

# 7. Check dependencies
pip-audit  # Python
pnpm audit  # Node
```

## Automated Pre-Commit

**.pre-commit-config.yaml example:**
```yaml
repos:
  - repo: local
    hooks:
      - id: ruff-format
        name: ruff format
        entry: ruff format
        language: system
        types: [python]
      - id: ruff-check
        name: ruff check
        entry: ruff check --fix
        language: system
        types: [python]
      - id: mypy
        name: mypy
        entry: mypy
        language: system
        types: [python]
      - id: pytest
        name: pytest
        entry: pytest
        language: system
        pass_filenames: false
        always_run: true
```

Install: `pre-commit install`

---

# Performance Profiling

```bash
# Profile Python code
python -m cProfile -o profile.stats app/main.py
python -m pstats profile.stats

# Memory profiling
python -m memory_profiler app/main.py

# Line profiling
kernprof -l -v app/main.py

# API load testing
# wrk
wrk -t12 -c400 -d30s http://localhost:8000/api/v1/endpoint

# Apache Bench
ab -n 1000 -c 10 http://localhost:8000/api/v1/endpoint

# Locust (Python load testing)
locust -f locustfile.py --host=http://localhost:8000
```

---

# Debugging Tools

```bash
# Python debugger
python -m pdb app/main.py

# Remote debugging (debugpy)
python -m debugpy --listen 5678 --wait-for-client app/main.py

# Interactive debugging in pytest
pytest --pdb  # Drop into debugger on failure
pytest --pdb --maxfail=1  # Stop on first failure

# Print debugging (structured logging)
python -m app.main --log-level DEBUG

# Database query debugging (SQLAlchemy)
# Set echo=True in create_engine() or:
export SQLALCHEMY_ECHO=1
```

---

# Documentation Generation

```bash
# API documentation (OpenAPI/Swagger)
# FastAPI auto-generates at /docs and /redoc

# Code documentation (Sphinx)
cd docs/
make html
python -m http.server -d _build/html

# Type hints documentation
python -m pydoc -w app.module

# Generate OpenAPI spec file
python -c "import json; from app.main import app; print(json.dumps(app.openapi()))" > openapi.json
```

---

This is free and unencumbered software released into the public domain.

For more information, please refer to <http://unlicense.org/>