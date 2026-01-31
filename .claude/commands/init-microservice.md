---
description: Bootstrap new microservice from template
argument-hint: [service-name] [--type TYPE] [--port PORT]
---

# Initialize Microservice

Create a new microservice from template with automatic configuration regeneration.

## Usage

```bash
# Interactive mode - prompts for all details
/init-microservice

# With service name - prompts for type and port
/init-microservice user-service

# Explicit options - minimal prompts
/init-microservice billing-service --type backend --port 8002
```

## Arguments

- **service-name**: Name for the new service (RFC 1123 DNS label format)
- **--type**: Template type: `backend` | `frontend` (default: backend)
- **--port**: Dev port for local port forwarding (auto-assigned if not specified)

## When to Use

- Creating a new service **inside meta-work** to be orchestrated with other services
- Need automatic registration in services.yaml
- Want DevSpace configuration regenerated automatically
- Need immediate availability with `devspace dev`

## Template Types

| Type | Template | Description | Database |
|------|----------|-------------|----------|
| `backend` | `./fastapi-template` | FastAPI REST API service | Yes |
| `frontend` | `./react-template` | React SPA | No |
| `worker` | (future) | Background job processor | Optional |
| `library` | (future) | Shared Python package | No |
| `cli` | (future) | Command-line tool | No |
| `mobile` | (future) | React Native app | No |

## What It Does

### 1. Validate Service Name

RFC 1123 DNS label validation:
- Lowercase alphanumeric and hyphens only
- Must start and end with alphanumeric
- Examples: `user-service` ✅, `UserService` ❌, `user_service` ❌

### 2. Determine Configuration

- **Type**: Prompts if not specified via `--type`
- **Port**: Auto-assigns next available if not specified via `--port`
- **Database**: For backend services, database name = service name with hyphens → underscores

### 3. Generate Service

Runs: `./scripts/add-service.sh <name> <type> --port <port>`

This:
- Creates `services/<name>/` from Copier template
- Adds entry to `services.yaml` with `enabled: true`

### 4. Regenerate DevSpace Config

Runs: `./scripts/generate-service-config.sh`

This regenerates `services-generated.yaml` so the new service is immediately available.

### 5. Validate Service Structure

Runs: `./scripts/validate-service.sh <name>` (if available)

Verifies:
- Service directory exists
- Required files present (Dockerfile, devspace.yaml, etc.)
- Entry in services.yaml is correct

### 6. Guide Database Setup (Backend Only)

For backend services, provides guidance:
```bash
# After devspace dev is running:
kubectl exec -it postgres -- createdb <database_name>
devspace run alembic-upgrade
```

## Workflow

```mermaid
graph TD
    A[/init-microservice] --> B{Service name provided?}
    B -->|No| C[Prompt for name]
    B -->|Yes| D{Type specified?}
    C --> D
    D -->|No| E[Prompt for type]
    D -->|Yes| F{Port specified?}
    E --> F
    F -->|No| G[Auto-assign next available]
    F -->|Yes| H[Run add-service.sh]
    G --> H
    H --> I[Run generate-service-config.sh]
    I --> J[Run validate-service.sh]
    J --> K{Backend?}
    K -->|Yes| L[Guide database setup]
    K -->|No| M[Show next steps]
    L --> M
```

## Examples

### Example 1: Interactive Mode

```bash
/init-microservice

# Prompts:
# Service name: user-service
# Type: backend (Recommended) / frontend
# Port: 8001 (next available)

# Output:
# ✅ Created services/user-service/
# ✅ Added to services.yaml
# ✅ Regenerated DevSpace config
# ✅ Validated service structure
#
# Next steps for backend service:
# 1. Start cluster: devspace dev
# 2. Create database: kubectl exec -it postgres -- createdb user_service
# 3. Run migrations: devspace run alembic-upgrade
```

### Example 2: Explicit Options

```bash
/init-microservice billing-api --type backend --port 8002

# Output:
# ✅ Created services/billing-api/
# ✅ Added to services.yaml
# ✅ Regenerated DevSpace config
# ✅ Validated service structure
#
# Service is ready. Run: devspace dev
```

### Example 3: Frontend Service

```bash
/init-microservice admin-dashboard --type frontend --port 5174

# Output:
# ✅ Created services/admin-dashboard/
# ✅ Added to services.yaml
# ✅ Regenerated DevSpace config
# ✅ Validated service structure
#
# Service is ready. Run: devspace dev
```

## Verification Commands

After creating a service:

```bash
# Verify service directory exists
ls services/<name>/

# Verify in services.yaml
yq '.services["<name>"]' services.yaml

# Verify DevSpace config regenerated
grep "<name>" services-generated.yaml

# Test service in isolation
cd services/<name> && devspace dev

# Test with full stack
cd /home/matthew/workspace/meta-work && devspace dev
```

## Troubleshooting

### "Service name already exists"

**Problem**: Directory `services/<name>` or entry in `services.yaml` exists.

**Solution**:
1. Choose different name
2. Or remove existing service:
   ```bash
   rm -rf services/<name>
   # Edit services.yaml to remove entry
   ./scripts/generate-service-config.sh
   ```

### "Service not appearing in devspace dev"

**Problem**: Service created but not available when running `devspace dev`.

**Solution**:
1. Check services.yaml has `enabled: true`:
   ```bash
   yq '.services["<name>"].enabled' services.yaml
   ```
2. Regenerate config manually:
   ```bash
   ./scripts/generate-service-config.sh
   ```
3. Restart DevSpace:
   ```bash
   devspace purge && devspace dev
   ```

### "Database not created"

**Problem**: Backend service can't connect to database.

**Solution**:
1. Ensure postgres is running: `devspace list`
2. Create database:
   ```bash
   kubectl exec -it postgres -- createdb <database_name>
   ```
3. Run migrations:
   ```bash
   devspace run alembic-upgrade
   ```

### "Port already in use"

**Problem**: Specified port conflicts with existing service.

**Solution**:
1. Let the script auto-assign: omit `--port`
2. Or check used ports:
   ```bash
   yq '.services[].dev_port' services.yaml
   ```

## Related Skills

- `/devspace-status` - Check cluster health
- `/devspace-logs <service>` - View service logs
- `/alembic-upgrade` - Run database migrations
- `/domain-context` - Load domain context for the new service

## Implementation Notes

**For Claude Code execution**:

1. **Parse arguments** from user input
2. **Prompt for missing values** using AskUserQuestion tool
3. **Run add-service.sh** via Bash tool
4. **Run generate-service-config.sh** via Bash tool
5. **Run validate-service.sh** via Bash tool (if exists)
6. **Output next steps** based on service type

**Integration points**:
- `./scripts/add-service.sh` - Creates service from Copier template
- `./scripts/generate-service-config.sh` - Regenerates DevSpace config
- `./scripts/validate-service.sh` - Validates service structure
- `services.yaml` - Service registry

---

**Tip**: After creating a service, load its domain context with `/domain-context` to help Claude understand its specific patterns and conventions.
