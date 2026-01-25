# Memory System Guide

The adaptive memory system provides persistent context across Claude Code sessions. Never re-explain dev commands, database schema, or domain concepts again.

## Overview

Memory is stored in two complementary layers:

| Layer | Storage | Purpose |
|-------|---------|---------|
| **Markdown Files** | `.claude/domain/*.md` | Source of truth, human-readable, git-tracked |
| **SQLite + FTS5** | `mcp-servers/memory-mcp/.cache/memory.db` | Fast semantic search with BM25 ranking |

---

## Memory Files

### Standard Categories

| File | Purpose | Update Frequency |
|------|---------|------------------|
| `dev-commands.md` | Development commands reference | When adding tools/scripts |
| `domain-glossary.md` | Business terms and concepts | When concepts change |
| `database-schema.md` | Database structure snapshot | After every migration |
| `architecture.md` | Design decisions and patterns | When architecture evolves |
| `common-mistakes.md` | Lessons learned, gotchas | After fixing non-obvious bugs |

### File Locations

```
.claude/
└── domain/                    # Per-project memory
    ├── dev-commands.md
    ├── domain-glossary.md
    ├── database-schema.md
    ├── architecture.md
    └── common-mistakes.md

.claude-memory/
└── templates/                 # Templates for new services
    ├── template-dev-commands.md
    ├── template-domain-glossary.md
    ├── template-database-schema.md
    ├── template-architecture.md
    └── template-common-mistakes.md
```

---

## Core Skills

### `/domain-context` - Load All Context

Loads all `.claude/domain/*.md` files into the conversation.

```
/domain-context
```

**Use when:**
- Starting a new coding session
- Need full project context
- Working on unfamiliar area

**Output includes:**
- File contents with headers
- Last-modified timestamps
- Staleness warnings (>30 days old)

---

### `/recall` - Search Memory

Fast full-text search using SQLite FTS5.

```
/recall "database migration"
/recall "pytest fixtures"
/recall "user authentication"
```

**Features:**
- BM25 ranking for relevance
- Searches across all categories
- Shows source file and context

**Example output:**
```
=== Memory Search Results ===

Query: pytest

--- Results ---

[1] [commands] Python Environment
    Source: .claude/domain/dev-commands.md
    - `uv run pytest` - Run full test suite...

[2] [domain] Testing Tools
    Source: .claude/domain/domain-glossary.md
    pytest-xdist for parallel execution...

---
Found 2 result(s)
```

---

### `/remember` - Capture Learning

Store insights discovered during development.

```
/remember "The user service requires email validation on create"
```

**Prompts for:**
- Category (commands, database, domain, architecture, mistakes)
- Key (short identifier)
- Value (the insight)

**Options:**
- `update_markdown: true` - Also append to markdown file
- `update_markdown: false` - SQLite only (default)

---

### `/memory-summary` - Statistics

Check memory health and statistics.

```
/memory-summary
```

**Output:**
```
=== Memory Summary ===

Categories:
  architecture   : 11 entries
  commands       : 13 entries
  database       : 3 entries
  domain         : 9 entries

Total: 36 entries

Sync Status:
  Last sync: 2026-01-25 14:30:00
  Files synced: 4

Database: ./mcp-servers/memory-mcp/.cache/memory.db
Size: 136K

Federation:
  Enabled: false
  Peers: 0 configured
```

---

## Keeping Memory Fresh

### Best Practices

**DO:**
- Update `dev-commands.md` when adding new tools/scripts
- Update `database-schema.md` after EVERY migration
- Run `/domain-context` at start of each session
- Use `/remember` to capture learnings as you go
- Review staleness warnings from `/domain-context`

**DON'T:**
- Let files go stale for months
- Ignore staleness warnings
- Forget to document new patterns
- Skip updating after schema changes

### Staleness Detection

`/domain-context` warns if files are >30 days old:

```
⚠️  WARNING: database-schema.md is 45 days old
    Consider updating after recent migrations
```

---

## Syncing Markdown to SQLite

Memory files are automatically synced to SQLite for fast search.

### Manual Sync

```bash
# Via skill
/memory-summary  # Shows last sync time

# Via CLI
DB_PATH="./mcp-servers/memory-mcp/.cache/memory.db" \
MEMORY_DIR=".claude/domain" \
./mcp-servers/memory-mcp/handlers/memory_sync.sh '{}'
```

### Sync Behavior

- Parses markdown sections into individual entries
- Extracts category from filename
- Indexes with FTS5 for fast search
- Preserves section structure

---

## Federation (Cross-Workspace Sharing)

Enable memory sharing across workspaces or team members.

### Enable Federation

