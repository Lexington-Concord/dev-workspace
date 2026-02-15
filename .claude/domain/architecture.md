# Architecture Decisions

> **workspace-template architecture and design decisions**
> This file documents how the workspace-template project is structured and why.

---

## Project Overview

**Name**: meta-work (workspace-template)
**Purpose**: Centralized Claude Code configuration and service templates (React + FastAPI)
**Pattern**: Multi-repo workspace with shared configuration
**Primary User**: Matthew (agentic-first development workflow)

**Service Templates**:
- **react-template** - React frontend (Vite, TypeScript, TanStack Query)
- **fastapi-template** - Python backend (FastAPI, SQLAlchemy, Alembic)
- **mobile-template** - React Native mobile (Expo, TypeScript, TanStack Query)

---

## System Context

### This Repository

**workspace-template** is the **central configuration hub** for all microservices.

**Primary Responsibilities**:
- Claude Code configuration (CLAUDE.md, PYTHON-PATTERNS.md, WORKSPACE-PATTERNS.md)
- Skill definitions (`.claude/commands/`)
- Agent definitions (`.claude/agents/`)
- Memory system templates (`.claude-memory/templates/`)
- Shared patterns and conventions

**NOT responsible for**:
- Application code (that lives in individual microservice repos)
- Service-specific configuration (each service has its own)

### Upstream Dependencies

None - this is a pure configuration repository.

### Downstream Consumers

**Service Templates (submodules)**:
- [react-template](./react-template.md) - React frontend, consumes OpenAPI spec
- [fastapi-template](./fastapi-template.md) - FastAPI backend, exports OpenAPI spec
- [mobile-template](./mobile-template.md) - React Native mobile, consumes OpenAPI spec

**Future Services** consume configuration via:
1. **Symlinks** (preferred) - `.claude/` directory symlinked from each service
2. **Copies** (fallback) - `.claude/` copied and synced via `/sync-templates` skill

---

## Architecture Decision Records (ADRs)

### ADR-001: Multi-Repo Pattern (2025-12-15)

**Status**: Accepted

**Context**:
- Need to develop multiple microservices
- Each service should have isolated context for Claude Code
- Shared configuration should be centralized to avoid duplication
- User works with Claude Code exclusively (agentic-first workflow)

**Decision**:
We will use a **multi-repo approach** with workspace-template as the central configuration hub.

**Rationale**:
- **Context scoping**: Each microservice repo provides focused context to Claude
- **Reduced noise**: Claude doesn't see unrelated services when working on one
- **Independent deployment**: Services can be deployed separately
- **Shared standards**: workspace-template ensures consistency across all services
- **Scalability**: Easy to add new services without bloating existing repos

**Alternatives Considered**:
1. **Monorepo**
   - Pros: Easier code sharing, atomic commits across services
   - Cons: Claude Code sees too much context, slow git operations, deployment coupling
   - Rejected because: Context overload for agentic workflow

2. **Fully independent repos with duplicated config**
   - Pros: Complete independence
   - Cons: Config drift, inconsistent patterns, maintenance nightmare
   - Rejected because: Inconsistency and duplicate maintenance

**Consequences**:
- ✅ Positive: Clean context boundaries, fast Claude responses
- ✅ Positive: Easy to add new services
- ⚠️ Neutral: Need symlink or sync mechanism for config
- ❌ Negative: Cross-repo changes require coordination

**Implementation**:
- workspace-template holds all Claude config
- Each microservice repo symlinks `.claude/` → workspace-template
- Services have their own `.claude/domain/` for service-specific memory
- Use `/init-microservice` skill to bootstrap new services

---

### ADR-002: Memory System via Git-Tracked Markdown (2026-01-05)

**Status**: Accepted

**Context**:
- User repeatedly explains same commands/concepts to Claude (pain point)
- Need persistent context across sessions
- Must work offline and be version-controlled
- Should be human-readable and editable

**Decision**:
Implement **two-level memory system** using git-tracked markdown files.

**Level 1**: Universal templates in `.claude-memory/templates/`
**Level 2**: Per-service context in `.claude/domain/`

**Rationale**:
- **Git-tracked**: Version control, diffs, history, rollback
- **Markdown**: Human-readable, easy to edit, works everywhere
- **Simple**: No database, no complex tooling, just files
- **Offline**: Works without network or special servers
- **Scannable**: Claude can load entire memory quickly

