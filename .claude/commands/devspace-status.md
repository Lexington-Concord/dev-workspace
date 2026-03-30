---
description: Check DevSpace cluster health and status
---

# DevSpace Status

Get a comprehensive overview of your DevSpace cluster health, including pod states, services, and deployments.

## Prerequisites

- DevSpace running (`devspace dev`)
- k3d cluster active

## Usage

```bash
/devspace-status               # Show full cluster status
```

## What It Does

1. Queries the DevSpace cluster for current state
2. Lists all pods with their status (Running, Pending, Error, etc.)
3. Shows active services and their endpoints
4. Displays deployment status and replica counts

## MCP Tools Used

| Tool | Purpose |
|------|---------|
| `devspace_status` | Retrieves cluster health overview |

## Output Includes

- **Pods**: Name, status, restarts, age
- **Services**: Name, type, cluster IP, ports
- **Deployments**: Name, ready replicas, available replicas

## Error Handling

### Cluster Not Running

**Troubleshooting:** Start the cluster with `devspace dev` or check if k3d is running with `k3d cluster list`

### Connection Refused

**Troubleshooting:** Ensure kubectl context is set correctly: `kubectl config use-context k3d-${CLUSTER_NAME}`
