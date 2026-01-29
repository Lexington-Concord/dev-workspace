---
description: Wrap up work session with handoff generation and progress sync
argument-hint: [--plan <path>] [--issue <number>] [--sync] [--no-sync] [--completed <tasks>]
---

# Wrap Up Work Session

End your work session with automated progress tracking, handoff generation, and sync to GitHub Issues and/or Notion.

## Usage

```bash
# Auto-detect plan from marker
/session-done

# GitHub Issue integration
/session-done --issue 52                           # Post summary to GitHub Issue #52
/session-done --issue 52 --completed "Task 1,Task 2"  # Mark specific tasks complete

# Notion integration
/session-done --sync                               # Sync to Notion

# Combined
/session-done --issue 52 --sync                    # GitHub + Notion sync

# Legacy plan-based
/session-done --plan path/to/plan.md               # Specify plan explicitly
/session-done --no-sync                            # Skip all syncing
```

## What This Command Does

1. **Detects active plan** from todo marker, GitHub Issue context, or recent modifications
2. **Updates plan frontmatter** with session metadata:
   - Last session timestamp
   - Completed todos count
   - Current phase
   - Session summary
3. **Generates handoff document** in `.handoffs/session-YYYY-MM-DD-HHMM.md`
4. **Syncs progress** (optional):
   - **GitHub**: Posts session summary comment, updates task checkboxes, auto-closes if complete
   - **Notion**: Syncs plan metadata and progress to Notion database

## GitHub Issue Integration

When working on a GitHub Issue (via `/start-issue`):

```bash
/session-done --issue 52
```

**What happens:**
1. Posts a session summary comment to Issue #52
2. Updates task checkboxes based on completed todos
3. Auto-closes issue if all tasks complete
4. Updates plan frontmatter with GitHub sync metadata

**With explicit task completion:**
```bash
/session-done --issue 52 --completed "Task 1,Task 2,Task 3"
```

**Output example:**
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Session Wrap-Up: Issue #52
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Step 1: Updating session metadata...
✓ Updated session metadata in frontmatter

Step 2: Generating handoff document...
✓ Generated handoff: .handoffs/session-2026-01-19-0332.md

Step 3: Syncing to GitHub Issue #52...
✓ Posted session summary comment
✓ Updated 3 task checkboxes
✓ Issue complete - auto-closed

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Session complete!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📄 Handoff document: .handoffs/session-2026-01-19-0332.md
🔗 GitHub Issue: https://github.com/owner/repo/issues/52

Next session: Copy the resumption prompt from the handoff doc
```

## Notion Integration

When `--sync` flag is provided:

```bash
/session-done --sync
```

**Requirements:**
- `NOTION_TOKEN` environment variable set
- Plan has `notion_sync: true` in frontmatter (optional)

**What syncs to Notion:**
- Plan metadata (title, status, phase)
- Progress percentage
- Last session timestamp
- Completed todos count
- Session summary

**Output example:**
```
Step 4: Syncing to Notion...
✓ Synced to Notion database
🔗 Notion page: https://notion.so/...
```

## Plan Marker System

Add a todo marker at session start for auto-detection:

```
📍 Working on: plan-name
```

**Supported formats:**
- `📍 Working on: plan-name`
- `Active plan: plan-name`
- `Plan: plan-name`

**Without marker:**
- Falls back to most recently modified plan (last 2 hours)
- May pick wrong plan if working on multiple

## Session Handoff

The command generates a handoff document containing:

- **Summary** - What was accomplished
- **Progress** - Percentage complete, todos done
- **Changes** - Git diff stats
- **Resumption prompt** - Copy-paste to resume work

## Resuming Work

Copy the resumption prompt from the handoff doc:

```bash
cat ~/.claude/plans/project-name/.handoffs/session-2026-01-19-0352.md
```

Paste into new Claude session to resume with full context.

**Or resume from GitHub Issue:**
```bash
/start-issue 52  # Pulls context and tasks automatically
```

## Options

| Option | Description |
|--------|-------------|
| `--issue <number>` | GitHub Issue number (posts summary, updates tasks, auto-closes) |
| `--completed <tasks>` | Comma-separated list of completed task names (with `--issue`) |
| `--sync` | Enable Notion sync (requires `NOTION_TOKEN`) |
| `--no-sync` | Disable all syncing (GitHub + Notion) |
| `--plan <path>` | Specify plan file explicitly (bypasses auto-detection) |

## Examples

```bash
# Standard session wrap-up (no sync)
/session-done

