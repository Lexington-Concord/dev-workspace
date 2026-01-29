# Format Validation Examples

Comprehensive guide to valid and invalid plan formats with explanations. Use this to understand what the validation system accepts and rejects.

**Reference Files**:
- [Plan File Format Specification](plan-file-format-spec.md) - Complete structure
- [Frontmatter Fields Reference](frontmatter-fields-reference.md) - Field types and constraints
- [GitHub Issue Format Spec](github-issue-format-spec.md) - Issue creation rules

---

## Valid Examples

### Example 1: Complete Implementation Plan (Full Features)

This plan demonstrates all recommended fields and structure.

```markdown
---
plan_id: complete-example-plan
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
  todowrite_state:
    total: 12
    completed: 5
    pending: 6
    in_progress: 1
  current_phase: 'Phase 2: Implementation'
  summary: 'Completed setup, working on implementation'
  handoff_path: .handoffs/session-2026-01-28-1430.md
github_sync: true
---

# Complete Example Plan

Plan to implement a comprehensive feature with full documentation.

## Context

This is a well-structured implementation plan that demonstrates all best practices for plan creation and management.

## Phase 1: Setup

### Tasks

- [x] Create project directory
- [x] Initialize configuration
- [ ] Set up CI/CD pipeline

### Verification

- [ ] Verify project structure
- [ ] Confirm configuration loads

## Phase 2: Implementation

### Tasks

- [ ] Implement core feature
- [ ] Add error handling
- [ ] Create unit tests

### Verification

- [ ] Unit tests pass
- [ ] Integration tests pass

## Critical Files

**To Create:**
- `src/core_module.py` - Core implementation
- `tests/test_core.py` - Unit test suite

**To Modify:**
- `setup.py` - Add new dependencies
- `README.md` - Update documentation

## Success Criteria

- [ ] All tests pass
- [ ] Code coverage > 85%
- [ ] Documentation complete
- [ ] Ready for production deployment
```

**Why This Is Valid:**
✅ Has required frontmatter with opening and closing `---`
✅ All required fields present: `plan_id`, `plan_type`, `status`, `created`
✅ Has H1 title
✅ Phases use standard `## Phase N:` format (H2 only)
✅ Tasks use standard checkbox format `- [ ]` and `- [x]`
✅ Lives in directory structure: `plans/complete-example-plan/main.md`

---

### Example 2: Minimal Valid Implementation Plan

The smallest valid implementation plan.

```markdown
---
plan_id: minimal-plan
plan_type: implementation
status: in_progress
created: 2026-01-28
---

# Minimal Plan

Quick implementation of a small feature.

## Phase 1: Implementation

- [ ] Implement feature
- [ ] Add tests
```

**Why This Is Valid:**
✅ Has required frontmatter with both `---` delimiters
✅ Has all 4 required fields: `plan_id`, `plan_type`, `status`, `created`
✅ Has H1 title
✅ Has at least one phase section with correct format
✅ Has checkboxes in standard format

---

### Example 3: Multi-Phase Implementation Plan

Shows proper handling of multiple phases.

```markdown
---
plan_id: multi-phase-feature
plan_type: implementation
status: in_progress
created: 2026-01-25
progress:
  overall: 25.0
  total_todos: 12
  completed_todos: 3
  pending_todos: 9
current_phase: 'Phase 1: Research'
---

# Multi-Phase Feature Implementation

## Context

This feature requires careful planning across multiple phases with dependencies between them.

## Phase 1: Research

- [x] Analyze requirements
- [x] Gather existing code patterns
- [ ] Document approach

## Phase 2: Design

- [ ] Create architecture diagram
- [ ] Define interfaces
- [ ] Review with team

## Phase 3: Implementation

- [ ] Build core components
- [ ] Add integration tests
- [ ] Documentation

## Phase 4: Testing & Verification

- [ ] End-to-end testing
- [ ] Performance testing
- [ ] Production readiness check

## Success Criteria

- [ ] All phases complete
- [ ] Zero known bugs in production
```

**Why This Is Valid:**
✅ Multiple phases using standard `## Phase N:` format
✅ Phases numbered sequentially (1, 2, 3, 4)
✅ Each phase can have different numbers of tasks
✅ Progress tracked across all phases

