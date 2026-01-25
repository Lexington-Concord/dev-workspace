# Execute Plan Phase

Execute decomposed plan phases one at a time with controlled concurrency.

## Usage

```bash
# Auto-detect plan and execute first pending phase
/execute-plan

# Execute specific phase
/execute-plan "Phase 1: Setup Infrastructure"

# Preview without executing
/execute-plan --dry-run --phase "Phase 2"

# List available phases
/execute-plan --list

# Force execution (override in-progress check)
/execute-plan "Phase 1" --force
```

## What This Command Does

1. **Resolves phase** from decomposed sub-plans or main plan content
2. **Extracts tasks** from phase (checkboxes, subsections, task lists)
3. **Updates frontmatter** to mark phase "in_progress"
4. **Outputs execution plan** with agent spawn instructions
5. **Claude follows plan** to spawn agents, monitor progress, run tests
6. **Generates handoff** when phase completes

## Workflow

### Step 1: Decompose Plan (if needed)

```bash
/decompose-plan --sync
```

### Step 2: Execute First Phase

```bash
/execute-plan "Phase 1: Setup"
```

**Output includes:**
- Phase validation and task extraction
- Execution plan with agent instructions (JSON)
- Workflow steps for Claude to follow

### Step 3: Claude Spawns Agents

Claude (not the script) spawns background agents using Task tool:

```python
# For each task in execution plan
Task(
    prompt="Execute task: Create database schema\n\nContext: ...",
    run_in_background=True,
    model="sonnet"
)
```

### Step 4: Monitor Progress

Agents work autonomously. Claude can:
- Check agent status with TaskOutput
- Update frontmatter with agent IDs
- Track progress in current_phase

### Step 5: Integration Testing

After ALL agents complete, Claude runs:
- ✅ `pytest` (100% pass required)
- ✅ `mypy` (0 errors required)
- ✅ `ruff check` (0 violations required)

**CRITICAL**: Never run mypy in parallel with agents (type cache conflicts)

### Step 6: Complete Phase

```bash
$HOME/.claude/scripts/execute_plan.py ~/.claude/plans/my-plan/main.md --complete completed
```

Updates frontmatter:
- Marks phase "completed"
- Adds to execution_history
- Clears current_phase

### Step 7: Generate Handoff

```bash
$HOME/.claude/scripts/generate_phase_handoff.py ~/.claude/plans/my-plan/main.md
```

Creates `.handoffs/phase-{name}-{timestamp}.md` with:
- Execution summary
- Agent results
- Test results
- Next phase suggestion
- Resumption prompt

### Step 8: Next Phase

Manual handoff between phases:

```bash
/clear
/execute-plan "Phase 2: Core Implementation"
```

## Phase Resolution

### Decomposed Sub-Plans (Preferred)

After `/decompose-plan`, phases resolve to sub-plan files:

```
~/.claude/plans/my-project/
├── main.md
├── implementation/
│   ├── phase-1-setup.md          ← Resolved here
│   └── phase-2-core.md
└── verification/
    └── phase-3-testing.md
```

### Inline Phases (Fallback)

If no sub-plans, searches main.md for "## Phase N:" sections:

```markdown
## Phase 1: Setup Infrastructure

- [ ] Create database schema
- [ ] Setup API structure
```

## Options

### `--phase NAME`
Specify phase explicitly (bypasses auto-detection).

### `--list`
List all available phases and exit.

### `--dry-run`
Preview execution without updating frontmatter.

### `--force`
Override existing in-progress phase check.

### `--update-agents AGENT_IDS`
Helper to update frontmatter with agent IDs (comma-separated).

### `--complete STATUS`
Helper to mark phase complete (completed | blocked | failed).

## Frontmatter Tracking

### During Execution

```yaml
current_phase:
  name: "Phase 1: Setup Infrastructure"
  sub_plan_id: "phase-1-setup"
  status: "in_progress"
  started: "2026-01-19T10:00:00+00:00"
  agent_ids: ["agent-abc123", "agent-def456"]
  tasks_total: 4
  tasks_completed: 0
```

### After Completion

