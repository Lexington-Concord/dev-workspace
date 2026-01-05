# Database Schema Reference

> **workspace-template does not have a database**
> This file exists as a placeholder to demonstrate the memory system structure.

---

## Not Applicable

**workspace-template** is a **configuration repository** - it contains:
- Claude Code configuration
- Skills and agents
- Memory templates
- Documentation

It does **NOT** contain:
- Application code
- Database models
- Database schema

---

## For Microservices Using This Template

When you create a microservice using `/init-microservice`, that service will have its own database and should populate its own `database-schema.md` file.

### Example Microservice Database Schema

A FastAPI microservice created from backend-template might have:

**Database**: PostgreSQL
**ORM**: SQLAlchemy
**Migration Tool**: Alembic

**Tables**:
- `users` - User accounts
- `sessions` - Authentication sessions
- `audit_log` - Activity tracking

**See**: `.claude-memory/templates/template-database-schema.md` for the full template structure.

---

## Phase 2 Enhancement

In Phase 2 (Weeks 3-4), the **Database Schema MCP** will provide **live schema introspection** for microservices.

**Instead of manually updating this file**, the MCP will:
- Query PostgreSQL `information_schema` in real-time
- Extract tables, columns, constraints, indexes
- Show relationships and foreign keys
- Detect pending Alembic migrations
- **Never go stale** (always reflects current DB state)

**Benefit**: No more manual updates after migrations!

---

**Last Updated**: 2026-01-05 (Day 4 - Phase 1.4)
**Maintainer**: Matthew / workspace-template team

*This placeholder demonstrates the memory system structure.*
*Real microservices will populate this with actual schema information.*