**Alternatives Considered**:
1. **Database (SQLite, Postgres)**
   - Pros: Query capabilities, semantic search
   - Cons: Requires server, not human-editable, complex
   - Rejected because: Too complex for Phase 1

2. **MCP Server for memory**
   - Pros: Dynamic, could add semantic search
   - Cons: Requires running server, Phase 2 complexity
   - Deferred to: Phase 3+ (federated memory MCP)

3. **No persistence (rely on conversation history)**
   - Pros: Simple, no files to maintain
   - Cons: Doesn't solve the pain point, loses context across sessions
   - Rejected because: Doesn't address user need

**Consequences**:
- ✅ Positive: Solves command repetition immediately
- ✅ Positive: Simple to understand and maintain
- ✅ Positive: Works offline, version-controlled
- ⚠️ Neutral: Files can go stale (mitigated by staleness warnings)
- ❌ Negative: Manual updates required (Phase 2 MCPs will fix for DB schema)

**Implementation**:
- Created 5 memory template files (dev-commands, domain-glossary, database-schema, architecture, common-mistakes)
- `/domain-context` skill loads all memory
- `/recall` skill searches memory
- 30-day staleness warnings prevent using outdated info

**Related Decisions**: ADR-003 (MCP for live context)

---

### ADR-003: Phase 2 MCP Servers for Live Context (2026-01-05)

**Status**: Proposed (Phase 2)

**Context**:
- Static markdown files go stale (especially database-schema.md)
- Need live context: running services, current DB schema, test status
- MCP (Model Context Protocol) provides live context to Claude Code

**Decision**:
Build **4 custom MCP servers** in Phase 2 (TypeScript):

1. **Database Schema MCP** - Live schema introspection (replaces static schema.md)
2. **FastAPI Service Monitor MCP** - Running services, logs, OpenAPI specs
3. **Local CI Runner MCP** - Tests, linting, watch mode
4. **Service Dependency Graph MCP** - Service relationships, API contracts

