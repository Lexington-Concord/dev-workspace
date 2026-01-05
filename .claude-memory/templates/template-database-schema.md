# Database Schema Reference

> **Template for documenting database structure (static snapshot).**
> Copy this file to `.claude/domain/database-schema.md` in your service and customize.
>
> ⚠️ **IMPORTANT**: This is a STATIC snapshot. Update manually after migrations.
> Phase 2 Database Schema MCP will replace this with live introspection.

---

## Overview

**Database**: [PostgreSQL, MySQL, etc.]
**ORM**: [SQLAlchemy, Django ORM, etc.]
**Migration Tool**: [Alembic, Django Migrations, etc.]

**Total Tables**: [Number]
**Last Schema Update**: [YYYY-MM-DD]

---

## Core Tables

### `[table_name]`

**Purpose**: [What this table stores, why it exists]

**Columns**:
- `id` (UUID, PK) - Primary key, auto-generated
- `created_at` (TIMESTAMP) - Record creation time
- `updated_at` (TIMESTAMP) - Last modification time
- `[column_name]` ([type], [constraints]) - [Description]
- `[column_name]` ([type], [constraints]) - [Description]

**Indexes**:
- `idx_[table]_[column]` - Index on [column] for [query pattern]
- `idx_[table]_composite` - Composite index on ([col1], [col2]) for [query]

**Constraints**:
- `CHECK [constraint_name]`: [Constraint logic]
- `UNIQUE ([column])`: [Why unique]

**Foreign Keys**:
- `[fk_column]` → `[referenced_table]([referenced_column])`
  - ON DELETE: [CASCADE | SET NULL | RESTRICT]
  - ON UPDATE: [CASCADE | SET NULL | RESTRICT]

**Notes**:
- [Important information about this table]
- [Edge cases or gotchas]

---

### `[another_table]`

**Purpose**: [Description]

**Columns**:
- [Follow same format as above]

**Special Fields**:
- `[json_column]` (JSONB) - Stores [flexible data structure]
  - Example structure: `{"key": "value", ...}`

---

## Relationships

### One-to-Many

- `[parent_table]` ← `[child_table]`
  - One [parent] has many [children]
  - Foreign key: `child_table.parent_id`
  - Cascade behavior: [DELETE CASCADE | SET NULL]

### Many-to-Many

- `[table_a]` ↔ `[table_b]` (via `[junction_table]`)
  - Junction table columns: `table_a_id`, `table_b_id`
  - Constraint: UNIQUE(`table_a_id`, `table_b_id`)

### One-to-One

- `[table_a]` ↔ `[table_b]`
  - Enforced via UNIQUE constraint on foreign key
  - Use case: [Why one-to-one is needed]

---

## Entity Relationship Diagram (Text Format)

```
[Parent Table]
  id (PK)
  name
    |
    | 1:N
    |
[Child Table]
  id (PK)
  parent_id (FK → Parent.id)
  description
    |
    | N:M
    |
[Related Table] (via junction_table)
  id (PK)
  data
```

---

## Enums & Custom Types

### `[enum_name]` (PostgreSQL ENUM or CHECK constraint)

**Values**:
- `VALUE_1` - [Description]
- `VALUE_2` - [Description]
- `VALUE_3` - [Description]

**Usage**: Used in `[table].[column]`

---

## Indexes Strategy

### Performance-Critical Indexes

1. **`idx_[table]_[column]`**
   - Table: `[table_name]`
   - Columns: `[column(s)]`
   - Query Pattern: [What queries this optimizes]
   - Type: [BTREE | HASH | GIN | GIST]

2. **`idx_[table]_composite`**
   - Table: `[table_name]`
   - Columns: `([col1], [col2])`
   - Query Pattern: [Filter on col1, sort on col2]

### Partial Indexes

- **`idx_[table]_[column]_where_[condition]`**
  - Condition: `WHERE [column] IS NOT NULL`
  - Rationale: [Why partial index is needed]

---

## Migration Patterns

### Common Migration Types

1. **Adding Column**
   ```sql
   ALTER TABLE [table_name]
   ADD COLUMN [column_name] [type] DEFAULT [value];
   ```

2. **Adding Index**
   ```sql
   CREATE INDEX CONCURRENTLY idx_[name]
   ON [table_name] ([column]);
   ```

3. **Adding Foreign Key**
   ```sql
   ALTER TABLE [table_name]
   ADD CONSTRAINT fk_[name]
   FOREIGN KEY ([column])
   REFERENCES [ref_table]([ref_column])
   ON DELETE [action];
   ```

### Migration Gotchas

- **⚠️ NEVER** add NOT NULL column without default on large table
- **✅ DO** use `CONCURRENTLY` when creating indexes on production
- **✅ DO** add column as nullable first, then backfill, then add NOT NULL
- **⚠️ AVOID** renaming columns without coordinated code deploy

---

## Query Patterns

### Common Queries

```sql
-- Find [entity] by [condition]
SELECT *
FROM [table]
WHERE [condition]
AND [another_condition];

-- Complex join example
SELECT t1.*, t2.related_data
FROM [table1] t1
INNER JOIN [table2] t2 ON t1.id = t2.table1_id
WHERE t1.status = 'active';
```

### Problematic Queries (N+1 Risk)

- **❌ BAD**: Fetching [child] for each [parent] in loop
  - Solution: Use `SELECT ... WHERE parent_id IN (...)` or JOIN

---

## Database Triggers

### `[trigger_name]`

**Table**: `[table_name]`
**Event**: [BEFORE | AFTER] [INSERT | UPDATE | DELETE]
**Purpose**: [What the trigger does]

**Logic**:
```sql
CREATE TRIGGER [trigger_name]
BEFORE UPDATE ON [table_name]
FOR EACH ROW
EXECUTE FUNCTION [function_name]();
```

---

## Partitioning (if applicable)

### `[partitioned_table]`

**Partition Strategy**: [RANGE | LIST | HASH]
**Partition Key**: `[column]`

**Partitions**:
- `[table_name]_2024` - Data for 2024
- `[table_name]_2025` - Data for 2025

**Retention Policy**: [How old data is archived/deleted]

---

## Performance Considerations

### Table Size Estimates

- `[table_name]`: ~[X] million rows, ~[Y] GB
- `[table_name]`: ~[X] thousand rows, ~[Y] MB

### Query Performance Notes

- ✅ Index on `[column]` supports [query type]
- ⚠️ Full table scan on `[table]` for [query type] (acceptable for small table)
- ❌ Missing index for [query type] - add in next migration

---

## Schema Evolution Notes

### Upcoming Changes

- [ ] Add `[column]` to `[table]` for [feature]
- [ ] Create index on `[table].[column]` for [performance]
- [ ] Partition `[large_table]` by [date column]

### Historical Changes

- **2024-12-01**: Added `[table]` for [feature]
- **2024-11-15**: Partitioned `[table]` by date
- **2024-11-01**: Migrated from MySQL to PostgreSQL

---

## Backup & Recovery

**Backup Schedule**: [Daily, hourly, etc.]
**Retention**: [How long backups are kept]
**Recovery Time**: [Estimated RTO]

---

## Schema Version

**Current Alembic Head**: `[revision hash]`
**Last Migration**: `[migration_name]` - [YYYY-MM-DD]
**Migration Count**: [Number of migrations]

To check current schema version:
```bash
devspace run alembic current
```

---

**Last Updated**: [YYYY-MM-DD]
**Maintainer**: [Your Name/Team]

⚠️ **REMINDER**: Update this file after EVERY schema migration or it will become stale.
*Phase 2 Database Schema MCP will provide live schema introspection.*
