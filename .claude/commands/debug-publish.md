---
description: Publish debug postmortem to GitHub
argument-hint: [--postmortem PATH] [--project N]
---

# Debug Publish

Publish a debug session postmortem to GitHub, creating a summary issue and individual issues for deferred items.

## Usage

```bash
/debug-publish                          # Use most recent postmortem
/debug-publish --postmortem .debug/postmortem-2026-01-25-1430.md
/debug-publish --project 1              # Add to GitHub Project #1
```

## What It Does

1. **Reads postmortem** from `.debug/postmortem-*.md`
2. **Creates summary issue** with `debug-session` label
3. **Creates individual issues** for each deferred item
4. **Links deferred issues** in the summary
5. **Adds to Project** (if specified)

## Arguments

| Argument | Description |
|----------|-------------|
| `--postmortem PATH` | Path to postmortem file (default: most recent) |
| `--project N` | Add issues to GitHub Project number N |

## GitHub Summary Issue Format

```markdown
## Debug Session Summary: 2026-01-25

| Status | Count |
|--------|-------|
| Fixed | 5 |
| Deferred | 2 |
| Escalated | 1 |

### Deferred Issues
- [ ] #123 - Race condition in async handler
- [ ] #124 - Memory leak investigation

### Details
Full session log: [postmortem-2026-01-25-1430.md](.debug/postmortem-2026-01-25-1430.md)
```

## Deferred Issue Format

Each deferred item becomes a separate GitHub issue:

```markdown
## Debug Session Deferred: [Title]

**From session**: 2026-01-25

### Context
[Context captured during debug session]

### Blocker
[Why this was deferred]

### Related
- Summary: #125
- Session: .debug/session-2026-01-25-1430.md
```

## Output

```
Debug Postmortem Published
==========================

Summary issue: #125 - Debug Session Summary: 2026-01-25
  https://github.com/owner/repo/issues/125

Deferred issues created:
  #126 - Race condition in async handler
  #127 - Memory leak investigation

All issues added to Project #1
```

## What To Do

When this skill is invoked:

1. **Parse arguments** from user input after `/debug-publish`:
   - Extract `--postmortem PATH` if provided
   - Extract `--project N` if provided

2. **Execute the script** using the Bash tool:
   ```bash
   ~/.claude/skills/debug-publish.sh [arguments]
   ```

3. **Display the output** showing created issues

### Example Invocation

```bash
# Auto-detect postmortem
~/.claude/skills/debug-publish.sh

# With specific postmortem and project
~/.claude/skills/debug-publish.sh --postmortem .debug/postmortem-2026-01-25-1430.md --project 1
```

## Session Workflow

```
/debug-start                    # Initialize session
[Work through issues]           # Track in session file
/debug-end                      # Generate postmortem
[Review postmortem]             # User reviews/edits
/debug-publish                  # Create GitHub issues <- YOU ARE HERE
```

## Related Skills

- `/debug-start` - Start debug session
- `/debug-end` - End session and generate postmortem
