# Plan Format Validation Script

Validates plan files against the format specification defined in [plan-file-format-spec.md](../docs/formats/plan-file-format-spec.md).

## Location

```
global-claude/scripts/validate_plan_format.py
```

## Purpose

Ensures plan files conform to the standardized format, catching:
- Missing or invalid frontmatter fields
- Incorrect phase header levels
- Non-standard checkbox formats
- Directory structure violations
- Deprecated patterns (in strict mode)

## Usage

### Basic Validation

```bash
# Validate a single plan
python3 validate_plan_format.py ~/.claude/plans/my-project/main.md

# Validate with JSON output
python3 validate_plan_format.py plan.md --json

# Strict mode (checks deprecated patterns)
python3 validate_plan_format.py plan.md --strict
```

### Batch Validation

```bash
# Validate all plans
find ~/.claude/plans -name "main.md" -exec python3 validate_plan_format.py {} \;

# Validate all plans with JSON output
find ~/.claude/plans -name "main.md" -exec python3 validate_plan_format.py {} --json \;
```

### In Pre-Commit Hook

```bash
# Add to .git/hooks/pre-commit
changed_plans=$(git diff --cached --name-only | grep "\.md$")
for plan in $changed_plans; do
    python3 ~/.claude/scripts/validate_plan_format.py "$plan" || exit 1
done
```

## Exit Codes

- `0` - Valid (no errors)
- `1` - Invalid (format errors found)

## Validation Rules

### Frontmatter

**Required fields for implementation plans:**
- `plan_type` (must be "implementation" or "sub_plan")
- `status` (must be one of: draft, in_progress, blocked, completed, abandoned)
- `created` (format: YYYY-MM-DD)

**Type validation:**
- `current_phase` can be string OR object
- YAML must parse without errors
- Frontmatter must be enclosed in `---` delimiters

### Phase Headers

**Valid format:**
```markdown
## Phase 1: Setup and Configuration
## Phase 2: Implementation
```

**Invalid formats:**
```markdown
# Phase 1: Wrong Level    ❌ (H1 - should be H2)
### Phase 1: Wrong Level  ❌ (H3+ - use sub-plan file)
## Phase One: Wrong       ❌ (must use number)
## Setup Phase            ❌ (missing "Phase N:")
```

### Checkboxes

**Valid format:**
```markdown
- [ ] Pending task
- [x] Completed task
```

**Invalid formats:**
```markdown
1. [ ] Invalid numbered checkbox  ❌
- [?] Invalid marker               ❌
- [v] Invalid marker               ❌
```

### Directory Structure

**Implementation plans:**
- Must be in directory structure: `plan-name/main.md`
- Warning if loose file (should be epic instead)

**Epic plans:**
- Must be loose file: `plan-name.md`
- Warning if in directory structure (should be implementation instead)

### Deprecated Patterns (--strict only)

**Strikethrough unchecked:**
```markdown
- [ ] ~~Cancelled task~~  ⚠️ Use - [x] ~~task~~ instead
```

**Subsection tasks:**
```markdown
#### 1.1 Task description  ⚠️ Use standard checkboxes instead
```

## Output Formats

### Human-Readable

```
======================================================================
Plan Format Validation: main.md
======================================================================

✓ Valid

Warnings (2):
  [phase_header] No phase headers found (## Phase N: Name)
  [directory_structure] Implementation plans should use directory structure (plan-name/main.md)

======================================================================
```

### JSON

```json
{
  "valid": false,
  "file": "/path/to/plan.md",
  "errors": [
    {
      "line": 5,
      "column": 1,
      "rule": "frontmatter",
      "message": "Missing required frontmatter field: status",
      "severity": "error"
    }
  ],
  "warnings": [
    {
      "line": 12,
      "column": 1,
      "rule": "phase_header",
      "message": "Phase headers must be H2 (##), not H3+ (###). Use sub-plan files for sub-phases.",
      "severity": "warning"
    }
  ]
}
```

## Examples

### Valid Implementation Plan

```markdown
---
plan_id: minimal-example
plan_type: implementation
status: in_progress
created: 2026-01-28
---

# Minimal Plan Example

## Phase 1: Implementation

- [ ] Task one
- [ ] Task two

## Verification

- [ ] Verify tasks complete
```

**Result:** ✅ Valid

### Invalid Implementation Plan

```markdown
---
plan_id: invalid-example
plan_type: root
status: wrong_status
---

# Invalid Example

# Phase 1: Wrong Level

1. [ ] Invalid checkbox
```

**Errors:**
- Invalid plan_type value: root
- Invalid status value: wrong_status
- Phase headers must be H2, not H1
- Use standard checkbox format, not numbered lists

## Integration

### With CI/CD

```yaml
# .github/workflows/validate-plans.yml
name: Validate Plans
on: [push, pull_request]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Validate plan files
        run: |
          find ~/.claude/plans -name "main.md" | while read plan; do
            python3 validate_plan_format.py "$plan" || exit 1
          done
```

### With Pre-Commit Framework

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: validate-plan-format
        name: Validate Plan Format
        entry: python3 ~/.claude/scripts/validate_plan_format.py
        language: system
        files: '\.md$'
        pass_filenames: true
```

## Error Reference

### frontmatter

- Missing required frontmatter field
- Invalid YAML syntax
- Frontmatter missing closing delimiter
- Invalid field type (e.g., current_phase must be string or object)

### phase_header

- Phase headers at wrong level (not H2)
- No phase headers found (warning)

### checkbox

- Invalid checkbox format (numbered lists, wrong markers)

### directory_structure

- Implementation plan not in directory structure
- Epic plan in directory structure

### epic_metadata

- Missing inline metadata (**Status**, **Created**)

### deprecated

- Deprecated patterns detected (strict mode only)

## Related Documentation

- [Plan File Format Spec](../docs/formats/plan-file-format-spec.md) - Complete format specification
- [Frontmatter Fields Reference](../docs/formats/frontmatter-fields-reference.md) - Field documentation
- [validate_plan_standard.py](validate_plan_standard.py) - Content quality validation

## Differences from validate_plan_standard.py

| Feature | validate_plan_format.py | validate_plan_standard.py |
|---------|-------------------------|---------------------------|
| **Purpose** | Format compliance | Content quality |
| **Checks** | Structure, syntax, types | Context, verification, paths |
| **Scoring** | Binary (valid/invalid) | 0-100 points |
| **Use Case** | Pre-commit, CI/CD | Planning best practices |

**When to use each:**
- `validate_plan_format.py`: Enforce format standards before commit
- `validate_plan_standard.py`: Assess plan quality and completeness

## Maintenance

### Adding New Validations

1. Add validation method to `PlanFormatValidator` class
2. Call from `validate()` method
3. Add test cases
4. Update this documentation

### Modifying Valid Values

Edit constants at top of script:
```python
VALID_STATUS_VALUES = {"draft", "in_progress", "blocked", "completed", "abandoned"}
VALID_PLAN_TYPES = {"implementation", "sub_plan"}
```

## Testing

```bash
# Test on known valid plan
python3 validate_plan_format.py ~/.claude/plans/valid-example/main.md
# Expected: ✓ Valid

# Test on known invalid plan
python3 validate_plan_format.py ~/.claude/plans/invalid-example/main.md
# Expected: ✗ Invalid with specific errors

# Test JSON output
python3 validate_plan_format.py plan.md --json | jq .
# Expected: Well-formed JSON

# Test strict mode
python3 validate_plan_format.py plan.md --strict
# Expected: Warnings for deprecated patterns
```

---

**Created:** 2026-01-28
**Last Updated:** 2026-01-28
