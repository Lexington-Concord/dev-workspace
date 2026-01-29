# Plan File Format Specification

Complete specification for plan file structure, covering both implementation and epic plan types.

## Overview

Plans are markdown files with optional YAML frontmatter. The planning system supports two formats:

1. **Implementation plans**: Full frontmatter, automated progress tracking
2. **Epic plans**: No frontmatter, prose-based, GitHub Issues for tracking

## File Structure

### Implementation Plans

```
~/.claude/plans/
└── plan-name/
    ├── main.md                  # Primary plan file
    └── .handoffs/               # Session handoff documents
        └── session-YYYY-MM-DD-HHMM.md
```

### Epic Plans

```
~/.claude/plans/
└── plan-name.md                 # Single file (no directory)
```

---

## Implementation Plan Format

### Complete Structure

```markdown
---
plan_id: plan-name
plan_type: implementation
status: in_progress
created: 2026-01-28
progress:
  overall: 45.0
  total_todos: 20
  completed_todos: 9
  pending_todos: 11
current_phase: 'Phase 2: Implementation'
last_session:
  date: '2026-01-28T14:30:00.000000+00:00'
  completed_todos: 9
  todos_this_session: 5
  current_phase: 'Phase 2: Implementation'
  summary: 'Working on Phase 2, 45% complete'
  handoff_path: .handoffs/session-2026-01-28-1430.md
github_sync: true
---

# Plan Title

Brief description of what this plan accomplishes.

## Context

Background information and problem statement.

## Phase 1: Setup

### Tasks

- [x] Completed task description
- [ ] Pending task description
- [ ] Another pending task

### Verification

- [ ] Verification step 1
- [ ] Verification step 2

## Phase 2: Implementation

### Tasks

- [ ] Implementation task 1
- [ ] Implementation task 2

## Critical Files

**To Create:**
- `path/to/new/file.py` - Description

**To Modify:**
- `path/to/existing/file.py` - What changes

## Success Criteria

- [ ] Criterion 1
- [ ] Criterion 2

## Verification

Steps to verify the plan is complete.
```

### Required Sections

| Section | Purpose | Required |
|---------|---------|----------|
| Title (H1) | Plan name/description | Yes |
| Phase sections (H2) | Work breakdown | Yes (at least one) |
| Tasks | Actionable checkboxes | Yes |
| Critical Files | Files affected | Recommended |
| Verification | How to test | Recommended |

### Frontmatter

See [frontmatter-fields-reference.md](frontmatter-fields-reference.md) for complete field documentation.

---

## Epic Plan Format

### Complete Structure

```markdown
# Epic Plan Title

**Status**: planning
**Created**: 2026-01-27
**Context**: Brief context description

## Overview

High-level description of the epic scope.

## Phase 1: First Major Deliverable

### Goal

What this phase accomplishes.

### Implementation

Detailed prose description of the approach.

### Verification

How to verify the phase is complete.

### Dependencies

Other phases this depends on.

---

## Phase 2: Second Major Deliverable

### Goal

What this phase accomplishes.

...

---

## Success Criteria

Overall success criteria for the epic.

## Rollback Strategy

How to undo changes if needed.
```

### Inline Metadata

Epic plans use bold inline metadata instead of frontmatter:

```markdown
**Status**: planning | in_progress | completed
**Created**: YYYY-MM-DD
**Context**: Brief description or link to discovery document
```

### Issue Tracking

Epic phases become GitHub Issues:

```markdown
## Phase 1: Pre-commit DevSpace Validation

### Goal
...

---
**Issue**: [#61](https://github.com/owner/repo/issues/61) ✅ Completed
```

---

## Phase Headers

### Standard Format (H2 Only)

**Pattern**: `## Phase N: Name`

```markdown
## Phase 1: Setup and Configuration
## Phase 2: Implementation
## Phase 3: Testing and Verification
```

### Regex Pattern

```python
# Used by plan_to_issues.py (strict H2 only)
PHASE_PATTERN = r"^##\s+Phase\s+(\d+)[\.:]\s*(.+)$"
```

### Why H2 Only

- Consistent with GitHub Issue creation
- Sub-phases belong in separate sub-plan files
- Simplifies parsing and progress tracking

### Invalid Phase Headers

```markdown
# Phase 1: Wrong Level    ❌ (H1 - should be title only)
### Phase 1: Wrong Level  ❌ (H3 - use sub-plan file instead)
## Phase One: Wrong       ❌ (Must use number)
## Setup Phase            ❌ (Missing "Phase N:")
```

---

## Task Checkboxes

### Standard Format

```markdown
- [ ] Pending task
- [x] Completed task
```

### Regex Pattern

```python
# Used by markdown_parser.py
CHECKBOX_PATTERN = r"^\s*([-*+]|\d+\.)\s+\[([xX ])\]\s+(.+)$"

# Used by session_complete.py (line-anchored)
TOTAL_PATTERN = r"^- \[[ x]\]"      # Counts all checkboxes
COMPLETED_PATTERN = r"^- \[x\]"     # Counts completed
```

### Deprecated Patterns

The following patterns are deprecated but still recognized:

```markdown
- [ ] ~~Cancelled task~~    # Counted as complete (deprecated)
#### 1.1 Subsection task    # Subsection-as-task (deprecated)
```

