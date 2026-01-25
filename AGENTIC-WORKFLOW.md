# Agentic Workflow Best Practices

This guide covers best practices for maximizing productivity with agentic-first development.

## Core Principles

### 1. Context is Everything

Load context at the start of every session:

```
/domain-context
```

This gives Claude:
- Development commands and patterns
- Domain terminology
- Database schema
- Architecture decisions
- Known gotchas

### 2. Capture Learnings Immediately

When you discover something useful:

```
/remember "Key insight about X"
```

Future sessions benefit from today's discoveries.

### 3. Use Skills, Not Commands

Instead of explaining what to do, use the appropriate skill:

| Instead of | Use |
|------------|-----|
| "Check the cluster status" | `/devspace-status` |
| "Run the database migrations" | `/alembic-upgrade` |
| "Review my code changes" | `/review-quick` |
| "Show me what services depend on this" | `/dependencies-downstream` |

---

## Session Workflow

### Starting a Session

```bash
# 1. Ensure cluster is running
devspace dev

# 2. Open VSCode
code .

# 3. In Claude Code, load context
/domain-context

# 4. Check cluster health
/devspace-status
```

### During Development

**For quick lookups:**
```
/recall "pytest fixtures"
/recall "database migration"
```

**For cluster operations:**
```
/devspace-logs backend
/alembic-upgrade
/fastapi-health
```

**For code changes:**
```
/review-quick          # Small PRs (<5 files)
/review-standard       # Medium PRs (5-20 files)
/review-thorough       # Large/cross-repo changes
```

### Ending a Session

```
/session-done
```

This generates:
- Handoff document with session summary
- Resumption prompt for next session
- Progress tracking

---

## Parallel Development

### When to Use Parallel Agents

Use parallel agents when:
- Multiple independent subtasks exist
- Large feature has distinct parts
- Tests + implementation can run simultaneously
- Cross-repo work needed

### Worktree-Based Parallelism

```bash
# Create isolated worktrees for parallel work
/worktree-create feature-auth
/worktree-create feature-logging

# Run tasks in each worktree
/worktree-task feature-auth "implement JWT authentication"
/worktree-task feature-logging "add structured logging"

# Check status
/worktree-status

# Merge when complete
/feature-merge
```

### Feature-Parallel Workflow

For larger features with multiple phases:

```
/feature-parallel my-feature-plan.md
```

This:
1. Creates worktrees for each phase
2. Spawns agents to work in parallel
3. Tracks progress across all agents

```
# Check progress
/feature-status

# Merge completed work
/feature-merge
```

---

## Code Review Workflow

### Quick Reviews (<5 files, <200 lines)

```
/review-quick
```

Inline review with immediate feedback.

### Standard Reviews (5-20 files)

```
/review-standard
```

Selective agent delegation for thorough analysis.

### Comprehensive Reviews (Cross-repo)

```
/review-thorough
```

Full analysis including:
- Security review
- Architecture patterns
- Performance analysis
- Test coverage

### After Review Feedback

When implementing review feedback:

1. **Read entire review** before starting
2. **Count all items** explicitly
3. **Ask clarifying questions** if needed
4. **Implement ALL items** - never skip
5. **Verify tests pass** after fixes
6. **Run mypy** after all changes

---

## Database Workflow

### Before Schema Changes

```
# Check current migration status
/alembic-history

# Load live schema for reference
/db-schema
```

### Creating Migrations

```
# Generate new migration
/alembic-revision "add user preferences table"

# Review generated migration file
# Then apply
/alembic-upgrade
```

### After Migrations

```bash
# Update memory with new schema
/remember "Added user_preferences table with columns: ..."

# Or update database-schema.md manually
```

---

## Cross-Service Changes

### Check Dependencies First

```
# What services will be affected?
/dependencies-downstream backend

# Full dependency graph
/dependency-graph
```

### Validate API Changes

```
# Check contract compatibility
/api-contract-check backend frontend

# Analyze change impact
/change-impact backend "remove /legacy endpoint"
```

### Coordinate Breaking Changes

```
/cross-repo-change "Update authentication API"
```

This:
1. Creates linked PRs across repos
2. Ensures consumers update first
3. Coordinates review across changes

---

## Debugging Workflow

### Check Service Health

```
/devspace-status
/fastapi-health backend
```

### Tail Logs

```
/devspace-logs backend
/devspace-logs frontend
```

### Restart Services

