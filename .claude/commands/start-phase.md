---
description: Start work on a phase by plan name
argument-hint: <plan-name> <phase> [--parallel]
---

# Start Phase

Find and start work on a specific phase by plan name. Convenience wrapper around `/start-issue`.

## Usage

```bash
/start-phase user-auth 2              # Start Phase 2 of user-auth plan
/start-phase user-auth "Phase 2"      # Same, by full name
/start-phase user-auth 2 --parallel   # With parallel execution
```

## How It Works

1. Searches for issues with label `plan:<plan-name>`
2. Matches phase by number or title text
3. Calls `/start-issue` with found issue number

## Arguments

| Argument | Description |
|----------|-------------|
| `<plan-name>` | Plan identifier (label suffix) |
| `<phase>` | Phase number or title text |
| `--parallel` | Enable parallel execution mode |
| `--repo <owner/repo>` | Target repo (defaults to git remote) |

## Examples

```bash
# By phase number
/start-phase ory-auth 2

# By phase title
/start-phase ory-auth "Backend Integration"

# With parallel execution
/start-phase ory-auth 2 --parallel
```

## Finding Plans

If you don't remember the plan name:

```bash
# List plan labels
gh label list | grep "^plan:"

# List issues for a plan
gh issue list --label "plan:user-auth"
```

## Related

- `/start-issue` - Start by issue number
- `/plan-to-issues` - Create issues from plan
- `/session-done` - End session and update issue
