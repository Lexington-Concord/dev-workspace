# Context Enhancement Strategy for Backend Template Workspace

## Executive Summary

Design a comprehensive context management system for an agentic-first development workflow using multi-repo FastAPI microservices. The strategy combines MCP servers (live context), Claude skills (workflow automation), and adaptive memory (domain knowledge persistence) to minimize repeated explanations and maximize development velocity.

## Current State Analysis

### Workspace Structure
```
claude-configs/
├── .claude-oss/          # Universal templates (agents, commands, shared docs)
├── backend-template/     # FastAPI-specific template
├── CLAUDE.md            # Core configuration
├── PYTHON-PATTERNS.md   # Python standards
└── WORKSPACE-PATTERNS.md # Multi-repo organization
```

### Key Insights from User
- **Workflow**: Agentic-first (code exclusively through Claude)
- **Architecture**: Multi-repo approach for context scoping per service
- **Context Gaps**: Business domain knowledge, dev environment setup
- **Desired Automation**: DB schema, API docs, env state, dependency graph, CI feedback, mistake avoidance

## Recommended Architecture

### Three-Layer Context System

```
┌─────────────────────────────────────────────────────────┐
│ Layer 1: Static Context (Skills + Templates)           │
│ - Project initialization skills                         │
│ - Template distribution automation                      │
│ - Cross-repo workflow skills                            │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ Layer 2: Live Context (MCP Servers)                     │
│ - Database schema provider                              │
│ - API documentation provider                            │
│ - Dev environment monitor                               │
│ - Dependency graph mapper                               │
│ - CI/test runner integration                            │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ Layer 3: Learned Context (Adaptive Memory)              │
│ - Business domain glossary                              │
│ - Common mistakes database                              │
│ - Service-specific patterns                             │
│ - Architecture decision records                         │
└─────────────────────────────────────────────────────────┘
```

## Implementation Plan

### Phase 1: Claude Skills (Workflow Automation)

#### Skills to Create

**1. `/init-microservice` - Bootstrap new service from template**
- Location: `claude-configs/.claude/commands/init-microservice.md`
- Functionality:
  - Create new repo with backend-template structure
  - Symlink .claude-oss/ for centralized management
  - Initialize git, set up remote
  - Configure service-specific settings (name, port, DB)
  - Generate initial OpenAPI spec
  - Set up local dev environment

**2. `/sync-templates` - Update .claude configs across repos**
- Location: `claude-configs/.claude/commands/sync-templates.md`
- Functionality:
  - Pull latest from claude-configs repo
  - Update symlinked .claude-oss/ in all services
  - Report what changed
  - Run compatibility checks

**3. `/cross-repo-change` - Make changes across multiple services**
- Location: `claude-configs/.claude/commands/cross-repo-change.md`
- Functionality:
  - Use worktrees or multi-repo awareness
  - Coordinate API contract changes
  - Update dependent services
  - Run integration tests
  - Create linked PRs

**4. `/domain-context` - Load business domain knowledge**
- Location: Per-workspace `.claude/domain/` directory
- Functionality:
  - Read domain glossary
  - Load service dependency map
  - Show API contracts
  - Display current architecture decisions

### Phase 2: MCP Servers (Live Context Providers)

#### Priority 1: Custom MCP Servers (Build These)

**1. FastAPI Service Monitor MCP**
```typescript
// Provides live context about running services
Resources:
- /services/list - All running services with health status
- /services/{name}/openapi - Current OpenAPI spec
- /services/{name}/logs - Recent logs (last 100 lines)
- /services/{name}/metrics - Health, request counts, error rates

Tools:
- check_service_health(service_name) -> status
- get_api_endpoints(service_name) -> OpenAPI spec
- tail_logs(service_name, lines=100) -> log stream
```

**2. Database Schema MCP**
```typescript
// Provides current DB schema and migration context
Resources:
- /db/schema - Current schema (all tables, columns, relationships)
- /db/migrations/pending - Pending Alembic migrations
- /db/migrations/history - Applied migrations

Tools:
- get_table_schema(table_name) -> columns, constraints, indexes
- get_relationships(table_name) -> foreign keys, references
- check_migration_status() -> pending/applied migrations
- suggest_migration(changes) -> Alembic migration draft
```

