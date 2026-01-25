# Mobile Planning Workflow

Quick reference for creating and managing plans from mobile devices using Notion.

## Quick Start

### Creating a Plan on Mobile

1. **Open Notion Mobile App**
   - Navigate to "Meta-Work Planning" workspace
   - Tap "+ New" → "Plans" database

2. **Use the Template**
   - Select "📱 Mobile Plan Template"
   - Fill in plan title and details
   - Add phases and tasks as checkboxes

3. **Sync to Claude**
   - On desktop, run: `~/.claude/scripts/sync_notion_plan.py --discover-new`
   - Or include in regular sync: `~/.claude/scripts/sync_notion_plan.py --all --pull`
   - Plan appears in `~/.claude/plans/[plan-name]/main.md`

4. **Work in Claude**
   - Edit plan in Claude
   - Complete todos
   - Changes auto-sync back to Notion

## When to Use Mobile Workflow

### ✅ Good For

- **Brainstorming during commute** - Capture ideas quickly
- **Initial plan structure** - Outline phases and high-level tasks
- **Quick updates** - Add tasks or notes on the go
- **Progress checks** - Review plan status anywhere

### ❌ Not Ideal For

- **Detailed implementation notes** - Better typed on desktop
- **Code snippets** - Formatting works better in markdown
- **File path references** - Easier to copy/paste on desktop
- **Complex formatting** - Tables, nested structures tricky on mobile

## Template Structure

The Mobile Plan Template includes:

```markdown
# Executive Summary
[1-2 sentences describing the plan]

---

## Phase 1: [Phase Name]

**Scope:** [What this phase accomplishes]

**Key Deliverables:**
- Deliverable 1
- Deliverable 2

### Tasks
- [ ] Task 1: Description
- [ ] Task 2: Description

---

## Critical Files

**Files to create:**
- `path/to/new/file.py`

**Files to modify:**
- `path/to/existing/file.py`

---

## Verification Checklist

- [ ] All tests passing
- [ ] Linting clean (ruff + mypy)
- [ ] Documentation updated
- [ ] Manual testing complete

---

## Notes
[Additional context, links, considerations]
```

## Sync Commands

### Discover New Plans
```bash
# Find and create markdown for Notion-only plans
~/.claude/scripts/sync_notion_plan.py --discover-new
```

### Pull All Plans
```bash
# Sync all existing plans from Notion + discover new ones
~/.claude/scripts/sync_notion_plan.py --all --pull
```

### Push Changes Back
```bash
# After editing in Claude, push to Notion
~/.claude/scripts/sync_notion_plan.py --all --push
```

## Workflow Examples

### Scenario 1: Commute Planning

**On Mobile (Morning Commute):**
1. Create plan from template: "Implement User Notifications"
2. Add 3 phases with tasks
3. Save and close

**On Desktop (At Work):**
1. Run: `~/.claude/scripts/sync_notion_plan.py --discover-new`
2. Plan appears in `~/.claude/plans/implement-user-notifications/`
3. Claude: "Let's implement Phase 1"

### Scenario 2: Update During Meeting

**On Mobile (During Meeting):**
1. Open existing plan in Notion
2. Add Phase 4 based on discussion
3. Add 5 new tasks

**On Desktop (After Meeting):**
1. Run: `~/.claude/scripts/sync_notion_plan.py --all --pull`
2. Claude shows: "Pulled updates from Notion for user-notifications plan"
3. Git commit created automatically
4. Continue implementation with new tasks

### Scenario 3: Progress Check

**On Mobile (Evening):**
1. Open Notion app
2. Check plan database
3. See progress bars and completed checkboxes
4. Review what was accomplished today

**Desktop automatically synced:**
- Completed todos in Claude → Notion checkboxes updated
- Phase completion → Database status updated
- All changes reflected in real-time

## Properties Reference

### Database Properties

Plans in the Notion database have these properties:

| Property | Type | Purpose | Auto-Populated? |
|----------|------|---------|-----------------|
| **Name** | Title | Plan name | Manual |
| **Status** | Select | Planning, In Progress, Complete | Auto on progress |
| **Priority** | Select | High, Medium, Low | Manual |
| **Phase** | Select | Current phase | Auto on completion |
| **Workspace** | Select | meta-work, etc. | Manual |
| **Markdown Path** | Text | Path to local file | Auto on first sync |
| **Progress** | Number | Completion percentage | Auto calculated |

