---
description: Coordinate breaking API changes across repos with linked PRs
argument-hint: [--provider <service>] [--create-prs] [--cancel]
---

# Cross-Repo Change

Coordinate breaking API changes across multiple microservices with linked PRs, leveraging dependency analysis to identify affected services and create parallel worktrees for coordinated changes.

## Prerequisites

- Phase 7 dependency graph tools available
- `gh` CLI authenticated for PR creation
- Git worktree support (Git 2.5+)
- Multiple service repositories in workspace

## Usage

```bash
/cross-repo-change                    # Auto-detect breaking changes
/cross-repo-change --provider fastapi-template --change "Remove /users endpoint"
/cross-repo-change --create-prs       # Create PRs after agents complete
/cross-repo-change --cancel           # Cancel workflow and cleanup
```

## Arguments

- **--provider <service>**: Specify provider service (auto-detects if omitted)
- **--change <description>**: Manual change description
- **--create-prs**: Generate linked PRs after implementation
- **--cancel**: Cancel workflow, remove worktrees, terminate agents

## What It Does

### Phase 1: Change Detection

Detect API changes from git diff on OpenAPI spec:

```bash
# Check for changes in specs/openapi.json
git diff HEAD specs/openapi.json
```

Classifies changes as:
- **Breaking**: Removed/modified endpoints
- **Non-breaking**: Added endpoints

### Phase 2: Impact Analysis

Find affected services using Phase 7 tools:

```bash
# Get downstream consumers
./mcp-servers/dependency-graph-mcp/dependency-graph.sh get_downstream <provider>

# Check API contract compatibility
./mcp-servers/dependency-graph-mcp/dependency-graph.sh check_api_contract <provider> <consumer>

# Validate change safety
./mcp-servers/dependency-graph-mcp/dependency-graph.sh validate_change <provider> "<change>"
```

### Phase 3: Worktree Creation

Create isolated worktrees for parallel changes:

```bash
# Branch name: {change-id}-{date}
# Pattern: ../{service}-{branch-name}/

git -C ../fastapi-template worktree add ../fastapi-template-remove-users-2026-01-25/ -b remove-users-2026-01-25
git -C ../react-template worktree add ../react-template-remove-users-2026-01-25/ -b remove-users-2026-01-25
```

### Phase 4: Agent Spawning

Spawn background agents for coordinated implementation:

**Provider agent:**
```
Task: Implement breaking change
- Update specs/openapi.json
- Write migration guide
- Run tests
- Output <promise>PROVIDER_COMPLETE</promise>
```

**Consumer agents:**
```
Task: Update API calls to new contract
- Update fetch/httpx calls
- Run tests
- Verify integration
- Output <promise>CONSUMER_COMPLETE</promise>
```

### Phase 5: PR Generation

Create linked PRs using `gh` CLI:

```bash
gh pr create --draft \
  --title "Remove /users endpoint" \
  --body "Breaking change, see linked PRs..."
```

PR body includes:
- Change description
- Linked PR numbers
- Merge order (provider first, consumers follow)
- Migration guide link

### Phase 6: Merge Order

Calculate safe merge sequence:
1. Provider PR (breaking change)
2. Consumer PRs (topological sort by dependencies)

## Execution Steps

1. Use `Bash` tool to detect changes in current repo
2. Use Python script `.claude/scripts/cross_repo_change.py` for orchestration
3. Use Phase 7 dependency-graph tools for impact analysis
4. Use `Task` tool to spawn background agents
5. Use `gh` CLI for PR creation

## Error Handling

| Error | Response | Recovery |
|-------|----------|----------|
| No breaking changes | Info, exit | Nothing to coordinate |
| Affected service not found | Skip service, warn | Continue with found services |
| Worktree creation fails | Rollback all, error | Clean up partial worktrees |
| Agent spawn fails | Cancel workflow, error | Terminate agents, clean worktrees |
| PR creation fails | Warn, manual steps | User creates PRs manually |

## Rollback/Cancel

Cancel workflow and cleanup:

```bash
/cross-repo-change --cancel
```

Cleanup actions:
- Terminate background agents
- Remove worktrees (`git worktree remove`)
- Optionally delete branches
- Close draft PRs (manual)

## Integration

- Uses `/dependency-graph`, `/api-contract-check`, `/change-impact` (Phase 7)
- Uses `/feature-status` to monitor agents
- Uses `gh` CLI for PR operations (pre-approved)
- Follows `/feature-parallel` pattern for agent coordination

## Related Skills

- `/dependency-graph` - Analyze service dependencies
- `/api-contract-check` - Validate API compatibility
- `/change-impact` - Assess impact of changes
- `/feature-status` - Monitor parallel agent progress

---

**Tip**: Run dependency analysis first to understand impact before coordinating changes.

**Note**: Creates `.claude/.cross-repo-state.json` to track active coordinated changes.
