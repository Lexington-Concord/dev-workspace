# Handoff Format Specification

Complete specification for session and phase handoff documents.

## Overview

Handoff documents are generated at the end of work sessions to enable seamless context transfer between sessions. They capture:

- **Session summary**: What was accomplished
- **Progress status**: Current completion percentage and phase
- **Next actions**: Immediate work items to resume with
- **Resumption prompt**: Fresh-context prompt for the next Claude Code session
- **Optional context**: Files changed, agent results, test results

Handoffs follow the **fresh-context principle**: They must be completely self-contained and include all context needed to resume work without referring to previous sessions.

---

## Handoff Types

### Session Handoffs

Generated automatically at the end of a work session via `/session-done`.

**Purpose**: Enable resumption of ongoing work after a session break

**Trigger**: User completes work session and runs `/session-done --issue #N` or calls `session_complete.py`

**Scope**: Single session's work on a plan

**Content**: Summary, progress, next actions, resumption prompt

### Phase Handoffs

Generated when a major phase within a plan completes.

**Purpose**: Archive completed phase work and provide context for subsequent phases

**Trigger**: Phase progress reaches 100% (automatic via `plan_lifecycle.py` or manual via `/session-done`)

**Scope**: All work across potentially multiple sessions within a phase

**Content**: Phase summary, completion verification, lessons learned, next phase context

---

## Naming Conventions

### Session Handoff Format

```
session-YYYY-MM-DD-[descriptor].md
```

**Pattern**: Date-based with optional descriptor for clarity

**Examples**:
- `session-2026-01-28-1430.md` - Session with timestamp
- `session-2026-01-28-issue-61.md` - Session for specific GitHub issue
- `session-2026-01-28-format-spec-phase0.md` - Session with plan and phase info
- `session-2026-01-28-latest.md` - Latest session (symlink target)

**Components**:
- `YYYY-MM-DD` - ISO date of session end
- `[descriptor]` - Optional human-readable context (lowercase, hyphens)

### Phase Handoff Format

```
phase-[slug]-YYYYMMDD-HHMMSS.md
```

**Pattern**: Plan slug with ISO timestamp (no time zone abbreviations)

**Examples**:
- `phase-stateless-swinging-wozniak-20260128-144300.md` - Full phase completion
- `phase-delightful-knitting-eclipse-20260127-180000.md` - Another example

**Components**:
- `phase-` - Prefix indicating phase handoff
- `[slug]` - Kebab-case plan identifier
- `YYYYMMDD` - Date of phase completion
- `HHMMSS` - Time of phase completion (24-hour UTC format)

---

## Location Rules

### Session Handoffs

Stored in `.handoffs/` directory at the workspace or plan level.

**Workspace-level** (for plan files in `~/.claude/plans/plan-name/main.md`):
```
~/.claude/plans/
└── plan-name/
    ├── main.md
    └── .handoffs/
        ├── session-2026-01-27-phase5.md
        ├── session-2026-01-28-format-spec-phase0.md
        └── session-2026-01-28-issue-61.md
```

**Project-level** (for workspace plans in `/path/to/workspace/`):
```
/path/to/workspace/
├── meta-work/
├── .handoffs/
│   ├── session-2026-01-27-1430.md
│   └── session-2026-01-28-latest.md
└── ...
```

**Symlink convention**: Latest handoff may be symlinked as `session-latest.md` for quick access

### Phase Handoffs

Stored in same `.handoffs/` directory as session handoffs for phase-level archival.

```
~/.claude/plans/
└── plan-name/
    ├── main.md
    └── .handoffs/
        ├── session-2026-01-27-1430.md
        └── phase-plan-name-20260127-180000.md
```

---

## Required Sections

All handoff documents MUST include these sections:

### 1. Header

```markdown
# Session Handoff: [Title]

**Date**: YYYY-MM-DD HH:MM UTC
**Status**: in_progress | completed
**Plan**: [link to plan file or plan name]
```

**Purpose**: Immediately identify what was worked on and when

**Date format**: ISO 8601 with UTC timezone

