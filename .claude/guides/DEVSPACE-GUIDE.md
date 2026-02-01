# DevSpace Configuration Architecture

## Dual-Mode Template Design

Templates use **dependencies approach** for flexible deployment:

**Root orchestration** (`/home/matthew/workspace/meta-work/devspace.yaml`):
- Creates `meta-workspace` cluster
- Deploys infrastructure (Postgres, Kratos, Oathkeeper, MCP servers)
- Deploys services from `services.yaml` registry via `scripts/deploy-services.sh`
- Manages image builds and k3d imports
- Configures dev mode (port forwarding, sync)

**Template dual-mode operation**:
- **Standalone mode** (`cd fastapi-template && devspace dev`):
  - Creates own cluster (`fastapi-template` or `react-template`)
  - Deploys own dependencies (e.g., Postgres for backend)
  - Full development environment
- **Dependency mode** (called from root via `scripts/deploy-services.sh`):
  - Skips cluster creation (uses parent's cluster)
  - Deploys app only (assumes infrastructure exists)
  - Minimal setup for integration

**Mode detection**: Conditional pipelines use `is_dependency` function:
```yaml
if is_dependency; then
  create_deployments app      # Dependency: app only
else
  bash scripts/k3d-up.sh      # Standalone: full setup
  create_deployments --all
fi
```

## When to Use Each Mode

| Mode | Command | Use Case |
|------|---------|----------|
| Root | `cd meta-work && devspace dev` | Full-stack development, integration testing |
| Backend standalone | `cd fastapi-template && devspace dev` | Backend-only development, API testing |
| Frontend standalone | `cd react-template && devspace dev` | Frontend-only development, UI testing |
| Service standalone | `cd services/<name> && devspace dev` | Single service development |
| Root deploy | `cd meta-work && devspace deploy` | Production-like deployment without dev mode |

## Image Building Strategy

- **Root builds images**: Backend and frontend images built at root level
- **k3d import**: After build, images imported into cluster via hooks
- **Templates reference**: Subdirectories use `${runtime.images.app.image}` (works in both modes)
- **Standalone builds**: Templates can build own images when run independently

## Common Commands

```bash
# Full stack (meta-workspace)
cd /home/matthew/workspace/meta-work
devspace dev                         # Full stack with logs
devspace build                       # Build images only
devspace deploy                      # Deploy without logs
devspace purge                       # Remove all deployments

# Service management
devspace run list-services           # List all registered services
devspace run add-service -- user-service backend --port 8001  # Add new service

# Backend standalone
cd /home/matthew/workspace/meta-work/fastapi-template
devspace dev                         # Backend + Postgres

# Frontend standalone
cd /home/matthew/workspace/meta-work/react-template
devspace dev                         # Frontend only

# Generated service standalone
cd /home/matthew/workspace/meta-work/services/user-service
devspace dev                         # Service + its own dependencies
```

## For Template Users

When you generate a service from fastapi-template or react-template using Copier:
- You get a standalone `devspace.yaml` in your service repo
- That config creates its own cluster and deployments
- Dual-mode logic allows both standalone and coordinated operation

**This meta-workspace pattern is for template development, not production services.**

## Multi-Service Architecture

**Services Registry**: `services.yaml` defines which services to orchestrate.

```yaml
# services.yaml structure
services:
  backend-template:
    path: ./fastapi-template
    type: backend
    hostname: api              # → api.${ROOT_DOMAIN}
    dev_port: 8000
    database: app
    enabled: true

  user-service:
    path: ./services/user-service
    type: backend
    hostname: user-service
    dev_port: 8001
    database: user_service
    enabled: true
```

**Adding a new service:**

Use the `/init-microservice` skill (recommended) or the script directly:

```bash
# Via Claude skill (recommended)
/init-microservice user-service --type backend --port 8001

# Or via script directly
./scripts/add-service.sh user-service backend --port 8001
```

Both methods:
1. Generate `services/user-service/` from template via Copier
2. Add entry to services.yaml
3. Regenerate DevSpace config (services-generated.yaml)
4. Make service available immediately

```bash
devspace dev  # Now includes user-service
```

**Disabling a service temporarily:**
```yaml
# In services.yaml
user-service:
  enabled: false  # Won't start with devspace dev from root
```

**Service directory structure:**
```
meta-work/
├── services.yaml              # Service registry
├── services/                  # Generated services
│   ├── user-service/
│   └── billing-service/
├── fastapi-template/          # Template (for development)
├── react-template/            # Template (for development)
└── scripts/
    ├── add-service.sh         # Generate + register service
    ├── list-services.sh       # Show registry
    └── deploy-services.sh     # Deploy all enabled services
```

## DevSpace Abstraction Rules

**Core Principle**: DevSpace is the single abstraction layer. All other tools (kubectl, k3d, docker) are implementation details.

### Forbidden Commands

**Never use these commands directly**:

| Forbidden Command | Why | Use Instead |
|-------------------|-----|-------------|
| `kubectl get pods` | Implementation detail | `devspace list` or `/devspace-status` |
| `kubectl logs <pod>` | Implementation detail | `devspace logs` or `/devspace-logs` |
| `kubectl exec -it <pod>` | Implementation detail | `devspace enter` or `/devspace-exec` |
| `kubectl port-forward` | Implementation detail | `devspace dev` (automatic port forwarding) |
| `kubectl apply -f` | Bypasses DevSpace | Add to `devspace.yaml` deployments |
| `k3d cluster create` | Conflicts with DevSpace | `devspace dev` (creates cluster automatically) |
| `k3d cluster delete` | Incomplete cleanup | `devspace run k3d-down` |
| `docker build` | Bypasses DevSpace | `devspace build` |
| `docker exec` | Implementation detail | `devspace enter` |
| `docker logs` | Implementation detail | `devspace logs` |

### Approved DevSpace Alternatives

| Task | DevSpace Command | Skill/Tool |
|------|------------------|------------|
| **Check cluster status** | `devspace list` | `/devspace-status` |
| **View logs** | `devspace logs <service>` | `/devspace-logs <service>` |
| **Shell into container** | `devspace enter <service>` | `/devspace-exec <service>` |
| **Restart service** | `devspace purge && devspace deploy` | `/devspace-restart <service>` |
| **Rebuild and redeploy** | `devspace build && devspace deploy` | `/devspace-redeploy <service>` |
| **Run tests** | `devspace run integration-tests` | N/A |
| **Clean up cluster** | `devspace run k3d-down` | N/A |
| **Full rebuild** | `devspace run k3d-down && devspace dev` | `/cluster-rebuild` |

### When Direct kubectl IS Allowed

Only in these 3 scenarios:

1. **Debugging DevSpace itself**: If DevSpace commands are broken or hanging
   - Start debug session: `/debug-start`
   - Use raw kubectl for diagnosis only
   - Document findings in debug session

2. **Emergency cluster recovery**: If cluster is in broken state
   - Get approval from user first
   - Document what raw commands are needed and why

3. **MCP server operations**: Database schema inspection via MCP
   - Allowed: `/db-schema` skill (uses kubectl internally)
   - Allowed: `/db-migrations` skill (uses kubectl internally)

### Why Abstraction Matters

**Cognitive Load Reduction**:
- Don't hold context of "what's k3d, kubectl, devspace, docker"
- Single entry point: DevSpace
- Consistent command patterns

**Configuration as Code**:
- All infrastructure in `devspace.yaml`
- Reproducible deployments
- No manual kubectl apply commands

**Mode Awareness**:
- DevSpace handles standalone vs dependency mode
- Prevents cluster conflicts
- Automatic image imports, port forwarding, file sync

### Anti-Patterns to Avoid

❌ **Anti-pattern**: `kubectl apply -f postgres.yaml`
✅ **Correct**: Add postgres to `devspace.yaml` deployments section

❌ **Anti-pattern**: `docker build -t myapp . && k3d image import myapp`
✅ **Correct**: Add to `devspace.yaml` images section, use `devspace build`

❌ **Anti-pattern**: `kubectl port-forward svc/backend 8000:8000`
✅ **Correct**: Add to `devspace.yaml` dev section, use `devspace dev`

❌ **Anti-pattern**: `kubectl exec -it backend-pod -- bash`
✅ **Correct**: `devspace enter backend`

### Examples

**Wrong approach**:
```bash
# Creates cluster conflicts
k3d cluster create my-cluster
kubectl apply -f deployments/
kubectl port-forward svc/api 8000:8000
```

**Right approach**:
```bash
# DevSpace handles everything
devspace dev
```

**Wrong approach**:
```bash
# Manual debugging
kubectl get pods
kubectl logs backend-7d8f9c-abc123
kubectl exec -it backend-7d8f9c-abc123 -- bash
```

**Right approach**:
```bash
# DevSpace abstractions
devspace list
devspace logs backend
devspace enter backend
```