1. Copy the template:
   ```bash
   cp mcp-servers/memory-mcp/federation.json.template ~/.claude/federation.json
   ```

2. Edit `~/.claude/federation.json`:
   ```json
   {
     "enabled": true,
     "listen_port": 9876,
     "peers": [
       {
         "name": "team-workspace",
         "url": "http://192.168.1.50:9876",
         "categories": ["patterns", "commands"],
         "sync_direction": "pull"
       }
     ],
     "sharing": {
       "default": "private",
       "categories": {
         "patterns": "shared",
         "commands": "shared"
       }
     }
   }
   ```

3. Start the federation server:
   ```bash
   python3 mcp-servers/memory-mcp/federation_server.py --port 9876
   ```

### Federation Skills

```
# Search across federated peers
/recall "pattern query" --federated

# Check federation status
/memory-summary  # Shows federation config
```

### Privacy Controls

- **Default**: All categories are private
- **Explicit sharing**: List categories in `sharing.categories`
- **Entry-level**: Add `<!-- private -->` to exclude specific entries
- **Sync direction**:
  - `pull`: Query peer but don't share back
  - `push`: Share to peer but don't query
  - `both`: Bidirectional sharing

### Federation Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /v1/health` | Health check |
| `GET /v1/memory/search?q=<query>` | Search memories |
| `GET /v1/memory/categories` | List shared categories |
| `GET /v1/memory/entry/<category>/<key>` | Get specific entry |

---

## Git Workflow

### Union Merge Strategy

Memory files use union merge to automatically combine changes:

```gitattributes
.claude/domain/*.md merge=union
.claude-memory/templates/*.md merge=union
```

**How it works:**
- Two developers modify same file → git keeps BOTH changes
- No manual conflict resolution for append-only content
- Perfect for command lists, glossary entries, mistake logs

### Best Practices

1. **Pull before editing**: `git pull` to get latest
2. **Append when possible**: Add new content at end of sections
3. **One concept per commit**: Easier to review merged content
4. **Review after merge**: Check that union merge produced sensible results

---

## Custom Memory Files

Add any `.md` file to `.claude/domain/` and it will be:
- Loaded by `/domain-context`
- Indexed by `/recall`
- Git-tracked with union merge

**Example custom files:**
- `api-patterns.md` - API design patterns
- `deployment-notes.md` - Deployment procedures
- `vendor-integrations.md` - Third-party service notes

---

## Troubleshooting

### "Directory `.claude/domain/` not found"

```bash
# Create directory and copy templates
mkdir -p .claude/domain
cp .claude-memory/templates/*.md .claude/domain/
```

### "Files are stale (>30 days old)"

Review and update the indicated files. Pay special attention to `database-schema.md` after migrations.

### "Cannot find information with /recall"

- Information not documented yet → use `/remember`
- Using wrong search terms → try synonyms
- File doesn't exist → check `.claude/domain/` setup
- Database not synced → run `/memory-summary`

### FTS5 Not Available

The server automatically falls back to LIKE queries if FTS5 is unavailable. Install a SQLite version with FTS5 for best performance.

### Federation Connection Failed

1. Check peer URL is correct
2. Verify peer's federation server is running
3. Check firewall allows the port
4. Verify categories are shared on peer

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Claude Code Session                       │
│                                                              │
│  /domain-context ──▶ Read all .claude/domain/*.md           │
│  /recall ──────────▶ Memory MCP ──▶ SQLite FTS5             │
│  /remember ────────▶ Memory MCP ──▶ SQLite + optional .md   │
│                                                              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     Memory MCP Server                        │
│                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐   │
│  │ Markdown     │───▶│ Sync Engine  │───▶│ SQLite FTS5  │   │
│  │ .claude/     │    │              │    │ .cache/      │   │
│  │ domain/*.md  │    │ memory_sync  │    │ memory.db    │   │
│  └──────────────┘    └──────────────┘    └──────────────┘   │
│                                                    │         │
│                                                    ▼         │
│                                          ┌──────────────┐   │
│                                          │ Federation   │   │
│                                          │ HTTP REST    │   │
│                                          └──────────────┘   │
│                                                    │         │
└────────────────────────────────────────────────────┼─────────┘
                                                     │
                                                     ▼
                                          ┌──────────────────┐
                                          │ Peer Workspaces  │
                                          │ via HTTP REST    │
                                          └──────────────────┘
```

---

## Related Documentation

- [GETTING-STARTED.md](GETTING-STARTED.md) - Quick setup guide
- [MCP-SETUP.md](MCP-SETUP.md) - MCP server configuration
- [.claude-memory/README.md](.claude-memory/README.md) - Template details
- [mcp-servers/memory-mcp/README.md](mcp-servers/memory-mcp/README.md) - Server implementation