# GitHub Issue workflow
/session-done --issue 52

# GitHub + Notion sync
/session-done --issue 52 --sync

# Notion only
/session-done --sync

# Skip all sync
/session-done --no-sync

# Explicit plan + Notion
/session-done --plan ~/.claude/plans/auth-system/main.md --sync

# GitHub with explicit task completion
/session-done --issue 52 --completed "Setup database,Write tests,Update docs"
```

## Implementation

The command orchestrates:
- `$HOME/.claude/scripts/session_complete.py` - Update session metadata
- `$HOME/.claude/scripts/generate_handoff.py` - Create handoff document
- `$HOME/.claude/scripts/sync_github_issue.py` - Sync to GitHub Issues (optional)

## Frontmatter Updates

Session metadata added to plan frontmatter:

```yaml
---
last_session:
  date: '2026-01-19T03:52:30.908771+00:00'
  completed_todos: 3
  todos_this_session: 3
  current_phase: 1
  summary: Implemented session tracking
  handoff_path: .handoffs/session-2026-01-19-0352.md
  github_issue: 52
  github_synced: true

progress:
  overall: 45
  total_todos: 20
  completed_todos: 9
  pending_todos: 11

github_sync: true
notion_sync: true
---
```

## Best Practices

1. **Start with `/start-issue`** for GitHub-first workflow (recommended)
2. **Add marker todo** at session start if using plan-based workflow
3. **Run `/session-done`** before closing Claude (don't skip!)
4. **Copy handoff prompt** for seamless resumption
5. **Use `--issue`** when working on GitHub Issues
6. **Use `--sync`** when Notion integration is working
7. **Review handoff doc** before starting next session

## Troubleshooting

**"No active plan file found":**
- Add a plan marker todo: `📍 Working on: plan-name`
- Or specify plan explicitly: `/session-done --plan path/to/plan.md`

**"Failed to update session metadata":**
- Check plan file has valid frontmatter
- Ensure plan file is writable

**"GitHub sync failed":**
- Verify issue number is correct
- Check GitHub CLI (`gh`) is authenticated
- Ensure repository has the issue

**"Notion sync failed":**
- Verify `NOTION_TOKEN` environment variable is set
- Check Notion API connectivity
- Sync is optional - handoff still works without it

**"Cannot find completed tasks":**
- Use exact task names from the issue description
- Tasks are matched case-insensitively
- Verify issue has task list format (`- [ ] Task name`)

## Workflow Comparison

### GitHub-First (Recommended)
```bash
/start-issue 52        # Pull context from GitHub
[Do work...]
/session-done --issue 52   # Sync back to GitHub
```

### Plan-Based (Legacy)
```bash
📍 Working on: my-plan
[Do work...]
/session-done          # Auto-detect from marker
```

### Hybrid
```bash
/start-issue 52        # GitHub context
📍 Working on: my-plan # Track locally
[Do work...]
/session-done --issue 52 --sync  # Sync to both
```

## Related Commands

- `/start-issue` - Start work on a GitHub Issue
- `/start-phase` - Start work on a plan phase
- `/plan-to-issues` - Convert plan to GitHub Issues
- `/remember` - Capture learnings to memory
- `/recall` - Search memory files

## Documentation

- Full documentation: `global-claude/docs/planning/SESSION_TRACKING.md`
- Handoff format: [handoff-format-spec.md](../docs/formats/handoff-format-spec.md)
