---
description: Load live database schema context via MCP
---

# Database Schema

Load live database schema from PostgreSQL via the postgres-mcp server. Provides table structures, relationships, indexes, and constraints.

## Prerequisites

- DevSpace running (`devspace dev`)
- `postgres-mcp` container running (auto-started by DevSpace unless `ENABLE_POSTGRES_MCP=false`)

## Usage

```bash
/db-schema                    # Full schema context
/db-schema --table users      # Specific table details
/db-schema --relationships    # Focus on FK relationships only
```

## Arguments

| Argument | Description |
|----------|-------------|
| `--table <name>` | Load schema for specific table only |
| `--relationships` | Focus on foreign key relationships |
| `--schema <name>` | Target specific schema (default: public) |

## What It Does

1. **Check MCP availability** - Verify postgres-mcp container is running
2. **Call MCP tools** to introspect database:
   - `list_schemas` - Get all schemas
   - `list_objects` - Get tables, views, sequences per schema
   - `get_object_details` - Get columns, constraints, indexes per table
3. **Format output** as structured context for Claude

## MCP Tools Used

| Tool | Purpose |
|------|---------|
| `list_schemas` | Enumerate all database schemas |
| `list_objects` | List tables, views, sequences in schema |
| `get_object_details` | Column types, constraints, indexes, FKs |
| `execute_sql` | Custom queries if needed |

## Example Output

```markdown
## Database Schema (public)

### Tables

#### app_user
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK, DEFAULT gen_random_uuid() |
| email | VARCHAR | UNIQUE, NOT NULL |
| name | VARCHAR(100) | NOT NULL |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() |

**Indexes:**
- `uq_app_user_email` UNIQUE (email)
- `ix_app_user_created_at` (created_at)

**Triggers:**
- `set_updated_at` BEFORE UPDATE

---

#### organization
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK, DEFAULT gen_random_uuid() |
| name | VARCHAR(255) | NOT NULL |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() |

**Indexes:**
- `ix_organization_created_at` (created_at)

---

#### membership
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK, DEFAULT gen_random_uuid() |
| user_id | UUID | FK -> app_user.id (CASCADE), NOT NULL |
| organization_id | UUID | FK -> organization.id (CASCADE), NOT NULL |
| role | membership_role | NOT NULL, DEFAULT 'member' |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() |

**Indexes:**
- `uq_membership_user_org` UNIQUE (user_id, organization_id)
- `ix_membership_user_id` (user_id)
- `ix_membership_organization_id` (organization_id)

---

### Relationships

```
app_user
  └── membership.user_id (CASCADE)

organization
  └── membership.organization_id (CASCADE)
```

### Enums

- `membership_role`: owner, admin, member

**Total: 3 tables, 2 FKs, 1 enum**
```

## Error Handling

### MCP Server Not Running

```markdown
**postgres-mcp container not running**

The postgres-mcp container is not available. This is typically started automatically by DevSpace.

**Troubleshooting:**
1. Ensure DevSpace is running: `devspace dev`
2. Check container status: `docker ps | grep postgres-mcp`
3. Check port-forward: `lsof -i :5433`
4. Manually start: `docker start postgres-mcp`

If `ENABLE_POSTGRES_MCP=false` was set, restart DevSpace without that flag.
```

### Database Connection Error

```markdown
**Database connection failed**

Unable to connect to PostgreSQL database.

**Troubleshooting:**
1. Check postgres pod is running: `kubectl get pods -n <namespace> | grep postgres`
2. Check port-forward is active: `lsof -i :5433`
3. Restart port-forward: `kubectl port-forward -n <namespace> svc/postgres 5433:5432 &`
4. Check credentials in DevSpace vars match postgres-secret
```

## Benefits

- **Live schema** - Always current, no stale documentation
- **Comprehensive** - Includes columns, types, constraints, indexes, relationships
- **Context for Claude** - Enables accurate database queries and migration suggestions
- **Replaces static files** - No more manually updating database-schema.md

## Related Skills

- `/db-migrations` - Alembic migration status and history
- `/domain-context` - Load all project context (includes this automatically)
- `/recall database` - Search memory for database-related info

## Integration with /domain-context

When `/domain-context` runs, it can optionally call `/db-schema` to include live schema instead of static `database-schema.md`. This provides real-time accuracy.

---

**Note:** This skill requires the postgres-mcp MCP server. If working offline or without DevSpace, fall back to static `.claude/domain/database-schema.md`.
