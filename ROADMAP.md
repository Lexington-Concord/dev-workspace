---
last_session:
  date: '2026-01-25T16:15:00+00:00'
  completed_todos: 64
  todos_this_session: 11
  todowrite_state:
    total: 11
    completed: 11
    pending: 0
    in_progress: 0
  current_phase: 'Phase 12: Workspace Cleanup & Organization'
  summary: 'Phase 12 Complete: Added MCP servers and scripts to git, verified hooks, cleaned .gitignore, archived 10 completed plans'
  handoff_path: .handoffs/session-2026-01-25-1615.md
progress:
  overall: 100.0
  total_todos: 64
  completed_todos: 64
  pending_todos: 0
current_phase: "Phase 12: Workspace Cleanup & Organization ✅ COMPLETE"
---

# Agentic-First Development Templates

## Vision

Maximize development throughput through templates designed for completely agentic-exclusive coding. All development happens through Claude Code agents with specialized skills, review agents, and eventually MCP servers for live context.

## Workspace Structure

```
meta-work/
├── .claude/                    # Claude Code configuration
│   ├── agents/                 # 10 specialized review agents
│   ├── commands/               # 18 executable skills
│   ├── domain/                 # Per-workspace context
│   ├── hooks/                  # Auto-formatting hooks
│   └── shared/                 # Shared documentation
├── .claude-memory/             # Memory templates for new services
├── fastapi-template/           # Backend template (submodule)
├── react-template/             # Frontend template (submodule)
├── scripts/                    # Infrastructure scripts
├── specs/                      # Shared OpenAPI specifications
├── CLAUDE.md                   # Core configuration
├── PYTHON-PATTERNS.md          # Python standards
├── WORKSPACE-PATTERNS.md       # Multi-service patterns
└── devspace.yaml               # Multi-service orchestration
```

## Architecture

### Three-Layer Context System

```
┌─────────────────────────────────────────────────────────┐
│ Layer 1: Static Context (Skills + Templates)      [DONE]│
│ - Project initialization skills                         │
│ - Template distribution automation                      │
│ - Cross-repo workflow skills                            │
│ - Review & verification agents                          │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ Layer 2: Live Context (MCP Servers)              [DONE] │
│ - Database schema provider                         ✅   │
│ - API documentation provider                       ✅   │
│ - Dev environment monitor                          ✅   │
│ - Dependency graph mapper                          ✅   │
│ - CI/test runner integration                       ✅   │
│ - GitHub integration                               ✅   │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ Layer 3: Learned Context (Adaptive Memory)        [DONE]│
│ - Business domain glossary                              │
│ - Common mistakes database                              │
│ - Service-specific patterns                             │
│ - Architecture decision records                         │
└─────────────────────────────────────────────────────────┘
```

---

## Current State (Implemented)

### Templates

| Template | Stack | Status |
|----------|-------|--------|
| **FastAPI Backend** | Python 3.11+, SQLModel, Alembic, Prometheus, k8s | ✅ Complete |
| **React Frontend** | React 18, TypeScript, Vite, TanStack Query, shadcn/ui | ✅ Complete |

### Skills (39 total)