**3. Service Dependency Graph MCP**
```typescript
// Maps microservice dependencies
Resources:
- /dependencies/graph - Full service dependency graph
- /dependencies/{service}/upstream - Services this depends on
- /dependencies/{service}/downstream - Services that depend on this

Tools:
- check_api_contract(service_a, service_b) -> compatibility
- find_affected_services(service_name) -> downstream impacts
- validate_change_safety(service, change) -> risk assessment
```

**4. Local CI Runner MCP**
```typescript
// Continuous local test/lint execution
Resources:
- /ci/status - Current test/lint status across all services
- /ci/last-run - Last test run results
- /ci/coverage - Coverage reports

Tools:
- run_tests(service_name, path?) -> test results
- run_linting(service_name) -> ruff/mypy results
- get_coverage(service_name) -> coverage report
- watch_mode(service_name) -> continuous testing on file changes
```

#### Priority 2: Existing MCP Servers (Use These)

**1. Filesystem MCP (if available in VSCode)**
- Provides file watching, directory traversal
- Use for monitoring template changes

**2. Git MCP (if available)**
- Provides git history, blame, branch info
- Use for cross-repo coordination

**3. Postgres MCP (if available)**
- Direct database queries
- Combine with custom Database Schema MCP

### Phase 3: Adaptive Memory (Domain Knowledge Persistence)

#### Memory Storage Strategy

**Option A: Markdown-Based Memory (Recommended for Multi-Repo)**
```
Each service repo:
  .claude/
    domain/
      glossary.md          # Business terms, domain concepts
      architecture.md      # ADRs, design decisions
      common-mistakes.md   # Patterns that caused bugs
      api-contracts.md     # How this service integrates

claude-configs repo:
  .claude-memory/
    cross-service/
      dependency-map.md    # Service relationships
      shared-patterns.md   # Common architectural patterns
```

Benefits:
- Git-tracked, version-controlled
- Human-readable and editable
- Can be read by Read tool without special MCP
- Works across sessions naturally

**Option B: MCP-Based Memory Server**
```typescript
// Custom Memory MCP with semantic search
Resources:
- /memory/domain/{topic} - Retrieve domain knowledge
- /memory/mistakes - Common errors and solutions
- /memory/patterns - Service-specific patterns

Tools:
- remember(category, key, value) -> store knowledge
- recall(query) -> semantic search across memory
- forget(key) -> remove outdated info
- memory_summary() -> what Claude "knows" about project
```

**Hybrid Approach (Recommended):**
- Markdown files for explicit, structured knowledge (glossary, ADRs)
- MCP for semantic search and dynamic recall
- Skills that auto-update memory files based on conversations

#### Memory Update Workflow

