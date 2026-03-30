---
description: Rebuild and redeploy a DevSpace service
---

# DevSpace Redeploy

Rebuild the container image and redeploy a service to your DevSpace cluster.

## Prerequisites

- DevSpace running (`devspace dev`)
- Docker available for image builds

## Usage

```bash
/devspace-redeploy backend     # Rebuild and redeploy backend
/devspace-redeploy frontend    # Rebuild and redeploy frontend
/devspace-redeploy all         # Rebuild and redeploy all services
```

## Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| service | Yes | Service name: backend, frontend, postgres, postgres-mcp, or "all" |

## What It Does

1. Rebuilds the container image for the specified service
2. Pushes the new image to the in-cluster local registry
3. Updates the deployment with the new image
4. Reports deployment status

## MCP Tools Used

| Tool | Purpose |
|------|---------|
| `devspace_redeploy` | Rebuilds and redeploys the specified service |

## When to Use

- Code changes need to be deployed
- Dependencies have been updated
- Dockerfile has been modified
- Configuration embedded in image has changed

## Redeploy vs Restart

| Scenario | Use |
|----------|-----|
| Code changes | `/devspace-redeploy` |
| New dependencies | `/devspace-redeploy` |
| Clear cache/state | `/devspace-restart` |
| Recover from crash | `/devspace-restart` |

## Error Handling

### Build Failed

**Troubleshooting:** Check the build output for errors. Common issues: syntax errors in code, missing dependencies.

### Rollout Timeout

**Troubleshooting:** The new pod may be failing to start. Check logs with `/devspace-logs <service>`.
