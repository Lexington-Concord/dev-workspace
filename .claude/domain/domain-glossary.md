# Domain Glossary

> **Business terms, concepts, and service responsibilities for workspace-template**
> This file defines the vocabulary and mental model for this project.

---

## Core Concepts

### Agentic-First Development

**Definition**: Development workflow where Claude Code is the primary interface for writing code

**Context**: User (Matthew) works exclusively through Claude Code rather than direct manual coding

**Implications**:
- All tools and patterns optimized for Claude's usage
- Context management is critical (memory system, MCP servers)
- Skills automate common workflows
- Documentation written for Claude to consume

---

### Memory System

**Definition**: Git-tracked markdown files in `.claude/domain/` that persist context across sessions

**Purpose**: Eliminate need to repeatedly explain dev commands, database schema, and domain concepts

**Components**:
- **Level 1**: Universal templates in `.claude-memory/templates/`
- **Level 2**: Per-service context in `.claude/domain/`

**Files**:
- `dev-commands.md` - All CLI commands and workflows
- `domain-glossary.md` - Business terms and concepts (this file)
- `database-schema.md` - DB structure (static snapshot)
- `architecture.md` - Design decisions and patterns
- `common-mistakes.md` - Lessons learned and gotchas

**Usage**:
- Load with `/domain-context` at session start
- Search with `/recall <query>` during work
- Update with `/remember` after discoveries

---

### MCP (Model Context Protocol)

**Definition**: Protocol for providing live, dynamic context to Claude Code

**Context**: Phase 2 enhancement to memory system - replaces static files with live data

**Examples**:
- **Database Schema MCP** - Live schema introspection (no manual updates)
- **Service Monitor MCP** - Running service status, logs, OpenAPI specs
- **CI Runner MCP** - Real-time test/lint results, watch mode
- **Dependency Graph MCP** - Service relationships, API contracts

**Why MCP vs Memory Files**:
- Memory files = static, manually updated, good for commands/concepts
- MCP servers = dynamic, auto-updated, good for changing state (DB schema, service status)

**Status**: Phase 2 (Weeks 3-4), TypeScript implementation

---

### Skill

**Definition**: User-invocable command documented in `.claude/commands/*.md`

**Format**: Markdown file with YAML frontmatter (see `.claude-memory/SKILL-FORMAT-SPEC.md`)

**Examples**:
- `/domain-context` - Load all domain memory into conversation
- `/recall <query>` - Search memory files for keywords
- `/init-microservice` - Bootstrap new service from template
- `/remember` - Capture learnings to memory files
- `/review-quick` - Quick code review for small PRs

**Usage**: Type `/skill-name` in Claude Code conversation

**Implementation**: Claude reads the skill markdown and executes the described workflow

---

### Agent

**Definition**: Specialized subprocess that handles specific tasks autonomously

**Location**: `.claude/agents/*.md`

**Examples**:
- `code-reviewer.md` - Code quality, SOLID principles, DRY violations
- `architecture-reviewer.md` - Separation of concerns, coupling, patterns
- `performance-reviewer.md` - N+1 queries, caching opportunities
- `test-reviewer.md` - Test coverage, quality, AAA pattern

**Usage**: Spawned by skills (e.g., `/review-standard` spawns multiple agents)

**Model Selection**: Haiku for quick tasks, Sonnet for analysis, Opus rarely

---

## Project Structure

### workspace-template

**Definition**: Central configuration repository for all microservices

**Purpose**: Shared Claude Code configuration, skills, agents, memory templates

**Owns**:
- Claude Code configuration (CLAUDE.md, PYTHON-PATTERNS.md, WORKSPACE-PATTERNS.md)
- Skill definitions (`.claude/commands/`)
- Agent definitions (`.claude/agents/`)
- Memory system templates (`.claude-memory/templates/`)
- Shared patterns and conventions (`.claude/shared/`)

**Does NOT Own**:
- Application code (lives in individual microservice repos)
- Service-specific configuration (each service has its own)

**Distribution**:
- Microservices symlink `.claude/` → workspace-template (preferred)
- OR copy `.claude/` and sync with `/sync-templates` (fallback)

