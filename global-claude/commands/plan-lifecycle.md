# Plan Lifecycle Management

Automatically manages plan status transitions - completion detection and phase advancement.

## Overview

The plan lifecycle system closes the automation gap between "work done" and "plan marked complete". It:

- **Auto-completes plans** when progress reaches 100%
- **Advances phases** when current phase todos are done
- **Propagates completion** to parent plans when sub-plans complete
- **Triggers reviews** on phase completion

## Usage

```bash
# Check plan status (read-only)
python $HOME/.claude/scripts/plan_lifecycle.py --check ~/.claude/plans/my-project/main.md

# Update lifecycle (completion, phase transitions)
python $HOME/.claude/scripts/plan_lifecycle.py --update ~/.claude/plans/my-project/main.md

# Scan all plans for stale status
python $HOME/.claude/scripts/plan_lifecycle.py --scan ~/.claude/plans/

# Dry-run to preview changes
python $HOME/.claude/scripts/plan_lifecycle.py --update --dry-run ~/.claude/plans/my-project/main.md

# Update without triggering review
python $HOME/.claude/scripts/plan_lifecycle.py --update --no-review ~/.claude/plans/my-project/main.md
```

## Automatic Integration

Lifecycle management runs automatically:

1. **On `/session-done`** - `session_complete.py` calls `update_lifecycle()` after updating session metadata
2. **On todo completion** - `post_todo_complete.sh` hook runs lifecycle check after each TodoWrite

You don't need to run the script manually - it's integrated into the normal workflow.

## How It Works

### Plan Completion Detection

A plan is marked complete when:

1. **Plans with sub-plans:** All sub-plans have `status: completed`
2. **Plans without sub-plans:** Progress reaches 100% (all `- [x]` checkboxes)

```yaml
# Before (100% progress but not marked complete)
status: in_progress
progress:
  overall: 100
  completed: 10
  total: 10

# After lifecycle update
status: completed
completed: '2026-01-22T10:30:00+00:00'
```

### Phase Transition Detection

When current phase reaches 100%:

1. Old phase is noted for review trigger
2. `current_phase` advances to next phase
3. Review is triggered for completed phase

```yaml
# Before
current_phase: "Phase 1: Setup"

# After (Phase 1 complete)
current_phase: "Phase 2: Implementation"
```

### Parent Plan Propagation

When a sub-plan completes:

1. Parent plan progress is recalculated
2. If all sub-plans complete, parent is marked complete
3. Propagation continues up the hierarchy

## CLI Options

| Option | Description |
|--------|-------------|
| `--check` | Check plan status without making changes |
| `--update` | Update lifecycle (completion, phases) |
| `--scan DIR` | Scan directory for stale plans |
| `--no-review` | Skip review trigger on phase completion |
| `--dry-run` | Preview changes without applying |
| `-v, --verbose` | Enable debug logging |

## Example Output

### Check Mode

```
$ python plan_lifecycle.py --check ~/.claude/plans/my-project/main.md

Plan: main.md
  Status: in_progress
  Progress: 100% (15/15 todos)
  Current Phase: Phase 2: Implementation

  → Plan should be marked COMPLETE
```

### Update Mode

```
$ python plan_lifecycle.py --update ~/.claude/plans/my-project/main.md

INFO: Checking lifecycle: main.md
INFO: ✓ Marked complete: main.md

Lifecycle actions:
  ✓ Plan marked complete
```

### Scan Mode

```
$ python plan_lifecycle.py --scan ~/.claude/plans/

Found 2 plan(s) with status issues:

  ~/.claude/plans/old-feature/main.md
    Issue: progress_status_mismatch
    Details: Progress: 100%, Status: in_progress
    Suggested: mark_complete

  ~/.claude/plans/incomplete/main.md
    Issue: premature_completion
    Details: Status: completed, Progress: 45%
    Suggested: revert_to_in_progress
```

## Integration with Other Tools

### /session-done

Lifecycle is checked automatically after session metadata is updated:

```
✓ Updated session metadata in main.md
✓ Plan auto-marked complete (100% progress)
```

### post_todo_complete.sh Hook

Every TodoWrite completion triggers a lifecycle check:

```
[post_todo_complete] INFO: Checking lifecycle: main.md
[post_todo_complete] INFO: ✓ Advanced to phase: Phase 3: Testing
[post_todo_complete] Review requested: Phase completed: Phase 2: Implementation
```

### /review-* Skills

When a phase completes, the system logs a review request. Run `/review-quick` to review the completed phase before advancing.

## Troubleshooting

### Plan not auto-completing

Check that:
- All checkboxes are `- [x]` (completed)
- Plan file is being found by the hook (check plan marker todo)
- No parsing errors in frontmatter

### Phase not advancing

Check that:
- Phase sections use `## Phase N:` format
- All todos within the phase are complete
- Current phase is set in frontmatter

## Related

- [SESSION_TRACKING.md](global-claude/docs/planning/SESSION_TRACKING.md) - Session tracking workflow
- [PLANNING_STANDARDS.md](global-claude/docs/planning/PLANNING_STANDARDS.md) - Plan structure standards
- [/session-done](global-claude/commands/session-done.md) - Session wrap-up command