---

### Example 4: Epic Plan (Prose-Based, No Frontmatter)

Epic plans use inline metadata instead of frontmatter.

```markdown
# Epic: Redesign Authentication System

**Status**: in_progress
**Created**: 2026-01-20
**Context**: Current auth system has scalability issues; new design needed for multi-tenant support

## Overview

Complete redesign of the authentication system to support multi-tenant deployments with improved security and performance.

## Phase 1: Requirements & Design

### Goal

Document requirements and design the new authentication architecture.

### Implementation

- Interview stakeholders about scaling needs
- Analyze current system bottlenecks
- Design multi-tenant security model
- Create architecture decision record

### Verification

- [ ] Architecture reviewed by security team
- [ ] Performance requirements documented
- [ ] ADR approved by engineering leads

### Dependencies

None

---

## Phase 2: Core Implementation

### Goal

Implement the new authentication system.

### Implementation

Build microservice-based auth system with:
- JWT token management
- Multi-tenant isolation
- Rate limiting
- Audit logging

### Verification

- [ ] Unit test coverage > 90%
- [ ] Integration tests passing
- [ ] Load testing shows 10x throughput improvement

### Dependencies

- Phase 1 must be complete

---

## Phase 3: Migration & Rollout

### Goal

Migrate existing users to new system with zero downtime.

### Implementation

- Create migration scripts
- Plan blue-green deployment
- Set up monitoring
- Execute phased rollout

### Verification

- [ ] Shadow traffic testing complete
- [ ] Canary deployment successful
- [ ] Full rollout complete with zero production incidents

### Dependencies

- Phase 2 must be complete

---

## Success Criteria

- All users migrated to new system
- Zero authentication outages during migration
- 10x improvement in authentication throughput
- Full audit trail of all authentication events

## Rollback Strategy

If critical issues arise:
1. Immediately halt rollout
2. Keep old system operational
3. Revert affected users to old system
4. Investigate root cause
5. Resume migration after fix is validated

---

**Issue**: [#42](https://github.com/owner/repo/issues/42) ✅ Phase 1 Completed
```

**Why This Is Valid:**
✅ Has H1 title as required
✅ Has inline metadata (Status, Created, Context) instead of frontmatter
✅ Has multiple phases using `## Phase N:` format (H2)
✅ Uses prose descriptions (sub-sections like Goal, Implementation, Verification)
✅ Each phase is separated by `---` divider
✅ Includes success criteria and rollback strategy
✅ Lives as single file: `plans/epic-name.md` (not in directory)

---

### Example 5: Plan with All Polymorphic current_phase Formats

Shows both string and object formats for `current_phase`.

**Format A: String (Simple Case)**
```yaml
---
plan_id: current-phase-string
plan_type: implementation
status: in_progress
created: 2026-01-28
current_phase: 'Phase 2: Implementation'
---
```

**Format B: Object (During Execution)**
```yaml
---
plan_id: current-phase-object
plan_type: implementation
status: in_progress
created: 2026-01-28
current_phase:
  name: 'Phase 2: Implementation'
  status: in_progress
  started: '2026-01-28T14:30:00.000000+00:00'
  agent_ids:
    - agent-abc123
    - agent-def456
  tasks_completed: 3
  tasks_total: 8
---
```

**Why Both Are Valid:**
✅ String format: Simple, used for manual tracking
✅ Object format: Rich metadata for `/execute-plan` workflow
✅ Both are accepted interchangeably by the system

---

### Example 6: Sub-Plan (Child of Epic)

Sub-plans are implementation plans that belong to an epic hierarchy.

```markdown
---
plan_id: phase-1-setup
plan_type: sub_plan
status: in_progress
created: 2026-01-28
parent_path: ../main.md
plan_root: ..
sub_plan_category: implementation
sub_plan_id: phase-1-setup
level: 1
progress:
  overall: 60.0
  total_todos: 10
  completed_todos: 6
  pending_todos: 4
current_phase: 'Phase 1: Preparation'
---

# Phase 1: Setup and Configuration

Sub-plan for the first phase of the epic plan.

## Phase 1: Preparation

- [x] Install dependencies
- [x] Set up development environment
- [ ] Create configuration files
- [ ] Initialize database

## Phase 2: Validation

- [ ] Run tests
- [ ] Check configuration
- [ ] Verify environment

## Success Criteria

- [ ] All dependencies installed
- [ ] Tests passing
- [ ] Ready to move to Phase 2
```

