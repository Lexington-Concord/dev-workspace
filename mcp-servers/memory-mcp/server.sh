#!/usr/bin/env bash
# Memory MCP Server - JSON-RPC stdio server for memory operations
# Provides Claude with fast, indexed search over persistent knowledge

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Load libraries
source "$SCRIPT_DIR/lib/json-rpc.sh"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/sqlite.sh"
source "$SCRIPT_DIR/lib/sync.sh"

# Configuration from environment
MEMORY_DIR="${MEMORY_DIR:-.claude/domain}"
CACHE_DIR="${CACHE_DIR:-$SCRIPT_DIR/.cache}"

# Export for child scripts
export MEMORY_DIR CACHE_DIR

# Tool definitions for MCP
TOOLS_JSON='[
  {
    "name": "remember",
    "description": "Store a memory entry. Writes to SQLite index and optionally to source markdown file.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "category": {
          "type": "string",
          "enum": ["commands", "domain", "database", "architecture", "mistakes", "patterns"],
          "description": "Memory category"
        },
        "key": {
          "type": "string",
          "description": "Unique identifier/title for this memory"
        },
        "value": {
          "type": "string",
          "description": "Content to remember"
        },
        "update_markdown": {
          "type": "boolean",
          "description": "Also append to source markdown file (default: true)"
        }
      },
      "required": ["category", "key", "value"]
    }
  },
  {
    "name": "recall",
    "description": "Search memories using full-text search with ranking. Supports phrases, prefix*, AND/OR/NOT.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "query": {
          "type": "string",
          "description": "Search query (supports: phrases in quotes, prefix*, AND/OR/NOT)"
        },
        "categories": {
          "type": "array",
          "items": {"type": "string"},
          "description": "Filter to specific categories (default: all)"
        },
        "limit": {
          "type": "integer",
          "description": "Max results to return (default: 10, max: 50)"
        },
        "include_federated": {
          "type": "boolean",
          "description": "Also search federated peers (default: false)"
        }
      },
      "required": ["query"]
    }
  },
  {
    "name": "forget",
    "description": "Remove a memory entry from the index. Does NOT delete from source markdown by default.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "category": {
          "type": "string",
          "description": "Memory category"
        },
        "key": {
          "type": "string",
          "description": "Key of memory to forget"
        },
        "delete_from_markdown": {
          "type": "boolean",
          "description": "Also remove from source markdown (default: false, not yet implemented)"
        }
      },
      "required": ["category", "key"]
    }
  },
  {
    "name": "memory_summary",
    "description": "Get memory statistics: entry counts per category, sync status, database health.",
    "inputSchema": {
      "type": "object",
      "properties": {},
      "required": []
    }
  },
  {
    "name": "memory_sync",
    "description": "Sync markdown files to SQLite database. Run after manually editing memory files.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "file": {
          "type": "string",
          "description": "Specific file to sync (optional, syncs all if not provided)"
        }
      },
      "required": []
    }
  },
  {
    "name": "federation_query",
    "description": "Search memories across federated peers. Requires federation to be enabled in ~/.claude/federation.json",
    "inputSchema": {
      "type": "object",
      "properties": {
        "query": {
          "type": "string",
          "description": "Search query"
        },
        "peers": {
          "type": "array",
          "items": {"type": "string"},
          "description": "Specific peers to query (default: all enabled peers)"
        },
        "categories": {
          "type": "array",
          "items": {"type": "string"},
          "description": "Filter to specific categories"
        },
        "limit": {
          "type": "integer",
          "description": "Max results per peer (default: 10)"
        }
      },
      "required": ["query"]
    }
  },
  {
    "name": "federation_status",
    "description": "Get federation status: enabled/disabled, configured peers, sharing policies",
    "inputSchema": {
      "type": "object",
      "properties": {},
      "required": []
    }
  }
]'

# Handle MCP protocol messages
handle_initialize() {
    local id="$1"
    json_rpc_response "$id" '{"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"memory-mcp","version":"1.0.0"}}'
}

handle_tools_list() {
    local id="$1"
    # Compact TOOLS_JSON to single line
    local compact_tools
    compact_tools=$(echo "$TOOLS_JSON" | jq -c '.')
    json_rpc_response "$id" "{\"tools\":$compact_tools}"
}

handle_tools_call() {
    local id="$1"
    local tool_name="$2"
    local arguments="$3"

    local result
    local handler="$SCRIPT_DIR/handlers/${tool_name}.sh"

    if [[ ! -f "$handler" ]]; then
        json_rpc_error "$id" -32601 "Unknown tool: $tool_name"
        return
    fi

    # Execute handler with arguments
    if result=$(MEMORY_DIR="$MEMORY_DIR" CACHE_DIR="$CACHE_DIR" bash "$handler" "$arguments" 2>&1); then
        json_rpc_response "$id" "{\"content\": [{\"type\": \"text\", \"text\": $(echo "$result" | jq -Rs .)}]}"
    else
        json_rpc_response "$id" "{\"content\": [{\"type\": \"text\", \"text\": $(echo "Error: $result" | jq -Rs .)}], \"isError\": true}"
    fi
}

# Main loop - read JSON-RPC messages from stdin
main() {
    # Initialize database on startup
    if ! db_exists; then
        init_db
        # Auto-sync from markdown files on first run
        sync_all "$MEMORY_DIR" >/dev/null 2>&1 || true
    fi

    while IFS= read -r line; do
        [[ -z "$line" ]] && continue

        local method id params
        method=$(echo "$line" | jq -r '.method // empty')
        id=$(echo "$line" | jq -r '.id // empty')
        params=$(echo "$line" | jq -c '.params // {}')

        case "$method" in
            "initialize")
                handle_initialize "$id"
                ;;
            "notifications/initialized")
                # No response needed for notification
                ;;
            "tools/list")
                handle_tools_list "$id"
                ;;
            "tools/call")
                local tool_name arguments
                tool_name=$(echo "$params" | jq -r '.name')
                arguments=$(echo "$params" | jq -c '.arguments // {}')
                handle_tools_call "$id" "$tool_name" "$arguments"
                ;;
            "ping")
                json_rpc_response "$id" '{}'
                ;;
            *)
                if [[ -n "$id" ]]; then
                    json_rpc_error "$id" -32601 "Method not found: $method"
                fi
                ;;
        esac
    done
}

main
