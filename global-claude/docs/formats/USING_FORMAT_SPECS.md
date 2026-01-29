# Using Format Specifications

Practical guide for working with plan format specifications.

## When to Consult Each Spec

| Task | Consult |
|------|---------|
| Creating a new plan | [plan-file-format-spec.md](plan-file-format-spec.md) |
| Adding/modifying frontmatter | [frontmatter-fields-reference.md](frontmatter-fields-reference.md) |
| Writing phase headers | [plan-file-format-spec.md](plan-file-format-spec.md) (Phase Headers section) |
| Creating handoff documents | [handoff-format-spec.md](handoff-format-spec.md) |
| Syncing to GitHub Issues | [github-issue-format-spec.md](github-issue-format-spec.md) |
| Debugging parsing failures | [parsing-patterns-reference.md](parsing-patterns-reference.md) |
| Checking valid/invalid examples | [format-validation-examples.md](format-validation-examples.md) |

## Validating Plan Files

### Quick Validation

```bash
# Validate a plan file
global-claude/scripts/validate_plan_format.py ~/.claude/plans/my-plan/main.md

# JSON output for CI
global-claude/scripts/validate_plan_format.py plan.md --json

# Strict mode (catches deprecated patterns)
global-claude/scripts/validate_plan_format.py plan.md --strict
```

### What Gets Validated

1. **Frontmatter structure** - Valid YAML between `---` delimiters
2. **Required fields** - `status` field present
3. **Phase headers** - H2 format only (`## Phase N:`)
4. **Task checkboxes** - Standard format (`- [ ]` / `- [x]`)
5. **Directory structure** - `main.md` in plan directory

### Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Valid - no errors |
| 1 | Invalid - format errors found |

## Troubleshooting Parsing Errors

### "Failed to parse plan frontmatter"

**Cause:** Invalid YAML in frontmatter section.

**Check:**
1. Opening `---` on line 1
2. Closing `---` after frontmatter
3. Valid YAML syntax (no tabs, proper quoting)

**Example fix:**
```yaml
# Wrong - missing closing delimiter
---
status: in_progress

# Correct
---
status: in_progress
---
```

### "No phases detected"

**Cause:** Phase headers not in expected format.

**Check:**
1. Using `## Phase N:` format (H2 level)
2. Not using `# Phase N:` (H1) or `### Phase N:` (H3)

**Example fix:**
```markdown
# Wrong
# Phase 1: Setup

# Correct
## Phase 1: Setup
```

### "Progress calculation incorrect"

**Cause:** Mixed checkbox formats.

**Check:**
1. Using standard `- [ ]` and `- [x]` only
2. Not using strikethrough (`- [ ] ~~text~~`)
3. Not using subsection-as-task (`#### 1.1 Task`)

**Standard format:**
```markdown
- [ ] Pending task
- [x] Completed task
```

### "Frontmatter field type mismatch"

**Cause:** Polymorphic field has unexpected type.

**Common issue:** `current_phase` can be string OR dict.

**Check which type is expected:**
```yaml
# String form (simple)
current_phase: 'Phase 2: Implementation'

# Dict form (detailed)
current_phase:
  phase_id: 2
  name: 'Implementation'
  started: '2026-01-28'
```

## Creating Plans Manually

### Minimal Valid Plan

Copy from [templates/plan-template.md](templates/plan-template.md):

```markdown
---
status: planning
created: 2026-01-28
---

# Plan Title

## Phase 1: First Phase

### Tasks

- [ ] First task
- [ ] Second task

## Phase 2: Second Phase

### Tasks

- [ ] Third task
```

### Plan with Sub-Plans

For larger projects, use [templates/plan-template-with-subplans.md](templates/plan-template-with-subplans.md).

### Session Handoff

Copy from [templates/handoff-template.md](templates/handoff-template.md).

## Quick Reference

### Valid Phase Header

```markdown
## Phase 1: Setup Infrastructure
## Phase 2 - Core Implementation
```

### Valid Task Checkboxes

```markdown
- [ ] Pending task
- [x] Completed task
```

### Required Frontmatter

```yaml
---
status: planning  # Required: planning, in_progress, completed, blocked
---
```

### Recommended Frontmatter

```yaml
---
status: in_progress
created: 2026-01-28
plan_type: implementation  # or: epic, sub_plan
current_phase: 'Phase 1: Setup'
progress:
  overall: 25
  total_todos: 12
  completed_todos: 3
---
```

## Common Mistakes

| Mistake | Problem | Fix |
|---------|---------|-----|
| `# Phase 1:` | Wrong level (H1) | Use `## Phase 1:` (H2) |
| `### Phase 1a:` | Nested phases | Use separate sub-plan files |
| `- [ ] ~~done~~` | Strikethrough | Use `- [x] done` |
| `#### 1.1 Task` | Subsection-as-task | Use `- [ ] Task` |
| Missing `---` | Invalid frontmatter | Add closing delimiter |
| `status=done` | Invalid YAML | Use `status: completed` |

## Related Documentation

- [README.md](README.md) - Format specs overview
- [PLANNING_STANDARDS.md](../planning/PLANNING_STANDARDS.md) - Planning best practices
- [SESSION_TRACKING.md](../planning/SESSION_TRACKING.md) - Session workflow