**Why This Is Valid:**
✅ Has sub-plan specific fields: `parent_path`, `plan_root`, `sub_plan_category`, `sub_plan_id`, `level`
✅ Lives in proper directory: `plans/epic-plan/implementation/phase-1-setup.md`
✅ Links back to parent plan
✅ Can have its own phases and progress

---

## Invalid Examples (With Explanations)

Each invalid example shows what's wrong and why.

---

### Invalid Example 1: Missing Frontmatter Closing Delimiter

**❌ INVALID:**
```markdown
---
plan_id: missing-delimiter
plan_type: implementation
status: in_progress
created: 2026-01-28

# Title Missing Closing ---

## Phase 1: Implementation

- [ ] Task 1
```

**Why This Fails:**
❌ No closing `---` delimiter after frontmatter fields
❌ Parser looks for closing `---` in first 200 lines
❌ Without it, frontmatter is treated as markdown content
❌ `plan_id` field is never extracted
❌ Plan cannot be tracked or validated

**How to Fix:**
```markdown
---
plan_id: missing-delimiter
plan_type: implementation
status: in_progress
created: 2026-01-28
---

# Title Now Has Closing ---
```

---

### Invalid Example 2: Incorrect YAML Indentation (Tabs vs Spaces)

**❌ INVALID:**
```markdown
---
plan_id: bad-indentation
plan_type: implementation
status: in_progress
created: 2026-01-28
progress:
	overall: 45.0
	total_todos: 20
	completed_todos: 9
	pending_todos: 11
---
```

**Why This Fails:**
❌ Uses tabs for indentation instead of spaces
❌ YAML parser (safe_load) rejects mixed tabs/spaces
❌ Frontmatter fails to parse
❌ `progress` field becomes corrupted
❌ Plan data is lost

**How to Fix:**
```yaml
progress:
  overall: 45.0
  total_todos: 20
  completed_todos: 9
  pending_todos: 11
```
Use 2 spaces per indentation level, never tabs.

---

### Invalid Example 3: Wrong Phase Header Levels

**❌ INVALID (H1 for phase):**
```markdown
---
plan_id: wrong-phase-h1
plan_type: implementation
status: in_progress
created: 2026-01-28
---

# Phase 1: Implementation

This uses H1, not H2.
```

**Why This Fails:**
❌ Uses `# Phase 1:` (H1) instead of `## Phase 1:` (H2)
❌ Phase detection regex requires H2: `^##\s+Phase\s+(\d+)`
❌ Plan parser cannot find the phase
❌ Progress tracking fails (no phases found)
❌ `/plan-to-issues` cannot create GitHub Issues

**How to Fix:**
```markdown
## Phase 1: Implementation
```

---

**❌ INVALID (H3 for phase):**
```markdown
---
plan_id: wrong-phase-h3
plan_type: implementation
status: in_progress
created: 2026-01-28
---

# Main Title

### Phase 1: Implementation

This uses H3, not H2.
```

**Why This Fails:**
❌ Uses `### Phase 1:` (H3) instead of `## Phase 1:` (H2)
❌ Phase regex doesn't match H3: only `^##\s+Phase`
❌ Sub-phases should be in separate sub-plan files, not H3 sections
❌ Parser ignores this as a phase

**How to Fix:**
Use H2 for all phases, or create a sub-plan file:
```
plans/
└── main-plan/
    ├── main.md
    └── implementation/
        └── sub-phase.md
```

---

**❌ INVALID (Missing "Phase N:" format):**
```markdown
---
plan_id: missing-phase-format
plan_type: implementation
status: in_progress
created: 2026-01-28
---

## Setup and Configuration

- [ ] Task 1
```

