# Workspace Organization Patterns

Generic patterns for organizing multi-repository workspaces for microservice development.

---

# Multi-Service Command Patterns

**CRITICAL: Run commands without `cd`. Use tool-specific directory flags instead.**

## Why This Matters

- Agents lose working directory context between commands
- Chained `cd` commands cause confusion and errors in unattended execution
- Tool flags maintain consistent working directory throughout sessions

## Service Paths

| Service | Path |
|---------|------|
| **Workspace root** | `/home/matthew/workspace/meta-work` |
| **Backend (FastAPI)** | `/home/matthew/workspace/meta-work/fastapi-template` |
| **Frontend (React)** | `/home/matthew/workspace/meta-work/react-template` |

## Command Patterns

### Python/UV Commands (Backend)

```bash
# ✅ CORRECT - Uses --directory flag (comes BEFORE subcommand)
uv --directory /home/matthew/workspace/meta-work/fastapi-template run pytest
uv --directory /home/matthew/workspace/meta-work/fastapi-template run pytest tests/unit -v
uv --directory /home/matthew/workspace/meta-work/fastapi-template run ruff check .
uv --directory /home/matthew/workspace/meta-work/fastapi-template run ruff format .
uv --directory /home/matthew/workspace/meta-work/fastapi-template run mypy .

# ❌ WRONG - Loses working directory context
cd /home/matthew/workspace/meta-work/fastapi-template && pytest
cd fastapi-template && uv run ruff check .
```

### NPM/Node Commands (Frontend)

```bash
# ✅ CORRECT - Uses --prefix flag
npm --prefix /home/matthew/workspace/meta-work/react-template run dev
npm --prefix /home/matthew/workspace/meta-work/react-template run test
npm --prefix /home/matthew/workspace/meta-work/react-template run build
npm --prefix /home/matthew/workspace/meta-work/react-template run lint

# ❌ WRONG - Loses working directory context
cd /home/matthew/workspace/meta-work/react-template && npm run test
cd react-template && npm run build
```

### Git Operations

```bash
# ✅ CORRECT - Uses -C flag
git -C /home/matthew/workspace/meta-work/fastapi-template status
git -C /home/matthew/workspace/meta-work/fastapi-template diff
git -C /home/matthew/workspace/meta-work/fastapi-template log --oneline -5
git -C /home/matthew/workspace/meta-work/react-template status

# ❌ WRONG - Loses working directory context
cd fastapi-template && git status
cd /home/matthew/workspace/meta-work/react-template && git diff
```

### DevSpace (Full Stack Orchestration)

```bash
# DevSpace commands run from workspace root
devspace dev                    # Starts both services
devspace run backend-only       # Backend only
devspace run frontend-only      # Frontend only
devspace run alembic-upgrade    # Run migrations
```

## When `cd` is Acceptable

Use `cd` only when:
1. **User explicitly requests it**
2. **Command doesn't support directory flags** (rare)
3. **Multiple sequential commands in same directory:**
   ```bash
   cd /home/matthew/workspace/meta-work/fastapi-template && npm run check && npm run test
   ```

## Pre-Command Checklist

Before running bash commands, verify:
- [ ] Am I using absolute paths or tool-specific directory flags?
- [ ] Is `cd` actually required? (Most tools support `-C`, `--directory`, or `--prefix`)
- [ ] If `cd` is needed, am I using the full absolute path?
- [ ] Am I avoiding relative paths like `../` or `./`?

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

# Subagent Usage Patterns

Claude Code workflow commands that leverage specialized subagents for automated tasks.

## When to Use Each Subagent

### /simplify - Code Simplifier

**Use after:**
- Feature implementation (before PR)
- Code review fixes (if complexity increased)
- Parallel agent work completes
- Refactoring sessions

**What it does:**
- Removes unnecessary complexity
- Eliminates code duplication (DRY violations)
- Reduces over-engineering
- Removes unused imports/variables
- Flattens nested logic

**Example:**
```bash
# After implementing user authentication
/simplify
```

**Output:**
- Lines of code reduction (%)
- Cyclomatic complexity improvement
- Functions/classes removed
- Verification results (ruff + mypy + tests)

### /verify - Application Verifier

**Use before:**
- Creating pull requests
- Deploying to staging/production
- Merging feature branches
- Tagging releases

