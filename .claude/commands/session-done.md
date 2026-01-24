---
description: Wrap up work session with handoff generation
argument-hint: [--plan <path>] [--no-sync]
---

# Session Done

Wrap up work session by updating plan metadata, generating handoff document, and syncing progress to GitHub.

## Usage

```bash
/session-done                # Auto-detect plan, sync to GitHub
/session-done --no-sync      # Skip GitHub sync
/session-done --plan <path>  # Specify plan explicitly
```

## Arguments

- **--plan <path>**: Path to plan file (optional, auto-detects from plan marker)
- **--no-sync**: Skip GitHub issue sync (default: sync enabled)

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

3. **Syncs progress to GitHub** (unless `--no-sync`):
   - Parses **active plan** for completed tasks
   - Closes corresponding GitHub issues (labeled `plan:{plan_id}`)
   - Reports sync status in output
   - Only syncs if plan has `github_sync: true` in frontmatter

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

# Specify plan explicitly
/session-done --plan ~/.claude/plans/my-project/main.md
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

Step 3: Syncing to GitHub...
✓ Closed 2 issues (#5, #8)
✓ No new issues to create

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Session complete!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📄 Handoff document: .handoffs/session-2026-01-19-0332.md
🔗 GitHub issues: https://github.com/owner/repo/issues?q=label:roadmap-sync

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

# With explicit plan
~/.claude/skills/session-done.sh --plan ~/.claude/plans/my-project/main.md
```

## Implementation Details

The script `~/.claude/skills/session-done.sh`:
- Reads plan marker from `~/.claude/todos/*.json`
- Calls `~/.claude/scripts/session_complete.py` to update metadata
- Calls `~/.claude/scripts/generate_handoff.py` to create handoff doc

## Documentation

Full documentation: `~/.claude/docs/SESSION_TRACKING.md`

## Related Skills

- `/remember` - Capture learnings to memory
- `/recall` - Search memory files