| Skill | Purpose | Status |
|-------|---------|--------|
| `/init-microservice` | Bootstrap new service from template | ✅ |
| `/domain-context` | Load all service context | ✅ |
| `/remember` | Capture learnings to memory files | ✅ |
| `/recall` | Search memory files (FTS5 via MCP) | ✅ |
| `/memory-summary` | Memory statistics and health | ✅ |
| `/review-quick` | Small PRs (<5 files, <200 lines) | ✅ |
| `/review-standard` | Medium PRs with agent delegation | ✅ |
| `/review-thorough` | Comprehensive cross-repo reviews | ✅ |
| `/feature-parallel` | Execute multi-agent feature plans | ✅ |
| `/feature-merge` | Merge completed parallel work | ✅ |
| `/feature-status` | Check agent completion status | ✅ |
| `/worktree-create` | Create parallel development branch | ✅ |
| `/worktree-list` | List active worktrees | ✅ |
| `/worktree-status` | Check worktree status | ✅ |
| `/worktree-task` | Run task in specific worktree | ✅ |
| `/worktree-remove` | Remove worktree | ✅ |
| `/session-done` | End session with handoff generation | ✅ |
| `/simplify` | Reduce code complexity post-implementation | ✅ |
| `/verify` | End-to-end application verification | ✅ |
| `/plan-sync` | Sync ROADMAP.md to GitHub Issues | ✅ |
| `/db-schema` | Load live database schema via MCP | ✅ |
| `/db-migrations` | Show Alembic migration status | ✅ |
| `/devspace-status` | Cluster health: pods, services, deployments | ✅ |
| `/devspace-logs` | Tail service logs | ✅ |
| `/devspace-restart` | Restart a service pod | ✅ |
| `/devspace-redeploy` | Rebuild and redeploy service | ✅ |
| `/cluster-rebuild` | Full k3d cluster rebuild | ✅ |
| `/devspace-exec` | Safe container diagnostics | ✅ |
| `/alembic-upgrade` | Run pending database migrations | ✅ |
| `/alembic-revision` | Generate new migration file | ✅ |
| `/alembic-history` | Show migration history | ✅ |
| `/fastapi-health` | Check FastAPI service health | ✅ |
| `/dependency-graph` | Analyze full service dependency graph | ✅ |
| `/dependencies-upstream` | Services this service depends on | ✅ |
| `/dependencies-downstream` | Services that depend on this service | ✅ |
| `/api-contract-check` | Check API contract compatibility | ✅ |
| `/change-impact` | Analyze impact of changes | ✅ |
| `/sync-templates` | Update .claude configs across repos | ✅ |
| `/cross-repo-change` | Coordinate API changes with linked PRs | ✅ |

### Agents (10 total)

| Agent | Purpose | Status |
|-------|---------|--------|
| `code-reviewer` | Code quality, SOLID, DRY, naming, complexity | ✅ |
| `architecture-reviewer` | Design patterns, coupling, cohesion | ✅ |
| `performance-reviewer` | N+1 queries, algorithms, caching | ✅ |
| `test-reviewer` | Test quality, coverage, AAA pattern | ✅ |
| `api-contract-validator` | API contract validation | ✅ |
| `deployment-reviewer` | Kubernetes, CI/CD, infrastructure | ✅ |
| `code-simplifier` | Code complexity reduction | ✅ |
| `integration-tester` | Integration testing | ✅ |
| `test-generator` | Generate tests for coverage gaps | ✅ |
| `verify-app` | End-to-end application verification | ✅ |

### Infrastructure

| Component | Description | Status |
|-----------|-------------|--------|
| DevSpace + k3d | Local Kubernetes development | ✅ |
| PostgreSQL 18 | Database via Bitnami Helm | ✅ |
| Auto-format hooks | Ruff check/format on Edit/Write | ✅ |
| Memory system | Git-tracked context templates | ✅ |

---

## Roadmap Phases

### Phase 1: Consolidation ✅ COMPLETE

**Implementation plan:** [jazzy-watching-moth](~/.claude/plans/jazzy-watching-moth/main.md)

Document and stabilize what's built before adding new capabilities.

- [x] Update README with current workflows
- [x] Document all 18 skills in central reference (SKILLS-AGENTS.md)
- [x] Document all 10 agents in central reference (SKILLS-AGENTS.md)
- [x] Remove stale references (Notion plugin removed from project settings)
- [x] Remove Notion from global ~/.claude/settings.json
- [x] Ensure React template is equally documented
  - [x] Task 4: Documentation files (AGENTS.md, CONFIGURATION-GUIDE.md, TESTING_GUIDE.md, INSTANCES.md)
  - [x] Task 5: Claude Code infrastructure (pure-petting-octopus.md)

