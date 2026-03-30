# DevSpace Patterns Reference

Essential patterns for working with DevSpace in the meta-work ecosystem. **Read this before any DevSpace-related work.**

## 1. ROOT_DOMAIN Derivation Pattern

The root devspace.yaml derives ROOT_DOMAIN from CLUSTER_NAME:

```yaml
# devspace.yaml (root)
vars:
  CLUSTER_NAME:
    default: "meta-workspace"
    source: env
  ROOT_DOMAIN:
    default: "${CLUSTER_NAME}.localhost"
    source: env
```

**Pattern:** Domain is derived, not hardcoded. All service ingresses use `*.${ROOT_DOMAIN}`.

**Anti-pattern:** Hardcoding domains like `api.meta-workspace.localhost` directly in service configs.

## 2. Mode Detection (`is_dependency`)

Service devspace.yaml files detect whether they're running standalone or as a dependency:

```yaml
# fastapi-template/devspace.yaml
pipelines:
  deploy:
    run: |-
      if is_dependency; then
        # Running from parent (meta-workspace)
        bash scripts/devspace-banner.sh DEPENDENCY meta-workspace "Deploying: backend"
        create_deployments backend
      else
        # Standalone mode - manages own cluster
        bash scripts/devspace-banner.sh STANDALONE fastapi-template "Deploying: backend + postgres"
        build_images --all
        create_deployments --all
      fi
```

**Pattern:** Services have two behaviors - dependency mode (minimal) and standalone mode (full stack).

**Anti-pattern:** Assuming services always run with parent workspace or always standalone.

## 3. Image Building Hook Pattern

After building images, import them to the k3d cluster:

```yaml
# Conditional import - only if our cluster exists
hooks:
  - events: ["after:build"]
    command: |-
      if k3d cluster list | grep -q "^${CLUSTER_NAME} "; then
        k3d image import ${runtime.images.app.image}:${runtime.images.app.tag} -c ${CLUSTER_NAME}
      else
        echo "Skipping image import - cluster ${CLUSTER_NAME} not found (running as dependency)"
      fi
```

**Pattern:** Check if cluster exists before importing. When running as dependency, the parent handles images.

**Anti-pattern:** Always trying to import images, causing failures when running as dependency.

## 4. Shared Environment Variable Composition

Root workspace composes variables that services inherit:

```yaml
# Root devspace.yaml
vars:
  BACKEND_IMAGE:
    default: "${CLUSTER_NAME}/fastapi-template"
    source: env
  DATABASE_URL:
    value: postgresql+asyncpg://$(POSTGRES_USER):$(POSTGRES_PASSWORD)@postgres.${NAMESPACE}.svc.cluster.local:5432/${POSTGRES_DB}
```

**Pattern:** Use variable composition (`${VAR}`) for derived values. Reference secrets via `$(VAR)` in env values.

**Anti-pattern:** Duplicating the same composed values across multiple service configs.

## 5. Secret Idempotency Pattern

Secrets are created via idempotent scripts in pipelines:

```yaml
pipelines:
  deploy:
    run: |-
      # Generate secrets if needed (idempotent)
      bash scripts/ensure-db-secret.sh
      bash scripts/ensure-kratos-secret.sh
      bash scripts/ensure-oathkeeper-jwt-keys.sh
      bash scripts/ensure-tls-secret.sh
      create_deployments --all
```

**Pattern:** `ensure-*-secret.sh` scripts are idempotent - they create only if not exists.

**Anti-pattern:** Recreating secrets on every deploy (breaks existing pods), or not checking existence.

## 6. Dev Mode Sync Configuration

Dev mode syncs code into running containers:

```yaml
# Root - syncs specific paths
dev:
  backend:
    sync:
      - path: ./fastapi-template:/app
        excludePaths:
          - .venv
          - __pycache__
          - .ruff_cache
          - .mypy_cache

# Service standalone - syncs with gitignore
dev:
  api:
    sync:
      - path: ./:/app
        excludeFile: .gitignore
```

**Pattern:** Root workspace specifies exact excludes. Service standalones can use `.gitignore`.

**Anti-pattern:** Syncing `.venv`, `__pycache__`, or other generated files (causes performance issues).

## 7. Service Registry Pattern

Services are registered in `services.yaml`:

```yaml
# services.yaml
fastapi-template:
  enabled: true
  type: backend
  port: 8000
  template: ./fastapi-template

react-template:
  enabled: true
  type: frontend
  port: 5173
  template: ./react-template
```

**Pattern:** Central registry controls which services are deployed. Add via `/init-microservice`.

