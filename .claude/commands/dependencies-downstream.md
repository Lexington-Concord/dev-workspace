---
description: Show services that depend on a given service
---

# Downstream Dependencies

Show what services depend on a given service (its downstream dependencies).

## Usage

```bash
/dependencies-downstream fastapi-template   # What depends on backend?
/dependencies-downstream postgres           # What depends on database?
```

## What It Does

1. Queries the cached dependency graph
2. Finds all edges where the specified service is the target
3. Returns the list of source services with evidence

## Example Output

```
=== Downstream Dependencies for fastapi-template ===

Services that depend on fastapi-template:

  ← react-template (http)
    Evidence: src/api/client.ts
```

## CLI Tool

```bash
./mcp-servers/dependency-graph-mcp/dependency-graph.sh get_downstream fastapi-template
```

## Prerequisites

Run `/dependency-graph` first to build the graph.