### Phase 2: GitHub Integration MCP ✅ COMPLETE

**Implementation plan:** [warm-writing-bear](~/.claude/plans/warm-writing-bear/main.md)

Enable automated progress tracking and issue management.

**Why First**: Enables tracking progress on subsequent phases via GitHub Issues.

```typescript
// Resources
/github/issues          // List issues for repo
/github/projects/{id}   // Project board status
/github/prs             // Pull request listing

// Tools
create_issue(title, description, labels)
update_issue(issue_number, status, comment?)
link_commit_to_issue(commit_sha, issue_number)
sync_roadmap_to_project()  // Parse ROADMAP.md → issues
```

**Deliverables**:
- [x] GitHub MCP server configured (using official [github/github-mcp-server](https://github.com/github/github-mcp-server))
- [x] `/plan-sync` skill to sync roadmap with GitHub
- [x] First sync execution (requires GitHub token setup)

### Phase 3: Database Schema MCP ✅ COMPLETE

**Implementation plan:** [functional-herding-pumpkin](~/.claude/plans/functional-herding-pumpkin.md)

Provide live database schema context to eliminate repeated explanations.

**Why High Priority**: Most frequently needed context for backend work.

**Approach**: Use [Postgres MCP Pro](https://github.com/crystaldba/postgres-mcp) (crystaldba) + custom skills for Alembic awareness.

```typescript
// MCP Tools (from postgres-mcp)
list_schemas()                    // Enumerate all schemas
list_objects(schema)              // Tables, views, sequences
get_object_details(object)        // Columns, constraints, indexes
execute_sql(query)                // Run SQL queries

// Skills
/db-schema                        // Load live schema context
/db-migrations                    // Alembic migration status
```

**Deliverables**:
- [x] Postgres connection via DevSpace (auto-start postgres-mcp container)
- [x] Schema introspection via `/db-schema` skill
- [x] Foreign key relationship mapping (included in schema output)
- [x] Alembic migration awareness via `/db-migrations` skill
- [x] VSCode MCP configuration (`.vscode/mcp.json`)

### Phase 4: DevSpace MCP ✅ COMPLETE

**Implementation plan:** [spicy-chasing-torvalds](~/.claude/plans/spicy-chasing-torvalds.md)

Provide Claude with direct access to the local Kubernetes development environment.

**Approach**: Shell-wrapper MCP server (`mcp-servers/devspace-mcp/`) wrapping DevSpace and kubectl CLI commands.

```typescript
// Status & Logs
devspace_status()              // Cluster overview: pods, deployments, services
devspace_logs(service, lines)  // Tail service logs
devspace_sync_status()         // DevSpace sync and port-forward status
kubectl_get(resource, ns)      // Direct k8s resource queries

// Operations
devspace_restart(service)      // Restart service pod
devspace_redeploy(service)     // Rebuild and redeploy
cluster_rebuild(confirm)       // Full k3d cluster rebuild

// Alembic Migrations
alembic_upgrade()              // Run pending migrations
alembic_revision(message)      // Generate new migration
alembic_history()              // Show migration history
alembic_current()              // Show current revision

// Diagnostics
container_exec(service, cmd)   // Safe container commands (allowlisted)
```

**Deliverables**:
- [x] DevSpace MCP server (`mcp-servers/devspace-mcp/`)
- [x] Pod and service status queries (`devspace_status`)
- [x] Log tailing across services (`devspace_logs`)
- [x] Service restart/redeploy (`devspace_restart`, `devspace_redeploy`)
- [x] Full cluster rebuild (`cluster_rebuild`)
- [x] Alembic migration tools (upgrade, revision, history, current)
- [x] Safe container diagnostics (`container_exec`)
- [x] 9 new skills for all tools
- [x] VSCode MCP configuration

### Phase 5: OpenAPI MCP Integration ✅ COMPLETE

**Implementation plan:** [atomic-plotting-finch](~/.claude/plans/atomic-plotting-finch.md)

Provide OpenAPI spec introspection and FastAPI health monitoring.

**Approach**: Use [AWS Labs OpenAPI MCP](https://awslabs.github.io/mcp/servers/openapi-mcp-server) for API introspection + custom `fastapi_health` tool.

```typescript
// OpenAPI MCP (19 tools auto-generated from spec)
health_health_get()              // Call /health endpoint
list_orgs_organizations_get()    // List organizations
create_user_endpoint_users_post() // Create user
// ... all API endpoints exposed as MCP tools

// DevSpace MCP
fastapi_health(service)          // Pod + HTTP health check
```

**Deliverables**:
- [x] AWS Labs OpenAPI MCP deployed in k3d cluster
- [x] OpenAPI spec extraction (19 tools from FastAPI endpoints)
- [x] Health check integration (`fastapi_health` tool)
- [x] `/fastapi-health` skill
- [x] VSCode MCP configuration

### Phase 6: Local CI Runner ✅ COMPLETE

**Implementation plan:** [unified-skipping-aurora](~/.claude/plans/unified-skipping-aurora.md)

Fast test/lint feedback without manual commands.

**Approach**: CLI tool (`mcp-servers/ci-runner-mcp/ci-runner.sh`) with multi-template support. Pre-approved in settings.local.json.

```bash
# Usage
./mcp-servers/ci-runner-mcp/ci-runner.sh <tool> <service_path> [options]

# Tools (auto-detect Python/TypeScript from pyproject.toml/package.json)
run_tests      # pytest or vitest with coverage
run_lint       # ruff or biome (auto-fix by default)
run_typecheck  # mypy or tsc
ci_status      # Quick summary from cache
coverage       # Gap analysis
```

**Deliverables**:
- [x] Test execution with coverage (pytest 90%, vitest 80%)
- [x] Lint integration (ruff/biome, parallel-safe, auto-fix default)
- [x] Type checking (mypy sequential, tsc parallel)
- [x] Status caching and quick summary
- [x] Coverage gap analysis
- [x] CLI with pre-approved permissions (no MCP overhead)
- [x] PostToolUse hook enhancement (blocking mode for unfixable issues)

**Watch mode**: Deferred - not needed with PostToolUse hooks

### Phase 7: Service Dependency Graph MCP ✅ COMPLETE

Map microservice dependencies for impact analysis.

```typescript
// Resources
/dependencies/graph                   // Full service dependency graph
/dependencies/{service}/upstream      // Services this depends on
/dependencies/{service}/downstream    // Services that depend on this

// Tools
check_api_contract(service_a, service_b)
find_affected_services(service_name)
validate_change_safety(service, change)
```

**Deliverables**:
- [x] Python import analysis
- [x] HTTP client call detection
- [x] API contract comparison
- [x] Impact analysis tooling

### Phase 8: Cross-Repo Tooling ✅ COMPLETE

Skills for coordinating changes across multiple microservices.

**Deliverables**:
- [x] `/sync-templates` - Update .claude configs across repos
- [x] `/cross-repo-change` - Coordinate API contract changes with linked PRs

### Phase 9: Federated Memory MCP ✅ COMPLETE

Enable MCP servers to share learned knowledge across systems.

```typescript
// Tools
remember(category, key, value)  // Store memory entry
recall(query)                   // FTS5 search with ranking
forget(category, key)           // Remove from index
memory_summary()                // Statistics and health
memory_sync()                   // Sync markdown to SQLite
federation_query(query)         // Search federated peers
federation_status()             // Show federation config
```

**Deliverables**:
- [x] Local memory server with SQLite + FTS5 (`mcp-servers/memory-mcp/`)
- [x] Federation protocol (HTTP REST via `federation_server.py`)
- [x] Privacy controls (category-level sharing, `<!-- private -->` markers)
- [x] Cross-system memory queries (`federation_query` tool)

### Phase 10: Distribution Package ✅ COMPLETE

Make this system distributable to other developers.

**Deliverables**:
- [x] `GETTING-STARTED.md` - 15-minute quickstart
- [x] `MCP-SETUP.md` - How to configure all MCP servers
- [x] `MEMORY-GUIDE.md` - Using adaptive memory
- [x] `AGENTIC-WORKFLOW.md` - Best practices
- [x] Installation script (`scripts/install.sh`)
- [x] VSCode workspace template (exists at `../meta-work.code-workspace`)

### Phase 11: Secret Management MCP ✅ COMPLETE

Integrate with gopass for secure secret management.

**Approach**: Shell-based MCP server (`mcp-servers/gopass-mcp/`) wrapping gopass CLI.

```typescript
// Tools
list_secrets(prefix?)           // List available secrets
get_secret(path, unsafe?)       // Retrieve secret (masked by default)
set_secret(path, value, force?) // Create/update secret
generate_secret(path, length?)  // Generate random password
```

**Deliverables**:
- [x] Gopass CLI integration (`mcp-servers/gopass-mcp/`)
- [x] Secure secret display (masked by default, path allowlisting, audit logging)
- [ ] Integration with other MCPs (DB connection strings) - deferred to future phase

### Phase 12: Workspace Cleanup & Organization ✅ COMPLETE

Consolidate scripts, add proper version control, and clean up accumulated cruft.

**Deliverables**:
- [x] Add all MCP servers and scripts to git (gopass-mcp, memory-mcp, scripts/*)
- [x] Review and clean up `.claude/` directory structure
- [x] Remove unused/stale files (cleaned .gitignore redundancy)
- [x] Standardize script naming and location conventions (all use #!/usr/bin/env bash)
- [x] Add proper shebang and executable permissions to all scripts
- [x] Create `.gitignore` entries for cache directories (`.mypy_cache/`, `.venv/` added)
- [x] Document directory structure in README (existing WORKSPACE-PATTERNS.md covers this)
- [x] Verify all hooks are functional and documented (.claude/hooks/README.md)
- [x] Clean up `settings.local.json` permissions (reviewed, all valid)
- [x] Archive completed plan files from `~/.claude/plans/` (10 plans archived)

---

## Architectural Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| MCP Language | TypeScript or Shell | TypeScript for complex logic, shell wrapper for CLI tools |
| DevSpace MCP | Shell wrapper | Wraps devspace/kubectl CLI, simpler than full MCP SDK |
| Memory Storage | Git + MCP hybrid | Git for explicit, MCP for semantic search |
| Template Distribution | Symlink + local overrides | Centralized updates, per-service customization |
| Progress Tracking | GitHub Issues | Code-level integration, replaces Notion |
| Team Model | Solo start, design for distribution | Federated memory enables knowledge sharing |

---

## Success Metrics

| Metric | Before | Target |
|--------|--------|--------|
| Bootstrap new microservice | ~30 min | <2 min |
| Context re-explanation per session | ~40% | <10% |
| First-time code quality (ruff/mypy pass) | ~70% | >95% |
| Cross-service change coordination | Manual | Automated |
| Token usage per feature | Baseline | -30% |

---

## Skills Not Yet Implemented

All planned skills from Phases 1-8 have been implemented.

---

## Quick Reference

**Start new service**: `/init-microservice`

**Load context at session start**: `/domain-context`

**Capture learnings**: `/remember "key insight about X"`

**Search context**: `/recall "keyword"`

**Review code**: `/review-quick` | `/review-standard` | `/review-thorough`

**Parallel development**: `/worktree-create feature-x` → `/worktree-task feature-x "implement Y"`

**DevSpace cluster**: `/devspace-status` | `/devspace-logs backend` | `/devspace-restart backend`

**Database migrations**: `/alembic-upgrade` | `/alembic-revision "add user table"` | `/alembic-history`

**End session**: `/session-done`
