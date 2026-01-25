# MCP Server Setup

This guide covers configuring all Model Context Protocol (MCP) servers for the agentic development environment.

## Overview

The system includes 5 MCP servers providing live context to Claude Code:

| Server | Purpose | Tools |
|--------|---------|-------|
| **github** | GitHub integration | Issues, PRs, repository operations |
| **postgres** | Live database schema | Schema introspection, SQL execution |
| **devspace** | Kubernetes cluster | Pod status, logs, deployments, migrations |
| **openapi** | API documentation | All FastAPI endpoints as callable tools |
| **memory** | Semantic search | FTS5 search, federation |

---

## Configuration File

MCP servers are configured in `.vscode/mcp.json`:

```json
{
  "inputs": [
    {
      "type": "promptString",
      "id": "github_token",
      "description": "GitHub Personal Access Token",
      "password": true
    }
  ],
  "servers": {
    "github": { ... },
    "postgres": { ... },
    "devspace": { ... },
    "openapi": { ... },
    "memory": { ... }
  }
}
```

---

## Server Configuration

### 1. GitHub MCP

**Purpose**: GitHub API integration for issues, PRs, and repository management.

**Setup**:
1. Create a GitHub Personal Access Token at https://github.com/settings/tokens
2. Required scopes: `repo`, `read:org`, `read:project`
3. When first connecting, VSCode prompts for the token

**Configuration**:
```json
"github": {
  "command": "docker",
  "args": [
    "run", "-i", "--rm",
    "-e", "GITHUB_PERSONAL_ACCESS_TOKEN",
    "ghcr.io/github/github-mcp-server"
  ],
  "env": {
    "GITHUB_PERSONAL_ACCESS_TOKEN": "${input:github_token}"
  }
}
```

**Related Skills**:
- `/plan-sync` - Sync ROADMAP.md to GitHub Issues

---

### 2. Postgres MCP

**Purpose**: Live database schema introspection and SQL execution.

**Setup**:
1. Ensure DevSpace is running: `devspace dev`
2. The postgres-mcp container runs inside the cluster
3. Auto-connects via DevSpace enter command

**Configuration**:
```json
"postgres": {
  "command": "devspace",
  "args": [
    "enter",
    "--namespace", "warren-enterprises-ltd",
    "--label-selector", "app.kubernetes.io/component=postgres-mcp",
    "--container", "mcp",
    "--",
    "sh", "-c",
    "export DATABASE_URI=\"postgresql://$POSTGRES_USER:$POSTGRES_PASSWORD@postgres.warren-enterprises-ltd.svc.cluster.local:5432/$POSTGRES_DB\" && exec postgres-mcp --access-mode unrestricted"
  ]
}
```

**Related Skills**:
- `/db-schema` - Load live database schema
- `/db-migrations` - Show Alembic migration status

**Available Tools**:
- `list_schemas()` - Enumerate all schemas
- `list_objects(schema)` - Tables, views, sequences
- `get_object_details(object)` - Columns, constraints, indexes
- `execute_sql(query)` - Run SQL queries

---

### 3. DevSpace MCP

**Purpose**: Kubernetes cluster management and Alembic migrations.

**Setup**:
1. Ensure DevSpace is running: `devspace dev`
2. Server runs locally, connects to cluster via kubectl

**Configuration**:
```json
"devspace": {
  "command": "bash",
  "args": ["${workspaceFolder}/mcp-servers/devspace-mcp/server.sh"],
  "env": {
    "NAMESPACE": "warren-enterprises-ltd",
    "CLUSTER_NAME": "meta-workspace"
  }
}
```

**Related Skills**:
| Skill | Tool |
|-------|------|
| `/devspace-status` | `devspace_status` |
| `/devspace-logs` | `devspace_logs` |
| `/devspace-restart` | `devspace_restart` |
| `/devspace-redeploy` | `devspace_redeploy` |
| `/cluster-rebuild` | `cluster_rebuild` |
| `/alembic-upgrade` | `alembic_upgrade` |
| `/alembic-revision` | `alembic_revision` |
| `/alembic-history` | `alembic_history` |
| `/devspace-exec` | `container_exec` |

**Available Tools**:
- `devspace_status()` - Cluster overview: pods, deployments, services
- `devspace_logs(service, lines)` - Tail service logs
- `devspace_restart(service)` - Rolling restart
- `devspace_redeploy(service)` - Rebuild and redeploy
- `cluster_rebuild(confirm)` - Full k3d cluster rebuild
- `alembic_upgrade()` - Run pending migrations
- `alembic_revision(message)` - Generate new migration
- `alembic_history()` - Show migration history
- `alembic_current()` - Show current revision
- `container_exec(service, cmd)` - Safe diagnostic commands

---

### 4. OpenAPI MCP

**Purpose**: Auto-generated tools from FastAPI OpenAPI specification.

**Setup**:
1. Ensure DevSpace is running: `devspace dev`
2. The openapi-mcp container runs inside the cluster
3. Reads OpenAPI spec from backend service

