---
description: Capture learnings to memory files
argument-hint: [category] [content]
---

# Remember

Capture new learnings, commands, or discoveries to the appropriate memory file for future reference.

## Usage

```bash
# Interactive mode (prompts for details)
/remember

# With category specified
/remember commands "uv run pytest -n auto for parallel tests"

# With both category and content
/remember mistakes "Always run ruff before mypy"
```

## Arguments

- **category**: Which memory file to update (optional, will prompt if not provided)
- **content**: What to remember (optional, will prompt if not provided)

## When to Use

- Discovered a new useful command or flag
- Found a gotcha or common mistake
- Learned new business domain terminology
- Made an architecture decision worth documenting
- Want to capture tribal knowledge before forgetting

## When NOT to Use

- Major documentation updates → Edit memory files directly
- Restructuring existing content → Manual editing is better
- Adding complex multi-section content → Edit files directly
- Information already documented → Use `/recall` to find it first

## What It Does

### 1. Prompt for Category

Asks which memory file to update using AskUserQuestion:

**Categories**:
- **commands** → Appends to `.claude/domain/dev-commands.md`
- **domain** → Appends to `.claude/domain/domain-glossary.md`
- **database** → Appends to `.claude/domain/database-schema.md`
- **architecture** → Appends to `.claude/domain/architecture.md`
- **mistakes** → Appends to `.claude/domain/common-mistakes.md`

### 2. Prompt for Content

Asks what to remember (if not provided as argument).

### 3. Format Entry

Creates formatted entry with:
- Current timestamp (YYYY-MM-DD)
- Content provided
- Source indicator (manual entry, bug fix, code review, etc.)

### 4. Append to File

Uses Edit tool to append entry to selected memory file:
- Preserves existing content
- Adds entry before "Last Updated" footer
- Maintains file structure

### 5. Update Memory Index (if MCP available)

If the Memory MCP server is running, also call the `remember` MCP tool to update the SQLite index immediately:
```json
{
  "category": "commands",
  "key": "Parallel test execution",
  "value": "uv run pytest -n auto for parallel tests",
  "update_markdown": false  // Already updated above
}
```

This ensures the new entry is immediately searchable via `/recall`.

### 6. Confirm Success

Shows what was saved and to which file.

## Categories Explained

### Commands Category

Adds to `dev-commands.md` under appropriate section.

**Good for**:
- New CLI commands discovered
- Useful flags for existing commands
- Shell aliases or shortcuts
- Tool-specific workflows

**Format**:
```markdown
- `command-name args` - Description of what it does ⭐ (Added YYYY-MM-DD)
```

### Domain Category

Adds to `domain-glossary.md` as new term or concept.

**Good for**:
- Business terminology
- Service responsibilities
- Workflow definitions
- Tool explanations

**Format**:
```markdown
### Term Name

**Definition**: Brief definition

**Usage**: How it's used in practice

**Added**: YYYY-MM-DD
```

### Database Category

Adds to `database-schema.md` (tables, relationships, notes).

**Good for**:
- New tables or columns
- Important constraints
- Query patterns
- Migration notes

**Format**:
```markdown
### Migration Note (YYYY-MM-DD)

**Change**: What changed
**Reason**: Why it changed
**Impact**: Who/what is affected
```

### Architecture Category

Adds to `architecture.md` as decision or pattern note.

**Good for**:
- Architecture decisions (mini ADRs)
- Design pattern choices
- Technology selections
- Trade-offs made

**Format**:
```markdown
### Decision: [Title] (YYYY-MM-DD)

**Context**: Why we needed to decide
**Decision**: What we chose
**Rationale**: Why this choice
```

### Mistakes Category

Adds to `common-mistakes.md` under appropriate section.

**Good for**:
- Gotchas discovered
- Common errors
- Lessons from bugs
- Anti-patterns observed

**Format**:
```markdown
### [Mistake Title] (YYYY-MM-DD)

**Problem**: What went wrong
**Solution**: How to do it correctly
**How to Avoid**: Prevention tips
```

## Examples

### Example 1: Remember a Command

```bash
/remember commands

# Prompts:
# What to remember: uv run pytest -n auto for parallel test execution

# Appends to dev-commands.md:
# - `uv run pytest -n auto` - Parallel test execution (auto-detect CPUs) ⭐ (Added 2026-01-05)
```

### Example 2: Remember a Gotcha

