# Skills & Agents Reference

Complete reference for all skills and specialized agents in the meta-work workspace.

---

## Skills (38 total)

### Core Context

| Skill | Purpose | Docs |
|-------|---------|------|
| `/domain-context` | Load all service context into conversation | [domain-context.md](.claude/commands/domain-context.md) |
| `/recall <query>` | Search memory files for specific information | [recall.md](.claude/commands/recall.md) |
| `/remember [category] [content]` | Capture learnings to memory files | [remember.md](.claude/commands/remember.md) |

### Database (MCP-powered)

| Skill | Purpose | Docs |
|-------|---------|------|
| `/db-schema` | Load live database schema via postgres-mcp | [db-schema.md](.claude/commands/db-schema.md) |
| `/db-migrations` | Show Alembic migration status and history | [db-migrations.md](.claude/commands/db-migrations.md) |

### DevSpace & Kubernetes (MCP-powered)

| Skill | Purpose | Docs |
|-------|---------|------|
| `/devspace-status` | Cluster health: pods, services, deployments | [devspace-status.md](.claude/commands/devspace-status.md) |
| `/devspace-logs` | Tail service logs | [devspace-logs.md](.claude/commands/devspace-logs.md) |
| `/devspace-restart` | Restart a service pod | [devspace-restart.md](.claude/commands/devspace-restart.md) |
| `/devspace-redeploy` | Rebuild and redeploy service | [devspace-redeploy.md](.claude/commands/devspace-redeploy.md) |
| `/cluster-rebuild` | Full k3d cluster rebuild | [cluster-rebuild.md](.claude/commands/cluster-rebuild.md) |
| `/devspace-exec` | Safe container diagnostics | [devspace-exec.md](.claude/commands/devspace-exec.md) |

### Alembic Migrations (MCP-powered)

| Skill | Purpose | Docs |
|-------|---------|------|
| `/alembic-upgrade` | Run pending database migrations | [alembic-upgrade.md](.claude/commands/alembic-upgrade.md) |
| `/alembic-revision` | Generate new migration file | [alembic-revision.md](.claude/commands/alembic-revision.md) |
| `/alembic-history` | Show migration history | [alembic-history.md](.claude/commands/alembic-history.md) |

### FastAPI / OpenAPI (MCP-powered)

| Skill | Purpose | Docs |
|-------|---------|------|
| `/fastapi-health` | Check FastAPI service health | [fastapi-health.md](.claude/commands/fastapi-health.md) |

**OpenAPI MCP**: Also provides 19 auto-generated tools from FastAPI's OpenAPI spec (all API endpoints callable directly).

### Service Dependencies

| Skill | Purpose | Docs |
|-------|---------|------|
| `/dependency-graph` | Analyze full service dependency graph | [dependency-graph.md](.claude/commands/dependency-graph.md) |
| `/dependencies-upstream` | Show services that a given service depends on | [dependencies-upstream.md](.claude/commands/dependencies-upstream.md) |
| `/dependencies-downstream` | Show services that depend on a given service | [dependencies-downstream.md](.claude/commands/dependencies-downstream.md) |
| `/api-contract-check` | Check API contract compatibility between services | [api-contract-check.md](.claude/commands/api-contract-check.md) |
| `/change-impact` | Analyze impact of changes to a service | [change-impact.md](.claude/commands/change-impact.md) |

### Cross-Repo Coordination

| Skill | Purpose | Docs |
|-------|---------|------|
| `/sync-templates` | Update .claude configs across service repos from meta-work | [sync-templates.md](.claude/commands/sync-templates.md) |
| `/cross-repo-change` | Coordinate breaking API changes across repos with linked PRs | [cross-repo-change.md](.claude/commands/cross-repo-change.md) |

### Code Review

| Skill | Purpose | Docs |
|-------|---------|------|
| `/review-quick` | Quick review for small PRs (<5 files, <200 lines) | [review-quick.md](.claude/commands/review-quick.md) |
| `/review-standard` | Standard review (5-20 files), selective agent delegation | [review-standard.md](.claude/commands/review-standard.md) |
| `/review-thorough` | Comprehensive cross-repo review | [review-thorough.md](.claude/commands/review-thorough.md) |

### Workflow

| Skill | Purpose | Docs |
|-------|---------|------|
| `/worktree-create` | Create worktree for parallel development | [worktree-create.md](.claude/commands/worktree-create.md) |
| `/worktree-list` | List active worktrees | [worktree-list.md](.claude/commands/worktree-list.md) |
| `/worktree-remove` | Remove a worktree | [worktree-remove.md](.claude/commands/worktree-remove.md) |
| `/worktree-status` | Check worktree status | [worktree-status.md](.claude/commands/worktree-status.md) |
| `/worktree-task` | Run task in specific worktree | [worktree-task.md](.claude/commands/worktree-task.md) |
| `/feature-parallel` | Execute feature plan with parallel agents | [feature-parallel.md](.claude/commands/feature-parallel.md) |
| `/feature-status` | Check status of parallel feature work | [feature-status.md](.claude/commands/feature-status.md) |

### Utility

