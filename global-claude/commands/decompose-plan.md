# Decompose Plan into Sub-Plans

Auto-decompose plan files with "## Phase N" sections into hierarchical sub-plans.

## Usage

```bash
# Auto-detect plan from marker
/decompose-plan

# Preview without creating files
/decompose-plan --dry-run

# Specify plan explicitly
/decompose-plan --plan path/to/main.md

# Force overwrite existing sub-plans
/decompose-plan --force

# Override category for all phases
/decompose-plan --category implementation
```

## What This Command Does

1. **Detects "## Phase N:" sections** in your plan markdown
2. **Creates sub-plan files** (one per phase) in category directories:
   - `implementation/` - Build, create, develop phases
   - `approaches/` - Design, analysis, research phases
   - `verification/` - Testing, validation phases
3. **Updates main.md frontmatter** with `sub_plans` array

## Section Detection

The command detects H2 phase headers only:

**Supported format:**
- `## Phase 1: Setup Infrastructure`
- `## Phase 2 - Core Implementation`

**Phase numbering:**
- `Phase N` (e.g., Phase 1, Phase 2)
- Separators: `:` or `-` after phase identifier

Each phase section includes all content until the next `## Phase` header.

**Note:** For complex multi-level plans, use separate plan files instead of nested headers. See [plan-file-format-spec.md](../docs/formats/plan-file-format-spec.md) for plan type guidance.

## Category Assignment

Phases are automatically categorized using keyword matching:

**Verification** (`verification/`):
- Keywords: test, testing, validation, verification, verify

**Approaches** (`approaches/`):
- Keywords: approach, design, analysis, options, research, evaluate

**Implementation** (`implementation/`):
- Keywords: implement, build, create, develop, setup, core
- **Default** if no keywords match

**Override:** Use `--category` to force all phases into one category.

## File Naming

Sub-plan filenames are generated from phase titles using kebab-case:

- `Phase 1: Setup Infrastructure` → `phase-1-setup-infrastructure.md`
- `Phase 2: Core Implementation` → `phase-2-core-implementation.md`

Filenames are limited to 50 characters.

## Directory Structure

Sub-plans are organized by category in a flat structure:

```
~/.claude/plans/my-project/
├── main.md
├── implementation/
│   ├── phase-1-foundation.md
│   └── phase-2-core.md
├── approaches/
│   └── phase-3-design.md
└── verification/
    └── phase-4-testing.md
```

Each phase goes into its assigned category directory based on keyword matching.

## Frontmatter Structure

### Main Plan (main.md)

After decomposition, the main plan gets a `sub_plans` array:

```yaml
---
plan_type: root
sub_plans:
  - path: implementation/phase-1-setup.md
    title: 'Phase 1: Setup'

  - path: implementation/phase-2-core.md
    title: 'Phase 2: Core Implementation'

  - path: verification/phase-3-testing.md
    title: 'Phase 3: Testing'
---
```

### Sub-Plans

Each sub-plan file includes:

```yaml
---
plan_root: plan-directory-name
plan_type: sub_plan
sub_plan_id: phase-1-setup
sub_plan_category: implementation
parent_path: ../../main.md
status: not_started
created: '2026-01-19T04:00:00+00:00'
---
```

See [frontmatter-fields-reference.md](../docs/formats/frontmatter-fields-reference.md) for complete field documentation.

## Options

### `--plan PATH`
Specify plan file explicitly (bypasses auto-detection).

```bash
/decompose-plan --plan ~/.claude/plans/my-project/main.md
```

### `--dry-run`
Preview decomposition without creating files.

```bash
/decompose-plan --dry-run
```

Shows:
- Detected phases
- Assigned categories
- Filenames
- Statistics (todos, subsections, line count)

### `--force`
Overwrite existing sub-plan files.

```bash
/decompose-plan --force
```

**Warning:** This overwrites files without backup. Use cautiously.

### `--category CATEGORY`
Force all phases into specified category.

```bash
/decompose-plan --category implementation
```

Choices: `implementation`, `approaches`, `verification`

## Plan Auto-Detection

If `--plan` not specified, the command searches for active plan using:

1. **Plan marker todo:** `📍 Working on: plan-name`
2. **Recently modified:** Plans modified in last 2 hours

**Best practice:** Always add a plan marker todo at session start:

```
- [ ] 📍 Working on: my-project
```

## Examples

### Basic Decomposition