**1. `/remember` skill**
- Captures important context from conversation
- Appends to appropriate .claude/domain/*.md file
- Categories: domain glossary, architecture decisions, common mistakes, patterns

**2. `/recall` skill**
- Searches memory files for relevant context
- Loads into conversation automatically
- Can be triggered at session start or on-demand

**3. Auto-memory hooks**
- After bug fixes: append to common-mistakes.md
- After architecture decisions: append to architecture.md
- After API changes: update api-contracts.md

### Phase 4: Template Distribution Strategy

#### Recommended Approach: Symlink + Local Overrides

```
For each microservice repo:
  .claude/
    agents/ -> ../../claude-configs/.claude-oss/agents/  (symlink)
    commands/ -> ../../claude-configs/.claude-oss/commands/  (symlink)
    shared/ -> ../../claude-configs/.claude-oss/shared/  (symlink)

    # Service-specific overrides (not symlinked)
    domain/           # Business domain knowledge (unique per service)
    local-agents/     # Service-specific agents (rare)
    local-commands/   # Service-specific workflows

    CLAUDE.md -> ../../claude-configs/CLAUDE.md  (symlink)
    PYTHON-PATTERNS.md -> ../../claude-configs/PYTHON-PATTERNS.md  (symlink)
```

Benefits:
- Centralized updates via claude-configs repo
- One place to improve agents/commands
- Per-service domain knowledge isolation
- Override mechanism for special cases

Implementation:
- `/init-microservice` skill creates this structure
- `/sync-templates` skill updates symlinks
- Git ignores symlinks, tracks local overrides

## Incremental Implementation Roadmap

### Phase 0: TypeScript Learning & MCP Foundation (3-5 days)
**Goal**: Get comfortable with TypeScript and MCP SDK basics

**Chunks**:
1. **Day 1-2**: TypeScript crash course
   - Set up Node.js + TypeScript environment
   - Learn basic types, interfaces, async/await
   - Build simple CLI tool (e.g., file watcher)
   - Resources: TypeScript handbook, practical exercises

2. **Day 3**: MCP SDK exploration
   - Read MCP SDK documentation
   - Study existing MCP examples (filesystem, git)
   - Understand resources vs tools vs prompts
   - Run sample MCP server in VSCode

3. **Day 4-5**: Hello World MCP
   - Build simplest possible MCP (e.g., system info provider)
   - Implement 1 resource, 1 tool
   - Test in VSCode with Claude
   - Document learnings
   - **Deliverable**: `hello-world-mcp/` with README

### Phase 1: Foundation - Skills & Template Structure (8-10 days)
**Goal**: Establish the template distribution system and core workflow skills

**Chunk 1.1**: Memory structure (1 day)
- ⏳ Create `.claude-memory/` in claude-configs
- ⏳ Design template markdown files:
  - `template-domain-glossary.md`
  - `template-architecture.md`
  - `template-common-mistakes.md`
  - `template-api-contracts.md`
- ⏳ Document memory usage patterns
- **Deliverable**: Memory templates with examples

**Chunk 1.2**: `/domain-context` skill (1 day)
- ⏳ Create `.claude-oss/commands/domain-context.md`
- ⏳ Loads all memory files for current service
- ⏳ Displays in readable format
- ⏳ Test with sample domain data
- **Deliverable**: Working domain-context skill

**Chunk 1.3**: `/init-microservice` skill (2-3 days)
- ⏳ Create `.claude-oss/commands/init-microservice.md`
- ⏳ Functionality:
  - Accept service name, port, description
  - Create new directory structure
  - Copy backend-template/
  - Set up symlinks to .claude-oss/
  - Initialize git repo
  - Copy memory templates to .claude/domain/
  - Generate initial README
- ⏳ Test creating 2 sample services
- **Deliverable**: init-microservice skill + 2 test services

**Chunk 1.4**: `/sync-templates` skill (1 day)
- ⏳ Create `.claude-oss/commands/sync-templates.md`
- ⏳ Pull latest claude-configs
- ⏳ Update symlinks across all services
- ⏳ Report changes
- **Deliverable**: sync-templates skill

**Chunk 1.5**: `/remember` and `/recall` skills (1-2 days)
- ⏳ Create `.claude-oss/commands/remember.md`
  - Parse conversation for key insights
  - Categorize (domain, architecture, mistake, pattern)
  - Append to appropriate .claude/domain/*.md
- ⏳ Create `.claude-oss/commands/recall.md`
  - Search memory files
  - Load relevant context
  - Support semantic search (simple keyword matching initially)
- ⏳ Test memory lifecycle
- **Deliverable**: remember/recall skills

**Chunk 1.6**: GitHub Issues/Projects MCP (2-3 days)
- ⏳ Create repo: `github-integration-mcp/`
- ⏳ TypeScript + GitHub API integration
- ⏳ Resources:
  - `/github/issues` - List issues for repo
  - `/github/projects/{id}` - Project board status
- ⏳ Tools:
  - `create_issue(title, description, labels)`
  - `update_issue(issue_number, status, comment?)`
  - `link_commit_to_issue(commit_sha, issue_number)`
  - `sync_roadmap_to_project()` - Parse ROADMAP.md, create/update issues
- ⏳ Create `.claude-oss/commands/plan-sync.md` skill
  - Reads ROADMAP.md
  - Updates GitHub issues with progress
  - Closes completed issues
  - Creates new issues for pending chunks
- ⏳ Test with this roadmap
- **Deliverable**: Automated progress tracking via GitHub

### Phase 2: MCP Server 1 - Database Schema MCP (7-10 days)
**Goal**: First production MCP - provide live database schema context

**Chunk 2.1**: Project setup (1 day)
- ⏳ Create new repo: `database-schema-mcp/`
- ⏳ TypeScript + MCP SDK setup
- ⏳ Project structure
- **Deliverable**: Empty MCP skeleton

**Chunk 2.2**: Basic schema inspection (2-3 days)
- ⏳ Connect to Postgres database (from env var)
- ⏳ Query information_schema for tables
- ⏳ Extract columns, types, constraints
- ⏳ Implement first resource: `/db/schema`
- ⏳ Return JSON schema representation
- ⏳ Unit tests for schema parsing
- **Deliverable**: Can read and expose table schemas

**Chunk 2.3**: Relationships and indexes (2 days)
- ⏳ Parse foreign key relationships
- ⏳ Extract indexes
- ⏳ Build relationship graph
- ⏳ Implement resource: `/db/relationships/{table}`
- ⏳ Unit tests
- **Deliverable**: Full relationship mapping

**Chunk 2.4**: Alembic migration support (2-3 days)
- ⏳ Parse alembic version table
- ⏳ Read migration files from alembic/versions/
- ⏳ Detect pending migrations
- ⏳ Implement resources:
  - `/db/migrations/pending`
  - `/db/migrations/history`
- ⏳ Implement tool: `check_migration_status()`
- **Deliverable**: Migration awareness

**Chunk 2.5**: Integration & documentation (1 day)
- ⏳ VSCode MCP configuration
- ⏳ Test with real FastAPI service
- ⏳ Write comprehensive README
- ⏳ Create example queries
- **Deliverable**: Production-ready DB Schema MCP

### Phase 3: MCP Server 2 - FastAPI Service Monitor (7-10 days)
**Goal**: Monitor running FastAPI services, extract OpenAPI specs, tail logs

**Chunk 3.1**: Project setup (1 day)
- ⏳ Create repo: `fastapi-service-monitor-mcp/`
- ⏳ TypeScript project structure
- **Deliverable**: MCP skeleton

**Chunk 3.2**: Service discovery (2-3 days)
- ⏳ Detect running Python processes
- ⏳ Filter for FastAPI/uvicorn processes
- ⏳ Parse ports from process args
- ⏳ Implement resource: `/services/list`
- ⏳ Health check each service (HTTP GET /)
- **Deliverable**: Service discovery working

**Chunk 3.3**: OpenAPI extraction (2-3 days)
- ⏳ HTTP client to fetch /openapi.json from services
- ⏳ Parse OpenAPI spec
- ⏳ Extract endpoints, methods, schemas
- ⏳ Implement resource: `/services/{name}/openapi`
- ⏳ Implement tool: `get_api_endpoints(service_name)`
- **Deliverable**: OpenAPI spec provider

**Chunk 3.4**: Log tailing (2 days)
- ⏳ Find log files (uvicorn logs, app logs)
- ⏳ Tail last N lines
- ⏳ Support filtering by level (ERROR, WARNING)
- ⏳ Implement resource: `/services/{name}/logs`
- ⏳ Implement tool: `tail_logs(service_name, lines, level)`
- **Deliverable**: Log access from MCP

**Chunk 3.5**: Metrics and health (1-2 days)
- ⏳ Query service /health endpoint
- ⏳ Parse metrics if available (Prometheus format?)
- ⏳ Implement tool: `check_service_health(service_name)`
- ⏳ Integration testing
- **Deliverable**: Production-ready Service Monitor MCP

### Phase 4: MCP Server 3 - Local CI Runner (5-7 days)
**Goal**: Run tests, linters, type checks on demand or in watch mode

**Chunk 4.1**: Project setup (1 day)
- ⏳ Create repo: `local-ci-runner-mcp/`
- ⏳ TypeScript project structure
- **Deliverable**: MCP skeleton

**Chunk 4.2**: Test runner integration (2-3 days)
- ⏳ Execute pytest via child process
- ⏳ Parse pytest output (JSON reporter)
- ⏳ Track pass/fail/skip counts
- ⏳ Implement tool: `run_tests(service_path, test_path?)`
- ⏳ Implement resource: `/ci/last-run`
- **Deliverable**: Test execution via MCP

**Chunk 4.3**: Linter integration (1-2 days)
- ⏳ Run ruff check (fast, parallel-safe)
- ⏳ Run mypy (sequential only, type cache conflicts)
- ⏳ Parse output, extract violations
- ⏳ Implement tools:
  - `run_ruff(service_path)`
  - `run_mypy(service_path)`
- **Deliverable**: Linting via MCP

**Chunk 4.4**: Watch mode (1-2 days)
- ⏳ File watcher (chokidar)
- ⏳ Auto-run tests on file changes
- ⏳ Debouncing (don't run on every save)
- ⏳ Implement tool: `watch_tests(service_path)`
- **Deliverable**: Continuous testing

**Chunk 4.5**: Coverage reporting (1 day)
- ⏳ Parse pytest-cov output
- ⏳ Implement resource: `/ci/coverage`
- ⏳ Integration testing
- **Deliverable**: Production-ready CI Runner MCP

### Phase 5: MCP Server 4 - Service Dependency Graph (7-10 days)
**Goal**: Map microservice dependencies, track API contracts, impact analysis

**Chunk 5.1**: Project setup (1 day)
- ⏳ Create repo: `service-dependency-graph-mcp/`
- ⏳ TypeScript project structure
- **Deliverable**: MCP skeleton

**Chunk 5.2**: Static analysis - imports (2-3 days)
- ⏳ Parse Python imports across services
- ⏳ Detect httpx/requests calls to other services
- ⏳ Build initial dependency graph
- ⏳ Implement resource: `/dependencies/graph`
- ⏳ Store graph in memory or SQLite
- **Deliverable**: Import-based dependency mapping

**Chunk 5.3**: API contract tracking (2-3 days)
- ⏳ Load OpenAPI specs from Service Monitor MCP
- ⏳ Compare schemas across versions
- ⏳ Detect breaking changes
- ⏳ Implement tool: `check_api_contract(service_a, service_b)`
- **Deliverable**: Contract compatibility checking

**Chunk 5.4**: Impact analysis (2 days)
- ⏳ Given a service change, find affected downstream services
- ⏳ Implement tool: `find_affected_services(service_name)`
- ⏳ Implement resource: `/dependencies/{service}/downstream`
- **Deliverable**: Impact analysis tool

**Chunk 5.5**: Validation and safety checks (1-2 days)
- ⏳ Implement tool: `validate_change_safety(service, change_description)`
- ⏳ Use dependency graph + API contracts
- ⏳ Suggest required updates to dependent services
- ⏳ Integration testing
- **Deliverable**: Production-ready Dependency Graph MCP

### Phase 6: Federated Memory Network (5-7 days)
**Goal**: Enable MCP servers to share learned knowledge across developer systems

**Chunk 6.1**: Memory MCP server (2-3 days)
- ⏳ Create repo: `federated-memory-mcp/`
- ⏳ Store learned patterns in local SQLite
- ⏳ Implement resources
- ⏳ Implement tools
- **Deliverable**: Local memory MCP working

**Chunk 6.2**: Federated protocol (2-3 days)
- ⏳ Define federation protocol (HTTP REST API?)
- ⏳ MCP servers can announce themselves on local network
- ⏳ Query remote memory MCPs
- ⏳ Merge results from multiple sources
- ⏳ Privacy controls (opt-in sharing)
- **Deliverable**: Cross-system memory queries

**Chunk 6.3**: Integration and testing (1-2 days)
- ⏳ Test with 2 isolated developer setups
- ⏳ Verify knowledge sharing
- ⏳ Document setup process
- **Deliverable**: Federated memory working

### Phase 7: Cross-Repo Workflow Skills (3-5 days)
**Goal**: Skills for coordinating changes across multiple microservices

**Chunk 7.1**: `/cross-repo-change` skill (2-3 days)
- ⏳ Create `.claude-oss/commands/cross-repo-change.md`
- ⏳ Use worktrees for parallel changes
- ⏳ Coordinate API contract updates
- ⏳ Run integration tests
- ⏳ Create linked PRs
- **Deliverable**: cross-repo-change skill

**Chunk 7.2**: Integration testing (1-2 days)
- ⏳ Test with 3 interdependent services
- ⏳ Verify coordinated changes
- ⏳ Document workflow
- **Deliverable**: Tested cross-repo workflow

### Phase 8: Documentation & Distribution (3-5 days)
**Goal**: Make this system distributable to other developers

**Chunk 8.1**: Comprehensive documentation (2-3 days)
- ⏳ `GETTING-STARTED.md` - 15-minute quickstart
- ⏳ `MCP-SETUP.md` - How to configure all MCP servers
- ⏳ `MEMORY-GUIDE.md` - Using adaptive memory
- ⏳ `AGENTIC-WORKFLOW.md` - Best practices
- ⏳ `FEDERATION-GUIDE.md` - Setting up knowledge sharing
- ⏳ Video walkthrough (optional)
- **Deliverable**: Complete documentation

**Chunk 8.2**: Distribution package (1-2 days)
- ⏳ Installation script
- ⏳ VSCode workspace template
- ⏳ Sample microservices (2-3 with real features)
- ⏳ Test on fresh system
- **Deliverable**: Distributable package

### Phase 9: Secret Management MCP (3-5 days) - Stretch Goal
**Goal**: Integrate with gopass for secret management

**Chunk 9.1**: Project setup (1 day)
- ⏳ Create repo: `gopass-secrets-mcp/`
- ⏳ TypeScript project structure
- **Deliverable**: MCP skeleton

**Chunk 9.2**: Gopass integration (2-3 days)
- ⏳ Implement resources
- ⏳ Implement tools
- ⏳ Integration with DB Schema MCP, Service Monitor MCP
- **Deliverable**: Production-ready Secret Management MCP

### Total Timeline Estimate
- **Phase 0** (TypeScript + MCP basics): 3-5 days
- **Phase 1** (Skills + GitHub MCP): 8-10 days
- **Phase 2** (DB Schema MCP): 7-10 days
- **Phase 3** (Service Monitor MCP): 7-10 days
- **Phase 4** (CI Runner MCP): 5-7 days
- **Phase 5** (Dependency Graph MCP): 7-10 days
- **Phase 6** (Federated Memory): 5-7 days
- **Phase 7** (Cross-repo skills): 3-5 days
- **Phase 8** (Documentation): 3-5 days
- **Phase 9** (Gopass MCP - stretch goal): 3-5 days

**Total**: 51-74 days (10-15 weeks) of focused work

**Recommendation**:
- Weeks 1-2: Phase 0 + Phase 1 (foundation + GitHub MCP)
- Weeks 3-4: Phase 2 (DB Schema MCP)
- Weeks 5-6: Phase 3 (Service Monitor MCP)
- Weeks 7-8: Phase 4 (CI Runner MCP)
- Weeks 9-10: Phase 5 (Dependency Graph MCP)
- Weeks 11-12: Phase 6 + Phase 7 (federation + cross-repo)
- Week 13: Phase 8 (polish + distribution)
- Week 14-15 (optional): Phase 9 (Gopass MCP for secret management)

Each chunk is independently valuable and testable. Can pause/adjust between phases based on priorities.

## Critical Files to Create

### Immediate (Post-Planning)
- ✅ `claude-configs/ROADMAP.md` - This plan, saved permanently in repo

### New Skills (Phase 1)
- ⏳ `.claude-oss/commands/domain-context.md` - Load domain memory into conversation
- ⏳ `.claude-oss/commands/init-microservice.md` - Bootstrap new service from template
- ⏳ `.claude-oss/commands/sync-templates.md` - Update .claude configs across repos
- ⏳ `.claude-oss/commands/remember.md` - Capture learnings to memory files
- ⏳ `.claude-oss/commands/recall.md` - Search and load relevant memory
- ⏳ `.claude-oss/commands/plan-sync.md` - Sync ROADMAP.md with GitHub issues

### Cross-Repo Skills (Phase 7)
- ⏳ `.claude-oss/commands/cross-repo-change.md` - Coordinate changes across services

### Memory Structure (Phase 1)
- ⏳ `.claude-memory/template-domain-glossary.md` - Business terms, concepts
- ⏳ `.claude-memory/template-architecture.md` - ADRs, design decisions
- ⏳ `.claude-memory/template-common-mistakes.md` - Patterns that caused bugs
- ⏳ `.claude-memory/template-api-contracts.md` - Service integration specs

### MCP Servers (separate repos)
1. ⏳ **Phase 1**: `github-integration-mcp/` - Progress tracking, issue management
2. ⏳ **Phase 2**: `database-schema-mcp/` - Live DB schema context
3. ⏳ **Phase 3**: `fastapi-service-monitor-mcp/` - Running services, OpenAPI, logs
4. ⏳ **Phase 4**: `local-ci-runner-mcp/` - Tests, linters, watch mode
5. ⏳ **Phase 5**: `service-dependency-graph-mcp/` - Service relationships, impact analysis
6. ⏳ **Phase 6**: `federated-memory-mcp/` - Shared learned knowledge
7. ⏳ **Phase 9** (stretch): `gopass-secrets-mcp/` - Secret management integration

### Documentation (Phase 8)
- ⏳ `backend-template/GETTING-STARTED.md` - 15-minute quickstart
- ⏳ `backend-template/MEMORY-GUIDE.md` - How to use adaptive memory
- ⏳ `backend-template/MCP-SETUP.md` - How to configure all MCP servers
- ⏳ `backend-template/AGENTIC-WORKFLOW.md` - Best practices for Claude-first dev
- ⏳ `backend-template/FEDERATION-GUIDE.md` - Setting up knowledge sharing

## Expected Benefits

### Context Efficiency
- **Before**: Explain DB schema, API contracts, service relationships every session
- **After**: MCP servers provide live context automatically

### Workflow Velocity
- **Before**: Manual repo creation, config copying, dependency setup
- **After**: `/init-microservice` bootstraps in 30 seconds

### Mistake Avoidance
- **Before**: Repeat same bugs (e.g., missing async/await, N+1 queries)
- **After**: common-mistakes.md loaded at session start, proactive warnings

### Multi-Repo Coordination
- **Before**: Manually track which services need updates for API changes
- **After**: Dependency graph MCP identifies affected services automatically

### Cost Optimization
- **Before**: Sonnet explores codebase repeatedly
- **After**: Haiku with MCP context, Sonnet only for implementation

## Architectural Decisions (User Confirmed)

### MCP Implementation Language: TypeScript
- **Primary**: TypeScript for all MCP servers (user learning goal + better MCP SDK)
- **Fallback**: Python examples/documentation if TypeScript learning curve slows progress
- **Rationale**: Industry standard for MCP, mature tooling, better long-term maintainability

### Memory Architecture: Hybrid (Git + MCP Network)
- **Explicit Knowledge** (Git-tracked markdown):
  - Domain glossary, API contracts, architecture decisions
  - Committed to repos, version-controlled, human-editable
  - Per-service: `.claude/domain/*.md`
  - Shared core: `claude-configs/.claude-memory/shared-domain/*.md`

- **Dynamic Knowledge** (MCP Network):
  - Learned patterns, common mistakes, optimization hints
  - Federated MCP servers can query each other
  - Shareable across isolated developer systems
  - Not git-tracked (generated, ephemeral)

### Team Model: Solo Start, Design for Distribution
- **Current**: Solo developer (user)
- **Future**: Distribute to other developers who work in isolated systems
- **Knowledge Sharing**: Developers benefit from shared learned patterns via MCP network
- **Design Principles**:
  - Easy to clone and customize
  - Federated memory (opt-in knowledge sharing)
  - No central dependency (works offline)
  - Graceful degradation (works without network)

### Build Strategy: Comprehensive & Incremental
- Plan all MCP servers upfront
- Build in isolated, testable chunks
- Each MCP is independently valuable
- Iterative refinement based on usage

## Remaining Decisions (User Confirmed)

1. **CI Integration**: ✅ Agreed - Start local, add GH Actions monitoring later

2. **Template Versioning**: ✅ Opinionated approach - Stomp over edits to controlled files. Keep it simple. No complex versioning/migrations for now.

3. **Security**: ✅ Better than env vars needed
   - **Stretch goal**: Integrate with `gopass` password manager
   - **Phase 1**: Use env vars (.env.local)
   - **Phase 9** (after MCP proficiency): Build gopass MCP for secret management
   - **Critical**: Never store secrets in memory/knowledge files

4. **Federated MCP Protocol**: ✅ Agreed - Local network broadcast + manual config for remote

5. **Knowledge Contribution**: ✅ **CRITICAL** - Scrub ALL user data/preferences before sharing
   - Privacy-first design
   - Only share anonymized patterns/learnings
   - Explicit opt-in required
   - No PII, credentials, or user-specific data in federated knowledge

## Progress Tracking & Plan Management

**User Request**: Keep this plan updated as work progresses, integrate with GitHub Issues

**Solution**: GitHub Issues/Projects MCP Server

**Implementation**:
1. ✅ **Immediate**: Save this plan to repo as `ROADMAP.md` (permanent, version-controlled)
2. ⏳ **Phase 1.6**: Build GitHub Issues MCP
   - Create/read/update GitHub issues
   - Sync roadmap phases with GitHub Projects
   - Automatic issue creation from plan phases
   - Update issue status as chunks complete
   - Link commits to issues
3. ⏳ **Workflow**: `/plan-sync` skill to update ROADMAP.md and sync with GitHub

**Benefits**:
- Persistent, versioned plan in repo
- Visual progress tracking via GitHub Projects
- Automatic issue creation/updates
- Commit→Issue→Plan traceability

## Success Metrics

- Time to bootstrap new microservice: <2 minutes (down from ~30 minutes manual)
- Context re-explanation per session: <10% (down from ~40%)
- First-time code quality (ruff/mypy pass): >95% (up from ~70%)
- Cross-service change coordination: Automated (currently manual)
- Cost per feature (token usage): -30% (better context scoping)

## What to Start With (Immediate Next Steps)

### Option A: Foundation First (Recommended for Immediate Value)
**Timeline**: 1-2 weeks to see benefits

1. **Day 1**: Create memory structure
   - Set up `.claude-memory/` directory
   - Create template markdown files
   - Populate with your first domain glossary examples
   - **Immediate benefit**: Stop re-explaining domain concepts

2. **Day 2-3**: Build `/domain-context` skill
   - Loads memory files into conversation
   - **Immediate benefit**: One command to load all context

3. **Day 4-7**: Build `/init-microservice` skill
   - Automate new service creation
   - Test with 2 sample services
   - **Immediate benefit**: 30-minute → 2-minute service bootstrap

4. **Week 2**: Build `/remember` and `/recall` skills
   - Capture learnings as you go
   - **Immediate benefit**: Context accumulates automatically

### Option B: TypeScript + Quick MCP Win (Recommended for Learning)
**Timeline**: 1-2 weeks for foundation + first MCP

1. **Days 1-3**: TypeScript crash course + MCP hello world
   - Learn TypeScript basics
   - Build simplest MCP (system info provider)
   - Get comfortable with MCP SDK
   - **Immediate benefit**: TypeScript proficiency, MCP knowledge

2. **Days 4-10**: Database Schema MCP (first real MCP)
   - Most frequently needed context
   - Relatively straightforward to build
   - Follow Phase 2 chunks
   - **Immediate benefit**: Never explain DB schema again

3. **Days 11-14**: Memory structure + basic skills
   - Parallel to MCP work
   - Set up domain memory files
   - **Immediate benefit**: Combined MCP + memory context

### Option C: Quick Wins Only (Minimal Investment)
**Timeline**: 2-3 days

1. **Day 1**: Just create memory structure
   - Template markdown files in `.claude-memory/`
   - Manually populate with your domain knowledge
   - Manually load at session start (via Read tool)
   - **Immediate benefit**: Reusable context files

2. **Day 2**: Explore existing MCP servers
   - Check if filesystem/git/database MCPs already exist for VSCode
   - Install and configure what's available
   - **Immediate benefit**: Some MCP context without building

3. **Day 3**: Create minimal `/domain-context` skill
   - Just reads and displays .claude/domain/*.md files
   - **Immediate benefit**: One-command context loading

### Recommended Path: Start with Option A (Foundation)

**Why**:
- Immediate value (same week)
- No TypeScript learning curve
- Skills are simpler than MCP servers
- Sets up structure for future MCPs
- You'll use memory system daily while building MCPs

**Then**: Move to TypeScript + MCPs (Phase 0 → Phase 2)

**Result**: By week 4, you'll have:
- Memory system working ✅
- Core skills (/init-microservice, /domain-context, /remember, /recall) ✅
- TypeScript proficiency ✅
- First MCP (Database Schema) ✅

This gives you the foundation to continue building remaining MCPs incrementally.
