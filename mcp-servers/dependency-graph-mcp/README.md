# Dependency Graph MCP

CLI tool for analyzing service dependencies and impact analysis in the meta-work workspace.

## Features

- **Dependency Analysis**: Analyze Python imports, HTTP client calls, and TypeScript fetch patterns
- **Graph Construction**: Build a dependency graph showing service relationships
- **API Contract Checking**: Verify consumer services use only endpoints in provider's OpenAPI spec
- **Impact Analysis**: Understand which services are affected by changes
- **Change Validation**: Validate if proposed changes are safe before implementing

## Installation

The CLI is pre-installed at `mcp-servers/dependency-graph-mcp/dependency-graph.sh`.

Permissions are pre-approved in `.claude/settings.local.json`.

## Usage

### Analyze Dependencies

Build or refresh the dependency graph:

```bash
./mcp-servers/dependency-graph-mcp/dependency-graph.sh analyze_dependencies
./dependency-graph.sh analyze_dependencies --force  # Force re-analysis
./dependency-graph.sh analyze_dependencies --json   # JSON output
```

### Query Dependencies

```bash
# What does react-template depend on?
./dependency-graph.sh get_upstream react-template

# What depends on fastapi-template?
./dependency-graph.sh get_downstream fastapi-template
```

### API Contract Check

Verify that a consumer uses only endpoints available in the provider:

```bash
./dependency-graph.sh check_api_contract fastapi-template react-template
```

### Impact Analysis

```bash
# Find services affected by changes
./dependency-graph.sh find_affected fastapi-template

# Validate a specific change is safe
./dependency-graph.sh validate_change fastapi-template "remove /users endpoint"
```

## Architecture

```
dependency-graph-mcp/
├── dependency-graph.sh          # CLI entry point
├── lib/
│   ├── security.sh              # Service discovery, path validation
│   ├── cache.sh                 # Graph caching utilities
│   ├── python-analyzer.sh       # Python import + httpx detection
│   ├── typescript-analyzer.sh   # TypeScript import + fetch detection
│   └── graph-builder.sh         # Build dependency graph
├── handlers/
│   ├── analyze_dependencies.sh  # Full dependency scan
│   ├── get_upstream.sh          # Services this depends on
│   ├── get_downstream.sh        # Services that depend on this
│   ├── check_api_contract.sh    # Compare OpenAPI specs
│   ├── find_affected.sh         # Impact analysis
│   └── validate_change.sh       # Safety validation
├── .cache/                      # Cached analysis results
└── README.md
```

## Supported Services

| Service | Type | Analysis |
|---------|------|----------|
| fastapi-template | Python | Imports, httpx calls, database connections |
| react-template | TypeScript | Imports, fetch/fetchApi calls, package.json |
| postgres | Database | Target only (no code analysis) |

## Analysis Details

### Python Analysis

- **Imports**: Extracts `from X import Y` and `import X` statements
- **HTTP Calls**: Detects `httpx.get/post/...` and `client.get/post/...` patterns
- **Database**: Checks for asyncpg/SQLAlchemy usage, DATABASE_URL references

### TypeScript Analysis

- **Imports**: Extracts `import X from 'Y'` statements
- **Fetch Calls**: Detects `fetch()`, `fetchApi()`, `fetchApiFormData()` patterns
- **Package Dependencies**: Reads from package.json

### Dependency Types

- **http**: Service-to-service HTTP/REST calls
- **database**: Database connections

## Caching

Results are cached in `.cache/`:

- `dependency-graph.json`: Full graph with all edges
- `services/<service>/analysis.json`: Per-service analysis

Cache is invalidated when:
- Files in service directory are modified
- `--force` flag is used

## Skills

| Skill | Purpose |
|-------|---------|
| `/dependency-graph` | Analyze full graph |
| `/dependencies-upstream` | Show upstream deps |
| `/dependencies-downstream` | Show downstream deps |
| `/api-contract-check` | Check API compatibility |
| `/change-impact` | Analyze change impact |

## Example Output

### Dependency Graph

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

### Change Validation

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