**Repository**: `/home/matthew/workspace/meta-work/workspace-template`

---

### backend-template

**Definition**: FastAPI microservice template (git submodule)

**Purpose**: Starting point for new microservices

**Contains**:
- FastAPI project structure
- Docker/Kubernetes configs
- Alembic migrations setup
- pyproject.toml with dependencies
- Its own `.claude/` directory with backend-specific agents/commands

**Usage**: Copied when running `/init-microservice` skill

**Location**: `workspace-template/backend-template/` (submodule)

---

## Workflow Concepts (Continued)

### Feature Flags

**Definition**: Configuration switches that enable/disable features without deploying code

**Usage**: Control rollout of new features, A/B testing, gradual rollout

**Tools**: LaunchDarkly, Split.io, or custom implementation

**Best Practice**: Use for high-risk features, avoid technical debt from unused flags

**Added**: 2026-01-05 (Developer 4)

---

## Development Tools

### uv

**Definition**: Fast Python package installer and virtual environment manager

**Commands**:
- `uv run <command>` - Run command in managed environment
- `uv pip list` - List packages
- `uv sync` - Sync dependencies from pyproject.toml

**Why uv**: Faster than pip, handles environments automatically

---

### devspace

**Definition**: Local Kubernetes development tool

**Purpose**: Run microservices locally with Kubernetes without complex setup

**Common Commands**:
- `devspace dev` - Start local development environment
- `devspace logs` - Tail service logs
- `devspace run <command>` - Execute command in dev container
- `devspace purge` - Stop and remove dev environment

**Why devspace**: Mirrors production Kubernetes locally, enables `devspace run alembic-*` commands

---

### Alembic

**Definition**: Database migration tool for SQLAlchemy

**Usage**: Via devspace (`devspace run alembic-revision "message"`)

**Common Operations**:
- Create migration: `devspace run alembic-revision "add users table"`
- Apply migrations: `devspace run alembic-upgrade head`
- Rollback: `devspace run alembic-downgrade -1`
- View history: `devspace run alembic-history`

**Why Alembic**: Standard for SQLAlchemy, supports autogeneration from models

---

### ruff

**Definition**: Fast Python linter and formatter (replaces flake8, black, isort)

**Commands**:
- `uv run ruff check` - Lint code ⭐ **ALWAYS RUN FIRST**
- `uv run ruff check --fix` - Auto-fix issues
- `uv run ruff format` - Format code

**Critical**: Zero ruff violations required before merge (enforced by code review skills)

**Parallel-Safe**: Can run ruff in parallel across multiple agents

---

### mypy

**Definition**: Static type checker for Python

**Commands**:
- `uv run mypy` - Type check
- `uv run mypy --strict` - Strict mode

**Critical**:
- Zero mypy errors required before merge
- **NOT parallel-safe** - run serially only
- Run AFTER ruff (ruff is faster, catches syntax errors first)

**Why mypy**: Catches type errors at development time, enforced in PYTHON-PATTERNS.md

---

## Workflow Concepts

### Worktree

**Definition**: Git feature that allows multiple working trees from same repository

**Purpose**: Work on multiple branches in parallel without switching

**Usage**:
- Create: `/worktree-create feature-branch`
- List: `/worktree-list`
- Remove: `/worktree-remove feature-branch`

**Location**: Worktrees created adjacent to main repo (`../repo-branch-name/`)

**Benefits**:
- No branch switching in main directory
- Parallel builds (separate node_modules, venv)
- Independent work on multiple features

**Use Case**: Fix bug while working on feature without losing context

---

### Parallel Agent Execution

**Definition**: Running multiple Claude Code agents simultaneously on independent tasks

**Usage**: `/feature-parallel` skill creates worktrees and spawns agents for each subtask

**Guidelines** (from CLAUDE.md):
- ✅ **DO run in parallel**: ruff, pytest, independent file edits
- ❌ **DON'T run in parallel**: mypy (type cache conflicts)
- **Max agents**: 6 agents for light tasks, 3-4 for heavy (tests, builds)

**Benefits**: 3-4x faster for multi-task work (code review feedback, cross-repo changes)

---

### Code Review Standards

**Definition**: Zero-tolerance quality gates enforced by review skills