**Why This Fails:**
❌ Uses `## Setup and Configuration` instead of `## Phase 1: ...`
❌ Phase pattern requires "Phase" keyword: `^##\s+Phase\s+(\d+)`
❌ Parser doesn't recognize this as a phase section
❌ No phase tracking possible

**How to Fix:**
```markdown
## Phase 1: Setup and Configuration
```

---

### Invalid Example 4: Mixed Checkbox Formats in Same Plan

**❌ INVALID:**
```markdown
---
plan_id: mixed-checkboxes
plan_type: implementation
status: in_progress
created: 2026-01-28
---

## Phase 1: Implementation

- [ ] Standard checkbox (valid)
- [ ]Standard checkbox missing space (invalid)
- [x] Completed checkbox (valid)
- [X] Capital X (invalid - must be lowercase x)
- ( ) Parentheses format (invalid)
- { } Brace format (invalid)
```

**Why This Fails:**
❌ Lines like `- [ ]Standard` (missing space) don't match checkbox pattern
❌ Pattern requires space after bullet: `^\s*([-*+])\s+\[`
❌ Pattern requires lowercase x: `\[([xX ])\]` only accepts x or space
❌ Progress calculation counts fewer checkboxes than expected
❌ Inconsistent formatting makes file unparseable

**How to Fix:**
Use consistent format:
```markdown
- [ ] Task description (pending)
- [x] Task description (completed)
```

Always:
- Use hyphen `-` or asterisk `*`
- Add space after bullet
- Add space after opening bracket
- Use lowercase x for completion
- Close with `]`

---

### Invalid Example 5: current_phase Type Mismatch (Dict with Invalid Fields)

**❌ INVALID (Dict but wrong field types):**
```yaml
---
plan_id: current-phase-bad
plan_type: implementation
status: in_progress
created: 2026-01-28
current_phase:
  name: 'Phase 2: Implementation'
  status: in_progress
  started: 2026-01-28  # ← Should be ISO timestamp string
  agent_ids: 'agent-abc123'  # ← Should be list, not string
  tasks_completed: '3'  # ← Should be int, not string
  tasks_total: [8]  # ← Should be int, not list
---
```

**Why This Fails:**
❌ `started` is date not ISO timestamp string
❌ `agent_ids` is string instead of list
❌ `tasks_completed` is string instead of int
❌ `tasks_total` is list instead of int
❌ Type validation fails during parsing
❌ Session metadata cannot be processed

**How to Fix:**
```yaml
current_phase:
  name: 'Phase 2: Implementation'
  status: in_progress
  started: '2026-01-28T14:30:00.000000+00:00'  # ISO timestamp
  agent_ids:  # List of strings
    - agent-abc123
    - agent-def456
  tasks_completed: 3  # Integer
  tasks_total: 8  # Integer
```

---

### Invalid Example 6: GitHub Issue Missing Tasks Section

**❌ INVALID:**
```markdown
# Epic: Database Migration

**Status**: in_progress
**Created**: 2026-01-25

## Phase 1: Planning

### Goal
Document current schema and migration strategy.

### Implementation
Write migration plan.
```

**Why This Fails (for GitHub Issue creation):**
❌ Phase has no `### Tasks` subsection
❌ `/plan-to-issues` looks for checkbox-based tasks
❌ Cannot determine what work items go into the issue
❌ Issue body will be empty or malformed
❌ No way to track progress in GitHub

**How to Fix:**
Add a `### Tasks` section with checkboxes:
```markdown
## Phase 1: Planning

### Goal
Document current schema and migration strategy.

### Tasks

- [ ] Audit current database schema
- [ ] Document all tables and relationships
- [ ] Identify migration blockers
- [ ] Create migration timeline

### Implementation
Write migration plan based on findings.
```

---

### Invalid Example 7: Missing Required Frontmatter Fields

**❌ INVALID (Missing plan_id):**
```markdown
---
plan_type: implementation
status: in_progress
created: 2026-01-28
---

# Plan Without ID
```

**Why This Fails:**
❌ Missing required `plan_id` field
❌ Cannot create GitHub label `plan:{id}`
❌ Cannot track plan in session system
❌ `/plan-to-issues` cannot create project

