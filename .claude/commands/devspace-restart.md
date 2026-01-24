---
description: Restart a DevSpace service pod
---

# DevSpace Restart

Restart a specific service pod in your DevSpace cluster without rebuilding the image.

## Prerequisites

- DevSpace running (`devspace dev`)
- Target service deployed

## Usage

```bash
/devspace-restart backend      # Restart backend pod
/devspace-restart frontend     # Restart frontend pod
/devspace-restart postgres     # Restart postgres pod
/devspace-restart all          # Restart all services
```

## Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| service | Yes | Service name: backend, frontend, postgres, postgres-mcp, or "all" |

## What It Does

1. Initiates a rolling restart for the specified deployment
2. Kubernetes creates new pod while terminating old one
3. Reports restart status

## MCP Tools Used

| Tool | Purpose |
|------|---------|
| `devspace_restart` | Restarts the specified service pod |

## When to Use

- Service is in a bad state but code hasn't changed
- Need to reload configuration without rebuilding
- Clearing service memory/cache
- Recovering from transient errors

## When NOT to Use

- Code changes require rebuild (use `/devspace-redeploy` instead)
- Database needs migration (run migrations first)
- Cluster-wide issues (use `/cluster-rebuild` instead)

## Error Handling

### Pod Stuck Terminating

**Troubleshooting:** Wait 30 seconds or check for finalizers blocking deletion.

### New Pod Keeps Crashing

**Troubleshooting:** Check logs with `/devspace-logs <service>`. The underlying issue may require code changes.