```bash
/remember mistakes "Forgot to run migrations after pulling, got SQLAlchemy errors"

# Appends to common-mistakes.md:
### Forgetting to Run Migrations After Pull (2026-01-05)

**Problem**: Pulled changes but forgot to run `devspace run alembic-upgrade head`, got SQLAlchemy errors

**Solution**: Always run migrations after pulling:
```bash
git pull && devspace run alembic-upgrade head
```

**How to Avoid**: Add to shell alias or pre-commit hook
```

### Example 3: Remember Domain Term

```bash
/remember domain

# Prompts:
# What to remember: Customer Lifecycle - The stages a customer goes through from signup to churn

# Appends to domain-glossary.md:
### Customer Lifecycle

**Definition**: The stages a customer goes through from signup to churn

**Added**: 2026-01-05
```

### Example 4: Remember Architecture Decision

```bash
/remember architecture

# Prompts:
# What to remember: Chose PostgreSQL over MongoDB for user data because we need ACID guarantees and complex queries

# Appends to architecture.md:
### Decision: PostgreSQL for User Data (2026-01-05)

**Decision**: Use PostgreSQL instead of MongoDB for user data storage

**Rationale**:
- Need ACID guarantees for transactions
- Complex relational queries required
- Team expertise in PostgreSQL
```

## Output Format

```markdown
# Remember: Command Added

## Entry Created

**Category**: commands
**File**: .claude/domain/dev-commands.md
**Content**: `uv run pytest -n auto` - Parallel test execution (auto-detect CPUs)

## Confirmation

✅ Entry appended successfully

**Location in file**: Line 234 (under "## Python Environment > ### Testing")

## Next Steps

- Use `/recall "pytest"` to find this command later
- Use `/domain-context` to load updated memory
```

## Validation

Before appending:

1. **Check file exists**: Verify `.claude/domain/` directory and target file exist
2. **Check for duplicates**: Warn if very similar content already exists (optional)
3. **Validate format**: Ensure entry has required fields (timestamp, content)

## Edge Cases

### Directory Not Found

```markdown
❌ **Error**: `.claude/domain/` directory not found

This project hasn't been initialized with memory templates yet.

**Solutions**:
1. Run `/init-microservice` to set up project structure
2. OR manually create `.claude/domain/` and copy templates
```

### File Not Found

```markdown
❌ **Error**: `dev-commands.md` not found in `.claude/domain/`

**Solutions**:
1. Copy template from workspace-template:
   cp workspace-template/.claude-memory/templates/template-dev-commands.md .claude/domain/dev-commands.md
2. Or create file manually
```

### Duplicate Content

```markdown
⚠️ **Warning**: Similar content already exists in dev-commands.md

**Existing**: Line 42: `uv run pytest -n 4` - Parallel tests with 4 workers

**You want to add**: `uv run pytest -n auto` - Parallel test execution

**Action**:
- Proceed anyway? (y/n)
- Edit existing entry instead? (e)
- Cancel? (c)
```

## Implementation Notes

**For Claude Code**: This skill requires:
1. AskUserQuestion tool to prompt for category and content
2. Read tool to check if files exist
3. Edit tool to append to memory files
4. Bash tool to get current date

**Execution Flow**:
1. Check if `.claude/domain/` exists
2. Prompt for category (if not provided)
3. Prompt for content (if not provided)
4. Get current date
5. Format entry based on category
6. Append to target file (before footer)
7. Confirm success

**Append Location**:
- Find last section before "Last Updated" footer
- Append entry there
- Or create new section if appropriate

## Related Skills

- `/recall` - Search memory files to check if content already exists
- `/domain-context` - Load updated memory after adding entries
- `/init-microservice` - Set up memory structure for new services

## Benefits

- ✅ **Quick capture**: Don't lose important learnings
- ✅ **Consistent format**: All entries properly formatted
- ✅ **Timestamped**: Know when knowledge was captured
- ✅ **Organized**: Content goes to right file automatically
- ✅ **Searchable**: Use `/recall` to find entries later

## Comparison with Manual Editing

| Feature | `/remember` | Manual Edit |
|---------|-------------|-------------|
| **Speed** | Fast (one command) | Slower (open file, find location) |
| **Format** | Always consistent | Might vary |
| **Simple adds** | Perfect | Overkill |
| **Complex adds** | Not ideal | Better |
| **Restructuring** | Can't do | Can do |
| **Best for** | Quick captures | Major updates |

---

**Tip**: Use `/remember` for quick captures during work. When you have time, review and reorganize memory files manually for clarity.

**Pro Tip**: Before using `/remember`, run `/recall <term>` to check if the information already exists. Avoid duplicates!
