---
description: Show Alembic migration history
---

# Alembic History

Display the migration revision chain showing applied and pending migrations.

## Prerequisites

- DevSpace running (`devspace dev`)
- Backend pod running

## Usage

```bash
/alembic-history               # Show full migration history
```

## What It Does

1. Connects to the backend container via MCP
2. Retrieves the Alembic revision history
3. Shows the revision chain with verbose output

## MCP Tools Used

| Tool | Purpose |
|------|---------|
| `alembic_history` | Retrieve migration revision chain |

## Output Format

The history shows:
- Revision IDs (hash)
- Migration messages
- Parent/child relationships
- Revision creation timestamps

## Related Commands

- `/alembic-upgrade` - Apply pending migrations
- `/alembic-revision "message"` - Generate new migration
- `/db-schema` - View current database schema

## Notes

- Use before `/alembic-upgrade` to see what will be applied
- Helps debug migration conflicts or branching issues
- Shows all revisions in the migration chain