**Anti-pattern:** Manually editing devspace.yaml deployments instead of using service registry.

## 8. LocalRegistry Configuration

Root workspace enables local registry for all services:

```yaml
# Root devspace.yaml
localRegistry:
  enabled: true
  localbuild: true

# Service devspace.yaml (standalone)
localRegistry:
  enabled: false  # Not needed when running standalone
```

**Pattern:** Root enables local registry. Services disable it for standalone mode.

**Anti-pattern:** Enabling local registry in both root and services (conflicts).

## 9. Label Selector Patterns

Components use consistent label selectors:

```yaml
# For devspace enter/logs commands
labelSelector:
  app.kubernetes.io/component: fastapi-template

# For kubectl wait
kubectl wait --for=condition=ready pod \
  -l app.kubernetes.io/component=fastapi-template \
  --timeout=120s
```

**Pattern:** Use `app.kubernetes.io/component` for service identification.

**Anti-pattern:** Using inconsistent labels across kubectl and devspace commands.

## 10. Namespace Consistency

All resources use the same namespace variable:

```yaml
vars:
  NAMESPACE:
    default: warren-enterprises-ltd
    source: env

deployments:
  postgres:
    namespace: ${NAMESPACE}
  backend:
    namespace: ${NAMESPACE}
```

**Pattern:** Single namespace variable, consistent across all deployments.

**Anti-pattern:** Hardcoding namespaces or using different variables.

## 11. Image Distribution — localRegistry (Not skipPush)

The root devspace.yaml enables `localRegistry: enabled: true, localbuild: true`. This means:
- DevSpace builds images locally
- Pushes to an in-cluster registry with a **unique content-hash tag** per build
- k8s pulls from the in-cluster registry using the unique tag
- No stale image issues — each build produces a new tag

**Generated configs MUST NOT use `skipPush: true`** — this bypasses the local registry and leaves images with static `:dev` tags. Combined with `imagePullPolicy: IfNotPresent`, k8s caches the first version forever.

**Generated configs MUST NOT use `tags: ["dev"]`** — hardcoded tags defeat content-hash tagging.

**Generated configs MUST NOT include k3d image import hooks** — redundant with localRegistry, and they import the stale local tag.

```yaml
# ✅ CORRECT — let localRegistry handle everything
images:
  my-service:
    image: my-service
    dockerfile: ./services/my-service/Dockerfile
    context: ./services/my-service

# ❌ WRONG — bypasses local registry, stale tags
images:
  my-service:
    image: my-service
    dockerfile: ./services/my-service/Dockerfile
    context: ./services/my-service
    skipPush: true
    tags:
      - dev
```

**Pattern:** Rely on localRegistry for image distribution. No `skipPush`, no hardcoded tags, no k3d import hooks.

**Anti-pattern:** Using `skipPush: true` with `localRegistry: enabled` — they contradict each other.

---

## Common Anti-Patterns to Avoid

### Configuration Duplication

**Bad:** Copying DATABASE_URL formula to multiple services
```yaml
# Service A
DATABASE_URL: postgresql+asyncpg://$(USER):$(PASS)@postgres.ns.svc:5432/db
# Service B (duplicated)
DATABASE_URL: postgresql+asyncpg://$(USER):$(PASS)@postgres.ns.svc:5432/db
```

**Good:** Define once in root, reference in services

### Magic Strings

**Bad:** Hardcoded service names
```yaml
url: "http://my-service.my-namespace.svc.cluster.local"
```

**Good:** Composed from variables
```yaml
url: "http://${SERVICE_NAME}.${NAMESPACE}.svc.cluster.local"
```

### Ignoring Mode Context

**Bad:** Always running full stack
```yaml
pipelines:
  dev:
    run: |-
      build_images --all
      create_deployments --all
      start_dev --all
```

**Good:** Check if dependency first
```yaml
pipelines:
  dev:
    run: |-
      if is_dependency; then
        start_dev api
      else
        build_images --all
        create_deployments --all
        start_dev --all
      fi
```

---

## Quick Reference Commands

```bash
# Check cluster status
devspace list

# View service logs
devspace logs fastapi-template

# Enter container shell
devspace enter fastapi-template

# Restart service
devspace restart fastapi-template

# Full rebuild
devspace purge && devspace dev
```

---

## Related Documentation

- [DEVSPACE-GUIDE.md](../guides/DEVSPACE-GUIDE.md) - Full DevSpace guide
- [TROUBLESHOOTING.md](../guides/TROUBLESHOOTING.md) - Common issues
- [services.yaml](../../services.yaml) - Service registry
