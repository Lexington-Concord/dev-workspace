# Session Tracking Workflow

**Automated session wrap-up with handoff documents for seamless resumption.**

Session tracking maintains continuity across work sessions by capturing progress, generating handoff documents, and updating plan metadata automatically.

## Overview

Session tracking solves the "where was I?" problem when resuming work:

**Without session tracking:**
- Manually remind Claude about progress
- Reconstruct context from git history
- Repeat completed work
- Lose momentum between sessions

**With session tracking:**
- `/session-done` captures everything automatically
- Handoff documents provide exact resumption prompts
- Plan metadata tracks progress
- Copy-paste to resume exactly where you left off

## Quick Start

### 1. Start Session with Plan Marker

```
📍 Working on: session-tracking-implementation
```

Add this as your first todo when working on a plan.

### 2. Track Work with Todos

```
- Implement feature X
- Write tests for feature X
- Update documentation
```

Mark todos complete as you work - progress auto-updates.

### 3. End Session with `/session-done`

```bash
# Auto-detects plan from marker
/session-done

# Include Notion sync
/session-done --sync
```

### 4. Resume with Handoff Prompt

Copy resumption prompt from `.handoffs/session-YYYY-MM-DD-HHMM.md` and paste into new session.

## Plan Marker System

### Marker Formats

**All these formats work:**
- `📍 Working on: plan-name`
- `Active plan: plan-name`
- `Plan: plan-name`

**How it works:**
1. `/session-done` reads most recent todo file (`~/.claude/todos/*.json`)
2. Searches for todo matching marker pattern
3. Extracts plan name
4. Finds plan file in `~/.claude/plans/`

### Why Markers Matter

**With marker todo:**
```bash
/session-done
# ✓ Found plan marker: session-tracking-implementation
# ✓ Using plan: main.md
```

**Without marker todo:**
```bash
/session-done
# ⚠️  No plan marker found, falling back to recently modified plan...
# ✓ Using plan: some-other-plan.md  # (might be wrong!)
```

**Fallback behavior:**
- Searches for plan files modified in last 2 hours
- Uses most recently modified
- May pick wrong plan if you've been working on multiple

### Adding Markers

**Best practice - add immediately:**

```
User: "Implement the auth system according to the plan"
Claude: [Creates todo: 📍 Working on: auth-system-implementation]
Claude: [Creates regular work todos]
```

**Mid-session addition:**

```
User: "Add a plan marker for session-tracking-implementation"
Claude: [Uses TodoWrite to add: 📍 Working on: session-tracking-implementation]
```

## Session Wrap-Up Command

### Basic Usage

```bash
# Auto-detect plan from marker
/session-done

# Explicitly specify plan
/session-done --plan ~/.claude/plans/my-project/main.md

# Include Notion sync
/session-done --sync
```

### What Happens

**Step 1: Update session metadata**

Updates plan frontmatter with:
- Last session date/time
- Todos completed this session
- Current phase (if applicable)
- Session summary from git diff
- Progress percentage

**Step 2: Generate handoff document**

Creates `.handoffs/session-YYYY-MM-DD-HHMM.md` with:
- Session summary
- Changes made (git diff stats)
- Progress metrics
- Resumption prompt (copy-paste ready)

**Step 3: Optionally sync to Notion** (with `--sync`)

Updates Notion database:
- Progress percentage
- Last session metadata
- Todo completion status

### Output Example

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Session Wrap-Up: main.md
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Step 1: Updating session metadata...
✓ Updated session metadata in frontmatter

Step 2: Generating handoff document...
✓ Generated handoff: .handoffs/session-2026-01-19-0332.md

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Session complete!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📄 Handoff document: .handoffs/session-2026-01-19-0332.md

Next session: Copy the resumption prompt from the handoff doc

Continuing work on the plan at ~/.claude/plans/session-tracking-implementation/main.md

Context:
- Progress: 67% complete (8/12 todos done)
- Last session: Completed Part B - hook implementation
- Handoff doc: .handoffs/session-2026-01-19-0332.md

Read the plan file first to understand remaining work.

