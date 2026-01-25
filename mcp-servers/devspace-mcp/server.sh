#!/usr/bin/env bash
# DevSpace MCP Server - JSON-RPC stdio server for DevSpace/k8s operations
# Provides Claude with direct access to the local Kubernetes development environment

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Load libraries
source "$SCRIPT_DIR/lib/json-rpc.sh"
source "$SCRIPT_DIR/lib/security.sh"

# Configuration from environment
NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"
CLUSTER_NAME="${CLUSTER_NAME:-meta-workspace}"

# Tool definitions for MCP
TOOLS_JSON='[
  {
    "name": "devspace_status",
    "description": "Get cluster status: pods, deployments, and services",
    "inputSchema": {
      "type": "object",
      "properties": {},
      "required": []
    }
  },
  {
    "name": "devspace_logs",
    "description": "Get logs for a service",
    "inputSchema": {
      "type": "object",
      "properties": {
        "service": {
          "type": "string",
          "description": "Service name: backend, frontend, postgres, or postgres-mcp"
        },
        "lines": {
          "type": "integer",
          "description": "Number of lines to retrieve (default: 100, max: 500)"
        }
      },
      "required": ["service"]
    }
  },
  {
    "name": "devspace_sync_status",
    "description": "Get DevSpace sync and port-forward status",
    "inputSchema": {
      "type": "object",
      "properties": {},
      "required": []
    }
  },
  {
    "name": "devspace_restart",
    "description": "Restart a service pod",
    "inputSchema": {
      "type": "object",
      "properties": {
        "service": {
          "type": "string",
          "description": "Service to restart: backend, frontend, postgres, or postgres-mcp"
        }
      },
      "required": ["service"]
    }
  },
  {
    "name": "devspace_redeploy",
    "description": "Rebuild and redeploy a service",
    "inputSchema": {
      "type": "object",
      "properties": {
        "service": {
          "type": "string",
          "description": "Service to redeploy: backend, frontend, postgres, or postgres-mcp. Use 'all' for all services."
        }
      },
      "required": ["service"]
    }
  },
  {
    "name": "cluster_rebuild",
    "description": "Full cluster rebuild: tear down k3d and restart with devspace dev",
    "inputSchema": {
      "type": "object",
      "properties": {
        "confirm": {
          "type": "boolean",
          "description": "Must be true to confirm rebuild"
        }
      },
      "required": ["confirm"]
    }
  },
  {
    "name": "alembic_upgrade",
    "description": "Run pending database migrations",
    "inputSchema": {
      "type": "object",
      "properties": {},
      "required": []
    }
  },
  {
    "name": "alembic_revision",
    "description": "Generate a new migration file",
    "inputSchema": {
      "type": "object",
      "properties": {
        "message": {
          "type": "string",
          "description": "Migration description message"
        }
      },
      "required": ["message"]
    }
  },
  {
    "name": "alembic_history",
    "description": "Show migration history",
    "inputSchema": {
      "type": "object",
      "properties": {},
      "required": []
    }
  },
  {
    "name": "alembic_current",
    "description": "Show current migration revision",
    "inputSchema": {
      "type": "object",
      "properties": {},
      "required": []
    }
  },
  {
    "name": "container_exec",
    "description": "Execute a safe diagnostic command inside a container",
    "inputSchema": {
      "type": "object",
      "properties": {
        "service": {
          "type": "string",
          "description": "Service: backend or frontend"
        },
        "command": {
          "type": "string",
          "description": "Command to execute (allowed: ls, cat, head, tail, ps, env, whoami, pwd, find, grep, df, du)"
        }
      },
      "required": ["service", "command"]
    }
  },
  {
    "name": "kubectl_get",
    "description": "Get Kubernetes resources (fallback for raw k8s queries)",
    "inputSchema": {
      "type": "object",
      "properties": {
        "resource": {
          "type": "string",
          "description": "Resource type: pods, services, deployments, configmaps, secrets, events"
        },
        "name": {
          "type": "string",
          "description": "Specific resource name (optional)"
        },
        "output": {
          "type": "string",
          "description": "Output format: wide, yaml, json (default: wide)"
        }
      },
      "required": ["resource"]
    }
  },
  {
    "name": "fastapi_health",
    "description": "Check FastAPI service health: pod status, HTTP response, and timing",
    "inputSchema": {
      "type": "object",
      "properties": {
        "service": {
          "type": "string",
          "description": "Service to check (default: backend)"
        }
      },
      "required": []
    }
  }
]'

# Handle MCP protocol messages
handle_initialize() {
    local id="$1"
    json_rpc_response "$id" '{"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"devspace-mcp","version":"1.0.0"}}'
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
    if result=$(NAMESPACE="$NAMESPACE" CLUSTER_NAME="$CLUSTER_NAME" bash "$handler" "$arguments" 2>&1); then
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
