# Template Interface Specification

This document defines the interface requirements for templates in meta-work. All templates must conform to this specification to integrate correctly with the orchestration system.

## Overview

meta-work uses **Copier templates** to generate new services. Each template type provides a standardized starting point that integrates with:
- DevSpace for Kubernetes orchestration
- The services registry (services.yaml)
- Shared infrastructure (Postgres, Kratos, Oathkeeper)

## Template Types

| Type | Directory | Deployable | Database | Status |
|------|-----------|------------|----------|--------|
| `backend` | `./fastapi-template` | Yes | Yes | ✅ Implemented |
| `frontend` | `./react-template` | Yes | No | ✅ Implemented |
| `worker` | `./worker-template` | Yes | Optional | ✅ Implemented |
| `library` | `./library-template` | No | No | 📋 Planned |
| `cli` | `./cli-template` | No | No | 📋 Planned |
| `mobile` | `./mobile-template` | Yes* | No | ✅ Implemented |

*Mobile deploys to app stores, not Kubernetes

## Required Files

### All Templates

Every template MUST provide:

```
<template-name>/
├── copier.yaml           # Copier configuration (REQUIRED)
├── CLAUDE.md             # AI coding instructions (REQUIRED)
├── README.md             # Human documentation (REQUIRED)
└── {{ project_slug }}/   # Templated source directory (REQUIRED)
```

### copier.yaml Requirements

```yaml
_subdirectory: "{{ project_slug }}"

# Required variables
project_name:
  type: str
  help: Human-readable project name

project_slug:
  type: str
  help: URL-safe project identifier (used in paths, hostnames)
  default: "{{ project_name | lower | replace(' ', '-') }}"

port:
  type: int
  help: Dev port for local port forwarding
  default: 8000  # or 5173 for frontend

# Optional but recommended
description:
  type: str
  help: Brief project description
  default: ""
```

### Deployable Templates

Templates that deploy to Kubernetes MUST also provide:

```
<template-name>/
├── Dockerfile            # Container build (REQUIRED)
├── devspace.yaml         # Standalone dev mode (REQUIRED)
└── k8s/                  # Kubernetes manifests (OPTIONAL)
    └── *.yaml
```

#### Dockerfile Requirements

- MUST expose the standard port (8000 for backend, 5173 for frontend)
- MUST support multi-stage builds with `dev` and `prod` targets
- SHOULD use non-root user for security

#### devspace.yaml Requirements

