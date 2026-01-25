# CI Runner

CLI tool providing test, lint, and type-check operations for Python and TypeScript projects.

## Overview

This CLI enables Claude Code to run CI tools without manual command execution, supporting both:
- **Python** (fastapi-template): pytest, ruff, mypy
- **TypeScript** (react-template): Vitest, Biome, tsc

## Tools

| Tool | Description | Parallel-Safe |
|------|-------------|---------------|
| `run_tests` | Run tests with coverage | Yes |
| `run_lint` | Run linter | Yes |
| `run_typecheck` | Run type checker | Python: **No**, TypeScript: Yes |
| `ci_status` | Quick summary from cache | Yes |
| `coverage_report` | Coverage gap analysis | Yes |

## Usage

### Via CLI (Recommended for Claude Code)

```bash
./mcp-servers/ci-runner-mcp/ci-runner.sh <tool> <service_path> [options]

# Examples
./mcp-servers/ci-runner-mcp/ci-runner.sh ci_status fastapi-template
./mcp-servers/ci-runner-mcp/ci-runner.sh run_lint fastapi-template      # auto-fixes
./mcp-servers/ci-runner-mcp/ci-runner.sh run_lint react-template --no-fix  # check only
./mcp-servers/ci-runner-mcp/ci-runner.sh run_tests react-template
./mcp-servers/ci-runner-mcp/ci-runner.sh run_typecheck fastapi-template
```

**Options:**
- `--no-fix` - Skip auto-fix (run_lint only, fix is default)
- `--no-parallel` - Disable parallel execution (run_tests only)
- `--no-coverage` - Skip coverage report (run_tests only)

## Template Support

### Python (fastapi-template)

| Operation | Command | Threshold |
|-----------|---------|-----------|
| Tests | `uv run pytest -n auto --cov` | 90% coverage |
| Lint | `uv run ruff check` | 0 violations |
| Types | `uv run mypy` | 0 errors |

### TypeScript (react-template)

| Operation | Command | Threshold |
|-----------|---------|-----------|
| Tests | `npm run test:coverage` | 80% coverage |
| Lint | `npm run lint` (Biome) | 0 violations |
| Types | `npm run typecheck` (tsc) | 0 errors |

## Parallel Execution Warning

**Python mypy is NOT parallel-safe** due to type caches. When running multiple agents:
- Run `run_typecheck` on Python serially (one at a time)
- TypeScript `tsc` can run in parallel

## Caching

Results are cached in `.cache/{service}/`:
- `last-test-run.json`
- `last-lint-run.json`
- `last-typecheck-run.json`

Use `ci_status` tool to view cached results without re-running tools.

## Architecture

```
ci-runner-mcp/
├── ci-runner.sh        # CLI entry point
├── lib/
│   ├── security.sh     # Path validation
│   └── parsers.sh      # Output parsing & caching
├── handlers/
│   ├── run_tests.sh
│   ├── run_lint.sh
│   ├── run_typecheck.sh
│   ├── ci_status.sh
│   └── coverage_report.sh
├── .cache/             # Cached results
└── README.md
```

## PostToolUse Hook Integration

The `.claude/hooks/auto-format.sh` hook provides automatic feedback:
- Runs on every Edit/Write to Python or TypeScript files
- Auto-fixes safe violations
- **Blocks** when unfixable issues remain (exit 1)
- Forces agents to fix issues before continuing

## Dependencies

- `jq` - JSON parsing
- `uv` - Python package manager (for fastapi-template)
- `npm` - Node package manager (for react-template)
