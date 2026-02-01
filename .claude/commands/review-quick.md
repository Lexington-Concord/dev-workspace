---
description: Quick inline code review for small PRs (<5 files, <200 lines)
---

# Quick Code Review

Perform a fast, focused code review for small pull requests.

## When to Use

- **1-4 files changed**
- **< 200 lines of code**
- **Straightforward changes** (bug fixes, small features, simple refactoring)

## When NOT to Use

- 5+ files → use `/review-standard`
- 200+ lines → use `/review-standard`
- Complex architecture changes → use `/review-thorough`

## Execution Steps

1. **Check changed files**
2. **Run linting** (zero violations required)
3. **Run type checking** (zero errors required)
4. **Run tests** (100% pass rate required)
5. **Review code** inline for:
   - Logic errors
   - Security issues
   - Missing error handling
   - Code smells
6. **Quick sysadmin check** (no agent delegation - keep it fast):
   - Scope alignment: Are all changes related to the stated task?
   - DRY violations: Any obvious config/value duplication?
   - Kitchen-sink: Any "while I'm here" additions?
7. **Report findings** using quick format (no praise, only actionable issues)

## Linting & Type Checks (MANDATORY)

```bash
# Must pass with zero violations
ruff check .
mypy .

# Must pass with 100% rate
pytest
```

**If any checks fail:** Report as CRITICAL BLOCKER

## Output Format

### If no issues:
```markdown
# Code Review: [PR Title]

## Status
✅ No issues found. Ready to merge.

- Ruff: ✅ 0 violations
- MyPy: ✅ 0 errors
- Tests: ✅ X/X passing
```

### If issues found:
```markdown
# Code Review: [PR Title]

## Findings

### [Issue Title]
- **File**: `path/to/file.py:123`
- **Problem**: [What is wrong]
- **Fix**: [Specific action]

### [Issue Title]
- **File**: `path/to/file.py:456`
- **Problem**: [What is wrong]
- **Fix**: [Specific action]

## Status
- ❌ Ruff: X violations
- ✅ MyPy: 0 errors
- ⚠️ Tests: X/Y passing
```

---

**Key principle:** Only report actionable problems. No summaries, praise, or fluff.
