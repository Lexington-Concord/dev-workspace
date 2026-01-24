---
description: Run pending database migrations
---

# Alembic Upgrade

Run pending Alembic migrations to bring the database schema up to date.

## Prerequisites

- DevSpace running (`devspace dev`)
- Backend pod running
- Database connection available

## Usage

```bash
/alembic-upgrade               # Run all pending migrations
```

## What It Does

1. Connects to the backend container via MCP
2. Runs `alembic upgrade head` to apply all pending migrations
3. Reports migration results and any errors

## MCP Tools Used

| Tool | Purpose |
|------|---------|
| `alembic_upgrade` | Execute pending database migrations |

## Notes

- Migrations run against the database in the k8s cluster
- Check `/alembic-history` first to see pending migrations
- Use `/db-schema` after upgrade to verify schema changes
- Wraps the existing `devspace run alembic-upgrade` command

## Error Handling

### Migration Failed

**Troubleshooting:** Check the error message for details. Common issues:
- Database connection failed - check postgres is running
- Conflicting migration - resolve migration conflicts in code
- Schema already exists - may need to stamp or downgrade first

### Backend Not Running

**Troubleshooting:** Check `/devspace-status` and ensure backend pod is running.
