# FastAPI Template - Domain Context

> Production-ready Python FastAPI microservice template with async patterns.

**Repository**: `/home/matthew/workspace/meta-work/fastapi-template`
**Related**: [react-template](./react-template.md) (frontend counterpart)

---

## Tech Stack Summary

| Layer | Technology | Version |
|-------|------------|---------|
| Language | Python | 3.11+ |
| Framework | FastAPI | latest |
| ORM | SQLAlchemy | 2.x (async) |
| Validation | Pydantic | 2.x |
| Migrations | Alembic | latest |
| Testing | pytest + pytest-asyncio | latest |
| Linting | ruff | latest |
| Type Checking | mypy | latest |
| Package Manager | uv | latest |

---

## Quick Commands

### Development
- `uv --directory /path/to/fastapi-template sync` - Install dependencies
- `devspace dev` - Start local Kubernetes development

### Testing
- `uv run pytest` - Run test suite
- `uv run pytest -v` - Verbose output
- `uv run pytest --cov` - With coverage
- `uv run pytest -k "test_name"` - Run specific tests

### Linting & Types
- `uv run ruff check` - Lint code (parallel-safe)
- `uv run ruff check --fix` - Auto-fix issues
- `uv run ruff format` - Format code
- `uv run mypy` - Type check (run serially, NOT parallel)

### Database Migrations
- `devspace run alembic-revision "message"` - Create migration
- `devspace run alembic-upgrade head` - Apply migrations
- `devspace run alembic-downgrade -1` - Rollback one
- `devspace run alembic-history` - View history

### Building
- `docker build -t fastapi-template .` - Build image

---

## Development Workflow

### Runnable-First Architecture
Work directly on the template code (no Copier generation needed for dev):

```bash
# Development happens directly
uv --directory /path/to/fastapi-template run pytest
uv --directory /path/to/fastapi-template run ruff check .
uv --directory /path/to/fastapi-template run mypy .
```

### Parallel Development (Worktrees)
```bash
# Create worktree for feature
git worktree add ../fastapi-template-feature-auth feature/auth

# Each worktree is immediately runnable
cd ../fastapi-template-feature-auth
uv sync && uv run pytest
```

### Test → Lint → Type Check Order
```bash
uv run ruff check     # Fast, run first
uv run pytest         # Run tests
uv run mypy           # Slow, run last (serially only)
```

---

## Project Structure

```
fastapi-template/
├── fastapi_template/     # Main Python package
│   ├── api/              # API endpoints (routes)
│   ├── models/           # SQLAlchemy models
│   ├── services/         # Business logic layer
│   ├── schemas/          # Pydantic schemas
│   └── main.py           # FastAPI app entry
├── tests/
│   ├── unit/             # Unit tests
│   ├── integration/      # Integration tests
│   └── conftest.py       # Shared fixtures
├── alembic/              # Database migrations
├── scripts/
│   └── templatize.sh     # Generate Copier template
├── pyproject.toml        # Dependencies + tool config
└── copier.yaml           # Copier template config
```

---

## Key Patterns

### Service Layer Architecture
API layer handles HTTP concerns only. Business logic lives in service layer.
See [CLAUDE.md - API Patterns](../../../fastapi-template/CLAUDE.md#api-patterns)

### Async SQLAlchemy
Async session management with proper transaction boundaries.
See [CLAUDE.md - Database Patterns](../../../fastapi-template/CLAUDE.md#database-patterns)

### Pydantic Validation
Request/response validation with Pydantic v2. Schemas mirror API contracts.
See [CLAUDE.md - API Patterns](../../../fastapi-template/CLAUDE.md#api-patterns)

### AAA Test Pattern
Arrange-Act-Assert structure. Real database data, not mocks.
See [CLAUDE.md - Testing Patterns](../../../fastapi-template/CLAUDE.md#testing-patterns)

### Zero Violations Policy
No ruff or mypy violations allowed. Fix root causes, no suppressions without approval.
See [CLAUDE.md - Code Quality](../../../fastapi-template/CLAUDE.md#code-quality)

---

## Skills & Agents

### Skills (`.claude/commands/`)
| Skill | Purpose |
|-------|---------|
| `/implement` | Implement feature from requirements |
| `/follow-pod` | Follow Kubernetes pod logs |

### Agents (`.claude/agents/`)

**Implementation:**
| Agent | Focus |
|-------|-------|
| `api-designer` | REST API endpoint design |
| `backend-implementer` | Feature implementation |
| `test-writer` | Comprehensive test coverage |

**Review:**
| Agent | Focus |
|-------|-------|
| `code-reviewer` | Python code quality |
| `security-reviewer` | Auth, validation, vulnerabilities |
| `database-migration-reviewer` | Schema changes, migrations |
| `async-patterns-reviewer` | N+1 queries, async patterns |
| `observability-reviewer` | Logging, metrics, tracing |

---

## Environment Variables

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db

# API
API_HOST=0.0.0.0
API_PORT=8000

# Auth (when enabled)
AUTH_SECRET_KEY=...
AUTH_ALGORITHM=HS256
```

See `.env.example` for full list.

---

## Links

**Documentation:**
- [CLAUDE.md](../../../fastapi-template/CLAUDE.md) - Full patterns and workflows
- [README.md](../../../fastapi-template/README.md) - Setup and architecture
- [INSTANCES.md](../../../fastapi-template/INSTANCES.md) - Deployment guide

**Related Services:**
- [react-template](./react-template.md) - Frontend service
- Exports OpenAPI spec to: `../specs/openapi.json`

**Workspace:**
- [PYTHON-PATTERNS.md](../../PYTHON-PATTERNS.md) - Python coding standards
- [WORKSPACE-PATTERNS.md](../../WORKSPACE-PATTERNS.md) - Cross-service workflows

---

**Last Updated**: 2026-01-25
**Maintainer**: Matthew / workspace-template team

*Update this file when:*
*- Adding new devspace commands*
*- Major dependency upgrades*
*- New skills/agents added*
*- Changing development workflow*
