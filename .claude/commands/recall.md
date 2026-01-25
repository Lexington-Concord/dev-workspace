---
description: Search memory files for specific keywords
argument-hint: <search-query>
---

# Recall

Search across all `.claude/domain/*.md` files for specific keywords or phrases.

## Usage

```bash
/recall <search-query>
```

## Arguments

- **search-query**: Keyword or phrase to search for (required)

## Examples

```bash
# Search for database-related content
/recall postgres
/recall alembic

# Search for specific command
/recall "uv run pytest"

# Search for business term
/recall "MCP server"
/recall "customer lifecycle"

# Search for architecture pattern
/recall "service layer"
/recall FastAPI
```

## When to Use

- **Need specific information** quickly without reading all files
- **Can't remember which file** contains a concept
- **Want to see all mentions** of a term across memory
- **Looking for command syntax** (e.g., "how do I run tests?")
- **Finding architecture decisions** related to a topic
- **Checking if concept is documented** before asking

## When NOT to Use

- **Need all context** → Use `/domain-context` to load everything
- **Know which file** → Just read the specific file directly
- **Empty domain directory** → Populate memory files first
- **Very broad search** → Better to load full context with `/domain-context`

## What It Does

**If Memory MCP is running** (preferred):
1. Uses the `recall` MCP tool for FTS5 full-text search
2. Returns ranked results using BM25 scoring
3. Supports advanced queries: phrases, prefix*, AND/OR/NOT
4. Shows category, key, preview, and source file
5. Limits to **top 10 matches** by relevance

**Fallback (if MCP unavailable)**:
1. Uses Grep tool to search all `.claude/domain/*.md` files
2. Finds lines matching the search query (case-insensitive)
3. Shows **3 lines before and after** each match for context
4. Groups results by file
5. Limits to **top 10 matches** (most relevant first)
6. Highlights which file each match came from

## Output Format

```markdown
# Recall Results: "pytest"

## dev-commands.md

**Match 1:**
```
5: ### Testing
6: - `uv run pytest` - Run full test suite
7: - `uv run pytest -v` - Run tests with verbose output
8: - `uv run pytest --cov` - Run tests with coverage report
9:
```

**Match 2:**
```
15: - `devspace run alembic-revision "migration message"` - Create new migration
16:
17: ### Applying Migrations
18: - `devspace run alembic-upgrade head` - Apply all pending migrations
```

---

## domain-glossary.md

**Match 1:**
```
18: **Examples**:
19: - `/domain-context` - Load all domain files
20: - `/recall` - Search memory files
21: - `/init-microservice` - Bootstrap new service
```

---

**Summary:**
- Found **3 matches** across **2 files**
- Files searched: dev-commands.md, domain-glossary.md, database-schema.md
```

## Search Features

### Case-Insensitive

Searches are case-insensitive by default:
- `/recall pytest` matches "pytest", "Pytest", "PYTEST"
- `/recall MCP` matches "mcp", "MCP", "Mcp"

### Multi-Word Searches

Use quotes for multi-word phrases:
```bash
# Good - searches for exact phrase
/recall "uv run pytest"

# Without quotes - searches for "uv" OR "run" OR "pytest" separately
/recall uv run pytest
```

### Regex Support

Basic regex patterns work:
```bash
# Find any mention of alembic commands
/recall "alembic-.*"

# Find test or testing
/recall "test(ing)?"
```

## Result Limiting

- Shows **top 10 matches** by default
- If more matches exist, shows count of total matches
- Matches are grouped by file
- Context lines (3 before/after) help understand usage

### When Results are Limited

```markdown
# Recall Results: "user"

[... 10 matches shown ...]

---

**Summary:**
- Showing **10 of 23 total matches**
- Files searched: 5
- 💡 Narrow your search term for more specific results
```

## Error Handling

### No Matches Found

```markdown
# Recall Results: "nonexistent-term"

❌ **No matches found**

**Searched files**:
- dev-commands.md
- domain-glossary.md
- database-schema.md

**Suggestions**:
- Check spelling of search term
- Try synonyms or related terms
- Search for broader concepts
- Use `/domain-context` to browse all files
```

### Domain Directory Not Found

```markdown
❌ **Directory `.claude/domain/` not found**

Cannot search memory files because domain context hasn't been initialized.

**Next Steps**:
1. Run `/init-microservice` to set up project structure
2. OR manually create `.claude/domain/` and populate with memory files
3. Then run `/recall <query>` again
```

### Empty Domain Directory

```markdown
⚠️ **Directory `.claude/domain/` exists but contains no markdown files**

Cannot search empty directory.

**Next Steps**:
1. Copy templates from `.claude-memory/templates/`
2. Customize with your project specifics
3. Then run `/recall <query>` to search
```

## Use Cases

### Finding Commands

```bash
# How do I run tests?
/recall pytest

# How do I create a migration?
/recall alembic-revision

# How do I view logs?
/recall logs
```

### Finding Business Terms

```bash
# What does "customer lifecycle" mean?
/recall "customer lifecycle"

# Where is "authentication" mentioned?
/recall authentication
```

### Finding Architecture Patterns

```bash
# How do we handle errors?
/recall "error handling"

# What database do we use?
/recall postgres

# What's our service architecture?
/recall "service layer"
```

### Finding Gotchas

```bash
# Are there known issues with async?
/recall async

# What are common mistakes with migrations?
/recall migration

# Any N+1 query warnings?
/recall "N+1"
```

## Benefits

- ✅ **Fast** - grep-based search is instant
- ✅ **Contextual** - shows surrounding lines for understanding
- ✅ **Grouped** - results organized by file
- ✅ **Limited** - top 10 prevents overwhelming output
- ✅ **Simple** - no complex query syntax needed

## Comparison with `/domain-context`

| Feature | `/domain-context` | `/recall` |
|---------|-------------------|-----------|
| **Use case** | Load all context | Find specific info |
| **Output** | Full file contents | Matching sections only |
| **Speed** | Slower (more content) | Faster (filtered) |
| **When** | Start of session | During work |
| **Best for** | Full context | Quick lookups |

**Tip**: Use `/domain-context` at session start, then `/recall` for quick lookups during work.

## Implementation Note

**Dual implementation**:
- **Memory MCP**: SQLite + FTS5 full-text search with BM25 ranking (faster, ranked results)
- **Grep fallback**: Simple keyword search when MCP unavailable

To check if MCP is available, look for the `recall` tool in the MCP tools list. If present, use it. Otherwise, fall back to grep-based search.

**MCP Usage**:
```json
{
  "query": "pytest",
  "categories": ["commands", "architecture"],  // optional filter
  "limit": 10
}
```

## Related Skills

- `/domain-context` - Load all memory files into conversation
- `/remember` - Capture new learnings to memory files (Day 9)
- `/init-microservice` - Bootstrap new service with domain structure (Days 7-8)

---

**Tip**: Start broad, then narrow your search. If `/recall "database"` returns too many results, try `/recall "database migration"` instead.

**Pro Tip**: Keep search terms short and specific. "pytest" is better than "how do I run tests?" because it matches the actual command syntax in memory files.
