---
description: File a ticket for deferred work (GitHub Issue or Notion task)
argument-hint: "<description>" [--repo <name>] [--label <category>] [--notion]
---

# Defer Work Item

File a ticket for work that is being intentionally skipped in the current session.

## Instructions

### Step 1: Parse Arguments

- **description** (required): Clear, actionable description of the deferred work
- **--repo <name>** (optional): Target GitHub repo name (e.g., `minutes-api`, `dev-workspace`)
- **--label <category>** (optional): Category label. One of: `tech-debt`, `bug`, `enhancement`, `scope-creep`, `design-decision`. Default: `tech-debt`
- **--notion** (optional): Force routing to Notion instead of GitHub

### Step 2: Determine Destination

If `--notion` is specified, route to Notion (Step 4b).

If `--repo` is specified, use `Lexington-Concord/<repo>`.

If neither is specified, auto-detect from context:

| Context | Repo |
|---------|------|
| Recent work in `services/minutes-api` | `Lexington-Concord/minutes-api` |
| Recent work in `services/minutes-portal` | `Lexington-Concord/minutes-portal` |
| Recent work in `services/minutes-worker` | `Lexington-Concord/minutes-worker` |
| Workspace root, templates, cross-service | `Lexington-Concord/dev-workspace` |
| Business/product decision, no code impact | Notion (Step 4b) |

Use recent file edits, current working directory, and conversation context to determine which service the deferred item relates to. When ambiguous, default to `dev-workspace`.

### Step 3: Build Context

Compose the issue body with:

1. **What**: The deferred work description (from arguments)
2. **Why deferred**: Brief reason (scope, time, complexity, etc.) — infer from conversation context
3. **Original context**: What you were working on when this came up (active plan, issue, or task)
4. **Related files**: Any specific files mentioned or relevant to the deferred item

Format as markdown:

```markdown
## What

<description>

## Why Deferred

<reason this was skipped — scope, time, complexity, etc.>

## Context

<what was being worked on when this came up>

## Related Files

- `path/to/relevant/file.py`
```

### Step 4a: File GitHub Issue

Run:

```bash
gh issue create \
  --repo Lexington-Concord/<repo> \
  --title "<description>" \
  --label "deferred" \
  --label "<category>" \
  --body "<composed body>"
```

If the labels don't exist yet on the repo, create them first:

```bash
gh label create "deferred" --repo Lexington-Concord/<repo> --description "Work identified but intentionally deferred" --color "d4c5f9" --force
gh label create "<category>" --repo Lexington-Concord/<repo> --force
```

### Step 4b: File Notion Task (if --notion or business decision)

Use `/Notion:create-task` with:
- Title: the description
- Status: Backlog
- Include the same context body as Step 3

### Step 5: Report

Display:
- The created issue/task URL
- The repo or Notion destination
- The labels applied

## Examples

```bash
# Auto-detect repo from context
/defer "Add retry logic to transcription task"

# Specify repo explicitly
/defer "Consolidate shared types across services" --repo dev-workspace

# Bug found during other work
/defer "Race condition in websocket reconnect" --label bug --repo minutes-portal

# Business decision, route to Notion
/defer "Decide on pricing tiers for municipality sizes" --notion

# Enhancement with explicit category
/defer "Add bulk upload support for audio files" --label enhancement
```
