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
│ Layer 2: Live Context (MCP Servers)             [PLANNED]│
│ - Database schema provider                              │
│ - API documentation provider                            │
│ - Dev environment monitor                               │
│ - Dependency graph mapper                               │
│ - CI/test runner integration                            │
│ - GitHub integration                                    │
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

### Skills (21 total)

| Skill | Purpose | Status |
|-------|---------|--------|
| `/init-microservice` | Bootstrap new service from template | ✅ |
| `/domain-context` | Load all service context | ✅ |
| `/remember` | Capture learnings to memory files | ✅ |
| `/recall` | Search memory files for context | ✅ |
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

### Phase 4: DevSpace MCP ← NEXT

Provide Claude with direct access to the local Kubernetes development environment.

**Why High Priority**: Foundation for all service-level operations. Claude can check pod status, tail logs, and manage the dev environment.

```typescript
// Resources
/devspace/status              // All pods, deployments, services
/devspace/services            // Running services with health
/devspace/logs/{service}      // Recent logs per service

// Tools
devspace_status()             // Get full cluster status
devspace_logs(service, lines) // Tail service logs
devspace_run(command)         // Execute devspace commands
kubectl_get(resource, ns)     // Direct k8s resource access
port_forward_status()         // List active port-forwards
```

**Deliverables**:
- [ ] DevSpace/kubectl integration via MCP
- [ ] Pod and service status queries
- [ ] Log tailing across services
- [ ] Port-forward management
- [ ] DevSpace command execution

### Phase 5: FastAPI Service Monitor MCP

Monitor running services, extract OpenAPI specs, tail logs.

```typescript
// Resources
/services/list                    // All running services with health
/services/{name}/openapi          // Current OpenAPI spec
/services/{name}/logs             // Recent logs

// Tools
check_service_health(service_name)
get_api_endpoints(service_name)
tail_logs(service_name, lines, level)
```

**Deliverables**:
- [ ] Process discovery (FastAPI/uvicorn)
- [ ] OpenAPI spec extraction
- [ ] Log tailing with level filtering
- [ ] Health check integration

### Phase 6: Local CI Runner MCP

Fast test/lint feedback without manual commands.

```typescript
// Resources
/ci/status        // Current test/lint status
/ci/last-run      // Last test run results
/ci/coverage      // Coverage reports

// Tools
run_tests(service_path, test_path?)
run_ruff(service_path)
run_mypy(service_path)
watch_tests(service_path)     // Continuous testing
```

**Deliverables**:
- [ ] Pytest execution with JSON output
- [ ] Ruff integration (parallel-safe)
- [ ] Mypy integration (sequential only)
- [ ] Watch mode with debouncing
- [ ] Coverage report parsing

### Phase 7: Service Dependency Graph MCP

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
- [ ] Python import analysis
- [ ] HTTP client call detection
- [ ] API contract comparison
- [ ] Impact analysis tooling

### Phase 8: Cross-Repo Tooling

Skills for coordinating changes across multiple microservices.

**Deliverables**:
- [ ] `/sync-templates` - Update .claude configs across repos
- [ ] `/cross-repo-change` - Coordinate API contract changes with linked PRs

### Phase 9: Federated Memory MCP

Enable MCP servers to share learned knowledge across systems.

```typescript
// Resources
/memory/domain/{topic}    // Domain knowledge by topic
/memory/mistakes          // Common errors and solutions
/memory/patterns          // Service-specific patterns

// Tools
remember(category, key, value)
recall(query)             // Semantic search
forget(key)
memory_summary()
```

**Deliverables**:
- [ ] Local memory server with SQLite
- [ ] Federation protocol (HTTP REST)
- [ ] Privacy controls (opt-in sharing, no PII)
- [ ] Cross-system memory queries

### Phase 10: Distribution Package

Make this system distributable to other developers.

**Deliverables**:
- [ ] `GETTING-STARTED.md` - 15-minute quickstart
- [ ] `MCP-SETUP.md` - How to configure all MCP servers
- [ ] `MEMORY-GUIDE.md` - Using adaptive memory
- [ ] `AGENTIC-WORKFLOW.md` - Best practices
- [ ] Installation script
- [ ] VSCode workspace template

### Phase 11: Secret Management MCP (Stretch)

Integrate with gopass for secure secret management.

```typescript
// Resources
/secrets/list             // Available secret paths
/secrets/{path}           // Secret value (secure display)

// Tools
get_secret(path)
set_secret(path, value)
rotate_secret(path)
```

**Deliverables**:
- [ ] Gopass CLI integration
- [ ] Secure secret display (masked by default)
- [ ] Integration with other MCPs (DB connection strings)

---

## Architectural Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| MCP Language | TypeScript | Industry standard, better MCP SDK |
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

| Skill | Purpose | Phase |
|-------|---------|-------|
| `/sync-templates` | Update .claude configs across repos | Phase 7 |
| `/cross-repo-change` | Coordinate changes across services | Phase 7 |

---

## Quick Reference

**Start new service**: `/init-microservice`

**Load context at session start**: `/domain-context`

**Capture learnings**: `/remember "key insight about X"`

**Search context**: `/recall "keyword"`

**Review code**: `/review-quick` | `/review-standard` | `/review-thorough`

**Parallel development**: `/worktree-create feature-x` → `/worktree-task feature-x "implement Y"`

**End session**: `/session-done`
