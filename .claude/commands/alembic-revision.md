---
description: Generate new Alembic migration
---

# Alembic Revision

Generate a new Alembic migration via DevSpace, then copy it back to the local filesystem.

## Arguments

$ARGUMENTS - Service name and migration message. Format: `<service> '<message>'`

Examples:
```
/alembic-revision minutes-api 'add meeting table'
/alembic-revision minutes-api 'initial minutes domain schema'
```

If no arguments provided, prompt the user for service name and message.

## Prerequisites

- k3d cluster running (`k3d cluster list`)
- Service deployed (`devspace deploy`)
- Service pod in Ready state
- Database exists and is accessible

## Procedure

### 1. Validate prerequisites

Check cluster and pod status:
```bash
k3d cluster list
kubectl get pods -n ${NAMESPACE} -l app.kubernetes.io/component=<SERVICE>
```

If the pod is not running/ready, stop and tell the user to run `devspace deploy` first.

### 2. Resolve service details

Read `services.yaml` at the workspace root to find the service:
- `path` — local directory for the service (e.g., `./services/minutes-api`)
- `database` — database name (for diagnostics)

Derive the local alembic versions directory: `<path>/alembic/versions/`

### 3. Generate the migration in-cluster

Run alembic autogenerate inside the running pod:
```bash
devspace run alembic-revision -- <SERVICE> '<MESSAGE>'
```

Capture the output. Look for the generated filename in the output line:
```
Generating /app/alembic/versions/<REVISION>_<slug>.py ...  done
```

Extract the filename (e.g., `52c3a33a1b9b_initial_minutes_domain_schema.py`).

If the output says "No changes detected", tell the user and stop.

### 4. Copy the migration file from the pod

The migration was generated inside the container at `/app/alembic/versions/`. Copy it to the local filesystem:

```bash
# Find the pod name
POD=$(kubectl get pod -n ${NAMESPACE} -l app.kubernetes.io/component=<SERVICE> -o jsonpath='{.items[0].metadata.name}')

# Copy the file
kubectl cp ${NAMESPACE}/${POD}:/app/alembic/versions/<FILENAME> <LOCAL_VERSIONS_DIR>/<FILENAME> -c api
```

### 5. Verify the local file

Confirm the file was copied successfully:
```bash
ls -la <LOCAL_VERSIONS_DIR>/<FILENAME>
```

Read the first 10 lines to show the revision ID and message.

### 6. Ask about applying

Ask the user: "Migration generated and saved locally. Run `alembic upgrade head` to apply it now?"

If yes, run:
```bash
devspace run alembic-upgrade -- <SERVICE>
```

### 7. Report results

Summarize:
- Migration file: `<path>/alembic/versions/<FILENAME>`
- Revision ID: `<REVISION>`
- Tables/changes detected (from the autogenerate output)
- Applied: yes/no

## MCP Tools Used

| Tool | Purpose |
|------|---------|
| `alembic_revision` | Generate new migration file with autogenerate |

## Error Handling

| Error | Resolution |
|-------|------------|
| Pod not running | `devspace deploy` first |
| Database doesn't exist | Check `k8s/postgres-init-configmap.yaml` includes the database |
| "No changes detected" | Models match current schema — nothing to do |
| Copy fails | Pod may have restarted; re-run from step 3 |

## Notes

- Migration files are **generated artifacts** — never hand-edit them
- Always review the generated migration before applying
- The file must be copied locally so it's committed to git
- The pod has the latest code via the container image build
- Autogenerate may miss some changes (data migrations, complex constraints)
- Message must contain only alphanumeric characters, spaces, underscores, and hyphens