**Status**: Whether work on the plan is ongoing or the plan is complete

**Plan reference**: Absolute path to plan file or plan name for context

### 2. Summary

```markdown
## Summary

[1-3 sentences describing what was accomplished this session]
[Key decisions or discoveries]
[Blockers encountered and how they were addressed]
```

**Purpose**: Quick understanding of session outcome without reading full document

**Length**: 50-200 words

**Content guidelines**:
- Focus on WHAT was accomplished, not HOW
- Include key decisions or unexpected discoveries
- Mention blockers only if they affect next steps
- Use past tense

### 3. Progress

```markdown
## Progress

- **Overall**: X% complete
- **Todos completed this session**: N
- **Total completed**: N/M
- **Current phase**: Phase X: [Name]
```

**Purpose**: Track completion status at a glance

**Fields**:
- **Overall**: Percentage of entire plan complete (0-100%)
- **Todos this session**: Count of tasks completed in this session only
- **Total completed**: Fraction format (N completed / M total)
- **Current phase**: Active phase name (optional if completed)

**Metadata source**: Extracted from plan frontmatter by `session_complete.py`

### 4. Next Actions

```markdown
## Next Actions

- [ ] Action from next unchecked todo
- [ ] Another action
- [ ] Third action

**Note**: Extracted from unchecked todos in plan. Update plan file for most current list.
```

**Purpose**: Immediate work items to resume with

**Content**:
- Up to 5 unchecked todos from plan file (in order)
- Each as a checkbox for easy copying into session context
- Note that these are extracted from plan, not hardcoded

**Source**: `generate_handoff.py` extracts via regex `^- \[ \] (.+)`

**When empty**: Omit section if no pending todos remain

### 5. Resumption Prompt

```markdown
## Resumption Prompt

Copy and paste this into your next session:

\`\`\`
Continuing work on [plan name] at [plan path]

Context:
- Current phase: Phase X: [Name]
- Progress: Y% complete
- Last session: [brief summary]
- Handoff doc: [path to this document]

Read the plan file first to understand the full scope.
\`\`\`
```

**Purpose**: Fresh-context prompt for next session

**CRITICAL REQUIREMENT**: Must be completely self-contained with:
- Plan file absolute path
- Current phase name
- Progress percentage
- Brief summary of last session
- Path to this handoff document
- Instruction to read the plan file

**Why fresh-context is critical**: Next Claude Code session may not have previous conversation history. All context must be in the prompt itself.

**Format**: Wrapped in markdown code block for easy copy-paste

**Generator**: Created by `generate_resumption_prompt()` in `generate_handoff.py`

---

## Optional Sections

Handoffs may include these sections if applicable:

### Changes This Session

```markdown
## Changes This Session

\`\`\`
path/to/file.py         | 24 ++--
path/to/other.py        |  8 ++-
global-claude/docs/...  | 15 +++
3 files changed, 47 insertions(+)
\`\`\`
```

**Purpose**: Track which files were modified

**Source**: Output of `git diff --stat` for plan directory

**When to include**: Only if git changes exist in plan directory

**Generator**: `get_git_diff_summary()` in `generate_handoff.py`

### Active Phase Execution

```markdown
## Active Phase Execution

- **Phase**: Phase 3: Implementation
- **Started**: 2026-01-27 14:30 UTC
- **Agents spawned**: 3
- **Progress**: 8/12 tasks complete

**Agent IDs**: agent-001, agent-002, agent-003
```

**Purpose**: Track concurrent work when agents are spawned

**When to include**: Only if `current_phase` contains execution metadata (dict format)

**Fields**:
- **Phase**: Active phase name
- **Started**: When phase execution began
- **Agents spawned**: Count of parallel agents
- **Progress**: Task completion within phase
- **Agent IDs**: IDs of running agents (for status checking)

**Source**: `include_phase_execution_context()` in `generate_handoff.py` via `detect_phase_execution()`

### Test Results