**How to Fix:**
```yaml
---
plan_id: plan-without-id
plan_type: implementation
status: in_progress
created: 2026-01-28
---
```

---

**❌ INVALID (Missing status):**
```markdown
---
plan_id: no-status
plan_type: implementation
created: 2026-01-28
---

# Plan Without Status
```

**Why This Fails:**
❌ Missing required `status` field
❌ Cannot determine if plan is planning/in_progress/completed
❌ Plan cannot be processed by lifecycle system
❌ Session tracking fails

**How to Fix:**
```yaml
status: in_progress  # One of: planning, in_progress, completed
```

---

**❌ INVALID (Missing plan_type):**
```markdown
---
plan_id: no-type
status: in_progress
created: 2026-01-28
---

# Plan Without Type
```

**Why This Fails:**
❌ Missing required `plan_type` field
❌ Cannot determine processing rules (implementation vs sub_plan)
❌ Parser doesn't know which validation rules to apply

**How to Fix:**
```yaml
plan_type: implementation  # One of: implementation, sub_plan
```

---

### Invalid Example 8: Frontmatter YAML Syntax Errors

**❌ INVALID (Unquoted colon in value):**
```yaml
---
plan_id: bad-yaml
plan_type: implementation
status: in_progress
created: 2026-01-28
current_phase: Phase 2: Implementation
---
```

**Why This Fails:**
❌ Value `Phase 2: Implementation` has unquoted colon
❌ YAML parser treats second colon as key-value separator
❌ Parses as: `current_phase: 'Phase 2'` with orphan text
❌ Frontmatter corrupted

**How to Fix:**
Quote the value:
```yaml
current_phase: 'Phase 2: Implementation'
# or
current_phase: "Phase 2: Implementation"
```

---

**❌ INVALID (Unclosed quote):**
```yaml
---
plan_id: unclosed-quote
plan_type: implementation
status: in_progress
created: 2026-01-28
summary: 'Working on implementation without closing quote
---
```

**Why This Fails:**
❌ String starts with `'` but never closes
❌ YAML parser expects closing quote
❌ Treats everything after quote as string content
❌ Never finds closing `---`
❌ Entire frontmatter becomes invalid

**How to Fix:**
Close the quote:
```yaml
summary: 'Working on implementation'
```

---

**❌ INVALID (Boolean value ambiguity):**
```yaml
---
plan_id: bool-ambiguous
plan_type: implementation
status: in_progress
created: 2026-01-28
github_sync: yes
---
```

**Why This Fails:**
❌ Uses `yes` instead of boolean `true`
❌ YAML interprets `yes` as string "yes", not boolean true
❌ Downstream code expects `boolean` type
❌ Type checking fails
❌ GitHub sync logic breaks

**How to Fix:**
```yaml
github_sync: true
# or
github_sync: false
```

---

## Edge Cases

### Edge Case 1: Empty Frontmatter (Valid)

**✅ VALID:**
```markdown
---
---

# Plan With Empty Frontmatter

## Phase 1: Implementation

- [ ] Task 1
```

**Why This Is Valid:**
✅ Technically valid YAML (empty document)
✅ Parser extracts empty dict `{}`
✅ Title extracted from H1 heading
✅ Works for simple plans without metadata

**Practical Note:**
Not recommended - missing key fields like `plan_id` means no tracking. Better to include minimum required fields.

---

### Edge Case 2: Plan With No Phases (Valid in Some Contexts)

**✅ VALID (for epic plans):**
```markdown
# Research Plan

**Status**: planning
**Created**: 2026-01-28

This is a research document without phases. It's stored as an epic plan rather than implementation plan.

## Background

Exploring options for new architecture.

## Key Questions

- Should we migrate to microservices?
- What are the cost implications?
- Timeline for migration?

## Next Steps

Schedule architecture review meeting.
```

**Why This Is Valid:**
✅ Epic plans (no frontmatter) don't require phases
✅ Can be used for exploratory/research documents
✅ Converted to implementation plan once scope is clear

