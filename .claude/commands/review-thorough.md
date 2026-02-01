---
description: Comprehensive cross-repo code review - scrutinize security, architecture, patterns, and quality
---

# Thorough Code Review

Deep, comprehensive code review with multi-agent analysis for critical or complex changes.

## When to Use

- **20+ files changed**
- **Cross-cutting changes** (multiple subsystems)
- **Security-sensitive** (auth, payments, data access)
- **Architecture changes** (new patterns, refactoring)
- **Pre-release reviews**

## Execution Strategy

**Multi-agent parallel review:**
- code-reviewer: Code quality and patterns
- architecture-reviewer: Design and structure
- performance-reviewer: Performance and optimization
- test-reviewer: Test quality and coverage
- security-reviewer (if available): Security analysis
- deployment-reviewer: If deployment configs changed
- sysadmin-reviewer: Scope alignment, DRY violations, operational concerns

## Execution Steps

### 1. Pre-Review Checks (MANDATORY)

```bash
# Zero violations required
ruff check .
mypy .

# 100% pass rate required
pytest --cov=app --cov-report=term-missing
```

**Any failures = CRITICAL BLOCKER**

### 2. Parallel Agent Review

Spawn specialized agents in parallel:

```python
# Spawn all relevant agents
Task(subagent_type="code-reviewer", run_in_background=True, ...)
Task(subagent_type="architecture-reviewer", run_in_background=True, ...)
Task(subagent_type="performance-reviewer", run_in_background=True, ...)
Task(subagent_type="test-reviewer", run_in_background=True, ...)
Task(subagent_type="sysadmin-reviewer", run_in_background=True, ...)  # Always for thorough

# If deployment configs changed:
Task(subagent_type="deployment-reviewer", run_in_background=True, ...)
```

### 3. Wait for All Agents

```python
# Block and wait for all agents to complete
results = []
for agent_id in agent_ids:
    results.append(TaskOutput(task_id=agent_id, block=True))
```

### 4. Integration Testing (MANDATORY)

**After all review agents complete, run integration-tester:**

```python
# Run integration tests on combined changes
Task(subagent_type="integration-tester", ...)
```

integration-tester will:
- Run full test suite on integrated code
- Run mypy across all modified files
- Check for API contract breaks between agents
- Verify cross-agent consistency (no conflicts)
- Detect circular dependencies introduced

**Critical:** Parallel agents may make compatible changes in isolation that conflict when integrated.

### 5. Consolidate Findings

- Merge findings from all agents
- Deduplicate overlapping issues
- Cross-reference related findings
- **Include integration test results**
- Organize by severity
- Add cross-cutting observations

### 6. Generate Comprehensive Report

Include:
- Arch itecture overview
- Security analysis
- Performance analysis
- Test coverage analysis
- All findings by severity
- Summary table

## Output Format

```markdown
# Code Review: [Feature/PR Title]

## Review Scope

- **Files**: N files, ~X lines changed
- **Focus**: [security, architecture, performance, etc.]
- **Risk**: [low, medium, high]

## Architecture Review

### Design Decisions
- [Key architectural changes]
- [New patterns introduced]
- [Dependencies added/modified]

### Concerns
- [Architecture issues]

## Security Review

### [Category]
- [Security findings]

## Performance Review

### [Category]
- [Performance findings]

## Test Coverage

### [Category]
- [Test quality findings]

## Findings by Severity

### 🚨 Critical Issues (Must Fix Before Merge)

#### [Issue Title]
- **Files**: [affected files]
- **Problem**: [Description]
- **Impact**: [Critical impact]
- **Fix**: [Required changes]

### ⚠️ Major Concerns (Should Fix Before Merge)

#### [Issue Title]
- **Files**: [list]
- **Problem**: [Description]
- **Impact**: [Affects quality/maintainability]
- **Fix**: [Recommended changes]

### ℹ️ Low Priority (Nice to Fix)

- **[Issue]**: [Description]

## Summary

| Aspect | Status | Details |
|--------|--------|---------|
| **Linting** | ✅/❌ | X violations |
| **Types** | ✅/❌ | X errors |
| **Tests** | ✅/❌ | X/Y passing |
| **Coverage** | ✅/⚠️ | X% |
| **Security** | ✅/⚠️ | [Status] |
| **Performance** | ✅/⚠️ | [Status] |

**Status**: 🚨 BLOCKED / ⚠️ CHANGES NEEDED / ✅ READY

**Next Steps**: [What to do]
```

---

**Key principle:** Leave no stone unturned. Use all available specialized agents.
