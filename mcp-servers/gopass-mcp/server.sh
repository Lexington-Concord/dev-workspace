#!/usr/bin/env bash
# Gopass MCP Server - JSON-RPC stdio server for secret management
# Provides Claude with secure access to gopass password store

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Load libraries
source "$SCRIPT_DIR/lib/json-rpc.sh"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/masking.sh"

# Configuration from environment
CACHE_DIR="${CACHE_DIR:-$SCRIPT_DIR/.cache}"

# Ensure cache directory exists
mkdir -p "$CACHE_DIR"

# Tool definitions for MCP
TOOLS_JSON='[
  {
    "name": "list_secrets",
    "description": "List available secret paths from gopass store",
    "inputSchema": {
      "type": "object",
      "properties": {
        "prefix": {
          "type": "string",
          "description": "Filter secrets by path prefix (e.g., dev/, staging/)"
        }
      },
      "required": []
    }
  },
  {
    "name": "get_secret",
    "description": "Retrieve a secret value. Masked by default unless unsafe=true.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "path": {
          "type": "string",
          "description": "Secret path (e.g., dev/db/postgres_password)"
        },
        "unsafe": {
          "type": "boolean",
          "description": "Show unmasked secret value (default: false)"
        }
      },
      "required": ["path"]
    }
  },
  {
    "name": "set_secret",
    "description": "Create or update a secret. Automatically commits to git.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "path": {
          "type": "string",
          "description": "Secret path to create/update"
        },
        "value": {
          "type": "string",
          "description": "Secret value"
        },
        "force": {
          "type": "boolean",
          "description": "Overwrite existing secret without confirmation (default: false)"
        }
      },
      "required": ["path", "value"]
    }
  },
  {
    "name": "generate_secret",
    "description": "Generate a new random password and store it",
    "inputSchema": {
      "type": "object",
      "properties": {
        "path": {
          "type": "string",
          "description": "Secret path to store generated password"
        },
        "length": {
          "type": "integer",
          "description": "Password length (default: 32)"
        },
        "symbols": {
          "type": "boolean",
          "description": "Include symbols (default: true)"
        }
      },
      "required": ["path"]
    }
  }
]'

# Handle MCP protocol messages
handle_initialize() {
    local id="$1"
    json_rpc_response "$id" '{"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"gopass-mcp","version":"1.0.0"}}'
}

handle_tools_list() {
    local id="$1"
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
    if result=$(CACHE_DIR="$CACHE_DIR" bash "$handler" "$arguments" 2>&1); then
        json_rpc_response "$id" "{\"content\": [{\"type\": \"text\", \"text\": $(echo "$result" | jq -Rs .)}]}"
    else
        json_rpc_response "$id" "{\"content\": [{\"type\": \"text\", \"text\": $(echo "Error: $result" | jq -Rs .)}], \"isError\": true}"
    fi
}

# Main loop - read JSON-RPC messages from stdin
main() {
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