```
# Rolling restart (keeps state)
/devspace-restart backend

# Full redeploy (rebuilds image)
/devspace-redeploy backend
```

### Container Diagnostics

```
/devspace-exec backend "env"
/devspace-exec backend "ls -la /app"
```

---

## Model Selection

Claude Code uses different models for different tasks:

| Model | Use For |
|-------|---------|
| **Haiku** | Quick searches, simple edits, status checks |
| **Sonnet** | Default - implementation, reviews, planning |
| **Opus** | Complex reasoning (only when Sonnet fails) |

### Cost Optimization

- Use Haiku for exploration tasks
- Let agents handle parallel work
- Avoid spawning when direct tools suffice

---

## Skill Categories Reference

### Project Setup
| Skill | Purpose |
|-------|---------|
| `/init-microservice` | Bootstrap new service from template |
| `/domain-context` | Load all domain memory |

### Memory
| Skill | Purpose |
|-------|---------|
| `/remember` | Capture learnings |
| `/recall` | Search memory (FTS5) |
| `/memory-summary` | Statistics and health |

### Reviews
| Skill | Purpose |
|-------|---------|
| `/review-quick` | Small PRs (<5 files) |
| `/review-standard` | Medium PRs (5-20 files) |
| `/review-thorough` | Comprehensive cross-repo |
| `/simplify` | Reduce code complexity |
| `/verify` | End-to-end verification |

### Parallel Development
| Skill | Purpose |
|-------|---------|
| `/feature-parallel` | Execute multi-agent plans |
| `/feature-merge` | Merge parallel work |
| `/feature-status` | Check agent status |
| `/worktree-create` | Create isolated worktree |
| `/worktree-list` | List active worktrees |
| `/worktree-status` | Check worktree status |
| `/worktree-task` | Run task in worktree |
| `/worktree-remove` | Remove worktree |

### DevSpace Operations
| Skill | Purpose |
|-------|---------|
| `/devspace-status` | Cluster health |
| `/devspace-logs` | Tail service logs |
| `/devspace-restart` | Rolling restart |
| `/devspace-redeploy` | Rebuild and redeploy |
| `/cluster-rebuild` | Full cluster rebuild |
| `/devspace-exec` | Container diagnostics |

### Database
| Skill | Purpose |
|-------|---------|
| `/db-schema` | Load live schema |
| `/db-migrations` | Migration status |
| `/alembic-upgrade` | Run migrations |
| `/alembic-revision` | Generate migration |
| `/alembic-history` | Migration history |
| `/fastapi-health` | Service health check |

### Dependencies
| Skill | Purpose |
|-------|---------|
| `/dependency-graph` | Full service graph |
| `/dependencies-upstream` | Services this depends on |
| `/dependencies-downstream` | Services depending on this |
| `/api-contract-check` | Contract compatibility |
| `/change-impact` | Impact analysis |

### Cross-Repo
| Skill | Purpose |
|-------|---------|
| `/sync-templates` | Update configs across repos |
| `/cross-repo-change` | Coordinate breaking changes |

### Session
| Skill | Purpose |
|-------|---------|
| `/session-done` | End session with handoff |

---

## Anti-Patterns to Avoid

### Don't Repeat Context

**Bad:**
```
"The database uses PostgreSQL with these tables: users, organizations, ..."
```

**Good:**
```
/domain-context
```

### Don't Explain Commands

**Bad:**
```
"Run uv run pytest to execute tests"
```

**Good:**
```
/recall "pytest"  # If you need to check syntax
```

### Don't Skip Reviews

**Bad:**
```
"The code looks fine, let's merge"
```

**Good:**
```
/review-quick  # Let the review process catch issues
```

### Don't Ignore Handoffs

**Bad:**
```
*Close session without documenting*
```

**Good:**
```
/session-done  # Capture progress for next session
```

---

## Related Documentation

- [GETTING-STARTED.md](GETTING-STARTED.md) - Quick setup guide
- [MCP-SETUP.md](MCP-SETUP.md) - MCP server configuration
- [MEMORY-GUIDE.md](MEMORY-GUIDE.md) - Memory system details
- [CLAUDE.md](CLAUDE.md) - Core configuration and coding standards
- [PYTHON-PATTERNS.md](PYTHON-PATTERNS.md) - Python coding patterns
- [WORKSPACE-PATTERNS.md](WORKSPACE-PATTERNS.md) - Multi-service patterns
