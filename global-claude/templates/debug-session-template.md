---
started: [TIMESTAMP]
status: active
project: [OPTIONAL_PROJECT_NUMBER]
---

# Debug Session: [DATE TIME]

## Issues

### Issue 1: [Brief title]
- **Status**: investigating
- **Attempts**: 1
- **Context**: [Optional initial context]

<!-- Add more issues as encountered -->

## Running Agents

_No agents running._

<!-- When agents are spawned, add entries like:
- Agent abc123: Investigating Issue 2
- Agent def456: Root cause analysis for Issue 3
-->

---

## Field Reference

### Issue Statuses

| Status | Meaning |
|--------|---------|
| `investigating` | Currently looking at this issue |
| `fixed` | Issue resolved |
| `deferred` | Captured context, will fix later |
| `escalated` | Spawned background agent to investigate |

### Issue Fields

| Field | Description |
|-------|-------------|
| **Status** | Current issue status (required) |
| **Attempts** | Number of fix attempts made |
| **Time Spent** | Approximate time spent on issue |
| **Root Cause** | Identified root cause (if known) |
| **Fix** | What was done to fix (for fixed issues) |
| **Context** | Additional context about the issue |
| **Blocker** | Why issue was deferred (for deferred issues) |
| **Agent ID** | ID of escalated agent (for escalated issues) |

### Example Fixed Issue

```markdown
### Issue 1: API returns 500 on empty request
- **Status**: fixed
- **Attempts**: 1
- **Time Spent**: ~5 min
- **Root Cause**: Missing null check in request parser
- **Fix**: Added validation in api/parser.py:42
```

### Example Deferred Issue

```markdown
### Issue 2: Race condition in async handler
- **Status**: deferred
- **Attempts**: 2
- **Context**: Sporadic failures under high load
- **Blocker**: Requires load testing setup, time-constrained
```

### Example Escalated Issue

```markdown
### Issue 3: Memory leak in long-running process
- **Status**: escalated
- **Attempts**: 1
- **Context**: GC not collecting certain objects
- **Agent ID**: agent_xyz789
```
