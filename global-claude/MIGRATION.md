# Claude Infrastructure Migration

## What Changed

- Global `~/.claude/` migrated to `workspace/global-claude/`
- All global infrastructure now versioned in git
- Plans moved to `global-claude/plans/` (git submodule)
- Install script manages `~/.claude/` symlinks to `global-claude/`
- Workspace `.claude/` remains separate (agents, domain, workspace tools)

## Why

- **Git versioning** - All infrastructure changes tracked in version control
- **Clear separation** - Global planning tools vs workspace-specific tools
- **No permission confusion** - Workspace owns global-claude/, user owns ~/.claude/ runtime
- **Workspace-specific plans** - Plans don't mix across projects
- **Token optimization** - Clean documentation hierarchy
- **Replicable** - Easy to set up for new workspaces

## Directory Mapping

| Before | After |
|--------|-------|
| `~/.claude/scripts/` | `global-claude/scripts/` (symlinked) |
| `~/.claude/skills/` | `global-claude/skills/` (symlinked) |
| `~/.claude/docs/` | `global-claude/docs/` (symlinked) |
| `~/.claude/commands/` | `global-claude/commands/` (symlinked) |
| `~/.claude/hooks/` | `global-claude/hooks/` (symlinked) |
| `~/.claude/templates/` | `global-claude/templates/` (symlinked) |
| `~/.claude/settings.json` | `global-claude/settings.json` (symlinked) |
| `~/.claude/plans/` | `global-claude/plans/` (git submodule, symlinked) |

**Runtime state preserved in `~/.claude/`:**
- `projects/` - Project-specific state
- `file-history/` - File change history
- `cache/` - Cached data
- `debug/` - Debug sessions
- `todos/` - Todo state
- `session-env/` - Session environment

## How to Install

```bash
./install-claude.sh
```

Options:
- `--dry-run` - Preview changes without making them
- `--force` - Override existing files/directories
- `--help` - Show usage information

## How to Uninstall

```bash
./install-claude.sh --uninstall
```

This removes symlinks but preserves runtime state.

## Rollback

To completely revert:

```bash
# Remove symlinks
./install-claude.sh --uninstall

# Switch to main branch
git checkout main

# Restore original ~/.claude/ if needed
# (Runtime state was preserved, no restore needed)
```

## Troubleshooting

### Broken Symlinks

```bash
# Check current state
ls -la ~/.claude/

# Repair with force
./install-claude.sh --force
```

### Permission Errors

Check that `global-claude/settings.json` has the correct permissions configured for your tools.

### Skill Execution Fails

Verify symlinks:
```bash
ls -la ~/.claude/skills/
readlink ~/.claude/skills
# Should show: /path/to/workspace/global-claude/skills
```

### Plans Not Accessible

```bash
# Check plans symlink
readlink ~/.claude/plans
# Should show: /path/to/workspace/global-claude/plans

# Check submodule status
git -C global-claude/plans status
```

### Wrong Symlink Target

If symlinks point to an old location:
```bash
./install-claude.sh --force
```

## Verification

After installation, verify:

```bash
# All symlinks should point to global-claude/
ls -la ~/.claude/ | grep "^l"

# Skills should work
# Try: /session-done, /start-issue

# Hooks should trigger
# Edit a Python file and verify auto-format runs
```