```bash
# Add plan marker
# (In your todo list): 📍 Working on: auth-system

# Decompose plan
/decompose-plan

# Output:
# ============================================================
# Plan Decomposition: main.md
# ============================================================
#
# ✓ Created backup: .backups/main-20260119-040922.md
# Step 1: Detecting decomposable sections...
# ✓ Found 3 phase(s):
#
#   1. Phase 1: Setup Infrastructure
#      Category: implementation/
#      Filename: phase-1-setup-infrastructure.md
#      Stats: 3 todos, 2 subsections, ~11 lines
#   ...
#
# Step 2: Creating sub-plan files...
# ✓ Created implementation/phase-1-setup-infrastructure.md
# ✓ Created implementation/phase-2-core-implementation.md
# ✓ Created verification/phase-3-testing-strategy.md
#
# Step 3: Updating main.md frontmatter...
# ✓ Updated main.md frontmatter (3 new sub-plans)
#
# ============================================================
# ✅ Decomposition complete!
# ============================================================
```

### Dry Run

```bash
/decompose-plan --dry-run

# Preview what would be created without making changes
```

### Override Category

```bash
/decompose-plan --category approaches

# Force all phases into approaches/ directory
```

## Workflow Integration

### After Decomposition

1. **Review sub-plan files** - Check generated content
2. **Edit as needed** - Refine phase descriptions
3. **Run /session-done** - Capture decomposition in handoff

### Working with Sub-Plans

```bash
# Decompose plan
/decompose-plan

# Work on specific phase
cd implementation/
# Edit phase-1-setup.md

# Mark todos complete as you work
# Run /session-done at end of session
```

## Error Handling

### No Phases Detected

```
❌ No decomposable sections found
   Looking for '## Phase N:' or '## Phase N -' headers
```

**Solution:** Add Phase headers to your plan:
```markdown
## Phase 1: Setup
...

## Phase 2: Implementation
...
```

### Sub-Plan Already Exists

```
⚠️  Sub-plan already exists: implementation/phase-1-setup.md
   Use --force to overwrite
```

**Solutions:**
- Delete existing sub-plan manually
- Use `--force` flag (caution: overwrites without backup)
- Rename existing sub-plan

### Invalid Frontmatter

```
❌ Validation failed: Failed to parse plan frontmatter
```

**Solution:** Check main.md has valid YAML frontmatter:
```markdown
---
plan_id: my-plan
status: planning
---
```

## Backups

Before decomposition, a backup is automatically created:

```
.backups/main-YYYYMMDD-HHMMSS.md
```

Location: Inside plan directory at `.backups/`

Backups allow rollback if decomposition goes wrong.

## Best Practices

1. **Use plan markers** for reliable auto-detection
2. **Run dry-run first** on large/complex plans
3. **Review generated sub-plans** before proceeding
4. **Commit to git** before decomposition (extra backup)
5. **Use /session-done** to capture decomposition event

## Limitations

### Current Limitations

- **H2 headers only**: Must use `## Phase N:` format (H3/H4 not supported)
- **Category heuristics**: May misclassify some phases
- **No phase dependencies**: Can't enforce order or prerequisites

### Planned Features (Future)

- Interactive mode (select which phases to decompose)
- Phase dependency tracking
- Custom category rules
- Merge sub-plans back to main

## Troubleshooting

### Plan Not Found

```
❌ No active plan file found
```

**Solutions:**
1. Add plan marker: `📍 Working on: plan-name`
2. Specify explicitly: `/decompose-plan --plan path/to/main.md`
3. Check plans are in `~/.claude/plans/`

### Wrong Category Assignment

Phase categorized incorrectly by heuristics.

**Solutions:**
1. Use `--category` to override all phases
2. Edit sub-plan frontmatter after creation:
   ```yaml
   sub_plan_category: verification  # Change this
   ```
3. Move file to correct category directory

### File Permission Errors

```
❌ Failed to write phase-1-setup.md: Permission denied
```

**Solution:** Check plan directory is writable:
```bash
chmod u+w ~/.claude/plans/my-plan/
```

## See Also

- `/session-done` - Wrap up work session and capture decomposition
- `SESSION_TRACKING.md` - Full session tracking documentation

## Format Specifications

- [plan-file-format-spec.md](../docs/formats/plan-file-format-spec.md) - Plan file structure and phase headers
- [frontmatter-fields-reference.md](../docs/formats/frontmatter-fields-reference.md) - Frontmatter field documentation

## Implementation

**Scripts:**
- `$HOME/.claude/scripts/decompose_plan.py` - Core decomposition logic
- `$HOME/.claude/skills/decompose-plan.sh` - CLI wrapper with auto-detection