- MUST support standalone mode (own cluster)
- MUST support dependency mode (parent's cluster)
- MUST use `is_dependency` function for mode detection

```yaml
pipelines:
  dev:
    run: |-
      if is_dependency; then
        create_deployments app
      else
        bash scripts/k3d-up.sh
        create_deployments --all
      fi
      start_dev --all
```

### Backend Templates (type: backend)

Additional requirements:

```
<template-name>/
├── alembic.ini           # Alembic configuration
├── alembic/              # Migration directory
│   ├── env.py
│   └── versions/
├── pyproject.toml        # Python project config
└── {{ project_slug }}/
    └── app/
        ├── __init__.py
        ├── main.py       # FastAPI app entry
        └── core/
            └── health.py # Health check endpoint
```

**Health endpoint**: MUST expose `GET /health` returning `{"status": "healthy"}`

### Frontend Templates (type: frontend)

Additional requirements:

```
<template-name>/
├── package.json          # Node.js project config
├── docker/
│   └── Dockerfile        # Multi-stage build
└── {{ project_slug }}/
    ├── src/
    │   └── main.tsx      # Entry point
    ├── public/
    └── index.html
```

### Worker Template Requirements

**Required files:**
- `copier.yaml` with variables: `project_name`, `project_slug`, `port`, `multi_tenant`, `enable_metrics`, `enable_scheduler`, `database_enabled`
- `Dockerfile` (same base as backend)
- `devspace.yaml` (dual-mode: standalone + dependency)
- `pyproject.toml` with TaskIQ dependencies
- `alembic/` for database migrations (if database_enabled)
- Health endpoint: `GET /health` returning `{"status": "healthy"}` on port 8080
- Health endpoint: `GET /ready` returning `{"status": "ready"}` on port 8080

**Key differences from backend:**
- No HTTP API routes (health server only)
- No ingress in Kubernetes deployment
- Requires RabbitMQ and Redis infrastructure
- Uses TaskIQ for task processing (not uvicorn for HTTP)
- Health server on port 8080 (not 8000)

### Mobile Templates (type: mobile)

Mobile templates differ from backend and frontend templates:

- **No Dockerfile required** - mobile apps are not containerized
- **No devspace.yaml required** - mobile apps are not deployed to Kubernetes
- Mobile apps deploy to **app stores** (Apple App Store, Google Play), not Kubernetes

Required files:

```
<template-name>/
├── copier.yaml           # Copier configuration (REQUIRED)
├── app.json              # Expo app configuration (REQUIRED)
├── package.json          # Node.js project config (REQUIRED)
├── app/                  # Expo Router directory (REQUIRED)
│   ├── _layout.tsx       # Root layout
│   └── index.tsx         # Home screen
└── {{ project_slug }}/   # Templated source directory
```

#### copier.yaml Requirements (Mobile)

In addition to the standard `project_name`, `project_slug`, and `port` variables, mobile templates require:

```yaml
bundle_id:
  type: str
  help: Reverse-domain bundle identifier (e.g., com.example.myapp)
```

The `bundle_id` is used in `app.json` for iOS (`ios.bundleIdentifier`) and Android (`android.package`) configuration.

## services.yaml Schema

Templates register services with this schema:

```yaml
services:
  <service-name>:
    path: <relative-path>     # Path to service directory
    type: <template-type>     # backend | frontend | worker | library | cli | mobile
    hostname: <subdomain>     # For Traefik routing
    dev_port: <port>          # Local dev port
    database: <db-name>       # Backend only: database name
    enabled: <boolean>        # Include in orchestration
```

### Type-Specific Fields

| Field | backend | frontend | worker | library | cli | mobile |
|-------|---------|----------|--------|---------|-----|--------|
| hostname | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| dev_port | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| database | ✅ | ❌ | Optional | ❌ | ❌ | ❌ |

## Integration Points

### 1. add-service.sh

When `./scripts/add-service.sh` runs:

1. Validates service name (RFC 1123 DNS label)
2. Runs `copier copy <template> services/<name>`
3. Adds entry to services.yaml
4. Runs `generate-service-config.sh`

### 2. generate-service-config.sh

Generates `services-generated.yaml` with:

- Image build definitions
- Kubernetes deployments
- Dev mode configurations
- k3d image import hooks

### 3. DevSpace Integration

DevSpace reads:
- `devspace.yaml` (main orchestration)
- `services-generated.yaml` (generated service configs)

## Creating a New Template Type

1. **Create template directory**: `<type>-template/`

2. **Add copier.yaml** with required variables

3. **Create CLAUDE.md** with AI coding instructions

4. **Add support to scripts**:
   - Update `add-service.sh` to handle new type
   - Update `generate-service-config.sh` for deployment generation
   - Update `validate-service.sh` with type-specific checks

5. **Update services.yaml schema** if new fields needed

6. **Document in CLAUDE.md** under Template Types section

## Upstream Sync Pattern

For implementations to pull template updates:

```bash
# In implementation service directory
cd services/user-service

# Check what would change
copier update --pretend

# Apply updates (interactive merge)
copier update

# Review changes, resolve conflicts
git diff
```

### When to Sync

- After significant template improvements
- When security updates are released
- Before major feature work

### What to Review

- Configuration file changes (devspace.yaml, Dockerfile)
- Dependency updates (pyproject.toml, package.json)
- Breaking API changes in templates

## Validation

Use `validate-service.sh` to check service conformance:

```bash
./scripts/validate-service.sh <service-name>
```

Checks performed:
- Service registered in services.yaml
- Required files present
- Port in valid range
- No port conflicts
- Included in services-generated.yaml (if enabled)

## Template Quality Contract

All templates (source and generated projects) must pass these quality gates:

### Source Template

- Zero lint violations (`biome check .` or `ruff check .`)
- Zero type errors (`tsc --noEmit` or `mypy .`)
- 100% test pass rate (`npm test` or `pytest`)
- `scripts/templatize.sh` produces clean `.templatized/` output with zero hardcoded references

### Generated Project (from Copier)

- `copier copy .templatized /tmp/test --defaults --trust` succeeds
- Post-generation tasks (`_tasks.py`) complete without errors
- Zero lint violations
- Zero type errors
- 100% test pass rate

### CI Enforcement

Each template must have these GitHub Actions workflows:
- `ci.yml` — lint + typecheck + test on push/PR
- `validate-template.yml` — generate project from template, run quality gates
- `publish-template.yml` — validate → templatize → publish to copier branch

## Examples

### Creating a Backend Service

```bash
./scripts/add-service.sh user-service backend --port 8001
```

Results in:
```
services/user-service/
├── Dockerfile
├── devspace.yaml
├── pyproject.toml
├── alembic.ini
├── alembic/
├── CLAUDE.md
├── README.md
└── user_service/
    └── app/
        ├── __init__.py
        ├── main.py
        └── core/
            └── health.py
```

### Creating a Frontend Service

```bash
./scripts/add-service.sh admin-ui frontend --port 5174
```

Results in:
```
services/admin-ui/
├── package.json
├── docker/
│   └── Dockerfile
├── devspace.yaml
├── CLAUDE.md
├── README.md
└── src/
    └── main.tsx
```
