---
description: Execute a feature plan with parallel agents
argument-hint: <feature-description>
---

# Parallel Feature Implementation

Break down a feature into parallel tasks, create worktrees, and execute with multiple agents simultaneously.

## Usage

```bash
/feature-parallel <feature-description>
```

## Arguments

- **feature-description**: Description of the feature to implement (required)

## What It Does

1. **Analyzes feature** and breaks into independent tasks
2. **Creates worktrees** for each parallel task
3. **Spawns agents** to work on tasks simultaneously
4. **Monitors progress** across all agents
5. **Reports status** when agents complete

## Example

```bash
/feature-parallel "Add user authentication system with email verification"
```

**Result:**
- Worktree 1: Agent implements auth models and database
- Worktree 2: Agent implements email verification service
- Worktree 3: Agent implements API endpoints
- Worktree 4: Agent writes tests

All work happens in parallel!

## Execution Steps

### 1. Planning Phase

- Analyzes feature requirements
- Identifies independent subtasks
- Determines optimal parallelization strategy
- Creates execution plan

### 2. Worktree Creation

```bash
# Creates worktrees for each task
git worktree add ../repo-auth-models auth-models
git worktree add ../repo-auth-email auth-email
git worktree add ../repo-auth-api auth-api
git worktree add ../repo-auth-tests auth-tests
```

### 3. Agent Spawning

Spawns background agents:

```python
Task(prompt="Implement auth models", run_in_background=True)
Task(prompt="Implement email service", run_in_background=True)
Task(prompt="Implement API endpoints", run_in_background=True)
Task(prompt="Write comprehensive tests", run_in_background=True)
```

### 4. Progress Monitoring

Checks agent status periodically:
- Tasks completed
- Files changed
- Tests passing
- Blockers encountered

### 5. Results Collection

When all agents finish:
- Collects results from each worktree
- Reports what was implemented
- Identifies integration points
- Suggests merge order

### 6. Integration Testing (MANDATORY)

**After all parallel agents complete:**

```python
# Run integration-tester on combined work
Task(subagent_type="integration-tester", ...)
```

integration-tester will:
- Run full test suite on integrated code
- Run mypy across all modified files
- Check for API contract breaks between agents
- Verify cross-agent consistency
- Catch integration bugs

**Critical:** Agents work independently. Integration bugs only appear when changes combine.

## After Completion

1. **Integration testing passes** → Use `/feature-merge` to integrate
2. **Integration testing fails** → Fix conflicts, re-test, then merge

## Best Practices

**Good candidates for parallelization:**
- Independent features/modules
- Frontend + backend simultaneously
- Multiple API endpoints
- Tests while implementing features

**Not good for parallelization:**
- Highly interdependent tasks
- Sequential requirements (A must finish before B starts)
- Single files requiring multiple changes

## Limitations

- **Max 6 parallel agents** (resource constraints)
- **Tasks must be independent** (no shared file conflicts)
- **Integration verification required** after completion

---

**Tip:** For simpler tasks, use standard implementation. This is for genuinely parallel work.
