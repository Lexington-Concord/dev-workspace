---
description: Show memory statistics and health status
---

# Memory Summary

Display statistics about the memory system including entry counts, sync status, and federation configuration.

## Usage

```bash
/memory-summary
```

## Arguments

None required.

## When to Use

- Check how many entries are in the memory database
- Verify sync status between markdown files and SQLite
- Check federation configuration (if enabled)
- Diagnose memory system issues

## When NOT to Use

- Looking for specific information → Use `/recall`
- Want to see all context → Use `/domain-context`

## What It Does

1. **Checks Memory MCP availability**
   - If MCP is running, uses the `memory_summary` tool
   - If not, reports that memory database is not initialized

2. **Shows category counts**
   - commands: Number of command entries
   - domain: Number of domain glossary entries
   - database: Number of database schema entries
   - architecture: Number of architecture entries
   - mistakes: Number of common mistakes entries
   - patterns: Number of pattern entries

3. **Shows sync status**
   - Last sync timestamp
   - Number of files synced
   - Number of markdown files in `.claude/domain/`

4. **Shows database info**
   - Database file path
   - Database size

5. **Shows federation status**
   - Whether federation is enabled
   - Number of configured peers

## Output Format

```
=== Memory Summary ===

Categories:
  architecture   : 11 entries
  commands       : 13 entries
  database       : 3 entries
  domain         : 9 entries
  mistakes       : 5 entries
  patterns       : 7 entries

Total: 48 entries

Sync Status:
  Last sync: 2026-01-25 14:30:00
  Files synced: 5
  Markdown files: 5

Database: ./mcp-servers/memory-mcp/.cache/memory.db
Size: 156K

Federation:
  Enabled: false
  Peers: 0 configured
```

## Error Handling

### Memory MCP Not Running

```
Memory MCP server is not running.

To initialize memory:
1. Start the Memory MCP server in VSCode
2. Or run: ./mcp-servers/memory-mcp/handlers/memory_sync.sh '{}'

The memory system will auto-sync from .claude/domain/*.md files.
```

### Database Not Initialized

```
Status: Not initialized

Run '/recall' or '/remember' to initialize the database.
The database will be populated from markdown files in: .claude/domain/
```

## Implementation Notes

**Requires**: Memory MCP server running (uses `memory_summary` tool)

**Fallback**: If MCP unavailable, count markdown files manually using Glob tool

## Related Skills

- `/recall` - Search memory for specific information
- `/remember` - Add new entries to memory
- `/domain-context` - Load all memory files into conversation

---

**Tip**: Run `/memory-summary` after syncing to verify all files were processed correctly.
