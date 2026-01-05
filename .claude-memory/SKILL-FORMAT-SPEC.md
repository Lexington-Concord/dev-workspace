# Claude Code Skill Format Specification

## Overview

All skills in `.claude/commands/` follow a consistent markdown format with YAML frontmatter. This specification ensures skills are predictable, scannable, and maintainable.

## File Structure

```markdown
---
description: Brief (5-10 word) description of what the skill does
argument-hint: <required-arg> [optional-arg]  # Optional: if skill takes arguments
---

# Skill Title

Brief explanation of what the skill does (1-2 sentences).

## Usage

```bash
/skill-name [arguments]
```

## Arguments

- **arg-name**: Description
- **arg-name**: Description

## Examples

```bash
# Example 1: [scenario]
/skill-name example-value

# Example 2: [scenario]
/skill-name another-example
```

## When to Use

- Bullet point criteria for when this skill is appropriate
- Another scenario

## When NOT to Use

- Criteria for when this skill should NOT be used
- Alternative skills to use instead

## What It Does

1. Step-by-step explanation of skill execution
2. Next step
3. Final step

## Output Format

(If applicable) Show expected output structure:

```markdown
# Example Output
...
```

## Benefits

(Optional) Key advantages of using this skill:

- Benefit 1
- Benefit 2

## After Execution

(Optional) What to do after skill completes:

- Next steps
- Follow-up actions

---

**Tip:** (Optional) Helpful usage tip or best practice.
```

## Required Sections

Every skill MUST have:

1. **YAML Frontmatter**
   - `description:` field (required, 5-10 words)
   - `argument-hint:` field (optional, only if skill takes arguments)

2. **Title** (`# Skill Name`)
   - Use title case
   - Match the skill filename (without .md extension)

3. **Opening Paragraph**
   - 1-2 sentences explaining what the skill does
   - Written in imperative mood

## Recommended Sections

Most skills SHOULD have:

4. **Usage** - Show command syntax
5. **When to Use** - Criteria for using this skill
6. **When NOT to Use** - When to use alternative approaches
7. **What It Does** or **Execution Steps** - Step-by-step explanation
8. **Output Format** (if applicable) - Show expected output

## Optional Sections

Include as needed:

9. **Arguments** - If skill takes parameters
10. **Examples** - Real usage examples with comments
11. **Benefits** - Key advantages of using this skill
12. **After Execution** - Post-execution steps
13. **Tip/Note** - Bottom-line helpful hint

## Formatting Guidelines

### YAML Frontmatter

```yaml
---
description: Create worktree for parallel development
argument-hint: <branch-name> [base-branch]
---
```

- `description`: Concise, actionable (no period at end)
- `argument-hint`: Use `<required>` and `[optional]` notation

### Code Blocks

Use triple backticks with language specifier:

```bash
/skill-name argument
```

```markdown
# Output example
```

### Lists

- Use **bold** for key terms
- Keep items concise
- Use consistent formatting

### Sections

- Use `##` for section headers
- Use `###` for subsections (rare)
- End with `---` horizontal rule
- Optional tip/note after horizontal rule

## Examples

### Simple Skill (No Arguments)

```markdown
---
description: Load all domain context into conversation
---

# Domain Context

Load all project-specific context from `.claude/domain/` files into the current conversation.

## When to Use

- Starting a new coding session
- Need to reference dev commands, schema, or domain concepts
- Want to ensure Claude has full project context

## When NOT to Use

- Files don't exist → use `/init-microservice` first
- Need specific search → use `/recall` instead

## What It Does

1. Checks if `.claude/domain/` directory exists
2. Reads all `.md` files in that directory
3. Displays each file's content with timestamps
4. Warns if files are >30 days old (may be stale)

## Output Format

```markdown
# Domain Context: project-name

## dev-commands.md (modified 5 days ago)
[file content]

## architecture.md (modified 12 days ago)
[file content]

⚠️ database-schema.md (modified 45 days ago) - May be stale
[file content]
```

---

**Tip:** Run this at the start of each session for full context.
```

### Skill with Arguments

```markdown
---
description: Search memory files for specific keywords
argument-hint: <search-query>
---

# Recall

Search across all `.claude/domain/*.md` files for specific keywords or phrases.

## Usage

```bash
/recall "search term"
/recall postgres
```

## Arguments

- **search-query**: Keyword or phrase to search for

## Examples

```bash
# Search for database-related content
/recall "postgres"

# Search for specific command
/recall "alembic-revision"

# Search for business term
/recall "customer lifecycle"
```

## When to Use

- Need to find specific information in memory
- Can't remember which file contains a concept
- Want to see all mentions of a term

## When NOT to Use

- Need all context → use `/domain-context`
- Know which file → just read it directly

## What It Does

1. Uses Grep to search `.claude/domain/*.md` files
2. Shows matching lines with context (3 lines before/after)
3. Groups results by file
4. Limits to top 10 most relevant matches

## Output Format

```markdown
# Recall Results: "search-term"

## dev-commands.md
15: devspace run alembic-revision "message" - Create new migration
16: devspace run alembic-upgrade head - Apply migrations

## architecture.md
42: We use Alembic for database migrations with auto-generation
43: enabled. All migrations are reviewed before applying.

Found 2 matches across 2 files.
```

---

**Tip:** Use quotes for multi-word searches.
```

## Skill Naming Conventions

- Use kebab-case: `domain-context`, `init-microservice`
- Use verbs: `create`, `sync`, `recall`, `remember`
- Keep names short and memorable
- Match filename to skill name exactly

## Testing Checklist

Before marking a skill complete:

- [ ] YAML frontmatter is valid
- [ ] Description is clear and concise (5-10 words)
- [ ] Title matches filename
- [ ] "When to Use" section exists
- [ ] "When NOT to Use" section exists
- [ ] Examples are realistic and helpful
- [ ] Output format is documented (if applicable)
- [ ] Skill has been tested with real inputs
- [ ] Edge cases handled (missing files, invalid input, etc.)

## Anti-Patterns to Avoid

❌ **Don't:**
- Write vague descriptions ("Does stuff with files")
- Omit "When NOT to Use" section
- Include implementation details in user-facing docs
- Use passive voice ("Files are read by the skill")
- Add unnecessary sections (keep it scannable)

✅ **Do:**
- Write specific descriptions ("Search memory files for keywords")
- Provide clear alternative skills in "When NOT to Use"
- Focus on user outcomes, not implementation
- Use imperative mood ("Read files", "Display output")
- Keep it minimal and scannable

## Maintenance

- Update skills when behavior changes
- Keep examples current and realistic
- Remove outdated tips or workarounds
- Test skills periodically to ensure they still work

---

This specification ensures consistency across all Claude Code skills in the workspace-template.
