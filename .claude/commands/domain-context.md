---
description: Load all domain context into conversation
---

# Domain Context

Load all project-specific context from `.claude/domain/` files into the current conversation.

## Usage

```bash
/domain-context
```

## When to Use

- **Starting a new coding session** - Get full project context immediately
- **Working on unfamiliar area** - Need domain knowledge, commands, architecture
- **Need reference to dev commands** - Quick access to pytest, alembic, devspace commands
- **After long break** - Refresh memory on project details
- **Onboarding to project** - Learn project structure and conventions

## When NOT to Use

- **Directory doesn't exist** → Run `/init-microservice` first to set up structure
- **Need specific search** → Use `/recall <query>` to find specific information
- **Files are empty** → Populate memory files first using templates from `.claude-memory/`

## Implementation

1. Run the freshness check script to get file metadata:
   ```bash
   ~/.claude/scripts/domain_freshness.py .claude/domain --json
   ```
2. Use the Glob tool to find all `.md` files in `.claude/domain/`
3. Use the Read tool to read each file's content
4. Display formatted output with section headers and staleness warnings

## What It Does

1. Checks if `.claude/domain/` directory exists
2. Finds all `.md` files in that directory
3. Reads each file's content and last-modified timestamp (via `domain_freshness.py`)
4. Displays formatted output with section headers
5. **Warns if any file is >30 days old** (staleness detection)
6. Provides suggestions if directory is missing or empty

## Output Format

```markdown
# Domain Context: workspace-template

## dev-commands.md
**Last Modified**: 5 days ago (2026-01-01)

[file content displayed here]

---

## domain-glossary.md
**Last Modified**: 12 days ago (2025-12-24)

[file content displayed here]

---

⚠️ **Staleness Warning**
## database-schema.md
**Last Modified**: 45 days ago (2025-11-20) - **MAY BE STALE**

[file content displayed here]

Consider updating this file or running `/remember` to capture recent changes.

---

**Total files loaded**: 5
**Stale files (>30 days)**: 1
```

## Staleness Detection

Files older than **30 days** trigger a warning:
- ⚠️ Yellow warning for database-schema.md, architecture.md
- 💡 Suggestion to update or use `/remember` to capture changes
- Helps prevent relying on outdated information

**Why 30 days?**
- Database schemas change ~monthly in active projects
- Architecture decisions are more stable but should be reviewed quarterly
- Domain concepts evolve but aren't completely stale after a month

## Error Handling

### Directory Not Found

```markdown
❌ **Directory `.claude/domain/` not found**

This project hasn't been initialized with domain context yet.

**Next Steps**:
1. Run `/init-microservice` to set up project structure
2. OR manually create `.claude/domain/` and copy templates from `.claude-memory/templates/`
3. Then run `/domain-context` again

**Templates available**:
- template-dev-commands.md
- template-domain-glossary.md
- template-database-schema.md
- template-architecture.md
- template-common-mistakes.md
```

### Empty Directory

```markdown
⚠️ **Directory `.claude/domain/` exists but contains no markdown files**

**Next Steps**:
1. Copy templates from `.claude-memory/templates/` to `.claude/domain/`
2. Customize each template with your project specifics
3. Run `/domain-context` again to load context

**Quick copy**:
```bash
cp /path/to/workspace-template/.claude-memory/templates/*.md .claude/domain/
```
```

### Empty Files

Files with no content are displayed with a note:
```markdown
## dev-commands.md
**Last Modified**: 1 day ago (2026-01-04)

_(File is empty - add your development commands here)_
```

## Benefits

- ✅ **One command** loads all project context (no more repeating explanations)
- ✅ **Persistent knowledge** across sessions
- ✅ **Staleness warnings** prevent using outdated information
- ✅ **Fast context refresh** when switching between projects
- ✅ **Onboarding tool** for new team members (and Claude!)

## After Loading

Once context is loaded, Claude has access to:
- All development commands (`uv run pytest`, `devspace run alembic-revision`, etc.)
- Database schema (tables, relationships, indexes)
- Domain terminology and business concepts
- Architecture decisions and patterns
- Common mistakes to avoid

You can reference this context in questions:
- "How do I run tests with coverage?" → Refers to dev-commands.md
- "What's the structure of the users table?" → Refers to database-schema.md
- "What does 'customer lifecycle' mean?" → Refers to domain-glossary.md

## Maintenance

**Keep context fresh**:
- Update `dev-commands.md` when adding new tools/scripts
- Update `database-schema.md` after EVERY migration ⚠️
- Update `domain-glossary.md` when new concepts emerge
- Update `architecture.md` when making design decisions
- Update `common-mistakes.md` after fixing interesting bugs

**Use `/remember` skill** (Day 9) to capture learnings automatically.

## Related Skills

- `/recall <query>` - Search for specific information in memory files
- `/remember` - Capture new learnings to memory files (Day 9)
- `/init-microservice` - Bootstrap new service with domain structure (Days 7-8)

---

**Tip**: Run this at the start of EVERY coding session for full context. It's fast and prevents having to explain commands, schema, or domain concepts repeatedly.

**Phase 2 Preview**: Database Schema MCP will replace the static `database-schema.md` with live schema introspection. This skill will integrate with that for real-time database context.
