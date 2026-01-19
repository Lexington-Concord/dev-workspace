---
description: Wrap up work session with handoff generation
argument-hint: [--plan <path>] [--sync]
---

# Session Done

Wrap up work session by updating plan metadata, generating handoff document, and optionally syncing to Notion.

## Usage

```bash
/session-done                # Auto-detect plan from marker
/session-done --sync         # Include Notion sync
/session-done --plan <path>  # Specify plan explicitly
```

## Arguments

- **--plan <path>**: Path to plan file (optional, auto-detects from plan marker)
- **--sync**: Sync progress to Notion (optional)

## What It Does

1. **Updates plan frontmatter** with session metadata:
   - Last session date/time
   - Todos completed this session
   - Current phase (if applicable)
   - Session summary from git diff
   - Progress percentage

2. **Generates handoff document** in `.handoffs/`:
   - Session summary
   - Changes made (git diff stats)
   - Progress metrics
   - Resumption prompt (copy-paste ready)

3. **Optionally syncs to Notion** (with `--sync`):
   - Updates progress percentage
   - Updates last session metadata
   - Syncs todo completion status

## Plan Marker System

For auto-detection, add a plan marker todo:

```
📍 Working on: plan-name
```

Supported formats:
- `📍 Working on: plan-name`
- `Active plan: plan-name`
- `Plan: plan-name`

## Examples

```bash
# End session with auto-detection
📍 Working on: auth-implementation
[Do work...]
/session-done

# End session with Notion sync
/session-done --sync

# Specify plan explicitly
/session-done --plan ~/.claude/plans/my-project/main.md

# Specify plan and sync
/session-done --plan ~/.claude/plans/my-project/main.md --sync
```

## Output

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Session Wrap-Up: main.md
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Step 1: Updating session metadata...
✓ Updated session metadata in frontmatter

Step 2: Generating handoff document...
✓ Generated handoff: .handoffs/session-2026-01-19-0332.md

Step 3: Syncing to Notion... (if --sync)
✓ Synced to Notion

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Session complete!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📄 Handoff document: .handoffs/session-2026-01-19-0332.md

Next session: Copy the resumption prompt from the handoff doc

Continuing work on plan at ~/.claude/plans/my-project/main.md

Context:
- Progress: 67% complete (8/12 todos done)
- Last session: Completed Part B
- Handoff doc: .handoffs/session-2026-01-19-0332.md

✨ Ready to resume in a fresh session!
```

## Resuming Work

Copy the resumption prompt from the handoff document and paste into a new Claude session for seamless continuation.

## What To Do

When this skill is invoked:

1. **Parse arguments** from user input after `/session-done`:
   - Extract `--plan <path>` if provided
   - Extract `--sync` flag if provided

2. **Execute the script** using the Bash tool:
   ```bash
   ~/.claude/skills/session-done.sh [arguments]
   ```

3. **Display the full output** to the user (script handles formatting)

### Argument Examples

```bash
# No arguments (auto-detect)
~/.claude/skills/session-done.sh

# With sync
~/.claude/skills/session-done.sh --sync

# With explicit plan
~/.claude/skills/session-done.sh --plan ~/.claude/plans/my-project/main.md

# Both
~/.claude/skills/session-done.sh --plan ~/.claude/plans/my-project/main.md --sync
```

## Implementation Details

The script `~/.claude/skills/session-done.sh`:
- Reads plan marker from `~/.claude/todos/*.json`
- Calls `~/.claude/scripts/session_complete.py` to update metadata
- Calls `~/.claude/scripts/generate_handoff.py` to create handoff doc
- Optionally calls `~/.claude/scripts/sync_notion_plan.py` if `--sync` flag provided

## Documentation

Full documentation: `~/.claude/docs/SESSION_TRACKING.md`

## Related Skills

- `/sync-notion` - Sync plan to Notion without ending session
- `/remember` - Capture learnings to memory
- `/recall` - Search memory files
