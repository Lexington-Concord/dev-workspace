# Notion Mobile Workflow

Guide for working with plans on mobile devices using the Notion app.

## Setup

1. **Install Notion mobile app**
   - iOS: https://apps.apple.com/app/notion/id1232780281
   - Android: https://play.google.com/store/apps/details?id=notion.id

2. **Sign in** with the same account used for the integration

3. **Find your workspace**
   - Open "AI Playground" workspace
   - Navigate to "Plans" database

## Database Views

Your Plans database has several useful views:

### Table View (Default)
Shows all plans with their properties:
- **Name** - Plan title
- **Status** - Planning / In Progress / Completed / Archived
- **Priority** - High / Medium / Low
- **Workspace** - meta-work / personal / archive
- **Phase** - Research / Design / Implementation / Testing / Review
- **Progress** - 0-100%
- **Markdown Path** - Location of source markdown file

### Filters

Tap the filter icon to create custom views:

**Active plans:**
```
Status is not Completed
Status is not Archived
```

**High priority:**
```
Priority is High
```

**By workspace:**
```
Workspace is meta-work
```

**In progress:**
```
Status is In Progress
```

### Sorts

Sort by:
- **Last edited** - See recent work
- **Priority** - High priority first
- **Progress** - Sort by completion
- **Name** - Alphabetical

## Mobile Workflows

### 1. Reviewing Plans

**On the go:**
1. Open Notion app
2. Navigate to Plans database
3. Tap any plan to read full content
4. Scroll through sections
5. Tap "..." → "Copy link" to share

**Pro tip:** Use reading mode for distraction-free viewing

### 2. Creating New Plans

**Quick capture:**
1. Tap "+" in Plans database
2. Fill in properties:
   - Name: Brief title
   - Status: Planning
   - Priority: High/Medium/Low
   - Workspace: meta-work
3. Add content using blocks:
   - Type `/heading` for headers
   - Type `/code` for code blocks
   - Type `/bulleted` for lists
   - Type `/toggle` for collapsible sections

**Template usage:**
1. Create template pages for common plan structures
2. Duplicate template when creating new plan
3. Fill in specific details

### 3. Updating Plan Status

**During implementation:**
1. Open the plan
2. Change **Status** property:
   - Planning → In Progress
   - In Progress → Completed
3. Update **Progress** percentage (0-100%)
4. Update **Phase**:
   - Research → Design → Implementation → Testing → Review

**Quick status update:**
- Swipe left on plan in list view
- Tap property to edit inline
- Changes sync immediately

### 4. Adding Notes and Updates

**Inline editing:**
1. Tap any text block
2. Edit directly
3. Changes auto-save

**Adding blocks:**
1. Tap "+" at end of page
2. Choose block type:
   - Text, heading, list
   - Code, quote, callout
   - To-do list for action items
3. Type content
4. Tap outside to save

**Comments (for collaboration):**
1. Tap "..." → "Add comment"
2. Type note
3. @mention yourself for reminders

### 5. Mobile Search

**Find plans quickly:**
1. Tap search icon (top)
2. Type keywords
3. Filter by:
   - Pages in Plans database
   - Recently edited
   - Created by you

**Search operators:**
- `in:Plans` - Search only Plans database
- `status:Planning` - Filter by status
- `created:@today` - Created today

## Offline Access

Notion mobile app supports offline mode:

1. **Downloaded pages** are cached automatically
2. **Edit offline** - changes queue for sync
3. **Auto-sync** when connection restored
4. **Conflict resolution** - Notion prompts if conflicts

**Pro tip:** Open plans you'll need offline while connected

## Mobile Best Practices

### Do:
- ✅ Use filters to find relevant plans quickly
- ✅ Update status/progress as you work
- ✅ Add quick notes/ideas as you think of them
- ✅ Use toggle blocks for collapsible sections
- ✅ Pin frequently used plans to favorites

### Don't:
- ❌ Don't make major structural changes on mobile
- ❌ Don't delete plans without desktop confirmation
- ❌ Don't forget to sync before going offline
- ❌ Don't rely solely on mobile for long writing sessions

### Mobile-Optimized Editing

**For better mobile experience:**

1. **Use shorter paragraphs** - Easier to read on small screens
2. **Leverage toggle blocks** - Collapse details when not needed
3. **Use callouts** - Highlight important info
4. **Add to-do lists** - Track action items inline
5. **Use tables sparingly** - Tables are hard to edit on mobile

## Syncing with Markdown

**Bidirectional sync:**
- Markdown files in `~/.claude/plans/` are source of truth
- Notion is the mobile-friendly mirror
- Changes sync bidirectionally with `/sync-notion` command

**When you edit in Notion:**
1. Changes save automatically to Notion
2. Run `/sync-notion --pull <plan-name>` on desktop to pull changes to markdown
3. Or run `/sync-notion --all` to sync all plans

**When you edit markdown:**
1. Edit files in `~/.claude/plans/`
2. Run `/sync-notion <plan-name>` to push changes to Notion
3. Changes appear immediately in Notion mobile app

**Conflict resolution:**
- Markdown wins by default
- You'll be prompted if both changed
- Backups are created before overwriting

## Mobile Shortcuts

### iOS Shortcuts
Create Siri shortcuts:
- "Open my plans" → Opens Plans database
- "Show active plans" → Opens filtered view
- "New plan" → Creates new plan entry

### Android Quick Actions
Add widget to home screen:
- Notion widget showing Plans database
- Quick access to recent plans
- One-tap plan creation

## Tips & Tricks

1. **Use emojis in plan titles** for visual scanning
   - 🚀 Launch plans
   - 🐛 Bug fix plans
   - ✨ Feature plans
   - 📚 Research plans

2. **Create board view** for Kanban-style planning
   - Group by: Status
   - Drag cards between columns
   - Visual progress tracking

3. **Set reminders** on plans
   - Tap "..." → "Reminders"
   - Get notified to review plan
   - Useful for weekly check-ins

4. **Share plans** via link
   - Tap "..." → "Copy link"
   - Share with collaborators
   - Or paste in other apps

5. **Use templates** for consistency
   - Create plan template
   - Include standard sections
   - Duplicate for new plans

## Troubleshooting

### Changes not syncing?
1. Check internet connection
2. Force close and reopen app
3. Check Notion status page
4. Re-login to account

### Can't find a plan?
1. Check filters (might be hidden)
2. Use search instead of browse
3. Check if plan is archived
4. Verify workspace selection

### Performance issues?
1. Close and reopen app
2. Clear app cache (Settings → Storage)
3. Update to latest Notion version
4. Reduce number of open pages

## Resources

- **Notion Mobile Guide:** https://www.notion.so/help/mobile-guide
- **Keyboard Shortcuts:** Type `Cmd+/` (iOS) or `Ctrl+/` (Android)
- **Notion Community:** https://www.notion.so/community

---

**Last updated:** 2026-01-18
**Applies to:** Notion iOS/Android app, Plans database
