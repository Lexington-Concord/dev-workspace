---
description: Standard code review (5-20 files) with selective agent delegation
---

# Standard Code Review

Comprehensive code review for medium-sized PRs with selective agent delegation for specialized concerns.

## When to Use

- **5-20 files changed**
- **200-1000 lines of code**
- **Typical feature work** (new endpoints, services, refactoring)

## When NOT to Use

- <5 files → use `/review-quick`
- 20+ files or complex changes → use `/review-thorough`

## Execution Strategy

1. **Direct review** for straightforward code
2. **Delegate to specialized agents** for:
   - Complex architecture changes → architecture-reviewer
   - Performance concerns → performance-reviewer
   - Test quality issues → test-reviewer
   - Deployment configs → deployment-reviewer

## Execution Steps

### 1. Pre-Review Checks (MANDATORY)

```bash
# Zero violations required
ruff check .
mypy .

# 100% pass rate required
pytest --cov=app
```

**Any failures = CRITICAL BLOCKER**

### 2. Code Review

**Review directly for:**
- Logic errors
- Security vulnerabilities
- Missing error handling
- Code quality (SOLID, DRY, naming)
- Type safety

**Delegate to agents when:**
- Architecture complexity needs deep analysis
- Performance optimization required
- Test coverage extensive and needs quality review
- Deployment configuration changes present

### 3. Selective Agent Delegation

**Only spawn agents for specialized concerns:**

```python
# If significant architecture changes:
Task(subagent_type="architecture-reviewer", ...)

# If performance-critical code:
Task(subagent_type="performance-reviewer", ...)

# If test quality concerns:
Task(subagent_type="test-reviewer", ...)

# If config/DevSpace changes OR refactoring/architectural changes:
Task(subagent_type="sysadmin-reviewer", ...)
```

**When to use sysadmin-reviewer:**
- DevSpace configuration changes (`devspace.yaml`, `services.yaml`)
- Kubernetes manifests or deployment configs
- Refactoring that spans multiple files
- Changes that touch shared infrastructure
- Any PR where scope alignment is questionable

**Don't spawn agents for:**
- Simple code quality issues (review directly)
- Minor changes
- Issues you can identify inline

### 4. Integration Testing (if parallel fixes)

**If review agents implement fixes in parallel:**

```python
# After parallel fix agents complete
Task(subagent_type="integration-tester", ...)
```

integration-tester will:
- Run full test suite on integrated code
- Run mypy on all modified files
- Check for API contract breaks
- Verify no conflicts between agents' fixes

### 5. Consolidate Findings

- Combine your findings with agent findings
- Deduplicate issues
- Organize by severity (Critical, Major, Low)
- Include integration test results (if run)
- Format using standard output format

## Output Format

```markdown
# Code Review: [PR Title]

## Findings by Severity

### 🚨 Critical Issues (Must Fix)

#### [Issue Title]
- **File**: `path/to/file.py:123`
- **Problem**: [What is wrong]
- **Impact**: [Why it matters]
- **Fix**: [Specific action]

### ⚠️ Major Concerns (Should Fix)

#### [Issue Title]
- **File**: `path/to/file.py:456`
- **Problem**: [What is wrong]
- **Impact**: [Why it matters]
- **Fix**: [Specific action]

### ℹ️ Low Priority (Nice to Fix)

- **[Area]**: [Description and recommendation]

## Summary

- **Files reviewed**: N
- **Findings**: X critical, Y major, Z low
- **Tests**: X/Y passing
- **Linting**: Status
- **Status**: 🚨 BLOCKED / ⚠️ NEEDS CHANGES / ✅ READY
```

---

**Key principle:** Balance speed and thoroughness. Delegate only when necessary.
