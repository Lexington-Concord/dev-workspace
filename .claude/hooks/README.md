# Claude Code Hooks

This directory contains hooks that execute automatically in response to Claude Code events.

## What Are Hooks?

Hooks are shell scripts or commands that run at specific points in Claude Code's lifecycle:

- **PostToolUse** - After tool execution (Edit, Write, Bash, etc.)
- **PreToolUse** - Before tool execution (can block operations)
- **PermissionRequest** - When permissions are requested
- **UserPromptSubmit** - Before Claude processes user input
- **Stop** - When main agent finishes responding
- **SubagentStop** - When subagents complete
- **SessionStart** - When session begins/resumes
- **SessionEnd** - When session terminates

## Current Hooks

### PostToolUse: auto-format.sh

**Triggers:** After `Edit` or `Write` tool usage on Python files

**Purpose:** Automatically format Python code with ruff (check + format)

**Behavior:**
- Reads JSON from stdin containing tool execution details
- Extracts `file_path` from `tool_input`
- Runs `uv run ruff check --fix` (auto-fixes safe violations)
- Runs `uv run ruff format` (formats code)
- Exits 0 (non-blocking) - reports issues but continues

**Configuration:** See `.claude/settings.local.json`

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

## Hook Input Schema

PostToolUse hooks receive JSON via stdin:

```json
{
  "session_id": "abc123",
  "transcript_path": "/path/to/session.jsonl",
  "cwd": "/current/working/directory",
  "permission_mode": "default",
  "hook_event_name": "PostToolUse",
  "tool_name": "Write",
  "tool_input": {
    "file_path": "/path/to/file.py",
    "content": "file content here"
  },
  "tool_response": {
    "filePath": "/path/to/file.py",
    "success": true
  },
  "tool_use_id": "toolu_01ABC123..."
}
```

## Exit Codes

- **0** - Success (non-blocking)
- **2** - Blocking error (stderr shown to Claude, operation fails)
- **Other** - Non-blocking error (stderr shown in verbose mode)

## Environment Variables

Hooks have access to:

- `$CLAUDE_PROJECT_DIR` - Project root directory
- `$CLAUDE_CODE_REMOTE` - "true" if running in web environment
- All standard bash environment variables

## Creating Custom Hooks

1. **Create hook script** in `.claude/hooks/`
2. **Make executable**: `chmod +x .claude/hooks/your-hook.sh`
3. **Add to settings**: Update `.claude/settings.local.json`
4. **Test manually**: `echo '{"tool_input":{"file_path":"test.py"}}' | .claude/hooks/your-hook.sh`

### Example: Post-commit hook

```bash
#!/bin/bash
# .claude/hooks/post-commit.sh

COMMIT_MSG=$(jq -r '.tool_input.message' <&0)

# Send notification
notify-send "Claude Code" "Commit created: $COMMIT_MSG"

exit 0
```

Configure in settings:

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/post-commit.sh"
          }
        ]
      }
    ]
  }
}
```

## Error Handling

### Non-blocking (recommended)

Exit 0 regardless of outcome. Claude continues working.

```bash
uv run ruff format "$FILE_PATH" 2>&1 || true
exit 0
```

### Blocking

Exit 2 to halt Claude and show error.

```bash
if ! uv run ruff format "$FILE_PATH" 2>&1; then
    echo "Critical formatting error!" >&2
    exit 2
fi
exit 0
```

## Debugging Hooks

1. **Test manually with sample JSON:**
   ```bash
   echo '{"tool_input":{"file_path":"app/main.py"}}' | .claude/hooks/auto-format.sh
   ```

2. **Check hook output in Claude Code logs**

3. **Add debug logging:**
   ```bash
   echo "Hook received: $FILE_PATH" >&2
   ```

4. **Use timeout to prevent hanging:**
   ```json
   {
     "type": "command",
     "command": "...",
     "timeout": 30
   }
   ```

## Best Practices

- ✅ Use absolute paths with `$CLAUDE_PROJECT_DIR`
- ✅ Add timeouts (default 60s, recommend 30s for formatting)
- ✅ Test hooks manually before deploying
- ✅ Use exit code 0 for side effects (non-blocking)
- ✅ Use exit code 2 only for critical blocking errors
- ✅ Quote shell variables: `"$VAR"` not `$VAR`
- ✅ Handle non-matching files gracefully (exit 0)
- ❌ Don't use interactive commands (no user prompts)
- ❌ Don't run long-running processes (use background tasks instead)

## Troubleshooting

### Hook not running

- Check `matcher` pattern is correct (case-sensitive)
- Verify hook script is executable (`chmod +x`)
- Confirm permissions in `.claude/settings.local.json`

### Hook timing out

- Increase timeout value in settings
- Optimize hook script (avoid slow operations)
- Use background processes for long tasks

### Hook blocking Claude

- Change exit code to 0 (non-blocking)
- Remove blocking operations
- Use conditional logic to skip errors

## Reference

- [Hooks Guide](https://code.claude.com/docs/en/hooks-guide.md)
- [Hooks Reference](https://code.claude.com/docs/en/hooks.md)
- [Settings Configuration](https://code.claude.com/docs/en/settings.md)
