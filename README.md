# workspace-template

**Claude Code configuration and memory system for agentic-first development**

Never explain dev commands, database schema, or domain concepts to Claude again.

---

## Quick Start

### For New Microservices

```bash
# 1. Bootstrap new service
/init-microservice my-service

# 2. Navigate to service
cd ../my-service

# 3. Load domain context
/domain-context

# 4. Start development!
```

### For Existing Services

Copy memory templates and customize:
```bash
mkdir -p .claude/domain
cp workspace-template/.claude-memory/templates/template-*.md .claude/domain/
# Rename template-*.md → *.md in .claude/domain/
# Customize with your service details
```

---

## What This Provides

This repository is the **central configuration hub** for all microservices:

- **Skills** - User-invocable commands (`.claude/commands/`)
- **Agents** - Specialized review agents (`.claude/agents/`)
- **Memory Templates** - Persistent context files (`.claude-memory/templates/`)
- **Shared Patterns** - Coding standards and conventions (`.claude/shared/`)

### Core Skills

- **`/domain-context`** - Load all service context into conversation ⭐ **Use at session start**
- **`/recall <query>`** - Search memory files for specific information
- **`/remember [category] [content]`** - Capture learnings to memory files
- **`/init-microservice`** - Bootstrap new service from template

### Review Skills

- **`/review-quick`** - Quick review for small PRs (<5 files, <200 lines)
- **`/review-standard`** - Standard review (5-20 files), selective agent delegation
- **`/review-thorough`** - Comprehensive cross-repo review

### Workflow Skills

- **`/worktree-create`** - Create worktree for parallel development
- **`/feature-parallel`** - Execute feature plan with parallel agents
- **`/feature-merge`** - Merge completed parallel work

---

## Memory System

**Problem Solved**: No more repeatedly explaining commands, schema, or domain concepts!

### How It Works

**Two-level system**:

**Level 1: Universal Templates** (this repo)
- Reusable memory templates in `.claude-memory/templates/`
- Distributed via `/init-microservice` skill

**Level 2: Service-Specific Context** (each service)
- Customized memory in `.claude/domain/` per service
- 5 memory files:
  1. **dev-commands.md** - All CLI commands you use regularly ⭐ **Most valuable**
  2. **domain-glossary.md** - Business terms, service responsibilities
  3. **database-schema.md** - DB structure (static snapshot, Phase 2 MCP will replace)
  4. **architecture.md** - Design decisions, patterns, ADRs
  5. **common-mistakes.md** - Gotchas, lessons learned

### Memory Files Features

- ✅ **Git-tracked** - Version controlled, history, rollback
- ✅ **Union merge** - Automatic merge of concurrent changes (`.gitattributes`)
- ✅ **Staleness detection** - Warns if files >30 days old
- ✅ **Fast search** - `/recall` for quick lookups
- ✅ **Easy capture** - `/remember` for adding new learnings

### Usage Example

```bash
# Session start - load all context
/domain-context

# During work - search for specific info
/recall "pytest"
/recall "alembic-revision"
/recall "database migration"

# After discovery - capture new learning
/remember commands "uv run pytest -n auto for parallel tests"
/remember mistakes "Always run ruff before mypy (mypy is NOT parallel-safe)"
```

---

## Architecture

### Directory Layout (CRITICAL)

For symlinks to work, services **must be siblings** to workspace-template:

```
workspace/
├── workspace-template/     # This repo (central config)
├── service-1/              # Microservice 1
├── service-2/              # Microservice 2
└── service-3/              # Microservice 3
```

### Service Structure

Each service created by `/init-microservice` has:

```
service-name/
├── .claude/
│   ├── agents -> ../../workspace-template/.claude/agents/       (symlink)
│   ├── commands -> ../../workspace-template/.claude/commands/   (symlink)
│   ├── shared -> ../../workspace-template/.claude/shared/       (symlink)
│   └── domain/                                                   (local directory)
│       ├── dev-commands.md      (service-specific commands)
│       ├── domain-glossary.md   (business terms)
│       ├── database-schema.md   (DB structure)
│       ├── architecture.md      (design decisions)
│       └── common-mistakes.md   (lessons learned)
├── README.md
└── (optional fastapi-template files)
```

**Benefits**:
- Zero drift - shared config automatically updated
- Local memory - service-specific context isolated
- Single source of truth - all services use same skills/agents

See [.claude-memory/SYMLINK-DECISION.md](.claude-memory/SYMLINK-DECISION.md) for full implementation details.