**Rationale**:
- Static files work for commands/domain, but not for dynamic state
- Database schema changes frequently (migrations)
- Service status is real-time (can't capture in markdown)
- MCP is official protocol for providing context to Claude

**Implementation Notes**:
- TypeScript chosen for MCP servers (industry standard, better tooling)
- Phase 0: Learn TypeScript + MCP SDK basics (3-5 days)
- Each MCP is independently valuable
- Graceful degradation if MCP server is down

**Status**: Planning complete, implementation starts Phase 2 (Weeks 3-4)

---

### ADR-004: OpenAPI Contract Sharing (2026-01-25)

**Status**: Accepted

**Context**:
- react-template consumes API from fastapi-template
- Frontend needs type-safe API client
- Manual type synchronization causes drift and bugs

**Decision**:
Use **OpenAPI spec as contract** between frontend and backend.

**Implementation**:
1. fastapi-template exports `specs/openapi.json` (auto-generated from FastAPI)
2. react-template imports spec via `npm run generate:types`
3. Generated types in `src/api/generated/types.ts` (never hand-edit)
4. Type aliases in `src/api/types.ts` wrap generated types

**Contract Flow**:
```
fastapi-template (backend)
    ↓ exports
specs/openapi.json
    ↓ consumed by
react-template → npm run generate:types → @/api/generated/types.ts
```

**Consequences**:
- ✅ Positive: Type-safe API calls, compile-time contract validation
- ✅ Positive: No manual type sync, single source of truth
- ⚠️ Neutral: Requires regeneration after API changes
- ❌ Negative: Build dependency between services

**Related**: Service Dependency Graph MCP (Phase 3) will visualize these contracts.

---

### ADR-005: React Native (Expo) for Mobile Template (2026-02-14)

**Status**: Accepted

**Context**:
- Need mobile template to demonstrate mobile client consuming FastAPI APIs
- Must support both iOS and Android from single codebase
- Should share patterns (TypeScript, TanStack Query, OpenAPI types) with react-template
- Must work with agentic development workflow (Claude Code)

**Decision**:
React Native with Expo managed workflow.

**Rationale**:
- TypeScript reuse with react-template (same language, same patterns)
- TanStack Query + OpenAPI type generation transfers directly
- Expo managed workflow eliminates native build complexity
- Strongest agentic code generation support among mobile frameworks
- Large ecosystem and community

**Alternatives Considered**:
1. **Flutter** - Rejected: Different language (Dart), immature websocket/graphics support reported
2. **Kotlin Multiplatform** - Deferred: Promising but different language, different patterns, less agentic support
3. **Native (Swift/Kotlin)** - Rejected: Two codebases, no pattern reuse with web templates

**Consequences**:
- ✅ Positive: Maximum code/pattern reuse with react-template
- ✅ Positive: Single codebase for iOS + Android
- ✅ Positive: Fast development with hot reload
- ⚠️ Neutral: Performance slightly below native for graphics-heavy apps
- ❌ Negative: Native module limitations in managed workflow (mitigated by Expo's extensive SDK)

**Key Difference from Other Templates**:
Mobile apps deploy to app stores, not Kubernetes. No Dockerfile, no devspace.yaml. The app runs on developer devices/simulators via Expo.

---

## Code Organization

### Directory Structure

```
workspace-template/
├── .claude/
│   ├── agents/              # Specialized review agents
│   │   ├── code-reviewer.md
│   │   ├── architecture-reviewer.md
│   │   ├── performance-reviewer.md
│   │   ├── test-reviewer.md
│   │   ├── api-contract-validator.md
│   │   └── deployment-reviewer.md
│   ├── commands/            # Skills (user-invocable)
│   │   ├── domain-context.md      # Load domain memory (Day 2)
│   │   ├── recall.md              # Search memory (Day 3)
│   │   ├── review-*.md            # Code review skills
│   │   ├── worktree-*.md          # Worktree management
│   │   └── feature-*.md           # Parallel feature work
│   └── shared/              # Shared docs for agents
│       ├── python-conventions.md
│       ├── typescript-conventions.md
│       ├── testing-philosophy.md
│       ├── model-selection.md
│       └── ... (12 total)
├── .claude-memory/
│   ├── README.md            # Memory system guide
│   ├── SKILL-FORMAT-SPEC.md # Skill implementation guide
│   └── templates/           # Memory templates
│       ├── template-dev-commands.md
│       ├── template-domain-glossary.md
│       ├── template-database-schema.md
│       ├── template-architecture.md
│       └── template-common-mistakes.md
├── services.yaml            # Service registry for orchestration
├── services/                # Generated services directory
│   └── (generated via ./scripts/add-service.sh)
├── scripts/
│   ├── add-service.sh       # Generate + register service from template
│   ├── list-services.sh     # List registered services
│   ├── deploy-services.sh   # Deploy all enabled services
│   └── ...
├── CLAUDE.md                # Core Claude Code config
├── PYTHON-PATTERNS.md       # Python coding standards
├── WORKSPACE-PATTERNS.md    # Multi-repo patterns
├── ROADMAP.md               # Phase 1-9 implementation plan
├── specs/
│   └── openapi.json         # Shared OpenAPI spec (exported by backend)
├── fastapi-template/        # Git submodule (Python backend template)
├── react-template/          # Git submodule (React frontend template)
└── mobile-template/         # React Native mobile template (Expo)
```

### Layer Responsibilities

**Configuration Layer** (`.claude/`, root-level .md files):
- Defines how Claude Code behaves
- Coding standards and patterns
- Review requirements (zero ruff/mypy violations)

**Skills Layer** (`.claude/commands/`):
- User-invocable workflows
- Automation (init-microservice, worktree management)
- Context management (domain-context, recall, remember)

**Agents Layer** (`.claude/agents/`):
- Specialized review agents
- Delegated tasks (code review, architecture review, etc.)

**Memory Layer** (`.claude-memory/`, `.claude/domain/`):
- Templates (universal patterns)
- Instances (per-service context)

**Service Templates** (git submodules):
- `fastapi-template/` - Python FastAPI backend structure
- `react-template/` - React TypeScript frontend structure
- Share OpenAPI spec via `specs/openapi.json`

---

## Template Distribution Strategy

### Current Approach (Day 1-5)

**Mechanism**: Manual file creation for workspace-template

**Process**:
1. Create `.claude/domain/` directory
2. Copy templates from `.claude-memory/templates/`
3. Customize with project-specific content

### Future Approach (Day 6+)

**Mechanism**: Symlinks + `/init-microservice` skill

**For new microservices**:
```
service-repo/
├── .claude/ -> ../../workspace-template/.claude/  (symlink to universal config)
├── .claude/domain/                                 (service-specific memory)
│   ├── dev-commands.md
│   ├── domain-glossary.md
│   ├── database-schema.md
│   ├── architecture.md
│   └── common-mistakes.md
└── [service code...]
```

**Benefits**:
- Centralized updates (edit workspace-template, all services get it)
- Service-specific memory isolated in `.claude/domain/`
- `/sync-templates` skill updates symlinks if they break

**Fallback**: If symlinks don't work (NFS issues, Day 6 testing), use copy approach with `/sync-templates` to propagate updates.

---

## Design Patterns

### Patterns Used

1. **Template Method Pattern** (Memory templates)
   - **Where**: `.claude-memory/templates/*.md`
   - **Purpose**: Consistent structure for memory files
   - **Implementation**: Copy template, fill in project specifics

2. **Strategy Pattern** (Review skills)
   - **Where**: `/review-quick`, `/review-standard`, `/review-thorough`
   - **Purpose**: Different review strategies based on PR size
   - **Implementation**: Each skill delegates to appropriate agents

3. **Command Pattern** (Skills)
   - **Where**: All `.claude/commands/*.md` files
   - **Purpose**: Encapsulate workflows as invocable commands
   - **Implementation**: Markdown spec → Claude executes

4. **Repository Pattern** (Memory files)
   - **Where**: `.claude/domain/` files
   - **Purpose**: Abstract knowledge storage
   - **Implementation**: Markdown files act as "database" for domain knowledge

---

## Testing Strategy

**Coverage Target**: Not applicable (configuration repository)

**Manual Testing**:
- Skills tested by executing them in real scenarios
- Memory templates tested by populating and using them
- Day 2: Tested `/domain-context` with sample files
- Day 3: Tested `/recall` with various search queries
- Day 4: Tested with real, fully populated memory files
- Day 5: Will test git merge behavior with memory files

**Validation**:
- Ruff/mypy if Python code exists
- Markdown linting (not enforced currently)
- Manual review of all skills and templates

---

## Deployment Architecture

**Environment**: Local development only (this is configuration, not a service)

**Distribution**: Git clone/fork

**Updates**:
- Pull latest workspace-template repo
- Symlinks automatically pick up changes
- Copied configs updated via `/sync-templates` skill

---

## Monitoring & Observability

Not applicable (configuration repository).

**User feedback**: Observed during usage, documented in ROADMAP.md

---

## Dependencies

### Core Tools

- **Claude Code**: VSCode extension or CLI
- **Git**: Version control
- **Markdown**: File format for all docs

### Optional (for services using these templates)

**Backend (fastapi-template)**:
- Python: uv, pytest, ruff, mypy
- Database: PostgreSQL, Alembic

**Frontend (react-template)**:
- Node.js: npm, Vite, Biome
- Testing: Vitest, Playwright

**Shared**:
- Devspace: Local Kubernetes development
- GitHub CLI: gh command for PRs/issues
- Docker: Container builds

---

## Future Improvements

### Planned (Phase 2-3)

- [x] Phase 1: Memory system (Days 1-10) - **IN PROGRESS**
- [ ] Phase 2: Database Schema MCP (Weeks 3-4)
- [ ] Phase 2: Service Monitor MCP (Weeks 3-4)
- [ ] Phase 3: CI Runner MCP (Weeks 5-6)
- [ ] Phase 3: Dependency Graph MCP (Weeks 7-8)
- [ ] Phase 4: Federated Memory MCP (Weeks 9-10)

### Under Consideration

- Semantic search for `/recall` (Phase 3+)
- Auto-update memory files from conversations (enhance `/remember`)
- Integration with IDE (VS Code extension improvements)
- Template versioning for backward compatibility

---

**Last Updated**: 2026-01-30
**Maintainer**: Matthew / workspace-template team

*Update this file when:*
*- Making architectural changes*
*- Adding new ADRs*
*- Changing directory structure*
*- Discovering new patterns*