✨ Ready to resume in a fresh session!
```

## Handoff Document Structure

### File Location

```
~/.claude/plans/
└── my-project/
    ├── main.md
    └── .handoffs/
        ├── session-2026-01-19-0332.md
        └── session-2026-01-19-1045.md
```

### Template Structure

```markdown
# Session Handoff: 2026-01-19 03:32 UTC

## Summary

Completed Phase 1 Part B: Enhanced TodoWrite hook implementation.
All tests passing, session tracking fully functional.

## Progress

- **Overall**: 67%
- **Todos completed this session**: 5
- **Total completed**: 8/12

## Changes This Session

```
.claude/hooks/post_todo_complete.sh | 45 ++++++++++++++++++++++
.claude/scripts/session_complete.py | 23 ++++++------
tests/test_session_tracking.py       | 38 ++++++++++++++++++
3 files changed, 95 insertions(+), 11 deletions(-)
```

## Resumption Prompt

Copy and paste this into your next session:

```
Continuing work on the plan at ~/.claude/plans/session-tracking-implementation/main.md

Context:
- Progress: 67% complete (8/12 todos done)
- Last session: Completed Part B - hook implementation
- Current phase: Phase 1 Part C - Documentation
- Handoff doc: .handoffs/session-2026-01-19-0332.md

Next steps:
- Update CLAUDE.md with session tracking conventions
- Document /session-done usage
- Add handoff template examples

Read the plan file first to understand remaining work.
```
```

### Summary Section

**Auto-generated from:**
- Git diff summary
- Completed todos
- Phase information

**Examples:**

```markdown
## Summary

Session in progress
```
(No meaningful changes yet)

```markdown
## Summary

Implemented auth middleware and tests.
Fixed type errors in user service.
Updated API documentation.
```
(From git commits and completed todos)

### Progress Section

**Metrics:**
- Overall progress percentage
- Todos completed this session
- Total completed vs total todos

**Calculated from:**
- TodoWrite completion tracking
- Plan frontmatter metadata

### Changes Section

**Git diff stats:**
- Files changed
- Lines added/removed
- Commit summaries (if any)

**Captures:**
- Committed changes
- Uncommitted staged changes
- Uncommitted unstaged changes

### Resumption Prompt

**Copy-paste ready:**
- Full context for Claude
- Progress metrics
- Phase information
- Next steps (if specified)
- Link to handoff doc

**Usage:**
1. Open handoff document
2. Find "## Resumption Prompt" section
3. Copy content inside code block
4. Paste into new Claude session
5. Claude reads plan and continues

## Plan Frontmatter Metadata

### Session Tracking Fields

```yaml
---
plan_id: session-tracking-implementation
status: in_progress

# Session tracking metadata
last_session:
  date: '2026-01-19T03:32:49.969814+00:00'
  completed_todos: 5
  todos_this_session: 5
  current_phase: "Phase 1 Part C"
  summary: "Completed hook implementation, all tests passing"
  handoff_path: .handoffs/session-2026-01-19-0332.md

# Progress tracking
progress:
  overall: 67
  total_todos: 12
  completed_todos: 8
  pending_todos: 4
---
```

### Field Descriptions

**last_session.date:**
- ISO 8601 timestamp
- UTC timezone
- Automatically set by session_complete.py

**last_session.completed_todos:**
- Todos marked complete in this session
- Counts only this session's completions
- Reset each session

**last_session.todos_this_session:**
- Total todos worked on this session
- Includes completed + pending
- Tracks session activity level

**last_session.current_phase:**
- Current phase name (if applicable)
- Extracted from plan structure
- Null if not using phases

**last_session.summary:**
- Brief description of session work
- Generated from git diff
- Fallback: "Session in progress"

**last_session.handoff_path:**
- Relative path to handoff document
- From plan directory root
- Used to find resumption prompt

**progress.overall:**
- Percentage complete (0-100)
- Calculated: (completed_todos / total_todos) * 100
- Rounded to nearest integer

**progress.total_todos:**
- Total todos in plan
- Counts all todos (completed + pending)
- Updated as todos added/removed

**progress.completed_todos:**
- Total completed across all sessions
- Cumulative count
- Never decreases

**progress.pending_todos:**
- Todos not yet completed
- Calculated: total_todos - completed_todos
- Changes as work progresses

## Integration with Workflows

### TodoWrite Integration

**Session tracking is TodoWrite-native:**

1. **Add plan marker as first todo**
2. **Track work with regular todos**
3. **Mark todos complete** - progress auto-updates
4. **Run `/session-done`** - captures all completed work

**Example workflow:**

```
User: "Work on auth implementation plan"