```markdown
## Test Results

\`\`\`
✅ pytest: 150 passed, 0 failed
✅ ruff: 0 violations
✅ mypy: 0 errors
\`\`\`
```

**Purpose**: Document quality assurance status

**When to include**: If test runs occurred during session

**Include**:
- Test suite name and results
- Linting results (ruff violations)
- Type checking results (mypy errors)

### Agent Results

```markdown
## Agent Results

**Agent 001** (code-review):
- Reviewed 5 files
- Found 3 issues (2 critical, 1 minor)
- [Link to detailed agent output]

**Agent 002** (implementation):
- Implemented Phase 2 tasks
- Created 3 new files, modified 7 existing
- All tests passing
```

**Purpose**: Summarize work completed by parallel agents

**When to include**: When agents were spawned during the session

**Format**:
- One subsection per agent
- Brief summary of agent's work
- Link to detailed output if stored separately

---

## Generation Pipeline

### Step 1: Session Complete (`session_complete.py`)

Runs at end of session via `/session-done` or user invocation.

**Actions**:
1. Reads plan file and parses frontmatter
2. Calculates todo progress from checkboxes
3. Detects current phase
4. Updates frontmatter with `last_session` metadata:
   ```yaml
   last_session:
     date: 2026-01-28T14:30:00.000000+00:00
     completed_todos: 5
     todos_this_session: 3
     current_phase: Phase 2: Implementation
     summary: Completed Phase 1, began implementation
     handoff_path: .handoffs/session-2026-01-28-1430.md
   ```
5. Updates `progress` field (overall percentage, completed/total counts)
6. Triggers lifecycle update (phase transitions, completion detection)

**Output**: Updated plan frontmatter (in place)

### Step 2: Generate Handoff (`generate_handoff.py`)

Runs after `session_complete.py` completes.

**Actions**:
1. Reads plan file (with updated frontmatter)
2. Extracts session metadata from `last_session` field
3. Collects handoff data:
   - Progress statistics
   - Next actions (unchecked todos)
   - Git diff summary
   - Phase execution context
   - Resumption prompt
4. Renders markdown document
5. Writes to handoff location

**Inputs**: Plan file path, session metadata (from frontmatter), handoff output path

**Output**: Handoff markdown file at `.handoffs/session-YYYY-MM-DD-*.md`

**Generator functions**:
- `extract_next_actions()` - Finds unchecked todos
- `get_git_diff_summary()` - Gets git changes
- `generate_resumption_prompt()` - Creates fresh-context prompt
- `include_phase_execution_context()` - Adds agent metadata
- `_build_handoff_content()` - Renders final markdown

---

## Fresh-Context Principle

Handoff documents MUST be completely self-contained and usable in a new Claude Code session without access to previous conversation history.

### What Must Be Included

✅ **Plan file absolute path** - So next session can locate and read it
✅ **Current phase name and number** - Understanding position in work
✅ **Progress percentage** - High-level completion status
✅ **Brief session summary** - What was done and why
✅ **Blocking issues** - Any problems preventing next steps
✅ **Git diff summary** - Files modified (for context)
✅ **Next actions** - Exact next steps from plan file
✅ **Links to related resources** - Other plans, issues, documentation

### What Must NOT Be Included

❌ "As discussed earlier..." - Use full context instead
❌ "You know how we..." - Replace with explicit description
❌ "Last time we found..." - Include findings, not references
❌ Ambiguous pronouns - Use specific names/paths
❌ Implicit assumptions - State all preconditions

### Implementation Details

**Resumption prompt**: Generated by `generate_resumption_prompt()` in `generate_handoff.py`:

```python
def generate_resumption_prompt(
    plan_file: Path,
    frontmatter: dict,
    session_metadata: dict,
    current_phase: str | None,
) -> str:
    """Generate resumption prompt for next session.

    Includes:
    - Plan file path
    - Current phase
    - Progress percentage
    - Brief session summary
    - Handoff document location
    """
```

