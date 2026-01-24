# DevSpace MCP Server

MCP (Model Context Protocol) server providing Claude with direct access to the local Kubernetes development environment.

## Overview

This server wraps DevSpace and kubectl commands to provide:
- Cluster status and health monitoring
- Service log tailing
- Pod restart and redeploy operations
- Alembic migration management
- Safe container diagnostics

## Architecture

```
Claude Code (VSCode)
    │
    ▼
MCP Protocol (stdio)
    │
    ▼
server.sh (JSON-RPC handler)
    │
    ▼
handlers/*.sh (tool implementations)
    │
    ▼
devspace / kubectl CLI
    │
    ▼
k3d Kubernetes cluster
```

## Tools

### Status & Logs

| Tool | Description |
|------|-------------|
| `devspace_status` | Get cluster overview: pods, deployments, services |
| `devspace_logs` | Tail logs for a service |
| `devspace_sync_status` | Check DevSpace sync and port-forward status |
| `kubectl_get` | Raw kubectl get for any resource type |

### Operations

| Tool | Description |
|------|-------------|
| `devspace_restart` | Restart a service pod (rolling restart) |
| `devspace_redeploy` | Rebuild image and redeploy service |
| `cluster_rebuild` | Full k3d cluster teardown and rebuild |

### Alembic Migrations

| Tool | Description |
|------|-------------|
| `alembic_upgrade` | Run pending database migrations |
| `alembic_revision` | Generate new migration file |
| `alembic_history` | Show migration history |
| `alembic_current` | Show current migration revision |

### Diagnostics

| Tool | Description |
|------|-------------|
| `container_exec` | Execute safe diagnostic commands in a container |

## Security

### Command Allowlist

The `container_exec` tool only allows these commands:
- `ls`, `cat`, `head`, `tail` - file viewing
- `ps`, `env`, `whoami`, `pwd` - process/environment info
- `find`, `grep` - searching
- `df`, `du` - disk usage

Blocked: `rm`, `mv`, `cp`, `curl`, `wget`, `python`, `node`, `sh`, `bash`, `kubectl`, `devspace`

### Service Allowlist

Operations are restricted to known services:
- `backend` - FastAPI application
- `frontend` - React application
- `postgres` - PostgreSQL database
- `postgres-mcp` - Postgres MCP server
- `all` - All services (for restart/redeploy)

### Namespace Isolation

All operations are scoped to the configured namespace (default: `warren-enterprises-ltd`).

## Configuration

The server is configured via environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `NAMESPACE` | `warren-enterprises-ltd` | Kubernetes namespace |
| `CLUSTER_NAME` | `meta-workspace` | k3d cluster name |

## Files

```
mcp-servers/devspace-mcp/
├── server.sh           # Main MCP server (JSON-RPC stdio)
├── lib/
│   ├── json-rpc.sh     # JSON-RPC utilities
│   └── security.sh     # Security validation
├── handlers/
│   ├── devspace_status.sh
│   ├── devspace_logs.sh
│   ├── devspace_sync_status.sh
│   ├── devspace_restart.sh
│   ├── devspace_redeploy.sh
│   ├── cluster_rebuild.sh
│   ├── alembic_upgrade.sh
│   ├── alembic_revision.sh
│   ├── alembic_history.sh
│   ├── alembic_current.sh
│   ├── container_exec.sh
│   └── kubectl_get.sh
└── README.md
```

## Prerequisites

- bash 4.0+
- jq (JSON parsing)
- devspace 6.3+
- kubectl 1.32+
- k3d cluster running

## Testing

### Manual Test

```bash
# Test JSON-RPC initialize
echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' | ./server.sh

# Test tools/list
echo '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' | ./server.sh

# Test devspace_status
echo '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"devspace_status","arguments":{}}}' | ./server.sh
```

### VSCode Integration

1. Reload VSCode window
2. Open MCP panel (Cmd+Shift+P → "MCP: Show Panel")
3. Verify "devspace" server shows with 12 tools
4. Click a tool to test

## Related Skills

| Skill | Tool Used |
|-------|-----------|
| `/devspace-status` | `devspace_status` |
| `/devspace-logs` | `devspace_logs` |
| `/devspace-restart` | `devspace_restart` |
| `/devspace-redeploy` | `devspace_redeploy` |
| `/cluster-rebuild` | `cluster_rebuild` |
| `/alembic-upgrade` | `alembic_upgrade` |
| `/alembic-revision` | `alembic_revision` |
| `/alembic-history` | `alembic_history` |
| `/devspace-exec` | `container_exec` |

## Troubleshooting

### Server Not Connecting

1. Check script is executable: `chmod +x server.sh handlers/*.sh`
2. Check jq is installed: `which jq`
3. Check kubectl context: `kubectl config current-context`

### Tool Returns Error

1. Check cluster is running: `kubectl get pods`
2. Check namespace exists: `kubectl get ns warren-enterprises-ltd`
3. Check devspace dev is active for sync/logs

### Permission Denied

The server runs with your user permissions. Ensure you have:
- kubectl configured for k3d cluster
- devspace installed and in PATH
