---
description: Generate new Alembic migration
---

# Alembic Revision

Generate a new Alembic migration file with autogenerate from SQLAlchemy model changes.

## Prerequisites

- DevSpace running (`devspace dev`)
- Backend pod running
- Database connection available

## Usage

```bash
/alembic-revision "Add user email column"    # Generate migration with message
/alembic-revision "Create posts table"       # Descriptive migration message
```

## Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| message | Yes | Descriptive name for the migration |

## What It Does

1. Connects to the backend container via MCP
2. Compares SQLAlchemy models against current database schema
3. Auto-generates migration with detected changes
4. Creates new revision file in `alembic/versions/`

## MCP Tools Used

| Tool | Purpose |
|------|---------|
| `alembic_revision` | Generate new migration file with autogenerate |

## Autogenerate Detection

Alembic autogenerate detects:
- New tables and columns
- Dropped tables and columns
- Column type changes
- Index and constraint changes
- Foreign key modifications

## Notes

- Always review generated migrations before running upgrade
- Autogenerate may miss some changes (data migrations, complex constraints)
- Use descriptive messages for easier history tracking
- Message must contain only alphanumeric characters, spaces, underscores, and hyphens
