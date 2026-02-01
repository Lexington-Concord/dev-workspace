# PostToolUse Hooks

**Auto-formatting and validation hooks run automatically after Edit/Write operations.**

## What Hooks Run

### auto-format.sh (PostToolUse)

**Triggers:** After `Edit` or `Write` tool usage on Python files

**Actions:**
1. Runs `uv run ruff check --fix` (auto-fixes safe violations)
2. Runs `uv run ruff format` (formats code to style guide)

**Behavior:**
- Reads JSON from stdin containing tool execution details
- Extracts `file_path` from `tool_input`
- Only processes Python files (`.py` extension)
- Exits 0 (non-blocking) - reports issues but continues working

**Benefits:**
- Immediate feedback on code quality
- Automatic fixes for common issues
- Consistent code formatting across all edits
- No manual formatting step required

## Hook Configuration

Hooks are configured in [.claude/settings.local.json](../.claude/settings.local.json):

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/auto-format.sh",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

## Temporarily Disabling Hooks

If hooks cause issues during development:

1. **Disable in settings.local.json:**
   ```json
   {
     "hooks": {
       "PostToolUse": []
     }
   }
   ```

2. **Or modify hook script** to skip certain files/directories

## Hook Execution Flow

```
1. Claude uses Edit/Write tool on Python file
2. Tool completes successfully
3. Hook receives JSON with file_path
4. Runs ruff check --fix on file
5. Runs ruff format on file
6. Hook exits 0 (non-blocking)
7. Claude continues working
```

## Hook Output

Hooks report results to stderr (visible in Claude Code logs):

```
Running auto-format hook on app/services/user_service.py...
ruff check --fix: 3 violations auto-fixed
ruff format: formatted 1 file
```

## Adding Custom Hooks

See [.claude/hooks/README.md](../hooks/README.md) for:
- Creating custom hooks
- Hook input schema
- Exit codes and error handling
- Best practices
- Troubleshooting

## Integration with Pre-Commit

PostToolUse hooks complement pre-commit hooks:

- **PostToolUse hooks:** Run during development (immediate feedback)
- **Pre-commit hooks:** Run before git commit (final validation)
- **Both use:** Same tools (ruff, mypy) for consistency

## Performance Considerations

- Hooks run synchronously after Edit/Write (blocking)
- Typical execution time: <2 seconds per file
- 30-second timeout prevents hanging
- Only runs on modified Python files (skips other file types)

If hooks become slow on large files, adjust timeout in settings.

---

# Integration Testing After Parallel Work

**When using parallel agents**, always verify integrated results:

1. Run full test suite immediately after agents complete
2. Run mypy/linter on integrated code
3. Check for conflicts between agents' changes
4. Verify API contract changes (one agent's refactor → another's broken tests)

**Why:** Agents work independently. Integration bugs only appear when their changes combine:
- Agent A changes pagination API → Agent B's tests use old API
- Agent A removes TYPE_CHECKING hints → Agent B triggers mypy errors
- Agent A adds async calls → Agent B expects sync

**Lesson:** Agent completion ≠ task completion. Integration verification is mandatory.
