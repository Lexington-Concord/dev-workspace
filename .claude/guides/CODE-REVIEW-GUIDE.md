# Code Review Standards

## Code Review Conducting Standards

**MANDATORY requirements for all code reviews:**

### Linting and Type Checking are Non-Negotiable

**Before approving ANY code:**
1. Run `ruff check` - **ZERO violations allowed**
2. Run `mypy` - **ZERO type errors allowed**
3. Run test suite - **100% pass rate required**

**If code has linting or type errors:**
- DO NOT approve the code
- DO NOT mark findings as "non-blocking" or "style issues"
- DO NOT call them "warnings" or "acceptable"
- DO report as **CRITICAL BLOCKER**
- DO require fixes before merge
- DO only allow suppressions (`# noqa`, `# type: ignore`) with user's explicit written approval and well-documented justification

**When ruff/mypy violations are found during review:**
1. Identify ALL violations
2. Determine if violations can be fixed (preferred) or MUST be suppressed
3. If suppression required:
   - Ask for user approval BEFORE proceeding
   - Provide detailed justification in inline comment
   - Verify requirement is truly unavoidable
4. Default response: "Code fails linting/type checks - requires fixes before approval"

**Never say:**
- "These are non-blocking"
- "Style violations are acceptable"
- "Can suppress with noqa"
- "Minor linting issues"

**Always say:**
- "Ruff violations found - must be fixed before merge"
- "Type errors detected - blocking"
- "No suppressions without explicit approval and documentation"

## Code Review Report Format

**CRITICAL: Code reviews should contain ONLY actionable problems and fixes. Zero praise, zero summaries, zero fluff.**

### FORBIDDEN Content (NEVER include these):
- "Positive Notes", "Strengths", "Good Practices", "Well Done"
- "Agent Findings Summary", "Overview", "Summary"
- "Overall Assessment", "Overall Recommendation", "Conclusion"
- Any praise: "great job", "well structured", "nicely implemented", "excellent"
- Preambles: "This code review analyzes...", "I found the following..."
- Acknowledgments: "The code is generally good but...", "Overall solid with..."
- Redundant severity explanations: "These are critical because..."

### If there are findings (output ONLY this):

```
# Code Review: [PR Title/Feature Name]

## Findings by Severity

### Critical Issues (Must Fix)

#### [Issue Title]
- **File**: `path/to/file.py:123`
- **Problem**: [What is wrong]
- **Impact**: [Why it matters]
- **Fix**: [Specific action to resolve]

### Major Concerns (Should Fix)

#### [Issue Title]
- **File**: `path/to/file.py:456`
- **Problem**: [What is wrong]
- **Impact**: [Why it matters]
- **Fix**: [Specific action to resolve]

### Low Priority (Will Fix)

- **[Issue/Area]**: [What to consider]
```

### If there are NO findings (output ONLY this):

```
# Code Review: [PR Title/Feature Name]

## Status

No issues found. Code passes all checks:
- Ruff: 0 violations
- MyPy: 0 type errors
- Tests: 100% passing

Ready to merge.
```

**If you include any praise, summaries, or non-actionable content, the review is WRONG.**

---

# Code Review Implementation Protocol

When implementing code review feedback:

## 1. Complete Reading Required
- **Read the ENTIRE code review document** before starting implementation
- Look for sections marked CRITICAL, BLOCKER, or similar priority indicators
- Identify ALL review items (count them explicitly)

## 2. Clarifying Questions First
- **Identify all review items** and ask clarifying questions of the user BEFORE implementing
- Questions to ask:
  - Scope confirmation (implement all or subset?)
  - Resource constraints (database setup, API access, etc.)
  - Dependencies on other work

## 3. Implementation Standards
- **Complete all review items. Every time.** If it's in the review, it's getting fixed.
- Prioritize CRITICAL/BLOCKER items first
- Never declare "ready to commit" unless:
  - 100% test pass rate
  - Zero broken tests
  - All CRITICAL issues resolved
  - All review items completed

## 4. Verification Steps
1. Run full test suite with coverage
2. Verify 100% pass rate
3. Run mypy after agent executions complete
4. Check all CRITICAL items resolved
5. Confirm all review items implemented

## 5. Communication Standards
- Be brutally honest about implementation status
- Report actual test pass rates (e.g., "24/25 passing" not "ready to commit")
- Identify any skipped items explicitly with user approval
- Never minimize broken tests or incomplete work