**Example output**:
```
Continuing work on the plan at /home/matthew/workspace/meta-work/global-claude/plans/stateless-swinging-wozniak.md

Context:
- Current phase: Phase 1: Create Core Format Specifications
- Progress: 0% complete
- Last session: Phase 0 complete. Archived 37 non-conformant plans, established baseline with 4 canonical examples.
- Handoff doc: /home/matthew/workspace/meta-work/.handoffs/session-2026-01-28-format-spec-phase0.md

Read the plan file first to understand the full scope.
```

---

## Examples

### Minimal Session Handoff

```markdown
# Session Handoff: Format Spec Phase 1

**Date**: 2026-01-28 15:30 UTC
**Status**: in_progress
**Plan**: /home/matthew/workspace/meta-work/global-claude/plans/stateless-swinging-wozniak.md

## Summary

Created plan-file-format-spec.md documenting both implementation and epic plan formats with complete examples and validation rules.

## Progress

- **Overall**: 17% complete
- **Todos completed this session**: 1
- **Total completed**: 1/6
- **Current phase**: Phase 1: Create Core Format Specifications

## Next Actions

- [ ] Create frontmatter-fields-reference.md
- [ ] Create github-issue-format-spec.md
- [ ] Create parsing-patterns-reference.md
- [ ] Create handoff-format-spec.md (this document)
- [ ] Create README.md for docs/formats/

## Resumption Prompt

\`\`\`
Continuing work on the plan at /home/matthew/workspace/meta-work/global-claude/plans/stateless-swinging-wozniak.md

Context:
- Current phase: Phase 1: Create Core Format Specifications
- Progress: 17% complete
- Last session: Created plan-file-format-spec.md with implementation and epic formats
- Handoff doc: /home/matthew/workspace/meta-work/.handoffs/session-2026-01-28-format-spec-phase1.md

Read the plan file first to understand the full scope.
\`\`\`
```

### Detailed Session Handoff

See `/home/matthew/workspace/meta-work/.handoffs/session-2026-01-28-format-spec-phase0.md` for a comprehensive example including:
- Executive summary
- Detailed accomplishments
- Critical discoveries and decisions
- Files created/modified
- Key context for next session
- Related resources

---

## Validation Checklist

### Required Elements

- [ ] Header section with date, status, plan reference
- [ ] Summary section (1-3 sentences)
- [ ] Progress section with overall %, todos completed, current phase
- [ ] Next Actions section (or note if complete)
- [ ] Resumption Prompt section (in code block)

### Content Quality

- [ ] Resumption prompt is completely self-contained
- [ ] No references to "as discussed" or implicit context
- [ ] All file paths are absolute
- [ ] Plan file path is correct and will resolve
- [ ] Phase name matches current phase in plan file

### Formatting

- [ ] Markdown syntax is valid
- [ ] Code blocks use triple backticks with language
- [ ] Dates are ISO 8601 format (YYYY-MM-DD HH:MM UTC)
- [ ] Links use markdown format `[text](path)`

---

## Related Specifications

- [Plan File Format Specification](plan-file-format-spec.md) - Plan structure that generates handoffs
- [Frontmatter Fields Reference](frontmatter-fields-reference.md) - `last_session` metadata structure
- [GitHub Issue Format](github-issue-format-spec.md) - Issue linking in handoffs

---

## Implementation Reference

### Key Scripts

| Script | Purpose |
|--------|---------|
| `session_complete.py` | Update plan frontmatter with session metadata |
| `generate_handoff.py` | Create handoff markdown document |
| `plan_lifecycle.py` | Detect phase completion, trigger phase transitions |

### Key Functions

**In `generate_handoff.py`**:
- `extract_next_actions(plan_content)` - Lines 90-113
- `get_git_diff_summary(plan_dir)` - Lines 30-83
- `generate_resumption_prompt()` - Lines 152-200
- `include_phase_execution_context()` - Lines 116-149
- `_build_handoff_content()` - Lines 303-342

**Regex Patterns**:
- Unchecked todos: `r"^- \[ \] (.+)"` (line-anchored)
- Next actions: First 5 matching unchecked todos

---

**Last Updated**: 2026-01-28
