---
description: End debug session and generate postmortem
argument-hint: [--session PATH]
---

# Debug End

End a debug triage session and generate a postmortem document for review.

## Usage

```bash
/debug-end                          # End active session
/debug-end --session .debug/session-2026-01-25-1430.md  # Specific session
```

## What It Does

1. **Finds active session** (or uses specified path)
2. **Generates summary** of all issues and their outcomes
3. **Checks running agents** and reports their status
4. **Creates postmortem document** at `.debug/postmortem-YYYY-MM-DD-HHMM.md`
5. **Marks session as completed**

## Arguments

| Argument | Description |
|----------|-------------|
| `--session PATH` | Path to session file (default: finds active session) |

## Postmortem Format

Location: `.debug/postmortem-YYYY-MM-DD-HHMM.md`

```markdown
# Debug Postmortem: 2026-01-25

## Summary
- **Duration**: ~45 min
- **Issues found**: 8
- **Fixed**: 5
- **Deferred**: 2
- **Escalated**: 1

## Fixed Issues
1. **[Title]** - [one-line fix description]
2. **[Title]** - [one-line fix description]

## Deferred Issues
1. **[Title]** - [why deferred, link to context in session file]
2. **[Title]** - [why deferred]

## Escalated Issues
1. **[Title]** - Agent findings: [summary or "still investigating"]

## Next Steps
- [ ] Address deferred issues when time permits
- [ ] Review agent findings for escalated issues

## Session Details
See: [.debug/session-2026-01-25-1430.md](.debug/session-2026-01-25-1430.md)
```

## Output

```
Debug Session Ended
===================

Session: .debug/session-2026-01-25-1430.md
Duration: ~45 min

Summary:
  Fixed: 5 issues
  Deferred: 2 issues
  Escalated: 1 issue (agent still running)

Postmortem generated: .debug/postmortem-2026-01-25-1430.md

Review the postmortem and run /debug-publish when ready to create GitHub issue.
```

## What To Do

When this skill is invoked:

1. **Parse arguments** from user input after `/debug-end`:
   - Extract `--session PATH` if provided

2. **Execute the script** using the Bash tool:
   ```bash
   ~/.claude/skills/debug-end.sh [arguments]
   ```

3. **Display the postmortem** to the user for review

4. **Mention next steps**:
   - Review/edit the postmortem if needed
   - Run `/debug-publish` to create GitHub issue

### Example Invocation

```bash
# Auto-detect active session
~/.claude/skills/debug-end.sh

# Specific session
~/.claude/skills/debug-end.sh --session .debug/session-2026-01-25-1430.md
```

## Running Agents Warning

If agents are still running when the session ends:

```
Running Agents (not yet complete):
- Agent abc123: Investigating Issue 2
- Agent def456: Root cause analysis for Issue 3

These agents are still working. Their findings will be noted as
"pending" in the postmortem. Check on them later with TaskOutput.
```

## Session Workflow

```
/debug-start                    # Initialize session
[Work through issues]           # Track in session file
/debug-end                      # Generate postmortem <- YOU ARE HERE
[Review postmortem]             # User reviews/edits
/debug-publish                  # Create GitHub summary
```

## Related Skills

- `/debug-start` - Start debug session
- `/debug-publish` - Create GitHub summary from postmortem
