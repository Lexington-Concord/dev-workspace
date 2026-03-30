---
description: Full k3d cluster rebuild (destroys all data)
---

# Cluster Rebuild

Completely destroy and recreate the k3d DevSpace cluster. This is a destructive operation.

## Prerequisites

- k3d installed
- Docker running

## Usage

```bash
/cluster-rebuild               # Rebuild cluster (requires confirmation)
```

## What It Does

1. **Requires confirmation** - You must confirm before proceeding
2. Deletes the existing k3d cluster
3. Creates a new k3d cluster
4. Starts devspace dev to redeploy all services

## MCP Tools Used

| Tool | Purpose |
|------|---------|
| `cluster_rebuild` | Destroys and recreates the k3d cluster |

## Data Loss Warning

**This operation will permanently delete:**
- All pods and their data
- All persistent volumes (database data)
- All secrets and configmaps
- All deployed services
- DevSpace sync state

**You will need to:**
- Re-run database migrations (`/alembic-upgrade`)
- Recreate any test data
- Wait for all services to redeploy

## When to Use

- Cluster is in an unrecoverable state
- Need a completely fresh environment
- Kubernetes resources are corrupted
- Major configuration changes to cluster

## When NOT to Use

- Single service issues (use `/devspace-restart` or `/devspace-redeploy`)
- Want to preserve database data
- Just need to redeploy code

## Error Handling

### Cluster Delete Failed

**Troubleshooting:** Try `k3d cluster delete ${CLUSTER_NAME}` directly, then retry.

### Cluster Create Failed

**Troubleshooting:** Check Docker is running and has sufficient resources. Check for port conflicts.