### Setting Properties on Mobile

1. Create plan from template
2. Tap property fields to edit:
   - **Status**: Leave as "Planning" (auto-updates)
   - **Priority**: Set to High/Medium/Low
   - **Workspace**: Select "meta-work"
   - **Markdown Path**: Leave empty (auto-fills)
   - **Progress**: Leave at 0 (auto-calculates)

## Troubleshooting

### Plan Not Appearing in Claude?

**Check:**
1. Plan exists in "Plans" database (not standalone page)
2. Workspace property set to "meta-work"
3. Run discovery: `~/.claude/scripts/sync_notion_plan.py --discover-new`

**If still not appearing:**
```bash
# Check for errors
~/.claude/scripts/sync_notion_plan.py --discover-new 2>&1 | grep Error

# Verify NOTION_TOKEN set
echo $NOTION_TOKEN
```

### Plan Structure Not Preserved?

**Ensure:**
- Used Mobile Plan Template (not blank page)
- Phase sections use "## Phase N:" format
- Checkboxes use "- [ ]" format in Notion
- No special characters in phase names

### Duplicate Plans Created?

**This happens when:**
- Manual markdown file created with same title
- Plan directory name conflicts

**Solution:**
1. Delete duplicate from filesystem or Notion
2. Re-run discovery
3. Use unique plan titles

### Changes Not Syncing?

**Check sync direction:**
```bash
# Pull from Notion
~/.claude/scripts/sync_notion_plan.py --pull [plan-name]

# Push to Notion
~/.claude/scripts/sync_notion_plan.py --push [plan-name]

# Bidirectional (default with --all)
~/.claude/scripts/sync_notion_plan.py --all
```

## Tips & Best Practices

### Mobile Creation Tips

1. **Keep it simple** - Outline structure, add details on desktop
2. **Use template** - Ensures consistent format for parsing
3. **Checkbox everything** - Enables automatic progress tracking
4. **Short tasks** - Easier to complete and track

### Naming Conventions

**Good Plan Titles:**
- "Implement User Dashboard"
- "Fix Authentication Bug"
- "Refactor API Layer"

**Avoid:**
- Special characters: `@#$%^&*()`
- Very long titles (>50 chars)
- Generic names: "TODO", "Plan1", "New"

### Sync Frequency

**Recommended:**
- Pull at start of day: `~/.claude/scripts/sync_notion_plan.py --all --pull`
- Push at end of day: `~/.claude/scripts/sync_notion_plan.py --all --push`
- Auto-sync hooks handle todo completion

**Optional:**
- Add to `.bashrc` or `.zshrc`:
  ```bash
  alias sync-notion-pull="~/.claude/scripts/sync_notion_plan.py --all --pull"
  alias sync-notion-push="~/.claude/scripts/sync_notion_plan.py --all --push"
  alias sync-notion-discover="~/.claude/scripts/sync_notion_plan.py --discover-new"
  ```

## Advanced Usage

### Filtering New Plans

To only discover plans for specific workspace:
```python
# Modify discover_notion_only_plans() to add filter
filter = {
    "property": "Workspace",
    "select": {
        "equals": "meta-work"
    }
}
all_pages = query_notion_database(database_id, token, filter=filter)
```

### Custom Directory Names

Plans are auto-named based on title (kebab-case). To customize:
1. Let discovery create initial directory
2. Rename directory manually
3. Update frontmatter `plan_id` if needed
4. Sync will continue working with renamed directory

### Sub-Plan Support

For large plans created on mobile:
1. Create main plan using template
2. After discovery, split into sub-plans on desktop:
   ```bash
   # Manual split (create subdirectories)
   mkdir -p ~/.claude/plans/plan-name/implementation
   # Move sections to sub-files
   # Update main.md with navigation links
   ```

## Related Documentation

- [Phase Implementation Plan](../plans/notion-integration/implementation/phase-implementation-plan.md) - Full technical details
- [Sync Script Documentation](../scripts/sync_notion_plan.py) - Code-level documentation
- [CLAUDE.md](../CLAUDE.md) - General Claude Code workflows

---

**Last Updated:** 2026-01-18
**Phase:** 5 (Mobile Workflow Optimization)
