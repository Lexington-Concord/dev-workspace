# Global Claude Infrastructure

This directory contains global Claude Code infrastructure that gets symlinked to `~/.claude/`. It provides planning, session management, and workflow tools that work across all workspaces.

## Directory Structure

```
global-claude/
├── commands/      # Global command definitions (session-done, execute-plan, etc.)
├── docs/          # Global documentation (planning standards, workflow guides)
├── hooks/         # Global hooks (plan-exit-structure, post_todo_complete)
├── plans/         # Plans git submodule (version-controlled plans)
├── scripts/       # Python scripts (plan_lifecycle, generate_handoff, etc.)
├── settings.json  # Global Claude Code settings (permissions, hooks)
├── skills/        # Skill scripts (session-done.sh, start-issue.sh, etc.)
└── templates/     # Templates (session handoff, debug session)
```

## Installation

From the workspace root:

```bash
./install-claude.sh           # Install (creates symlinks)
./install-claude.sh --dry-run # Preview without changes
./install-claude.sh --force   # Override existing files
```

This creates symlinks from `~/.claude/` to this directory:
- `~/.claude/scripts` → `global-claude/scripts`
- `~/.claude/skills` → `global-claude/skills`
- `~/.claude/docs` → `global-claude/docs`
- `~/.claude/commands` → `global-claude/commands`
- `~/.claude/hooks` → `global-claude/hooks`
- `~/.claude/templates` → `global-claude/templates`
- `~/.claude/settings.json` → `global-claude/settings.json`
- `~/.claude/plans` → `global-claude/plans`

## Uninstallation

```bash
./install-claude.sh --uninstall
```

This removes symlinks but preserves runtime state (projects, cache, file-history, etc.).

## Separation from Workspace .claude/

| Directory | Purpose | Scope |
|-----------|---------|-------|
| `global-claude/` | Planning, sessions, workflow tools | All workspaces |
| `.claude/` | Agents, domain context, workspace commands | This workspace only |

**global-claude/** contains tools that work across any project:
- Session tracking (`/session-done`, `/start-issue`)
- Plan management (`/plan-to-issues`, plan lifecycle)
- Global hooks and settings

**workspace/.claude/** contains project-specific tools:
- Review agents (code-reviewer, architecture-reviewer)
- Domain context (database schema, architecture docs)
- Workspace-specific commands (devspace, alembic)

## Plans Submodule

The `plans/` directory is a git submodule, allowing plans to be versioned separately:

```bash
# Update plans
cd global-claude/plans
git pull origin main

# Commit plan changes
git add .
git commit -m "Update plan"
git push
```

## Troubleshooting

### Broken Symlinks

```bash
# Check symlink status
ls -la ~/.claude/

# Repair with force
./install-claude.sh --force
```

### Permission Errors

Check that `global-claude/settings.json` has the correct permissions configured.

### Skill Execution Fails

Verify symlinks exist:
```bash
ls -la ~/.claude/skills/
readlink ~/.claude/skills
```

### Plans Not Accessible

```bash
# Check plans symlink
readlink ~/.claude/plans

# Should point to: /path/to/workspace/global-claude/plans
```

## Related Files

- [MIGRATION.md](MIGRATION.md) - Migration details and rollback instructions
- [../CLAUDE.md](../CLAUDE.md) - Main project instructions
- [../.claude/README.md](../.claude/README.md) - Workspace-specific tools

## Documentation

- [docs/formats/README.md](docs/formats/README.md) - Plan format specifications
- [docs/planning/PLANNING_STANDARDS.md](docs/planning/PLANNING_STANDARDS.md) - Planning best practices
- [docs/planning/SESSION_TRACKING.md](docs/planning/SESSION_TRACKING.md) - Session management guide