Claude:
[TodoWrite: 📍 Working on: auth-implementation]
[TodoWrite: Implement JWT validation]
[TodoWrite: Add password hashing]
[TodoWrite: Write auth tests]

[Implements JWT validation]
[TodoWrite: Mark "Implement JWT validation" complete]

[Implements password hashing]
[TodoWrite: Mark "Add password hashing" complete]

[Writes tests]
[TodoWrite: Mark "Write auth tests" complete]

User: "/session-done"

Claude:
✓ 3 todos completed this session
✓ Progress: 60% → 85%
✓ Handoff generated
```

### Parallel Agents Integration

**Session tracking captures parallel agent work:**

```bash
# Start session
📍 Working on: multi-agent-feature

# Spawn parallel agents
/feature-parallel "Implement auth + dashboard + API docs"

# Agents work independently
# (Each modifies different files)

# After agents complete
pytest  # Integration tests
/session-done --sync

# Handoff includes:
# - All agent changes (git diff)
# - Combined todo completion
# - Aggregated progress
```

**Git diff captures everything:**
- Agent A's auth changes
- Agent B's dashboard changes
- Agent C's documentation
- Integration test additions

### Plan Mode Integration

**Session tracking works with planning workflow:**

```bash
# Stage 1: Planning
User: "Plan the auth system implementation"
Claude: [EnterPlanMode]
Claude: [Explores codebase, designs approach]
Claude: [ExitPlanMode] → Creates ~/.claude/plans/auth-system/main.md

# Stage 2: Implementation
User: "Implement Phase 1 of the auth plan"
Claude: [TodoWrite: 📍 Working on: auth-system]
Claude: [TodoWrite: Implement JWT middleware]
Claude: [Implements and completes work]

# Stage 3: Session wrap-up
User: "/session-done --sync"
Claude: [Updates plan, generates handoff, syncs to Notion]

# Stage 4: Resumption
User: [Copies resumption prompt from handoff]
User: [Pastes in new session]
Claude: [Reads plan, understands context, continues Phase 2]
```

### Notion Sync Integration

**Session tracking updates Notion database:**

**With `--sync` flag:**
```bash
/session-done --sync
```

**Updates:**
- Progress percentage property
- Last session date property
- Todo checkboxes (if using post_todo_complete hook)
- Plan status (if changed)

**Without `--sync` flag:**
- Local updates only
- Handoff still generated
- Notion unchanged

**When to sync:**
- After completing a phase
- Before long breaks
- After significant progress
- End of day/week

**When to skip sync:**
- Quick exploratory sessions
- Mid-phase checkpoints
- Local-only experiments
- Rapid iteration

## Resuming Work Sessions

### Copy-Paste Workflow

**Standard resumption:**

1. **Open handoff document:**
   ```bash
   cat ~/.claude/plans/my-project/.handoffs/session-2026-01-19-0332.md
   ```

2. **Find "Resumption Prompt" section**

3. **Copy content inside code block:**
   ```
   Continuing work on the plan at ~/.claude/plans/my-project/main.md

   Context:
   - Progress: 67% complete (8/12 todos done)
   - Last session: Completed Part B
   - Handoff doc: .handoffs/session-2026-01-19-0332.md

   Read the plan file first to understand remaining work.
   ```

4. **Paste into new Claude session**

5. **Claude automatically:**
   - Reads plan file
   - Understands progress
   - Reviews handoff details
   - Continues work

### What Claude Sees

**From resumption prompt:**
- Plan file path
- Progress percentage
- Last session summary
- Handoff document path
- Next steps (if specified)

**Claude then reads:**
- Plan file frontmatter (full metadata)
- Plan content (phases, todos, requirements)
- Handoff document (detailed changes)
- Git history (if needed for context)

**Result:**
- Full context of work so far
- Clear understanding of next steps
- No repeated work
- Seamless continuation

## Best Practices

### Always Use Plan Markers

✅ **Do this:**
```
User: "Implement the auth system according to the plan"
Claude: [Creates todo: 📍 Working on: auth-system-implementation]
```

❌ **Don't do this:**
```
User: "Implement the auth system"
Claude: [Creates work todos without marker]
# /session-done falls back to recently modified file (unreliable)
```

### End Sessions Properly

**Always run `/session-done`:**
- Before closing Claude Code
- Before switching to different work
- After completing a phase
- Before long breaks

**Never:**
- Close Claude without wrapping up
- Skip session tracking for "quick" changes
- Forget to add plan marker
- Leave work mid-session without handoff

### Use Resumption Prompts

✅ **Copy-paste verbatim:**
- Provides exact context needed
- Includes progress metrics
- Links to handoff document
- Specifies next steps

❌ **Don't paraphrase:**
```
User: "Continue working on that auth thing we were doing"
# Vague, no context, Claude must reconstruct from history
```

### Sync to Notion Regularly

**Use `--sync` for milestones:**
```bash
# After completing a phase
/session-done --sync

