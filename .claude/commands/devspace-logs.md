---
description: Tail logs from DevSpace services
---

# DevSpace Logs

Stream or retrieve logs from services running in your DevSpace cluster.

## Prerequisites

- DevSpace running (`devspace dev`)
- Target service deployed and running

## Usage

```bash
/devspace-logs backend         # Tail backend service logs (last 100 lines)
/devspace-logs frontend        # Tail frontend service logs
/devspace-logs postgres        # Tail postgres logs
/devspace-logs backend --lines 200    # Show last 200 lines
```

## Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| service | Yes | Service name: backend, frontend, postgres, postgres-mcp |
| --lines N | No | Number of log lines to retrieve (default: 100, max: 500) |

## What It Does

1. Identifies the pod for the specified service
2. Retrieves log output from the container
3. Returns the requested number of lines (most recent)

## MCP Tools Used

| Tool | Purpose |
|------|---------|
| `devspace_logs` | Retrieves container logs from specified service |

## Common Services

- `backend` - FastAPI application server
- `frontend` - React/Vite application
- `postgres` - PostgreSQL database
- `postgres-mcp` - PostgreSQL MCP server

## Error Handling

### Pod Not Found

**Troubleshooting:** Check if the service is deployed with `/devspace-status`. The pod may not exist or may have a different name.

### Container Not Ready

**Troubleshooting:** Wait for the container to start. Check status with `/devspace-status` and look for pending or initializing pods.
