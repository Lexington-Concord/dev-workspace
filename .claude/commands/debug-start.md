---
description: Start a debug triage session
argument-hint: [--project N]
---

# Debug Start

Initialize a debug triage session for efficient bug-fixing during crunch time.

## Usage

```bash
/debug-start                    # Start session with default settings
/debug-start --project 1        # Start session linked to GitHub Project #1
```

## What It Does

1. **Creates session file** at `.debug/session-YYYY-MM-DD-HHMM.md`
2. **Initializes tracking** for issues, timing, and escalated agents
3. **Outputs session path** for Claude context

## Session File Format

The session file tracks all issues encountered during the session:

```markdown
---
started: 2026-01-25T14:30:00Z
status: active
project: 1  # optional
---

# Debug Session: 2026-01-25 14:30

## Issues

### Issue 1: [Brief title]
- **Status**: fixed | deferred | escalated
- **Time spent**: ~3 min
- **Root cause**: [if known]
- **Fix**: [what was done, or why deferred]
- **Agent ID**: [if escalated, for checking later]

## Running Agents
- Agent abc123: Investigating Issue 2
```

## Arguments

| Argument | Description |
|----------|-------------|
| `--project N` | Link session to GitHub Project number N |

## Session Workflow

```
/debug-start                    # Initialize session
[Work through issues]           # Track in session file
  -> Fix obvious ones
  -> Escalate complex ones to background agents
  -> Defer blockers with context
/debug-end                      # Generate postmortem
```

## Issue Statuses

| Status | Meaning |
|--------|---------|
| `investigating` | Currently looking at this issue |
| `fixed` | Issue resolved |
| `deferred` | Captured context, will fix later |
| `escalated` | Spawned background agent to investigate |

## Claude Behavior During Session

When a debug session is active, Claude will:

1. **Track issues** - Add each issue to the session file as encountered
2. **Attempt tracking** - Note each fix attempt
3. **Soft guidance** - After 2-3 failed attempts:
   > "This is taking a while. Options:
   > 1. **Escalate** - Spawn background agent while we move on
   > 2. **Defer** - Capture what we know and move on
   > 3. **Keep trying** - I have another idea..."
4. **No blocking** - Never force moving on, just suggest
5. **Background agent check** - Periodically mention if escalated agents have finished

## What To Do

When this skill is invoked:

1. **Parse arguments** from user input after `/debug-start`:
   - Extract `--project N` if provided

2. **Execute the script** using the Bash tool:
   ```bash
   ~/.claude/skills/debug-start.sh [arguments]
   ```

3. **Display the output** and confirm session is active

4. **Set context** - Remember that a debug session is now active

### Example Invocation

```bash
# No arguments
~/.claude/skills/debug-start.sh

# With project
~/.claude/skills/debug-start.sh --project 1
```

## Output

```
Debug Session Started
=====================

Session file: .debug/session-2026-01-25-1430.md
Project: 1 (optional)
Status: active

Ready to track issues. Commands available:
- Add issue: I'll track issues as we encounter them
- Escalate: Spawn background agent for complex issues
- Defer: Capture context and move on

Let's start debugging!
```

## Related Skills

- `/debug-end` - End session and generate postmortem
- `/debug-publish` - Create GitHub summary from postmortem
