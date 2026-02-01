# GitHub-First Development Workflow

**GitHub Issues are the source of truth for plans and progress tracking.**

## Workflow Overview

```
1. Plan mode → design approach (local file)
2. /plan-to-issues → create GitHub Project + Issues automatically
3. /start-issue #N → pull work, set context
4. Work on tasks
5. /session-done --issue #N → post summary, update tasks
```

## Skills Reference

| Skill | Purpose |
|-------|---------|
| `/plan-to-issues` | Create GitHub Project (auto) + Issues (one per phase) |
| `/plan-to-issues --project N` | Add issues to existing project N instead |
| `/start-issue #N` | Pull issue, parse tasks, set session context |
| `/start-issue #N --parallel` | Same, with parallel agent execution |
| `/start-phase plan-name N` | Find phase by name, call start-issue |

## Starting Work

```bash
# By issue number
/start-issue 52

# By plan and phase
/start-phase user-auth 2

# With parallel execution
/start-issue 52 --parallel
```

## Ending Sessions

```bash
# Post summary to GitHub Issue
/session-done --issue 52 --completed "Task 1,Task 2"
```

This posts a session summary comment, updates task checkboxes, and auto-closes if complete.

## Legacy: Plan Markers (Deprecated)

The old `📍 Working on: plan-name` marker system still works but is deprecated. Use `/start-issue` instead - GitHub Issue becomes your context automatically.

---

# Session Tracking

**Session tracking enables seamless work resumption across sessions.**

## Quick Reference

**Start session (preferred):**
```bash
/start-issue 52          # Pull context from GitHub Issue
```

**Start session (legacy):**
- Add plan marker: `📍 Working on: plan-name`

**End session:**
```bash
/session-done --issue 52  # Post to GitHub + generate handoff
/session-done             # Legacy: auto-detect from marker
```

**Resume session:**
- Run `/start-issue` with same issue number, OR
- Copy resumption prompt from `.handoffs/session-YYYY-MM-DD-HHMM.md`

## Documentation

**Full documentation:** `~/.claude/docs/planning/SESSION_TRACKING.md`

**Covers:**
- GitHub-first workflow (recommended)
- Legacy plan marker system
- Handoff document structure
- Integration with TodoWrite, parallel agents, plan mode
- Troubleshooting
- Best practices

---

# Plan Lifecycle Management

**Plans automatically update their status based on progress.**

## Automatic Status Transitions

| Trigger | Action |
|---------|--------|
| Progress reaches 100% | Plan marked `status: completed` |
| Phase todos all complete | `current_phase` advances to next phase |
| All sub-plans complete | Parent plan marked complete |
| Phase completes | Code review auto-triggered |

## How It Works

**Lifecycle checks run automatically:**
- On `/session-done` - after session metadata update
- On todo completion - via `post_todo_complete.sh` hook

**Completion detection:**
- Plans with sub-plans: All sub-plans must have `status: completed`
- Plans without sub-plans: All `- [ ]` checkboxes must be `- [x]` (100% progress)

## Manual Lifecycle Commands

```bash
# Check plan status
python ~/.claude/scripts/plan_lifecycle.py --check ~/.claude/plans/my-plan/main.md

# Update lifecycle (completion, phase transitions)
python ~/.claude/scripts/plan_lifecycle.py --update ~/.claude/plans/my-plan/main.md

# Scan all plans for stale status
python ~/.claude/scripts/plan_lifecycle.py --scan ~/.claude/plans/

# Dry-run to preview changes
python ~/.claude/scripts/plan_lifecycle.py --update --dry-run ~/.claude/plans/my-plan/main.md
```

## Phase Completion Workflow

When a phase completes (100% progress):
1. Review logged for completed phase (run `/review-quick`)
2. `current_phase` advances to next phase

## Documentation

**Full documentation:** [~/.claude/commands/plan-lifecycle.md](~/.claude/commands/plan-lifecycle.md)

---

# Plan Decomposition

**Auto-decompose plans into hierarchical sub-plans.**

## Quick Reference

```bash
/decompose-plan                    # Auto-detect from marker
/decompose-plan --dry-run          # Preview without creating files
/decompose-plan --force            # Overwrite existing sub-plans
```

## What It Does

1. Detects phases ("## Phase N:", "### Phase Na:", "#### Phase Na-i:")
2. Creates sub-plan files in category directories (implementation/, verification/, approaches/)
3. Updates frontmatter with hierarchy metadata

## Category Assignment

- **verification/** - test, testing, validation
- **approaches/** - approach, design, analysis, research
- **implementation/** - implement, build, create, develop (default)

## Documentation

**Full documentation:** [~/.claude/commands/decompose-plan.md](~/.claude/commands/decompose-plan.md)

**Covers:** Section detection, category heuristics, file naming, frontmatter structure, troubleshooting