| Skill | Purpose | Docs |
|-------|---------|------|
| `/init-microservice` | Bootstrap new service from template | [init-microservice.md](.claude/commands/init-microservice.md) |
| `/feature-merge` | Merge completed parallel work | [feature-merge.md](.claude/commands/feature-merge.md) |
| `/plan-sync` | Sync ROADMAP.md phases/tasks to GitHub Issues | [plan-sync.md](.claude/commands/plan-sync.md) |
| `/simplify` | Reduce code complexity post-implementation | [simplify.md](.claude/commands/simplify.md) |
| `/verify` | End-to-end application verification | [verify.md](.claude/commands/verify.md) |
| `/session-done` | Wrap up work session with handoff generation | [session-done.md](.claude/commands/session-done.md) |

---

## Agents (10 total)

Specialized review agents for code quality and architecture analysis.

### Code Quality

| Agent | Focus | Docs |
|-------|-------|------|
| **code-reviewer** | SOLID principles, DRY violations, naming, complexity | [code-reviewer.md](.claude/agents/code-reviewer.md) |
| **code-simplifier** | Reduce complexity after implementation | [code-simplifier.md](.claude/agents/code-simplifier.md) |
| **test-reviewer** | Test coverage, quality, AAA pattern | [test-reviewer.md](.claude/agents/test-reviewer.md) |

### Testing

| Agent | Focus | Docs |
|-------|-------|------|
| **test-generator** | Generate tests for coverage gaps | [test-generator.md](.claude/agents/test-generator.md) |
| **integration-tester** | E2E testing and verification | [integration-tester.md](.claude/agents/integration-tester.md) |

### Architecture

| Agent | Focus | Docs |
|-------|-------|------|
| **architecture-reviewer** | Design patterns, coupling, cohesion | [architecture-reviewer.md](.claude/agents/architecture-reviewer.md) |
| **api-contract-validator** | API contract validation and sync | [api-contract-validator.md](.claude/agents/api-contract-validator.md) |
| **performance-reviewer** | N+1 queries, algorithms, caching | [performance-reviewer.md](.claude/agents/performance-reviewer.md) |

### Deployment

| Agent | Focus | Docs |
|-------|-------|------|
| **deployment-reviewer** | DevOps, Kubernetes, CI/CD | [deployment-reviewer.md](.claude/agents/deployment-reviewer.md) |
| **verify-app** | End-to-end application verification | [verify-app.md](.claude/agents/verify-app.md) |

---

## Usage Patterns

### Starting a Work Session

```bash
# Load all domain context
/domain-context

# Search for specific info
/recall "pytest fixtures"
/recall "database migration"
```

### Code Review Workflow

```bash
# Small PR (<5 files)
/review-quick

# Medium PR (5-20 files)
/review-standard

# Large or cross-repo changes
/review-thorough
```

### Parallel Development

```bash
# Create isolated worktree
/worktree-create feature-auth

# Check all worktree status
/worktree-status

# Merge completed work
/feature-merge
```

### Session Management

```bash
# End session with handoff document
/session-done
```

---

## MCP Servers (4 total)

MCP tools are accessible via the VSCode MCP panel.

| Server | Tools | Description |
|--------|-------|-------------|
| **github** | 20+ | GitHub API (issues, PRs, repos) |
| **postgres** | 5 | Database schema introspection |
| **devspace** | 12 | Kubernetes cluster operations |
| **openapi** | 19 | Auto-generated from FastAPI spec |

---

## CI Runner CLI

CLI tool for test/lint/type-check operations. Pre-approved in settings.local.json.

```bash
./mcp-servers/ci-runner-mcp/ci-runner.sh <tool> <service_path> [options]
```

| Tool | Description | Parallel-Safe |
|------|-------------|---------------|
| `run_tests` | pytest (Python) / Vitest (TypeScript) | Yes |
| `run_lint` | ruff (Python) / Biome (TypeScript) | Yes |
| `run_typecheck` | mypy (Python) / tsc (TypeScript) | Python: **No** |
| `ci_status` | Quick summary from cache | Yes |
| `coverage_report` | Coverage gap analysis | Yes |

**Supports**: fastapi-template (Python) and react-template (TypeScript)

**Parallel warning**: Python mypy is NOT parallel-safe. Run serially or after parallel work completes.

---

## Dependency Graph CLI

CLI tool for analyzing service dependencies and impact analysis.

```bash
./mcp-servers/dependency-graph-mcp/dependency-graph.sh <tool> [service] [options]
```

| Tool | Description | Arguments |
|------|-------------|-----------|
| `analyze_dependencies` | Build/refresh dependency graph | `--force`, `--json` |
| `get_upstream` | Services this depends on | `<service>` |
| `get_downstream` | Services that depend on this | `<service>` |
| `check_api_contract` | Compare API contracts | `<provider> <consumer>` |
| `find_affected` | Impact analysis | `<service>` |
| `validate_change` | Safety validation | `<service> <change>` |

**Supports**: fastapi-template (Python), react-template (TypeScript), postgres

---

## See Also

- [CLAUDE.md](CLAUDE.md) - Core configuration and coding standards
- [ROADMAP.md](ROADMAP.md) - Project roadmap and phases
- [.claude-memory/README.md](.claude-memory/README.md) - Memory system guide