**Configuration**:
```json
"openapi": {
  "command": "bash",
  "args": [
    "-c",
    "devspace enter --silent --namespace warren-enterprises-ltd --label-selector app.kubernetes.io/component=openapi-mcp --container mcp -- awslabs.openapi-mcp-server --log-level ERROR 2>/dev/null"
  ]
}
```

**Related Skills**:
- `/fastapi-health` - Check FastAPI service health

**Available Tools** (19 auto-generated from OpenAPI):
- `health_health_get()` - Health check endpoint
- `list_orgs_organizations_get()` - List organizations
- `create_user_endpoint_users_post()` - Create user
- ... (all API endpoints as callable tools)

---

### 5. Memory MCP

**Purpose**: Semantic search over persistent knowledge with optional federation.

**Setup**:
1. Server runs locally, no cluster dependency
2. Reads from `.claude/domain/` markdown files
3. SQLite + FTS5 for fast full-text search

**Configuration**:
```json
"memory": {
  "command": "bash",
  "args": ["${workspaceFolder}/mcp-servers/memory-mcp/server.sh"],
  "env": {
    "MEMORY_DIR": "${workspaceFolder}/.claude/domain",
    "CACHE_DIR": "${workspaceFolder}/mcp-servers/memory-mcp/.cache"
  }
}
```

**Related Skills**:
- `/recall` - Search memory (uses FTS5)
- `/remember` - Store memory entry
- `/memory-summary` - Statistics and health

**Available Tools**:
- `remember(category, key, value)` - Store memory entry
- `recall(query)` - FTS5 search with BM25 ranking
- `forget(category, key)` - Remove from index
- `memory_summary()` - Statistics and health check
- `memory_sync()` - Sync markdown to SQLite
- `federation_query(query)` - Search federated peers
- `federation_status()` - Show federation config

See [MEMORY-GUIDE.md](MEMORY-GUIDE.md) for federation setup.

---

## Verifying MCP Servers

### VSCode MCP Panel

1. Open Command Palette (`Cmd+Shift+P`)
2. Run "MCP: Show Panel"
3. Each server should show:
   - Green status indicator
   - Tool count (e.g., "12 tools")

### Check Individual Servers

```bash
# Test devspace MCP
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' | \
  ./mcp-servers/devspace-mcp/server.sh

# Test memory MCP
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' | \
  MEMORY_DIR=.claude/domain \
  CACHE_DIR=./mcp-servers/memory-mcp/.cache \
  ./mcp-servers/memory-mcp/server.sh
```

---

## Troubleshooting

### Server Not Connecting

1. **Check server appears in MCP panel**: Command Palette → "MCP: Show Panel"
2. **Check logs**: View → Output → select "Claude Code MCP"
3. **Restart server**: Click refresh icon in MCP panel

### GitHub Token Issues

1. Verify token has required scopes: `repo`, `read:org`, `read:project`
2. Re-enter token: MCP Panel → click github → enter new token

### DevSpace/Postgres/OpenAPI Not Working

1. Ensure cluster is running: `devspace dev`
2. Check pods are healthy: `/devspace-status`
3. Wait for pods to be Running (may take ~1 minute after startup)

### Memory Server Issues

```bash
# Manually sync markdown to SQLite
DB_PATH="./mcp-servers/memory-mcp/.cache/memory.db" \
MEMORY_DIR=".claude/domain" \
./mcp-servers/memory-mcp/handlers/memory_sync.sh '{}'
```

### Permission Denied

```bash
chmod +x mcp-servers/*/*.sh
chmod +x mcp-servers/*/handlers/*.sh
chmod +x mcp-servers/*/lib/*.sh
```

---

## Adding Custom MCP Servers

To add a new MCP server:

1. Create server directory under `mcp-servers/`
2. Implement JSON-RPC stdio server (see existing servers for patterns)
3. Add configuration to `.vscode/mcp.json`
4. Create corresponding skills in `.claude/commands/`

---

## Architecture

```
Claude Code (VSCode)
    │
    ├──▶ GitHub MCP ──▶ github.com API
    │
    ├──▶ Postgres MCP ──▶ k3d cluster ──▶ PostgreSQL
    │
    ├──▶ DevSpace MCP ──▶ devspace/kubectl CLI ──▶ k3d cluster
    │
    ├──▶ OpenAPI MCP ──▶ k3d cluster ──▶ FastAPI /openapi.json
    │
    └──▶ Memory MCP ──▶ SQLite FTS5 ◀── .claude/domain/*.md
```

---

## Related Documentation

- [GETTING-STARTED.md](GETTING-STARTED.md) - Quick setup guide
- [MEMORY-GUIDE.md](MEMORY-GUIDE.md) - Memory system and federation
- [mcp-servers/devspace-mcp/README.md](mcp-servers/devspace-mcp/README.md) - DevSpace MCP details
- [mcp-servers/memory-mcp/README.md](mcp-servers/memory-mcp/README.md) - Memory MCP details
