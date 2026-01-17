---
name: simplify
description: Simplify code after implementation - reduce complexity, remove duplication
user_invocable: true
---

# Simplify Code

Spawn code-simplifier agent to reduce complexity and improve code maintainability.

## Usage

```
/simplify
```

Run after implementing features or completing code review fixes.

## What It Does

1. Identifies recently modified Python files
2. Spawns code-simplifier agent
3. Simplifies code:
   - Removes unnecessary complexity
   - Eliminates code duplication
   - Reduces over-engineering
   - Removes unused imports/variables
   - Flattens nested logic
4. Runs verification (ruff + mypy + tests)
5. Reports simplifications made

## When to Use

**After:**
- Feature implementation (before PR)
- Code review fixes (if complexity increased)
- Parallel agent work
- Refactoring sessions

**Before:**
- Running `/verify`
- Creating pull requests
- Deploying to production

## Example Output

```
Running code-simplifier on recently modified files...

Code Simplifier Report:

Modified Files (5):
- app/services/user_service.py (87 lines)
- app/api/routes/users.py (134 lines)
- app/utils/validators.py (45 lines)
- app/models/user.py (62 lines)
- tests/unit/services/test_user_service.py (215 lines)

Simplifications Applied:

app/services/user_service.py:
- Removed 3 unused imports (logging, json, Any)
- De-nested create_user function (4 levels → 1 level)
- Inlined _validate_email helper (single use)
- Reduced cyclomatic complexity from 12 to 6

app/api/routes/users.py:
- Merged create_user and create_admin into single endpoint with parameter
- Removed duplicate password hashing logic
- Simplified error handling (removed unnecessary try/except)

app/utils/validators.py:
- Removed AbstractValidator class (only one implementation)
- Inlined validation helper functions

Metrics:
- Lines of code: 543 → 471 (-72, -13.3%)
- Functions: 32 → 28 (-4)
- Cyclomatic complexity: avg 8.2 → 5.4

Verification:
✅ Ruff: 0 violations
✅ MyPy: 0 errors
✅ Tests: 47/47 passing (100%)

Status: Code simplified successfully
```

## Integration with Workflow

Called as part of commit workflow:

```
1. Feature implementation
2. /simplify (reduce complexity)
3. /verify (end-to-end validation)
4. Create PR
```

## Workflow

```mermaid
graph LR
    A[User runs /simplify] --> B[Collect modified files]
    B --> C[Spawn code-simplifier agent]
    C --> D[Agent analyzes complexity]
    D --> E[Apply simplifications]
    E --> F[Run ruff + mypy + tests]
    F --> G{All pass?}
    G -->|Yes| H[Report success]
    G -->|No| I[Revert simplification]
    I --> D
    H --> J[Done]
```

## Notes

- Simplifications are conservative - when unsure, agent doesn't change code
- All simplifications preserve functionality (verified by tests)
- Respects project coding standards (PYTHON-PATTERNS.md)
- Reports metrics: LOC reduction, complexity improvement

---

Reference `.claude/agents/code-simplifier.md` for detailed simplification rules.