```yaml
current_phase: {}  # Cleared

execution_history:
  - phase: "Phase 1: Setup Infrastructure"
    started: "2026-01-19T10:00:00+00:00"
    completed: "2026-01-19T11:30:00+00:00"
    status: "completed"
    agents_spawned: 4
    tasks_total: 4
    tasks_completed: 4
    handoff_path: ".handoffs/phase-1-setup-20260119-1130.md"
```

## Integration with Session Tracking

### Session Handoffs Include Phase Context

When `/session-done` runs during phase execution:

```markdown
## Active Phase Execution

- Phase: Phase 1: Setup Infrastructure
- Started: 2026-01-19T10:00:00+00:00
- Agents spawned: 4
- Progress: 2/4 tasks complete

Agent IDs: agent-abc123, agent-def456
```

### Plan Markers

Always use plan markers for reliable auto-detection:

```
📍 Working on: my-project
```

## Error Handling

### Phase Not Found

```
❌ Phase not found: "Phase 1"

Available phases:
  - Phase 1: Setup Infrastructure (implementation/phase-1-setup.md)
  - Phase 2: Core Implementation (implementation/phase-2-core.md)
```

### Phase Already In Progress

```
❌ Phase already in progress: Phase 1: Setup Infrastructure
   Started: 2026-01-19T10:00:00+00:00

   Complete or cancel current phase first
   Or use --force to override
```

### No Tasks Found

```
❌ No tasks found in phase content
   Phase must contain checkboxes, subsections, or task lists
```

### Integration Tests Failed

```
❌ Integration tests failed!

✗ Failures:
  - Pytest: 3/24 failing
  - MyPy: 8 errors

Phase marked as "blocked"
```

## Best Practices

1. **Decompose first**: Use `/decompose-plan` before executing
2. **One phase at a time**: Don't run multiple phases in parallel
3. **Manual handoffs**: Use `/clear` between phases to avoid context bloat
4. **Plan markers**: Always add `📍 Working on: plan-name` todo
5. **Integration testing**: Always run tests before marking complete
6. **Session tracking**: Use `/session-done` to capture progress

## Parallel Execution Constraints

From CLAUDE.md:

- **Max 6 agents** for lightweight tasks
- **Max 3-4 agents** for heavyweight tasks (pytest, builds)
- **Never run mypy in parallel** with agents or other mypy instances
- **OK to parallelize**: ruff, pytest (with proper isolation)

## Troubleshooting

### Plan File Not Found

**Solution**: Add plan marker or specify explicitly:
```bash
/execute-plan --plan ~/.claude/plans/my-project/main.md
```

### Tasks Not Extracted

**Cause**: Phase has no checkboxes, subsections, or task lists

**Solution**: Add tasks to phase content:
```markdown
## Phase 1: Setup

- [ ] Create database schema
- [ ] Setup API structure
```

### Agents Not Spawning

**Cause**: Only Claude can spawn agents (not Python scripts)

**Solution**: Claude must follow execution plan instructions manually

### Integration Tests Not Running

**Cause**: Tests must be run by Claude after agents complete

**Solution**: Follow Step 4 in Phase Execution Workflow

## Examples

### Complete Workflow

```bash
# 1. Decompose plan
/decompose-plan --sync

# 2. Execute first phase
/execute-plan "Phase 1: Setup"

# 3. (Claude spawns agents, monitors, tests)

# 4. Complete phase
$HOME/.claude/scripts/execute_plan.py ~/.claude/plans/my-project/main.md --complete completed

# 5. Generate handoff
$HOME/.claude/scripts/generate_phase_handoff.py ~/.claude/plans/my-project/main.md

# 6. Next phase (new session)
/clear
/execute-plan "Phase 2: Core Implementation"
```

### Dry Run

```bash
/execute-plan "Phase 1: Setup" --dry-run
```

**Shows:**
- Phase resolution
- Extracted tasks
- Execution plan
- No frontmatter updates

### List Phases

```bash
/execute-plan --list
```

**Output:**
```
Available phases in my-project/main.md:

  - Phase 1: Setup Infrastructure
    Path: implementation/phase-1-setup.md
    Type: sub-plan

  - Phase 2: Core Implementation
    Path: implementation/phase-2-core.md
    Type: sub-plan
```

## See Also

- `/decompose-plan` - Decompose plan into phases
- `/session-done` - Wrap up work session
- `SESSION_TRACKING.md` - Session tracking documentation
- `CLAUDE.md` - Parallel execution constraints