# Before long breaks
/session-done --sync

# After significant progress
/session-done --sync
```

**Skip sync for:**
- Quick exploratory sessions
- Mid-phase checkpoints
- Local-only experiments
- Rapid iteration cycles

### Commit Regularly

**Session tracking uses git diff:**
- Captures committed changes
- Captures staged changes
- Captures unstaged changes

**For best handoffs:**
- Commit after completing features
- Use descriptive commit messages
- Commit tests with implementation
- Commit docs with code changes

**Git diff shows:**
- File changes
- Line counts
- Commit summaries

## Troubleshooting

### "No active plan file found"

**Problem:** `/session-done` can't find your plan

**Symptom:**
```bash
/session-done
# ❌ No active plan file found
# Add a todo marker like: 📍 Working on: plan-name
# Or specify plan with: /session-done --plan path/to/plan.md
```

**Solutions:**

1. **Add plan marker todo:**
   ```
   📍 Working on: plan-name
   ```

2. **Specify plan explicitly:**
   ```bash
   /session-done --plan ~/.claude/plans/my-project/main.md
   ```

3. **Check plan exists:**
   ```bash
   ls ~/.claude/plans/my-project/main.md
   ```

### "Session in progress" in handoff

**Problem:** Handoff shows generic "session in progress" summary

**Symptom:**
```markdown
## Summary

Session in progress
```

**Cause:**
- No git changes detected
- No completed todos
- No meaningful work yet

**Solutions:**
- Make actual code changes
- Complete some todos
- Add descriptive commit messages
- Work longer before running `/session-done`

**Note:** This is normal for exploratory sessions!

### Handoff missing recent changes

**Problem:** Recent work not in handoff document

**Symptom:**
```markdown
## Changes This Session

```
(empty)
```

**Causes:**

1. **Changes not in git:**
   - Files not created/modified
   - Changes in ignored files (.gitignore)

2. **Changes in different directory:**
   - Git diff runs from plan directory
   - Changes outside plan scope

**Solutions:**

1. **Verify git sees changes:**
   ```bash
   cd ~/.claude/plans/my-project
   git status
   git diff --stat
   ```

2. **Check working directory:**
   - Session tracking uses plan directory
   - Changes in other repos not captured

3. **Commit changes:**
   ```bash
   git add .
   git commit -m "Descriptive message"
   /session-done
   ```

### Wrong plan detected

**Problem:** `/session-done` picks wrong plan

**Symptom:**
```bash
/session-done
# ⚠️  No plan marker found, falling back to recently modified plan...
# ✓ Using plan: wrong-project.md
```

**Cause:**
- No plan marker todo
- Multiple plans modified recently
- Fallback picks most recent

