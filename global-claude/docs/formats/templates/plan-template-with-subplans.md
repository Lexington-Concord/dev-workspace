# Plan Template: Epic Plan with Sub-Plans

Copy this template to create an epic plan that uses sub-plan files for complex phases.

---

## Template: Main Plan (main.md)

```markdown
---
plan_id: your-epic-name
plan_type: root
status: pending
created: YYYY-MM-DD
github_sync: true
progress:
  overall: 0.0
  total_todos: 0
  completed_todos: 0
  pending_todos: 0
sub_plans:
  - path: implementation/phase-1-setup.md
    title: Phase 1 Setup
    status: pending
  - path: implementation/phase-2-core.md
    title: Phase 2 Core Implementation
    status: pending
  - path: verification/testing-strategy.md
    title: Testing Strategy
    status: pending
---

# Epic Plan Title

High-level description of this multi-phase project.

## Overview

What this epic accomplishes and why it matters.

## Phase 1: Setup and Configuration

See [phase-1-setup.md](implementation/phase-1-setup.md) for detailed tasks.

### Goal

What this phase accomplishes.

### Deliverables

- Deliverable 1
- Deliverable 2

## Phase 2: Core Implementation

See [phase-2-core.md](implementation/phase-2-core.md) for detailed tasks.

### Goal

What this phase accomplishes.

### Deliverables

- Deliverable 1
- Deliverable 2

## Phase 3: Testing and Verification

See [testing-strategy.md](verification/testing-strategy.md) for detailed plan.

### Goal

Ensure quality and correctness.

## Success Criteria

- [ ] All sub-plans completed
- [ ] Integration tests pass
- [ ] Documentation complete
- [ ] Stakeholder approval

## Rollback Strategy

How to undo changes if needed.
```

---

## Template: Sub-Plan File

```markdown
---
plan_root: your-epic-name
plan_type: sub_plan
sub_plan_id: phase-1-setup
sub_plan_category: implementation
parent_path: ../../main.md
status: not_started
created: YYYY-MM-DDTHH:MM:SS+00:00
---

# Phase 1: Setup and Configuration

Detailed implementation plan for this phase.

## Context

Why this phase exists and what it depends on.

## Tasks

- [ ] Task 1 with detailed description
- [ ] Task 2 with detailed description
- [ ] Task 3 with detailed description

## Critical Files

**To Create:**
- `path/to/file.py` - Purpose

**To Modify:**
- `path/to/existing.py` - Changes

## Verification

- [ ] Verification step 1
- [ ] Verification step 2

## Dependencies

- Depends on: Nothing (first phase)
- Blocks: Phase 2
```

---

## Directory Structure

```
~/.claude/plans/
└── your-epic-name/
    ├── main.md                      # Parent epic plan (this file)
    ├── implementation/              # Implementation sub-plans
    │   ├── phase-1-setup.md
    │   └── phase-2-core.md
    ├── verification/                # Testing/validation sub-plans
    │   └── testing-strategy.md
    ├── approaches/                  # Design documents (optional)
    │   └── architecture.md
    └── .handoffs/                   # Session handoffs
        └── session-YYYY-MM-DD.md
```

## Sub-Plan Categories

| Category | Purpose | Keywords |
|----------|---------|----------|
| `implementation/` | Actual coding work | implement, build, create |
| `verification/` | Testing plans | test, validate, verify |
| `approaches/` | Design documents | design, approach, architecture |

## Main Plan Frontmatter

| Field | Description | Required |
|-------|-------------|----------|
| `plan_id` | Unique identifier | Yes |
| `plan_type` | Must be `root` for epics | Yes |
| `sub_plans` | Array of sub-plan references | Yes |
| `github_sync` | Enable GitHub Project sync | Recommended |

## Sub-Plan Frontmatter

| Field | Description | Required |
|-------|-------------|----------|
| `plan_root` | Parent plan_id | Yes |
| `plan_type` | Must be `sub_plan` | Yes |
| `sub_plan_id` | Unique within parent | Yes |
| `sub_plan_category` | Directory category | Yes |
| `parent_path` | Relative path to main.md | Yes |

## Creating Sub-Plans

Use the `/decompose-plan` skill to automatically create sub-plans:

```bash
# Preview decomposition
/decompose-plan --dry-run

# Create sub-plans from main plan phases
/decompose-plan
```

The skill:
1. Detects phases in main.md
2. Creates category directories
3. Generates sub-plan files with proper frontmatter
4. Updates main.md with sub_plans array

## GitHub Integration

When `github_sync: true`:
- Main plan becomes GitHub Project
- Each phase becomes a GitHub Issue
- Sub-plans link to their phase issue

```bash
# Sync to GitHub
/plan-to-issues
```

---

**See Also:**
- [Plan File Format Specification](../plan-file-format-spec.md)
- [Frontmatter Fields Reference](../frontmatter-fields-reference.md)
