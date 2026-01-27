---
description: Update .claude configs across service repos from meta-work
argument-hint: [--scan] [--dry-run] [--service <name>]
---

# Sync Templates

Update `.claude` configurations across multiple service repositories from meta-work, maintaining the three-tier sync strategy: symlink (shared configs), copy (service-specific), merge (settings.json).

## Prerequisites

- Meta-work repository contains `.claude/` configuration
- Target service repositories have `.claude/` directories
- Write permissions on target repositories

## Usage

```bash
/sync-templates                    # Sync all configs to all services
/sync-templates --scan             # Discover services only (no sync)
/sync-templates --dry-run          # Preview changes without applying
/sync-templates --service fastapi-template
```

## Arguments

- **--scan**: Discover services with `.claude/` directories (no sync)
- **--dry-run**: Preview changes without modifying files
- **--service <name>**: Sync specific service only (default: all discovered services)

## What It Does

### 1. Discover Services

Scan workspace for service repositories with `.claude/` directories.

### 2. Load Sync Strategy

Read sync strategy from `.claude/sync-strategy.json`:
- **Symlink**: `shared/`, `agents/`, `commands/`
- **Copy**: `domain/`, `hooks/`
- **Merge**: `settings.json`

### 3. Three-Tier Sync

**Symlinks** (shared configs):
```bash
.claude/shared/ → ../../meta-work/.claude/shared/
.claude/agents/ → ../../meta-work/.claude/agents/
.claude/commands/ → ../../meta-work/.claude/commands/
```

**Copies** (service-specific):
- `domain/` - Service documentation
- `hooks/` - May need customization

**Merge** (JSON configs):
- `settings.json` - Merge MCP servers + permissions

### 4. Validate and Report

Validate synced configs and report summary.

## Execution Steps

1. Use `Read` tool to parse arguments
2. Use `Bash` tool to discover services via `ls -d ../*/.claude 2>/dev/null`
3. Use Python script `.claude/scripts/sync_templates.py` for sync logic
4. Report results to user

## Integration

- Works with `/init-microservice` for new services
- Complements `/domain-context` for context loading
- Used before `/cross-repo-change` to ensure consistent configs

---

**Tip**: Run `/sync-templates --dry-run` first to preview changes.