**Solutions:**

1. **Add plan marker:**
   ```
   📍 Working on: correct-plan-name
   ```

2. **Specify plan explicitly:**
   ```bash
   /session-done --plan ~/.claude/plans/correct-plan/main.md
   ```

### Notion sync fails

**Problem:** `--sync` flag errors

**Symptom:**
```bash
/session-done --sync
# ⚠️  NOTION_TOKEN not set - skipping Notion sync
```

**Cause:** NOTION_TOKEN environment variable not set

**Solutions:**

1. **Set NOTION_TOKEN:**
   ```bash
   export NOTION_TOKEN=secret_xxx...
   ```

2. **Add to shell profile:**
   ```bash
   echo 'export NOTION_TOKEN=secret_xxx...' >> ~/.bashrc
   ```

3. **Skip sync for now:**
   ```bash
   /session-done  # Without --sync
   ```

## Advanced Usage

### Multiple Plans Per Session

**Switching between plans:**

```bash
# Work on plan A
📍 Working on: plan-a
[Do work on plan A]
/session-done

# Switch to plan B
📍 Working on: plan-b
[Do work on plan B]
/session-done

# Each gets separate handoff
```

**Result:**
- `.handoffs/session-2026-01-19-0332.md` (plan A)
- `.handoffs/session-2026-01-19-0445.md` (plan B)

### Archiving Old Handoffs

**Handoffs accumulate over time:**

```bash
.handoffs/
├── session-2026-01-15-0930.md
├── session-2026-01-16-1045.md
├── session-2026-01-17-1530.md
├── session-2026-01-18-0900.md
└── session-2026-01-19-1100.md
```

**Archive old handoffs:**

```bash
cd ~/.claude/plans/my-project/.handoffs
mkdir archive
mv session-2026-01-1*.md archive/
```

**Or delete after plan completion:**

```bash
rm -rf ~/.claude/plans/completed-plan/.handoffs
```

### Custom Handoff Scripts

**Session tracking is extensible:**

**Files:**
- `~/.claude/scripts/session_complete.py` - Metadata updater
- `~/.claude/scripts/generate_handoff.py` - Handoff generator

**Customize:**
- Add custom metadata fields
- Change handoff template
- Add project-specific summaries
- Integrate with other tools

**Example: Add custom field**

Edit `session_complete.py`:
```python
metadata["last_session"]["custom_field"] = "custom_value"
```

## Files and Scripts

### Command Scripts

**`~/.claude/skills/session-done.sh`**
- `/session-done` command implementation
- Plan detection logic
- Calls session_complete.py and generate_handoff.py
- Displays results and next steps

### Python Scripts

**`~/.claude/scripts/session_complete.py`**
- Updates plan frontmatter metadata
- Calculates progress percentages
- Extracts session summary from git
- Writes updated frontmatter

**`~/.claude/scripts/generate_handoff.py`**
- Generates handoff documents
- Creates resumption prompts
- Captures git diff stats
- Writes to `.handoffs/` directory

### Plan Structure

```
~/.claude/plans/
└── my-project/
    ├── main.md                          # Plan file with frontmatter
    ├── .handoffs/
    │   ├── session-2026-01-19-0332.md  # Session handoffs
    │   └── session-2026-01-19-1045.md
    └── implementation/                  # Sub-plans (if decomposed)
        └── phase-1.md
```

### Todo Files

```
~/.claude/todos/
└── session-{uuid}.json                 # Current session todos
```

**Plan marker detection:**
- Reads most recent JSON file
- Searches for marker pattern in `todos[].content`
- Extracts plan name

## Related Documentation

- `global-claude/docs/workflow/notion-mobile-workflow.md` - Notion sync workflow
- `global-claude/docs/workflow/mobile_planning_workflow.md` - Planning on mobile
- `/home/matthew/workspace/meta-work/CLAUDE.md` - Project conventions
- `/home/matthew/workspace/meta-work/WORKSPACE-PATTERNS.md` - Workspace organization

## License

This is free and unencumbered software released into the public domain.

For more information, please refer to <http://unlicense.org/>
