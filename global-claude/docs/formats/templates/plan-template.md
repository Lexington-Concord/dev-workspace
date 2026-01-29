# Plan Template: Implementation Plan

Copy this template to create a new implementation plan.

---

## Template

```markdown
---
plan_id: your-plan-name
plan_type: implementation
status: pending
created: YYYY-MM-DD
progress:
  overall: 0.0
  total_todos: 0
  completed_todos: 0
  pending_todos: 0
---

# Plan Title

Brief description of what this plan accomplishes.

## Context

**Problem**: What problem does this solve?

**Discovery**: What led to this plan?

**User Requirements**: What does the user need?

## Recommended Approach

Describe the chosen solution and why it was selected over alternatives.

**Benefits:**
- Benefit 1
- Benefit 2

**Alternatives Considered:**
1. Alternative 1 - Why rejected
2. Alternative 2 - Why rejected

## Phase 1: [Phase Name]

### Tasks

- [ ] Task 1 description
- [ ] Task 2 description
- [ ] Task 3 description

### Verification

- [ ] How to verify Phase 1 is complete

## Phase 2: [Phase Name]

### Tasks

- [ ] Task 1 description
- [ ] Task 2 description

### Verification

- [ ] How to verify Phase 2 is complete

## Critical Files

**To Create:**
- `path/to/new/file.py` - Purpose of new file

**To Modify:**
- `path/to/existing/file.py` - What changes and why

**Reference Files (Read-only):**
- `path/to/reference.py` - Why we need to read this

## Success Criteria

- [ ] Criterion 1
- [ ] Criterion 2
- [ ] All tests pass
- [ ] Documentation updated

## Verification

Steps to verify the entire plan is complete:

1. Run the test suite
2. Verify feature works end-to-end
3. Check documentation is accurate
```

---

## Required Fields

| Field | Description | Example |
|-------|-------------|---------|
| `plan_id` | Unique kebab-case identifier | `add-user-auth` |
| `plan_type` | Must be `implementation` | `implementation` |
| `status` | One of: `pending`, `in_progress`, `completed` | `pending` |
| `created` | ISO date (YYYY-MM-DD) | `2026-01-28` |

## Optional Fields

| Field | Description | When to Use |
|-------|-------------|-------------|
| `github_sync` | Enable GitHub issue sync | When using `/plan-to-issues` |
| `parent` | Path to parent plan | When part of larger epic |
| `parent_phase` | Phase in parent this fulfills | With parent field |

## Required Sections

| Section | Purpose |
|---------|---------|
| H1 Title | Plan name |
| Context | Problem and background |
| Phase N | At least one phase with tasks |
| Verification | How to test completion |

## Best Practices

1. **Use H2 for phases** - `## Phase N:` format only
2. **Standard checkboxes** - `- [ ]` for pending, `- [x]` for complete
3. **Keep phases focused** - 3-8 tasks per phase
4. **Include verification** - Each phase and overall
5. **List critical files** - Helps reviewers and future sessions

## File Location

Save as:
```
~/.claude/plans/your-plan-name/main.md
```

---

**See Also:**
- [Plan File Format Specification](../plan-file-format-spec.md)
- [Frontmatter Fields Reference](../frontmatter-fields-reference.md)
