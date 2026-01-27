---
description: Convert plan to GitHub Issues
argument-hint: [--plan <path>] [--project <num>] [--dry-run]
---

# Plan to Issues

Convert an approved plan file into GitHub Issues for execution tracking.

## Usage

```bash
/plan-to-issues                              # Create new project + issues
/plan-to-issues --project 1                  # Add to existing project #1
/plan-to-issues --plan ~/.claude/plans/foo/main.md  # Specific plan
/plan-to-issues --dry-run                    # Preview without creating
```

## What It Creates

### GitHub Project (Automatic)

When `--project` is NOT specified:
- Creates a new GitHub Project with the plan title
- Adds all phase issues to the new project

When `--project N` IS specified:
- Uses existing project #N
- Adds all phase issues to that project

### Phase Issues

One issue per phase:
- Title: `Phase N: <phase-name>`
- Body: Phase context + task checklist
- Labels: `plan:<plan-id>`, `phase:N`

The Project serves as the plan container (no parent issue needed).

## Example

**Plan file:**
```markdown
---
title: User Authentication
---

# User Authentication

Implement authentication with Ory Kratos.

## Phase 1: Configuration

- [ ] Configure identity schemas
- [ ] Set up Kratos config

## Phase 2: Backend Integration

- [ ] Create login endpoint
- [ ] Create registration endpoint
- [ ] Implement session middleware
```

**Result (without --project):**
```
Created project #2: User Authentication
#51 - Phase 1: Configuration (2 tasks)
#52 - Phase 2: Backend Integration (3 tasks)

All issues added to project #2
```

**Result (with --project 1):**
```
Using existing project #1
#51 - Phase 1: Configuration (2 tasks)
#52 - Phase 2: Backend Integration (3 tasks)

All issues added to existing project #1
```

## Workflow

```
1. Design in plan mode
2. User approves plan (ExitPlanMode)
3. Run /plan-to-issues --project 1
4. Work from GitHub Issues using /start-issue
```

## Arguments

| Argument | Description |
|----------|-------------|
| `--plan <path>` | Path to plan file |
| `--project <num>` | GitHub Project number to add issues to |
| `--dry-run` | Preview without creating issues |
| `--repo <owner/repo>` | Target repo (defaults to git remote) |

## Labels

Labels are auto-created:
- `plan:<plan-id>` - Plan identifier
- `phase:N` - Phase number

## Tips

- Run `--dry-run` first to preview
- Run immediately after plan approval
- Use `/start-issue` to begin work on a phase

## Related

- `/start-issue` - Start working on a GitHub Issue
- `/start-phase` - Start a phase by name
- `/session-done` - End session and update issue
