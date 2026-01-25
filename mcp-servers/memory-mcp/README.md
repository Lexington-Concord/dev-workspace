# Memory MCP Server

A Model Context Protocol (MCP) server that provides fast, indexed search over persistent knowledge with optional federation for cross-workspace sharing.

## Features

- **FTS5 Full-Text Search**: Fast, ranked search using SQLite's FTS5 extension
- **Hybrid Storage**: Markdown files as source of truth, SQLite for indexing
- **Backward Compatible**: Existing `/recall` and `/remember` skills continue working
- **Federation**: Optional cross-workspace memory sharing via HTTP REST
- **Privacy Controls**: Category-level sharing policies, default private

## Quick Start

### 1. VSCode MCP Panel

The Memory MCP server is configured in `.vscode/mcp.json`. Start it from the VSCode MCP panel.

### 2. Manual Start

```bash
# The server reads from stdin (JSON-RPC protocol)
./server.sh
```

### 3. Initialize Database

The database is auto-initialized on first query. To manually sync:

```bash
DB_PATH="./mcp-servers/memory-mcp/.cache/memory.db" \
MEMORY_DIR=".claude/domain" \
./handlers/memory_sync.sh '{}'
```

## MCP Tools

| Tool | Description |
|------|-------------|
| `remember` | Store a memory entry (SQLite + optionally markdown) |
| `recall` | FTS5 search with BM25 ranking |
| `forget` | Remove entry from index |
| `memory_summary` | Statistics and health check |
| `memory_sync` | Sync markdown files to SQLite |
| `federation_query` | Search across federated peers |
| `federation_status` | Show federation configuration |

## Directory Structure

```
memory-mcp/
├── server.sh              # JSON-RPC MCP server
├── lib/
│   ├── json-rpc.sh       # JSON-RPC utilities
│   ├── security.sh       # Category validation
│   ├── sqlite.sh         # SQLite operations (via Python)
│   ├── sync.sh           # Markdown parsing
│   └── federation.sh     # Federation client
├── handlers/
│   ├── remember.sh       # Store memory
│   ├── recall.sh         # Search memories
│   ├── forget.sh         # Delete memory
│   ├── memory_summary.sh # Statistics
│   ├── memory_sync.sh    # Sync markdown
│   ├── federation_query.sh    # Federated search
│   └── federation_status.sh   # Federation config
├── federation_server.py  # HTTP REST server for federation
├── federation.json.template  # Example federation config
└── .cache/
    └── memory.db         # SQLite database
```

## Usage Examples

### Search Memories

```json
{"name": "recall", "arguments": {"query": "pytest", "limit": 10}}
```

Response:
```
=== Memory Search Results ===

Query: pytest

--- Results ---

[1] [commands] Python Environment
    Source: .claude/domain/dev-commands.md
    - `uv run pytest` - Run full test suite...

[2] [domain] New Tool: pytest-xdist
    Source: .claude/domain/domain-glossary.md
    Parallel test execution plugin for pytest...

---
Found 2 result(s)
```

### Store Memory

```json
{"name": "remember", "arguments": {
  "category": "patterns",
  "key": "Test Pattern",
  "value": "Always use AAA pattern: Arrange, Act, Assert",
  "update_markdown": false
}}
```

### Get Statistics

```json
{"name": "memory_summary", "arguments": {}}
```

Response:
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
  Markdown files: 4

Database: ./mcp-servers/memory-mcp/.cache/memory.db
Size: 136K

Federation:
  Enabled: false
  Peers: 0 configured
```

## Federation

### Enable Federation

1. Copy the template:
   ```bash
   cp federation.json.template ~/.claude/federation.json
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
   python3 federation_server.py --port 9876
   ```

### Federation Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /v1/health` | Health check |
| `GET /v1/memory/search?q=<query>` | Search memories |
| `GET /v1/memory/categories` | List shared categories |
| `GET /v1/memory/entry/<category>/<key>` | Get specific entry |

### Privacy Controls

- **Default**: All categories are private
- **Explicit sharing**: List categories in `sharing.categories` with `"shared"` policy
- **Entry-level**: Add `<!-- private -->` comment to exclude specific entries
- **Sync direction**:
  - `pull`: Query peer but don't share back
  - `push`: Share to peer but don't query
  - `both`: Bidirectional sharing

## Categories

| Category | Source File | Default Sharing |
|----------|-------------|-----------------|
| `commands` | `dev-commands.md` | private |
| `domain` | `domain-glossary.md` | private |
| `database` | `database-schema.md` | private |
| `architecture` | `architecture.md` | private |
| `mistakes` | `common-mistakes.md` | private |
| `patterns` | `patterns.md` | private |

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `MEMORY_DIR` | `.claude/domain` | Directory with markdown files |
| `CACHE_DIR` | `./mcp-servers/memory-mcp/.cache` | SQLite cache directory |
| `DB_PATH` | `$CACHE_DIR/memory.db` | SQLite database path |
| `FEDERATION_CONFIG` | `~/.claude/federation.json` | Federation config path |

## Dependencies

- Python 3.8+ (with sqlite3 module)
- jq (for JSON parsing in shell)
- curl (for federation queries)

## Troubleshooting

### Database not initialized

```bash
# Manually initialize and sync
DB_PATH="./mcp-servers/memory-mcp/.cache/memory.db" \
./handlers/memory_sync.sh '{}'
```

### FTS5 not available

The server automatically falls back to LIKE queries if FTS5 is unavailable.

### Federation connection failed

1. Check peer URL is correct
2. Verify peer's federation server is running
3. Check firewall allows the port
4. Verify categories are shared on peer

## Related Skills

- `/recall` - Search memory (uses this MCP when available)
- `/remember` - Add memory entry (updates SQLite index)
- `/memory-summary` - Show statistics
- `/domain-context` - Load all memory files

## License

This is free and unencumbered software released into the public domain.
