# Getting Started

Get up and running with agentic-first development in 15 minutes.

## Prerequisites

Before starting, ensure you have:

- [ ] [Claude Code CLI](https://claude.ai/claude-code) installed
- [ ] VSCode with Claude Code extension
- [ ] Docker Desktop (for DevSpace + k3d)
- [ ] Git configured

**System requirements:**
- Python 3.11+ (via `uv`)
- Node.js 22+ (via `nvm`)
- 8GB+ RAM (for k3d cluster)

---

## Quick Setup (5 minutes)

### 1. Clone the Repository

```bash
git clone --recurse-submodules https://github.com/your-org/meta-work.git
cd meta-work
```

### 2. Run the Installation Script

```bash
./scripts/install.sh
```

This script:
- Installs required tools (uv, nvm, k3d, devspace, jq)
- Configures VSCode settings
- Sets up git hooks
- Initializes the k3d cluster

### 3. Start the Development Environment

```bash
devspace dev
```

First run takes ~5 minutes to pull images. Subsequent runs are fast.

### 4. Verify Installation

In Claude Code, run:

```
/devspace-status
```

You should see all pods running: backend, frontend, postgres.

---

## First Session (10 minutes)

### 1. Open in VSCode

```bash
code .
```

### 2. Configure MCP Servers

Open the Command Palette (`Cmd+Shift+P`) and run:
- "MCP: Show Panel"
- Click "github" server → enter your GitHub Personal Access Token
- Other servers auto-configure

See [MCP-SETUP.md](MCP-SETUP.md) for detailed configuration.

### 3. Load Context

Start a Claude Code session and run:

```
/domain-context
```

This loads all domain knowledge into the conversation.

### 4. Try Your First Skill

```
/devspace-status
```

You should see your cluster status: pods, services, deployments.

### 5. Explore Available Skills

The system includes 39 skills across these categories:

| Category | Skills |
|----------|--------|
| **Project Setup** | `/init-microservice`, `/domain-context` |
| **Memory** | `/remember`, `/recall`, `/memory-summary` |
| **Reviews** | `/review-quick`, `/review-standard`, `/review-thorough` |
| **Parallel Work** | `/feature-parallel`, `/feature-merge`, `/feature-status` |
| **Worktrees** | `/worktree-create`, `/worktree-list`, `/worktree-status`, `/worktree-task`, `/worktree-remove` |
| **DevSpace** | `/devspace-status`, `/devspace-logs`, `/devspace-restart`, `/devspace-redeploy`, `/cluster-rebuild`, `/devspace-exec` |
| **Database** | `/db-schema`, `/db-migrations`, `/alembic-upgrade`, `/alembic-revision`, `/alembic-history` |
| **Dependencies** | `/dependency-graph`, `/dependencies-upstream`, `/dependencies-downstream`, `/api-contract-check`, `/change-impact` |
| **Cross-Repo** | `/sync-templates`, `/cross-repo-change` |
| **Session** | `/session-done`, `/simplify`, `/verify`, `/fastapi-health` |

---

## Daily Workflow

### Starting a Session

```bash
# 1. Start the cluster (if not running)
devspace dev

# 2. Open VSCode
code .

# 3. Load context in Claude Code
/domain-context
```

### During Development

```bash
# Search memory for specific info
/recall "database migration"

# Check cluster status
/devspace-status

# Tail service logs
/devspace-logs backend

# Run database migrations
/alembic-upgrade
```

### After Making Changes

```bash
# Capture learnings
/remember "Key insight about X"

# Review your changes
/review-quick

# End session with handoff
/session-done
```

---

## Creating a New Microservice

```bash
# Bootstrap from template
/init-microservice my-new-service

# Service is created with:
# - FastAPI backend structure
# - .claude/domain/ memory files
# - Pre-configured CI/CD
# - DevSpace integration
```

---

## Next Steps

1. **[MCP-SETUP.md](MCP-SETUP.md)** - Configure all MCP servers
2. **[MEMORY-GUIDE.md](MEMORY-GUIDE.md)** - Understand the adaptive memory system
3. **[AGENTIC-WORKFLOW.md](AGENTIC-WORKFLOW.md)** - Best practices for agentic development
4. **[ROADMAP.md](ROADMAP.md)** - Full system overview and architecture

---

## Troubleshooting

### Cluster Not Starting

```bash
# Check cluster status via DevSpace
devspace status

# If cluster doesn't exist, create it
devspace run create-cluster

# For full rebuild (destroys data)
/cluster-rebuild
```

### MCP Server Not Connecting

1. Check the MCP panel in VSCode
2. Verify server is listed and connected
3. Check logs: View → Output → "Claude Code MCP"

### Permission Denied

```bash
# Make scripts executable
chmod +x scripts/*.sh
chmod +x mcp-servers/*/*.sh
chmod +x .claude/hooks/*.sh
```

### Database Issues

```bash
# Check postgres pod via DevSpace
devspace status

# Check Alembic status
/alembic-history

# Run pending migrations
/alembic-upgrade
```

### Service Not Responding

```bash
# Check service logs
/devspace-logs backend

# Restart service
/devspace-restart backend

# Full redeploy (rebuilds image)
/devspace-redeploy backend
```

---

## Support

- **Issues**: https://github.com/your-org/meta-work/issues
- **Documentation**: See `docs/` directory
- **Claude Code Help**: `/help` in any session

---

*Welcome to agentic-first development. Context that persists, skills that scale.*