**Not Valid For Implementation Plans:**
```markdown
---
plan_id: no-phases
plan_type: implementation
status: in_progress
created: 2026-01-28
---

# Implementation Plan With No Phases

This is invalid because implementation plans must have at least one phase.
```

---

### Edge Case 3: All Tasks Completed (100% Progress)

**✅ VALID:**
```markdown
---
plan_id: all-complete
plan_type: implementation
status: completed
created: 2026-01-25
progress:
  overall: 100.0
  total_todos: 5
  completed_todos: 5
  pending_todos: 0
current_phase: 'Phase 1: Complete'
---

# Completed Plan

## Phase 1: Implementation

- [x] Task 1 complete
- [x] Task 2 complete
- [x] Task 3 complete
- [x] Task 4 complete
- [x] Task 5 complete

## Verification

- [x] All tests passing
- [x] Ready for production
```

**Why This Is Valid:**
✅ `status: completed` signals plan is done
✅ All checkboxes marked `[x]`
✅ Progress shows `100.0` and `completed_todos == total_todos`
✅ Eligible for archival after review

---

### Edge Case 4: Tasks With Strikethrough (Deprecated but Recognized)

**⚠️ DEPRECATED but recognized:**
```markdown
---
plan_id: strikethrough
plan_type: implementation
status: in_progress
created: 2026-01-28
---

## Phase 1: Implementation

- [x] Completed task
- [ ] ~~Cancelled task~~ (superseded by Task 2)
- [ ] Task 2 (replaces cancelled approach)
```

**How It's Counted:**
```python
# From session_complete.py:
# Strikethrough unchecked = cancelled (counts as complete)
not_applicable = len(re.findall(r"^- \[ \] ~~[^~]+~~", content, re.MULTILINE))
completed += not_applicable
```

**Why It Works:**
✅ Unchecked strikethrough `- [ ] ~~text~~` counts toward completion
✅ Preserves history of decisions (shows what was tried)
✅ Doesn't block progress (cancelled items don't prevent completion)

**Recommendation:**
Migrate to standard format:
```markdown
- [x] ~~Cancelled~~ (superseded by Task 2)
```
Mark strikethrough items as `[x]` and note why they're cancelled.

---

### Edge Case 5: Different progress Field Formats

**Legacy format (deprecated):**
```yaml
progress: 45.0
```

**New format (current):**
```yaml
progress:
  overall: 45.0
  total_todos: 20
  completed_todos: 9
  pending_todos: 11
```

**Why Both Exist:**
✅ Old code stores simple float
✅ New code uses detailed object
✅ Parser handles both for backward compatibility
✅ Session scripts upgrade to new format

---

## Polymorphic Field Reference

### current_phase Polymorphism

**Normal Case: String**
```yaml
current_phase: 'Phase 2: Implementation'
```
- Used for: Regular session tracking
- When: Manual plan updates
- Parsing: Read as-is

**Execution Case: Object**
```yaml
current_phase:
  name: 'Phase 2: Implementation'
  status: in_progress
  started: '2026-01-28T14:30:00.000000+00:00'
  agent_ids: [agent-abc123, agent-def456]
  tasks_completed: 3
  tasks_total: 8
```
- Used for: `/execute-plan` workflow
- When: Spawning background agents
- Parsing: Extract nested fields
- Benefit: Rich execution metadata

**Both Valid Because:**
✅ Session tracking code handles both
✅ Parser checks field type at runtime
✅ Backward compatibility maintained
✅ No migration required

---

### progress Polymorphism

