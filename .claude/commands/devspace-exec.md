---
description: Safe container diagnostics and inspection
---

# DevSpace Exec

Execute safe diagnostic commands inside DevSpace containers for debugging and inspection.

## Prerequisites

- DevSpace running (`devspace dev`)
- Target service pod running

## Usage

```bash
/devspace-exec backend "ls -la /app"         # List files in backend container
/devspace-exec frontend "env | grep API"     # Check environment variables
/devspace-exec backend "ps aux"              # View running processes
```

## Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| service | Yes | Target service: `backend` or `frontend` |
| command | Yes | Shell command to execute |

## What It Does

1. Validates the command against the security allowlist
2. Connects to the specified service container via MCP
3. Executes the command and returns output
4. Blocks any unsafe or destructive commands

## MCP Tools Used

| Tool | Purpose |
|------|---------|
| `container_exec` | Execute commands in DevSpace containers |

## Allowed Commands

For security, only these commands are permitted:

| Command | Purpose |
|---------|---------|
| `ls` | List directory contents |
| `cat` | Display file contents |
| `head` | Show first lines of file |
| `tail` | Show last lines of file |
| `ps` | List running processes |
| `env` | Show environment variables |
| `whoami` | Display current user |
| `pwd` | Print working directory |
| `find` | Search for files |
| `grep` | Search file contents |
| `df` | Show disk usage |
| `du` | Show directory sizes |

## Security Restrictions

- Commands must start with an allowed command
- No shell operators (;, |, &, $()) that could bypass restrictions
- No write, delete, or modification commands
- No network commands (curl, wget, nc)

## Examples

```bash
# Debug file permissions
/devspace-exec backend "ls -la /app/alembic"

# View environment configuration
/devspace-exec backend "env"

# Check container resources
/devspace-exec backend "df -h"
```