---

## Documentation

- **[SKILLS-AGENTS.md](SKILLS-AGENTS.md)** - Complete skills and agents reference
- **[.claude-memory/README.md](.claude-memory/README.md)** - Complete memory system guide
- **[.claude-memory/SYMLINK-DECISION.md](.claude-memory/SYMLINK-DECISION.md)** - Symlink implementation approach
- **[.claude-memory/SKILL-FORMAT-SPEC.md](.claude-memory/SKILL-FORMAT-SPEC.md)** - How to write skills
- **[ROADMAP.md](ROADMAP.md)** - Project roadmap and phases
- **[PYTHON-PATTERNS.md](PYTHON-PATTERNS.md)** - Python coding standards
- **[WORKSPACE-PATTERNS.md](WORKSPACE-PATTERNS.md)** - Multi-repo patterns

---

## Phase 1 Complete ✅

**Goal**: Memory system + core skills (Never repeat commands again!)

**Timeline**: Days 1-10 (2026-01-01 to 2026-01-05)

**Delivered**:
- ✅ Memory template structure (5 templates)
- ✅ `/domain-context` skill (load all context)
- ✅ `/recall` skill (search memory)
- ✅ `/init-microservice` skill (bootstrap services)
- ✅ `/remember` skill (capture learnings)
- ✅ Git union merge strategy (automatic conflict resolution)
- ✅ Selective symlink approach (zero-drift config)
- ✅ 44KB of real memory content (workspace-template)

**Impact**: Primary pain point SOLVED - no more explaining commands!

---

## Git Workflow

### Union Merge for Memory Files

Memory files use **union merge strategy** to automatically combine changes from multiple branches.

**Configuration**: `.gitattributes`
```
.claude/domain/*.md merge=union
.claude-memory/templates/*.md merge=union
```

**Benefit**: No manual conflict resolution needed for append-only content!

See [.claude-memory/README.md#git-workflow--merge-behavior](.claude-memory/README.md#git-workflow--merge-behavior) for details.

---

---

## Application Templates

This workspace includes reference implementations for full-stack development:

### Templates

| Template | Description |
|----------|-------------|
| [fastapi-template](./fastapi-template) | Python FastAPI backend with PostgreSQL, Alembic, RBAC |
| [react-template](./react-template) | React frontend with TypeScript, TanStack Query, shadcn/ui |

### Deployment Options

**Option A: Independent Development**

Each template has its own `devspace.yaml` for standalone development:

```bash
# Backend only
cd fastapi-template && devspace dev

# Frontend only (with MSW mocks)
cd react-template && devspace dev
```

**Option B: Full-Stack Development**

Use the workspace-level `devspace.yaml` for integrated development:

```bash
# From workspace root
devspace dev

# Starts both services:
# - Backend: http://localhost:8000
# - Frontend: http://localhost:5173
```

### DevSpace Commands

| Command | Description |
|---------|-------------|
| `devspace dev` | Start full-stack development |
| `devspace run backend-only` | Start only backend |
| `devspace run frontend-only` | Start only frontend |
| `devspace run build-prod` | Build production images |
| `devspace run alembic-upgrade` | Run database migrations |
| `devspace run k3d-down` | Delete local cluster |

---

## Next: Phase 2 (Weeks 3-4)

**Goal**: Live context via MCP servers

**Planned MCP Servers**:
1. **Database Schema MCP** - Live schema introspection (replaces static database-schema.md)
2. **Service Monitor MCP** - Running services, logs, OpenAPI specs
3. **CI Runner MCP** - Tests, linting, watch mode
4. **Dependency Graph MCP** - Service relationships, API contracts

**Why MCP**: Static files go stale (especially DB schema). MCP provides real-time context.

---

## Contributing

### Adding New Skills

1. Follow [.claude-memory/SKILL-FORMAT-SPEC.md](.claude-memory/SKILL-FORMAT-SPEC.md)
2. Create skill in `.claude/commands/`
3. Test with real usage
4. Document in this README

### Improving Memory Templates

1. Edit templates in `.claude-memory/templates/`
2. Test with new service creation
3. Update `.claude-memory/README.md` if structure changes

---

## License

This is free and unencumbered software released into the public domain.

For more information, please refer to <http://unlicense.org/>

---

**Created**: 2026-01-01 (Day 1 - Phase 1.1)
**Completed**: 2026-01-05 (Day 10 - Phase 1.9)
**Maintainer**: Matthew / workspace-template team
