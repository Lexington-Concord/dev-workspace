# DevSpace Issues

Tracking issues encountered with DevSpace for potential fixes or workarounds.

## Gotchas & Tips

### Variable Escaping in devspace.yaml

DevSpace substitutes `${VAR}` syntax before shell execution. To use shell variables:

| Syntax | Behavior |
|--------|----------|
| `${VAR}` | DevSpace substitutes from vars section |
| `$VAR` | Passed to shell, shell substitutes |
| `\${VAR}` | Escaped, shell sees `${VAR}` literal |

**Example in hooks:**
```yaml
# WRONG - DevSpace tries to substitute POSTGRES_USER
DATABASE_URL="postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@..."

# CORRECT - Shell substitutes from container env vars
DATABASE_URL="postgresql://$POSTGRES_USER:$POSTGRES_PASSWORD@..."
```

### Sync excludePaths for Python projects

Always exclude these paths to prevent sync issues:
```yaml
excludePaths:
  - .venv      # Virtual environment (symlinks break)
  - .python    # uv managed Python installations
  - __pycache__
  - "*.pyc"
  - .git
```

---

## Issue 1: `devspace run k3d-down` fails with invalid kubeconfig

**Date**: 2026-01-24

**Behavior**: When k3d cluster is deleted or kubeconfig is stale, `devspace run k3d-down` fails because DevSpace tries to validate kubeconfig before running the command.

**Error**:
```
fatal: error trying to load remote cache from current context and namespace:
Get "https://0.0.0.0:46017/api/v1/namespaces/default/secrets/devspace-cache-meta-workspace": EOF
```

**Expected**: `devspace run k3d-down` should work regardless of kubeconfig state since it's a local script that doesn't need cluster access.

**Workaround**: Use `bash scripts/k3d-down.sh` directly instead of `devspace run k3d-down`.

**Fix Options**:
1. Add `--skip-kube-context` flag (if available) to the command
2. Modify devspace.yaml command to not require kubeconfig validation
3. Report upstream to DevSpace

---

## Issue 2: CrashLoopBackOff after image import

**Date**: 2026-01-24

**Behavior**: After importing images with `k3d image import`, pods sometimes go into CrashLoopBackOff. Need to investigate if this is timing-related or image caching issue.

**Status**: Investigating - may be related to Issue 4 (synced directories causing startup failures)

---

## Issue 3: Cluster API connection lost during `devspace dev`

**Date**: 2026-01-24

**Behavior**: During `devspace dev`, the connection to the k3s API server is sometimes lost with "client connection lost" error.

**Error**:
```
start_dev: waiting for pod to become ready: pods by image name: list pods:
Get "https://0.0.0.0:46017/api/v1/namespaces/warren-enterprises-ltd/pods": http2: client connection lost
```

**Status**: May be related to cluster resource exhaustion or network issues. Needs more investigation.

---

## Issue 4: Synced .venv and .python directories break uv

**Date**: 2026-01-24

**Behavior**: When DevSpace sync copies `.venv` or `.python` directories from host to container, `uv` fails with cryptic errors because:
1. Synced symlinks point to non-existent host Python paths
2. Partially synced Python installations have missing files

**Error**:
```
warning: Ignoring existing virtual environment linked to non-existent Python interpreter: .venv/bin/python3 -> python
error: failed to create file `/app/.python/cpython-3.14.2-linux-x86_64-musl/lib/python3.14/EXTERNALLY-MANAGED`: No such file or directory (os error 2)
```

**Workaround**: Add to `excludePaths` in devspace.yaml sync config:
```yaml
sync:
  - path: ./fastapi-template:/app
    excludePaths:
      - .venv
      - .python
      - .git
      - __pycache__
```

If directories already synced, manually remove them:
```bash
devspace enter --container api -- rm -rf /app/.venv /app/.python
```

**Status**: Fixed via excludePaths configuration

---

## Issue 5: DATABASE_URL not available in `devspace enter`

**Date**: 2026-01-24

**Behavior**: The `DATABASE_URL` environment variable is constructed at container startup via the command override in devspace.yaml. When using `devspace enter` for interactive sessions or running commands like `alembic`, this env var is not set.

**Root Cause**: The command override only runs at container start:
```yaml
command: ["sh", "-c", "export DATABASE_URL=\"...\" && exec uv run uvicorn ..."]
```

**Workaround**: Commands that need DATABASE_URL must construct it themselves:
```yaml
commands:
  alembic-upgrade:
    command: bash
    args:
      - -c
      - |
        devspace enter --container api -- sh -lc \
          'export DATABASE_URL="postgresql+asyncpg://$POSTGRES_USER:$POSTGRES_PASSWORD@postgres.warren-enterprises-ltd.svc.cluster.local:5432/$POSTGRES_DB" && uv run alembic upgrade head'
```

**Better Fix**: Consider adding DATABASE_URL directly to the container env in devspace.yaml if Kubernetes supports env var interpolation from other env vars (it doesn't natively, would need an init container or entrypoint script).

**Status**: Worked around in alembic-upgrade command

---

## Issue 6: Background hook error reporting is confusing

**Date**: 2026-01-24

**Behavior**: Hooks with `background: true` still show error messages in DevSpace output even when the hook completes successfully. This is confusing because it appears something failed when it didn't.

**Example**:
```
deploy:postgres Executing hook 'postgres-mcp-start' in background at after:deploy:postgres
deploy:postgres Error executing hook 'postgres-mcp-start' in background: error executing 'bash -c ...'
```

The hook actually runs successfully in the background, but DevSpace reports an "error" immediately.

**Status**: Cosmetic issue - hook runs correctly. May be worth reporting upstream.

---

## Issue 7: Kube context warning spam

**Date**: 2026-01-24

**Behavior**: DevSpace constantly shows warnings about kube context mismatch when switching between clusters:
```
warn Are you using the correct kube context?
warn Current kube context: 'k3d-meta-workspace'
warn Last    kube context: 'k3d-fastapi-template'
```

This warning appears on nearly every command even though the context is intentionally different.

**Workaround**: None known. The warning is just noise when working with multiple clusters.

**Status**: Cosmetic annoyance. Consider adding `--skip-context-check` flag or similar if reporting upstream.
