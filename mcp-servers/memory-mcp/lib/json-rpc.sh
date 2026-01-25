#!/usr/bin/env bash
# JSON-RPC utilities for MCP server

# Send a JSON-RPC response
json_rpc_response() {
    local id="$1"
    local result="$2"

    echo "{\"jsonrpc\": \"2.0\", \"id\": $id, \"result\": $result}"
}

# Send a JSON-RPC error
json_rpc_error() {
    local id="$1"
    local code="$2"
    local message="$3"

    echo "{\"jsonrpc\": \"2.0\", \"id\": $id, \"error\": {\"code\": $code, \"message\": $(echo "$message" | jq -Rs .)}}"
}

# Send a JSON-RPC notification (no id)
json_rpc_notification() {
    local method="$1"
    local params="$2"

    echo "{\"jsonrpc\": \"2.0\", \"method\": \"$method\", \"params\": $params}"
}