**Requirements** (MANDATORY):
- ✅ Zero ruff violations
- ✅ Zero mypy type errors
- ✅ 100% test pass rate

**Review Skills**:
- `/review-quick` - Small PRs (<5 files, <200 lines)
- `/review-standard` - Medium PRs (5-20 files), selective agent delegation
- `/review-thorough` - Large PRs, comprehensive cross-repo review

**Output Format**:
- ONLY actionable findings (no praise, no summaries)
- Critical/Major/Low priority buckets
- File path + line number for each issue

**Suppressions**: Only with explicit user approval and documentation (`# noqa`, `# type: ignore`)

---

## Phase Terminology

### Phase 1: Foundation (Weeks 1-2)

**Goal**: Memory system + core skills

**Deliverables**:
- Memory templates created
- `/domain-context`, `/recall`, `/init-microservice`, `/remember` skills
- Populated memory files for workspace-template
- Git workflow validated

**Status**: Day 4 of 10 (in progress)

---

### Phase 2: MCP Servers (Weeks 3-6)

**Goal**: Live context via MCP servers

**Deliverables**:
- Database Schema MCP (replaces static schema.md)
- Service Monitor MCP (running services, logs, OpenAPI)
- CI Runner MCP (tests, linting, watch mode)
- Service Dependency Graph MCP (relationships, contracts)

**Status**: Planned (starts after Phase 1 complete)

**Prerequisites**: TypeScript learning (Phase 0)

---

### Phase 3+: Advanced Features (Weeks 7+)

**Goal**: Enhanced automation and knowledge sharing

**Planned**:
- Federated Memory MCP (knowledge sharing across developer systems)
- Cross-repo workflow skills
- Semantic search for `/recall`
- Secret management (gopass integration)

**Status**: Deferred until Phase 2 complete

---

## Acronyms & Abbreviations

- **MCP**: Model Context Protocol
- **ADR**: Architecture Decision Record
- **PR**: Pull Request
- **CI/CD**: Continuous Integration / Continuous Deployment
- **API**: Application Programming Interface
- **ORM**: Object-Relational Mapping (SQLAlchemy)
- **UUID**: Universally Unique Identifier
- **CRUD**: Create, Read, Update, Delete
- **N+1**: Database anti-pattern (N queries in a loop)
- **AAA**: Arrange, Act, Assert (test pattern)
- **DRY**: Don't Repeat Yourself
- **SOLID**: Single responsibility, Open-closed, Liskov substitution, Interface segregation, Dependency inversion

---

## Glossary Index

**Core Concepts**:
- [Agentic-First Development](#agentic-first-development)
- [Memory System](#memory-system)
- [MCP](#mcp-model-context-protocol)
- [Skill](#skill)
- [Agent](#agent)

**Project Structure**:
- [workspace-template](#workspace-template)
- [backend-template](#backend-template)

**Development Tools**:
- [uv](#uv)
- [devspace](#devspace)
- [Alembic](#alembic)
- [ruff](#ruff)
- [mypy](#mypy)

**Workflow Concepts**:
- [Worktree](#worktree)
- [Parallel Agent Execution](#parallel-agent-execution)
- [Code Review Standards](#code-review-standards)

**Project Phases**:
- [Phase 1: Foundation](#phase-1-foundation-weeks-1-2)
- [Phase 2: MCP Servers](#phase-2-mcp-servers-weeks-3-6)
- [Phase 3+: Advanced Features](#phase-3-advanced-features-weeks-7)

---

---

## New Tool: pytest-xdist

**Definition**: Parallel test execution plugin for pytest

**Commands**:
- `uv run pytest -n auto` - Auto-detect CPU count and parallelize
- `uv run pytest -n 4` - Use 4 workers

**Why pytest-xdist**: Speeds up test suite execution for large codebases

**Added**: 2026-01-05 (Developer 3)

---

**Last Updated**: 2026-01-05 (Day 5 - Developer 3 addition)
**Maintainer**: Matthew / workspace-template team

*Update this file when:*
*- Introducing new concepts or tools*
*- Changing terminology*
*- Adding new phases or milestones*
*- Team members ask "what does X mean?"*