**Migration**: Convert deprecated patterns to standard checkboxes:
```markdown
# Instead of: - [ ] ~~Cancelled task~~
- [x] ~~Cancelled~~ (superseded by other approach)

# Instead of: #### 1.1 Create file
- [ ] Create file
```

---

## Title Extraction

### Priority Order

1. First H1 heading in content
2. First H2/H3/H4 heading (fallback for sub-plans)
3. `title` field in frontmatter
4. `sub_plan_id` field converted to title case
5. "Untitled Plan" (last resort)

### Code Reference

```python
# From markdown_parser.py
def _extract_title(self, ast, frontmatter):
    # Try H1 first
    for node in ast:
        if node.type == "heading" and node.level == 1:
            return node.content

    # Fallback to H2/H3/H4
    for node in ast:
        if node.type == "heading" and node.level in (2, 3, 4):
            return node.content

    # Fallback to frontmatter
    if frontmatter:
        if title := frontmatter.get("title"):
            return title
        if sub_plan_id := frontmatter.get("sub_plan_id"):
            return sub_plan_id.replace("-", " ").title()

    return "Untitled Plan"
```

---

## Section Conventions

### Standard Sections

| Section | Purpose | When to Include |
|---------|---------|-----------------|
| **Context** | Problem statement, background | Always |
| **Recommended Approach** | Chosen solution | When alternatives exist |
| **Phase N:** | Work breakdown | Always (at least one) |
| **Tasks** | Actionable items | Under each phase |
| **Verification** | How to test | Under each phase and at end |
| **Critical Files** | Files affected | When modifying codebase |
| **Success Criteria** | Definition of done | Always |
| **Dependencies** | External requirements | When relevant |

### Critical Files Format

```markdown
## Critical Files

**To Create:**
- `path/to/new/file.py` - Purpose of new file
- `path/to/new/config.yaml` - Configuration for X

**To Modify:**
- `path/to/existing.py` - What changes and why
- `path/to/another.py` - Brief description

**Reference Files (Read-only):**
- `path/to/reference.py` - Why we need to read this
```

---

## Sub-Plan Structure

Sub-plans are used for hierarchical epic plans, not for implementation plans.

### Directory Layout

```
~/.claude/plans/
└── epic-plan/
    ├── main.md                      # Parent epic plan
    ├── implementation/              # Implementation sub-plans
    │   ├── phase-1-setup.md
    │   └── phase-2-core.md
    ├── verification/                # Verification sub-plans
    │   └── testing-strategy.md
    └── approaches/                  # Design/approach documents
        └── architecture-decision.md
```

### Sub-Plan Frontmatter

```yaml
---
plan_id: phase-1-setup
plan_type: sub_plan
status: in_progress
parent_path: ../main.md
plan_root: ..
sub_plan_category: implementation
sub_plan_id: phase-1-setup
level: 1
---
```

### Category Assignment

| Category | Keywords | Purpose |
|----------|----------|---------|
| `implementation/` | implement, build, create, develop | Actual work |
| `verification/` | test, testing, validation | Testing plans |
| `approaches/` | approach, design, analysis, research | Design docs |

---

## Progress Calculation

### Checkbox-Based (Implementation Plans)

```python
# From session_complete.py
def calculate_todo_progress(content):
    total = len(re.findall(r"^- \[[ x]\]", content, re.MULTILINE))
    completed = len(re.findall(r"^- \[x\]", content, re.MULTILINE))

    # Strikethrough unchecked = cancelled (counts as complete)
    not_applicable = len(re.findall(r"^- \[ \] ~~[^~]+~~", content, re.MULTILINE))
    completed += not_applicable

    progress = (completed / total * 100) if total > 0 else 0
    return {"total": total, "completed": completed, "progress": progress}
```

### Phase Detection

```python
# From session_complete.py
PHASE_PATTERN = r"^#{2,3} (Phase \d+[^#\n]*)"

# Completion markers in headers
COMPLETE_MARKERS = r"✅|COMPLETE|complete|Done|done"
```

---

## Examples

### Minimal Valid Implementation Plan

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

### Minimal Valid Epic Plan

```markdown
# Minimal Epic Example

**Status**: planning
**Created**: 2026-01-28

## Phase 1: First Deliverable

### Goal

What this accomplishes.

### Implementation

How to do it.
```

---

## Validation Checklist

### Implementation Plan

- [ ] Has YAML frontmatter between `---` delimiters
- [ ] Has `plan_id` field in frontmatter
- [ ] Has `plan_type: implementation`
- [ ] Has `status` field (planning, in_progress, completed)
- [ ] Has H1 title
- [ ] Has at least one `## Phase N:` section
- [ ] Uses standard checkboxes (`- [ ]` / `- [x]`)
- [ ] Lives in directory structure (`plan-name/main.md`)

### Epic Plan

- [ ] Has H1 title
- [ ] Has inline metadata (Status, Created)
- [ ] Has at least one `## Phase N:` section
- [ ] Uses prose descriptions (not checkboxes for progress)
- [ ] Lives as loose file (`plan-name.md`)

---

## Related Specifications

- [Frontmatter Fields Reference](frontmatter-fields-reference.md) - Complete field documentation
- [GitHub Issue Format](github-issue-format-spec.md) - Issue creation from plans

---

**Last Updated**: 2026-01-28