**What it does:**
- Runs full test suite with coverage
- Runs mypy type checking
- Runs ruff linting
- Checks database migrations
- Verifies API health endpoints
- Runs smoke tests
- Validates K8s manifests
- Builds documentation

**Example:**
```bash
# Before creating PR
/verify
```

**Output:**
- Comprehensive verification report
- Pass/fail status for each check
- Coverage metrics
- Deployment readiness assessment

### integration-tester - Integration Validator

**Use after:**
- Parallel agent work completes
- Multiple review agents fix issues simultaneously
- `/feature-parallel` executes

**What it does:**
- Runs full test suite on integrated code
- Runs mypy on all modified files
- Checks for API contract breaks
- Verifies cross-agent consistency
- Detects circular dependencies

**Example:**
```bash
# Automatically called after /feature-parallel
# Or manually via Task tool:
Task(subagent_type="integration-tester", ...)
```

**Output:**
- Integration test results
- Conflict detection
- Cross-agent consistency report

### test-generator - Test Coverage Gap Filler

**Use when:**
- Coverage drops below 80% threshold
- After feature implementation
- Code review requests more tests
- After refactoring (tests removed/invalidated)

**What it does:**
- Analyzes coverage gaps
- Reads existing test patterns
- Generates tests following project conventions
- Verifies new tests pass
- Reports coverage improvement

**Example:**
```bash
# If coverage at 72%, below 80% threshold
Task(subagent_type="test-generator", ...)
```

**Output:**
- Before/after coverage metrics
- Tests generated (count, types)
- Coverage improvement (%)

## Workflow Integration

### Standard Commit Workflow

```bash
1. Implement feature
2. /simplify                # Reduce complexity
3. /verify                  # Comprehensive validation
4. git commit               # Create commit
5. Create PR
```

### Parallel Feature Workflow

```bash
1. /feature-parallel "feature description"
   → Spawns parallel agents in worktrees
   → Agents work simultaneously
   → integration-tester validates combined work (automatic)
2. /simplify                # Clean up complexity
3. /verify                  # End-to-end validation
4. /feature-merge           # Integrate worktrees
5. Create PR
```

### Code Review Fix Workflow

```bash
1. Receive code review with 5+ issues
2. Spawn parallel agents to fix issues
   → Agent A: Fix security issues
   → Agent B: Fix performance issues
   → Agent C: Fix test issues
3. integration-tester validates (automatic after parallel work)
4. /simplify                # Clean up any complexity introduced
5. /verify                  # Ensure all checks pass
6. Push fixes
```

## Subagent Decision Tree

```
Task Type?
│
├─ Feature complete, ready for PR?
│  → /simplify → /verify → Create PR
│
├─ Multiple independent subtasks?
│  → /feature-parallel → integration-tester → /simplify → /verify
│
├─ Coverage below 80%?
│  → test-generator
│
├─ Before deployment?
│  → /verify
│
└─ After parallel agent work?
   → integration-tester (automatic)
```

## Best Practices

### DO Use Subagents For

- ✅ Repetitive quality checks (`/verify`)
- ✅ Complex analysis (coverage gaps, complexity metrics)
- ✅ Post-parallel-work validation (`integration-tester`)
- ✅ Automated test generation
- ✅ Code simplification after implementation

### DON'T Use Subagents For

- ❌ Single-file simple edits (no `/simplify` needed)
- ❌ Documentation-only changes (no `/verify` needed)
- ❌ Exploratory work (use direct tools instead)
- ❌ Quick prototypes (no quality gates needed)

## Performance Considerations

- **Hooks (auto-format):** <2 seconds per file (synchronous)
- **/verify:** 2-5 minutes (full test suite + all checks)
- **/simplify:** 1-3 minutes (depends on file count)
- **integration-tester:** 2-4 minutes (full test suite + mypy)
- **test-generator:** 3-6 minutes (coverage analysis + test generation)

## Reference

- **Agents:** See `.claude/agents/*.md` for detailed specifications
- **Commands:** See `.claude/commands/*.md` for usage details
- **Hooks:** See `.claude/hooks/README.md` for hook documentation
- **Workflow:** See `CLAUDE.md` for coding standards and workflows

---

This is free and unencumbered software released into the public domain.

For more information, please refer to <http://unlicense.org/>
