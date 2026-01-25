---
description: Analyze full service dependency graph
---

# Dependency Graph

Build or refresh the service dependency graph showing all inter-service dependencies.

## Usage

```bash
/dependency-graph                # Analyze all services
/dependency-graph --force        # Force re-analysis (ignore cache)
/dependency-graph --json         # Output in JSON format
```

## What It Does

1. Discovers all services in the workspace (fastapi-template, react-template, postgres)
2. Analyzes Python imports and httpx/HTTP client calls
3. Analyzes TypeScript imports and fetch() calls
4. Detects database connections
5. Builds a dependency graph with edges and evidence

## Output Includes

- **Services**: All registered services with their types
- **Dependencies**: Source → Target relationships with evidence
- **Timestamp**: When the graph was last updated

## Example Output

```
=== Dependency Graph Summary ===

Services:
  - fastapi-template (python)
  - react-template (typescript)
  - postgres (database)

Dependencies:
  - fastapi-template → postgres (database)
  - react-template → fastapi-template (http)

Last updated: 2026-01-24T21:34:24-05:00
```

## CLI Tool

```bash
./mcp-servers/dependency-graph-mcp/dependency-graph.sh analyze_dependencies
```