**Legacy: Simple Float**
```yaml
progress: 45.0
```
- Meaning: 45% complete
- Type: `float`
- When: Old plans
- Issue: Loses detail (can't see breakdown)

**Current: Detailed Object**
```yaml
progress:
  overall: 45.0
  total_todos: 20
  completed_todos: 9
  pending_todos: 11
```
- Meaning: 9/20 tasks done (45%)
- Type: `dict`
- When: Modern plans
- Benefit: Can analyze incomplete work

**Migration Example:**
Old format 45.0 becomes:
```python
# Calculated by session_complete.py
progress = {
    'overall': 45.0,
    'total_todos': 20,
    'completed_todos': 9,
    'pending_todos': 11
}
```

---

## Validation Checklist

Use this checklist when creating or reviewing plans.

### Implementation Plan Checklist

- [ ] Frontmatter between `---` delimiters (both opening AND closing)
- [ ] All 4 required fields present:
  - [ ] `plan_id` (kebab-case)
  - [ ] `plan_type: implementation`
  - [ ] `status` (one of: planning, in_progress, completed)
  - [ ] `created` (YYYY-MM-DD format)
- [ ] No YAML syntax errors (quotes, colons, indentation)
- [ ] H1 title present
- [ ] At least one phase section with format `## Phase N: Name`
- [ ] Phase numbers sequential (1, 2, 3, ...)
- [ ] All checkboxes use standard format `- [ ]` or `- [x]`
- [ ] File in correct location: `plans/{plan_id}/main.md`

### Epic Plan Checklist

- [ ] No frontmatter (or frontmatter optional and metadata inline)
- [ ] H1 title present
- [ ] Inline metadata (Status, Created) in bold
- [ ] At least one phase section with format `## Phase N: Name`
- [ ] Phases separated by `---` dividers
- [ ] Each phase has subsections: Goal, Implementation, Verification
- [ ] Uses prose descriptions (not checkbox-based tracking)
- [ ] File location: `plans/{plan_name}.md` (single file, not directory)

### Sub-Plan Checklist

- [ ] Frontmatter present with closing delimiter
- [ ] Required sub-plan fields:
  - [ ] `parent_path` (relative to parent)
  - [ ] `plan_root` (relative to root)
  - [ ] `sub_plan_category` (one of: implementation, verification, approaches)
  - [ ] `sub_plan_id` (kebab-case)
  - [ ] `level` (integer, usually 1)
- [ ] File in category directory: `plans/{parent}/implementation|verification|approaches/{sub_plan_id}.md`

---

## Testing Your Plan

### Automated Validation

Use the plan validation tools:
```bash
# Check plan syntax
python ~/.claude/scripts/plan_lifecycle.py --check ~/.claude/plans/my-plan/main.md

# Preview lifecycle updates
python ~/.claude/scripts/plan_lifecycle.py --update --dry-run ~/.claude/plans/my-plan/main.md

# Scan all plans
python ~/.claude/scripts/plan_lifecycle.py --scan ~/.claude/plans/
```

### Manual Testing

1. **Check parsing:**
   ```bash
   cd ~/.claude/plans/my-plan
   cat main.md  # Verify structure
   ```

2. **Check frontmatter:**
   ```bash
   head -20 main.md  # Should see opening --- and closing ---
   ```

3. **Check checkboxes:**
   ```bash
   grep -E "^- \[[ x]\]" main.md  # Should see all tasks
   ```

4. **Check phases:**
   ```bash
   grep "^## Phase" main.md  # Should see phase headers
   ```

---

## Common Mistakes & Fixes

| Mistake | Why It Fails | Fix |
|---------|-------------|-----|
| Missing closing `---` | Parser can't find field boundaries | Add closing delimiter after last field |
| Tabs in YAML | YAML parser rejects mixed tabs/spaces | Use 2 spaces per level, never tabs |
| `# Phase 1:` | Regex expects `##` (H2) | Change to `## Phase 1:` |
| `- [X] Task` | Capital X (expects lowercase) | Use `- [x] Task` |
| Unquoted colon in value | YAML treats as field separator | Quote value: `'Phase 2: Title'` |
| List as string | Wrong type | Use list format: `[item1, item2]` |
| No `plan_id` | Can't track plan | Add required field |
| Lives as `plans/name/main.md` but epic | Wrong directory structure | Epic should be `plans/name.md` (no directory) |

---

## Related Documentation

- [Plan File Format Specification](plan-file-format-spec.md) - Complete structure details
- [Frontmatter Fields Reference](frontmatter-fields-reference.md) - Field types and constraints
- [GitHub Issue Format Specification](github-issue-format-spec.md) - Issue creation format
- [Plan Lifecycle Management](../planning/PLAN_LIFECYCLE.md) - Lifecycle automation

---

**Last Updated**: 2026-01-28
