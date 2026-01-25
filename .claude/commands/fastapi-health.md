# FastAPI Health Check

Check FastAPI service health: pod status, HTTP response, and connectivity.

## Prerequisites

- DevSpace running (`devspace dev`)
- Backend service deployed and running

## Usage

```bash
/fastapi-health              # Check backend service health (default)
/fastapi-health backend      # Explicitly check backend
```

## Arguments

| Argument | Required | Default | Description |
|----------|----------|---------|-------------|
| service | No | backend | Service to check (currently only backend supported) |

## What It Does

1. **Checks pod status** - Name, phase, ready state, restart count
2. **Calls /health endpoint** - Tests HTTP connectivity within the cluster
3. **Reports health status** - healthy, unhealthy, or unreachable

## Output

```
=== FastAPI Health Check ===

Service: backend
Health Status: healthy

--- Pod Status ---
Pod: backend-6754bf749d-c2rhh
Phase: Running
Ready: True
Restarts: 0

--- HTTP Health ---
Endpoint: http://fastapi-template.warren-enterprises-ltd.svc.cluster.local/health
HTTP Status: 200
Response: {"status":"ok"}
```

## MCP Tools Used

| Tool | Purpose |
|------|---------|
| `fastapi_health` | Check FastAPI service health status |

## Health Status Meanings

| Status | Meaning |
|--------|---------|
| healthy | Pod running, HTTP returns 200 with `{"status":"ok"}` |
| unhealthy | Pod may be running, but health check failed |
| unreachable | Cannot connect to service (network issue or pod not ready) |

## Troubleshooting

### Unreachable Status

- Check if DevSpace is running: `/devspace-status`
- Check pod logs: `/devspace-logs backend`
- Restart pod: `/devspace-restart backend`

### Unhealthy Status

- Check database connectivity (health endpoint tests DB)
- Check pod logs for errors: `/devspace-logs backend`
- Verify database is running: `/devspace-status`
