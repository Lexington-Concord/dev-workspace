---
description: Show services that a given service depends on
---

# Upstream Dependencies

Show what services a given service depends on (its upstream dependencies).

## Usage

```bash
/dependencies-upstream react-template     # What does react-template depend on?
/dependencies-upstream fastapi-template   # What does backend depend on?
```

## What It Does

1. Queries the cached dependency graph
2. Finds all edges where the specified service is the source
3. Returns the list of target services with evidence

## Example Output

```
=== Upstream Dependencies for react-template ===

Services that react-template depends on:

  → fastapi-template (http)
    Evidence: src/api/client.ts
```

## CLI Tool

```bash
./mcp-servers/dependency-graph-mcp/dependency-graph.sh get_upstream react-template
```

## Prerequisites

Run `/dependency-graph` first to build the graph.
