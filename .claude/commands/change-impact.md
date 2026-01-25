---
description: Analyze impact of changes to a service
---

# Change Impact Analysis

Understand which services would be affected by changes to a given service.

## Usage

```bash
/change-impact fastapi-template                         # Find affected services
/change-impact fastapi-template "remove /users endpoint"  # Validate specific change
```

## Commands

### find_affected

Find all services that depend on a given service:

```bash
./mcp-servers/dependency-graph-mcp/dependency-graph.sh find_affected fastapi-template
```

### validate_change

Validate if a specific change is safe:

```bash
./mcp-servers/dependency-graph-mcp/dependency-graph.sh validate_change fastapi-template "remove /users endpoint"
```

## Example Output (find_affected)

```
=== Impact Analysis for fastapi-template ===

Services affected by changes to fastapi-template:

  🟢 react-template (impact: low, uses ~2 endpoints)

Overall impact level: low
```

## Example Output (validate_change)

```
=== Change Safety Validation ===

Service: fastapi-template
Proposed change: remove /users endpoint

Change analysis:
  Type: remove_endpoint
  Affected endpoint: /users
  Risk level: high

❌ Change is UNSAFE

Affected services:
  - react-template

Recommendations:
  • Mark endpoint as deprecated before removal
  • Update affected services: react-template
  • Add migration guide for consumers
```

## Impact Levels

- 🟢 **Low**: Service uses few endpoints (<5)
- 🟡 **Medium**: Service uses moderate endpoints (5-10)
- 🔴 **High**: Service uses many endpoints (>10)

## Prerequisites

Run `/dependency-graph` first to build the graph.
