# Parsing Patterns Reference

Complete inventory of regex patterns used across the plan file parsing system. This document serves as the single source of truth for all regex patterns used in plan parsing scripts.

## Overview

Nine Python scripts parse plan files using consistent regex patterns for:
- Frontmatter detection and extraction
- Phase header identification
- Task checkbox parsing
- Metadata extraction
- Git remote URL parsing

This reference documents each pattern, its usage, examples, and edge cases.

---

## Pattern Categories Overview

| Category | Pattern | Used By | Purpose |
|----------|---------|---------|---------|
| **Frontmatter** | Delimiter-based parsing | markdown_parser.py | Detect and extract YAML frontmatter |
| **Phase Headers** | `^##\s+Phase\s+(\d+)[\.:]\s*(.+)$` | plan_to_issues.py, session_complete.py | Parse phase definitions (H2 level only) |
| **Checkboxes** | `^\s*([-*+]\|d+\.)\s+\[([xX ])\]\s+(.+)$` | markdown_parser.py, session_complete.py | Parse task items with completion state |
| **Phase Detection** | `^#{2,3} (Phase \d+[^#\n]*)` | session_complete.py, decompose_plan.py | Find all phase sections (H2 or H3) |
| **Completion Markers** | `✅\|COMPLETE\|Done` | session_complete.py, plan_lifecycle.py | Detect phase completion in headers |
| **Title Extraction** | `^#\s+(.+)$` | markdown_parser.py, plan_to_issues.py | Extract H1 title from content |
| **Git Remote** | `github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$` | plan_to_issues.py, start_issue.py | Parse GitHub repo from git URL |
| **Parent Reference** | `\*\*Parent:\*\*\s*#(\d+)` | start_issue.py | Find parent issue link |
| **Strikethrough** | `^- \[ \] ~~.+~~` | session_complete.py | **DEPRECATED** - cancelled tasks |
| **Subsection Task** | `^####\s+(?:\d+\.)?(\d+)\s+(.+)$` | plan_to_issues.py | **DEPRECATED** - subsection as task |

---

## Script-to-Pattern Cross-Reference

| Script | Lines | Patterns Used |
|--------|-------|----------------|
| **markdown_parser.py** | 49-52, 305-311 | Heading, Checkbox, Title |
| **plan_to_issues.py** | 91, 108, 126, 138 | Frontmatter, Title, Phase, Checkbox, Subsection |
| **session_complete.py** | 114-119, 148-168, 156 | Checkbox, Strikethrough, Phase, Completion Marker |
| **plan_lifecycle.py** | 97-98, 176 | Checkbox, Phase |
| **decompose_plan.py** | 103-106 | Phase (multi-level) |
| **start_issue.py** | 72, 120, 142 | Git Remote, Parent Reference, Checkbox |
| **generate_handoff.py** | 103 | Checkbox (unchecked pattern) |

---

## Detailed Pattern Documentation

### 1. Frontmatter Detection

**Purpose**: Detect and extract YAML frontmatter from markdown files

**Pattern**: Delimiter-based (not regex), uses string operations

```python
# From markdown_parser.py, lines 67-81
if content.startswith("---\n"):
    lines = content.split("\n")
    for i in range(1, min(len(lines), 200)):
        if lines[i] == "---":
            frontmatter_raw = "\n".join(lines[1:i])
            markdown_content = "\n".join(lines[i + 1:])
```

**Key Details**:
- Must start with `---` on first line followed by newline
- Searches up to 200 lines for closing `---` delimiter
- Ensures frontmatter limited to ~200 lines (accommodates execution_history)
- Uses YAML safe_load for parsing

**Scripts Using This**:
- markdown_parser.py (lines 67-81) - Primary parser
- plan_to_issues.py (lines 69-83) - Plan to issues conversion
- session_complete.py (lines 480-498) - Session metadata update
- decompose_plan.py - Sub-plan extraction
- start_issue.py - Issue context parsing

**Example Matches**:
```markdown
---
plan_id: my-plan
plan_type: implementation
status: in_progress
---

# Plan Title
```

**Example Non-Matches** (invalid):
```markdown
---
# Spaces after dashes - INVALID

---
plan_id: test
(no closing ---)

---
plan_id: test
-- # Wrong number of dashes
```

**Edge Cases**:
- Closing delimiter must be `---` alone on a line (not `-----` or `----`)
- Content before `---` on first line invalidates frontmatter
- Maximum 200 lines prevents infinite searching in large files
- YAML parse errors don't crash - returns empty dict

---

### 2. Phase Headers (H2 Level Only)

**Pattern**:
```regex
^##\s+Phase\s+(\d+)[\.:]\s*(.+)$
```

**Purpose**: Parse phase definitions in markdown

**Explanation**:
- `^##` - Exactly two hashes (H2 level)
- `\s+Phase` - Whitespace then literal "Phase"
- `(\d+)` - One or more digits, captured as phase number
- `[\.:]` - Either period or colon
- `\s*(.+)` - Optional whitespace, then phase name (captured)

**Scripts Using This**:
- plan_to_issues.py (line 108) - Phase parsing for GitHub issues
- session_complete.py (search within phase headers) - Phase completion detection

**Line References**:
```python
# plan_to_issues.py, line 108
phase_match = re.match(r"^##\s+Phase\s+(\d+)[\.:]\s*(.+)$", line, re.IGNORECASE)
```

**Example Matches**:
```markdown
## Phase 1: Setup and Configuration
## Phase 2: Implementation
## Phase 3: Testing
## Phase 10: Final Review
## Phase 1. Alternative Format with Period
```

**Captured Groups**:
1. `(\d+)` → Phase number (e.g., "1", "42")
2. `(.+)` → Phase name (e.g., "Setup and Configuration")

**Example Non-Matches** (enforced restrictions):
```markdown
# Phase 1: Wrong   ❌ H1 instead of H2
### Phase 1: Wrong ❌ H3 - use sub-plan file
## Phase One: Wrong ❌ Must use digit
## Setup Phase      ❌ Missing "Phase N:"
```

**Why H2 Only**:
- Ensures consistent plan structure
- Sub-phases (H3, H4) belong in separate sub-plan files
- Simplifies GitHub Issue creation (one issue per phase)
- Prevents hierarchy confusion in single file

**Edge Cases**:
- `re.IGNORECASE` allows "PHASE", "phase", "Phase" variants
- Both colon `:` and period `.` accepted as separators
- Trailing whitespace captured in phase name (must strip later)
- Empty phase name `(.+)` still requires at least one character

---

### 3. Task Checkboxes

**Pattern**:
```regex
^\s*([-*+]|\d+\.)\s+\[([xX ])\]\s+(.+)$
```

**Purpose**: Parse individual task items with completion state

**Explanation**:
- `^\s*` - Start of line, optional leading whitespace
- `([-*+]|\d+\.)` - Unordered marker `-*/+` or ordered `1.` (captured)
- `\s+\[([xX ])\]` - Whitespace, brackets, checked state (captured)
- `\s+(.+)` - Whitespace then task description (captured)

**Scripts Using This**:
- markdown_parser.py (line 52) - AST parsing
- plan_to_issues.py (line 126) - Task extraction
- session_complete.py (lines 114-115) - Progress calculation
- start_issue.py (line 142) - Issue task parsing
- generate_handoff.py (line 103) - Next actions extraction

**Line References**:
```python
# markdown_parser.py, line 52
self.checkbox_pattern = re.compile(r"^\s*([-*+]|\d+\.)\s+\[([xX ])\]\s+(.+)$")

# session_complete.py, lines 114-115
total = len(re.findall(r"^- \[[ x]\]", content, re.MULTILINE))
completed = len(re.findall(r"^- \[x\]", content, re.MULTILINE))
```

**Example Matches**:
```markdown
- [ ] Pending task
- [x] Completed task
- [X] Completed with capital X
* [x] Using asterisk marker
+ [ ] Using plus marker
1. [x] Ordered list with checkbox
    - [x] Indented checkbox
```

**Captured Groups**:
1. `([-*+]|\d+\.)` → List marker
2. `([xX ])` → Completion state: 'x', 'X', or ' ' (space)
3. `(.+)` → Task description text

**Status Determination**:
- `[x]` or `[X]` → Completed
- `[ ]` (space) → Pending

**Example Non-Matches**:
```markdown
[ ] Missing marker      ❌ No list marker
- [ Task                ❌ Missing closing bracket
- [x Task              ❌ Mismatched brackets
- [ ] [x] Double       ❌ Multiple checkbox syntax
Text without checkbox   ❌ No list marker
```

**Edge Cases**:
- Case-insensitive for 'x': both `[x]` and `[X]` count as complete
- Space `[ ]` is required for pending (not empty `[]`)
- Leading whitespace preserved (allows indentation tracking)
- Description can contain markdown formatting: `- [x] **Bold** task`
- Empty description `- [x]` still matches (at least empty string)

---

### 4. Phase Detection (H2 or H3)

**Pattern**:
```regex
^#{2,3} (Phase \d+[^#\n]*)
```

**Purpose**: Find all phase sections, flexible on header level

**Explanation**:
- `^#{2,3}` - Two or three hashes (H2 or H3)
- `\s+` - Whitespace after hashes
- `(Phase \d+[^#\n]*)` - "Phase N" followed by anything except # or newline (captured)

**Scripts Using This**:
- session_complete.py (lines 148-168) - Phase progress calculation
- decompose_plan.py (line 104) - Multi-level phase detection

**Line References**:
```python
# session_complete.py, lines 148, 151
phase_pattern = r"^#{2,3} (Phase \d+[^#\n]*)"
for match in re.finditer(phase_pattern, plan_content, re.MULTILINE):
```

**Example Matches**:
```markdown
## Phase 1: Setup
### Phase 2: Implementation
## Phase 3: Testing ✅ COMPLETE
### Phase 4a: Sub-phase
```

**Captured Groups**:
1. `(Phase \d+[^#\n]*)` → Full phase line content

**Difference from Phase Headers Pattern**:
- Allows H3 (###) in addition to H2 (##)
- Captures entire remaining line, not just name after colon
- Allows special characters and markers in phase name
- Used for flexible phase detection across file

**Example Non-Matches**:
```markdown
# Phase 1: Wrong      ❌ H1
#### Phase 1: Wrong   ❌ H4
Regular text Phase 1  ❌ Not at line start
```

**Edge Cases**:
- Captures everything after "Phase N" up to newline
- Includes completion markers: "✅ COMPLETE" captured in group 1
- Case-sensitive (must use "Phase" with capital P)
- Allows numeric patterns like "Phase 2a" or "Phase 3-i"

---

### 5. Completion Markers

**Pattern**:
```regex
✅|COMPLETE|complete|Done|done
```

**Purpose**: Detect phase completion in headers

**Explanation**:
- Literal emoji `✅` or text markers
- Case variants for text: "COMPLETE"/"complete", "Done"/"done"

**Scripts Using This**:
- session_complete.py (line 156) - Phase completion detection

**Line References**:
```python
# session_complete.py, line 156
header_marked_complete = bool(re.search(r"✅|COMPLETE|complete|Done|done", full_phase_header))
```

**Example Usage**:
```python
# Detects completion in phase headers
phase_header = "## Phase 1: Setup ✅ COMPLETE"
if re.search(r"✅|COMPLETE|complete|Done|done", phase_header):
    progress = 100.0  # Treat as 100% complete
```

**Example Matches**:
```markdown
## Phase 1: Setup ✅
## Phase 2: Core ✅ COMPLETE
## Phase 3: Testing ✅ complete
## Phase 4: Final Done
```

**Example Non-Matches**:
```markdown
## Phase 1: Setup         ❌ No marker
## Phase 1: ✓ Setup      ❌ Different checkmark (✓ vs ✅)
## Phase 1: completed    ❌ Wrong form (use "Done" or "COMPLETE")
```

**Related Cleanup Patterns**:
```python
# Remove completion markers from phase name for clean display
cleaned = re.sub(r"\s*✅\s*COMPLETE\s*$", "", name)
cleaned = re.sub(r"\s*✅\s*$", "", cleaned)
```

**Edge Cases**:
- Emoji `✅` may not render on all systems but pattern still matches
- Only matches end-of-line (in context of phase header parsing)
- Case-sensitive for text markers
- Multiple markers allowed: "✅ COMPLETE ✅" still matches

---

### 6. Title Extraction

**Pattern**:
```regex
^#\s+(.+)$
```

**Purpose**: Extract H1 heading as plan title

**Explanation**:
- `^#\s+` - Single hash followed by whitespace
- `(.+)` - One or more characters, captured as title

**Scripts Using This**:
- markdown_parser.py (line 305) - AST parsing
- plan_to_issues.py (line 91) - Plan title extraction

**Line References**:
```python
# markdown_parser.py, line 305-306
h1_match = re.search(r"^#\s+(.+)$", markdown_content, re.MULTILINE)
# plan_to_issues.py, line 91
h1_match = re.search(r"^#\s+(.+)$", markdown_content, re.MULTILINE)
```

**Example Matches**:
```markdown
# Plan Title
# My Long Plan Title with Details
# Phase 1: Setup (if no other H1)
```

**Captured Groups**:
1. `(.+)` → Plan title text

**Title Extraction Priority** (from plan-file-format-spec.md):
1. First H1 heading (preferred)
2. First H2/H3/H4 heading (fallback for sub-plans)
3. Frontmatter `title` field
4. Frontmatter `sub_plan_id` field (converted to title case)
5. "Untitled Plan" (last resort)

**Example Non-Matches**:
```markdown
## Plan Title      ❌ H2 (different heading level)
# Title with #hash  ❌ Hash inside content still matches
Regular text       ❌ No heading marker
```

**Edge Cases**:
- Trailing whitespace in title preserved: `# Title  ` captures "Title  "
- Empty title not matched: `#` without space or text doesn't match `(.+)`
- Special characters in title allowed: `# My Plan: Phase 1 [v2]`
- First H1 wins if multiple exist

---

### 7. Git Remote URL Parsing

**Pattern**:
```regex
github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$
```

**Purpose**: Extract owner/repo from GitHub remote URL

**Explanation**:
- `github\.com` - Literal domain (escaped dot)
- `[:/]` - Either colon `:` (SSH) or slash `/` (HTTPS)
- `([^/]+/[^/]+?)` - owner/repo pair, non-greedy (captured)
- `(?:\.git)?$` - Optional `.git` suffix, end of string
- Non-capturing group `(?:...)` for optional suffix

**Scripts Using This**:
- plan_to_issues.py (line 236) - GitHub repo detection
- start_issue.py (line 72) - Repo from git remote

**Line References**:
```python
# plan_to_issues.py, line 236
match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", url)
return match.group(1)  # Returns "owner/repo"

# start_issue.py, line 72
match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", url)
```

**Example Matches**:
```
https://github.com/anthropics/claude-code.git
git@github.com:anthropics/claude-code.git
https://github.com/owner/repo
git@github.com:owner/another-repo
```

**Captured Groups**:
1. `([^/]+/[^/]+?)` → `owner/repo` (e.g., "anthropics/claude-code")

**Example Non-Matches**:
```
https://gitlab.com/owner/repo        ❌ Not github.com
git@github.com:owner/repo/subpath    ❌ Has path separator
https://github.com/owner             ❌ Missing repo
```

**URL Format Support**:
- HTTPS: `https://github.com/owner/repo` ✓
- HTTPS with .git: `https://github.com/owner/repo.git` ✓
- SSH: `git@github.com:owner/repo` ✓
- SSH with .git: `git@github.com:owner/repo.git` ✓

**Edge Cases**:
- Non-greedy `([^/]+?)` allows exactly 2 path segments (owner/repo)
- `(?:\.git)?` makes `.git` optional
- Case-sensitive for domain: `GitHub.com` won't match
- Requires full URL (not partial paths)
- End anchor `$` ensures no trailing path components

---

### 8. Parent Reference (Issue Link)

**Pattern**:
```regex
\*\*Parent:\*\*\s*#(\d+)
```

**Purpose**: Extract parent issue number from issue body

**Explanation**:
- `\*\*Parent:\*\*` - Bold markdown "Parent:" (escaped asterisks)
- `\s*` - Optional whitespace
- `#(\d+)` - Hash followed by digits, captured as issue number

**Scripts Using This**:
- start_issue.py (line 120) - Parent issue detection

**Line References**:
```python
# start_issue.py, line 120
parent_match = re.search(r"\*\*Parent:\*\*\s*#(\d+)", body)
if parent_match:
    parent_issue = int(parent_match.group(1))
```

**Example Matches**:
```markdown
**Parent:** #42
**Parent:**#42
**Parent:**   #123
Some text **Parent:** #456 in body
```

**Captured Groups**:
1. `(\d+)` → Issue number (e.g., "42", "456")

**Usage Context**:
Used in GitHub Issue bodies to link phase issues to parent plan issue:
```markdown
## Phase Name

**Plan:** My Plan Title
**Parent:** #41

### Tasks

- [ ] Task 1
```

**Example Non-Matches**:
```markdown
Parent: #42              ❌ Missing bold markers
**Parent** #42          ❌ Wrong punctuation (no colon)
**Parent:** issue #42   ❌ Text before number
```

**Edge Cases**:
- Pattern doesn't require markdown bold to work, just looks for `**...**` syntax
- Whitespace between `**Parent:**` and `#` allowed
- Multiple parent references: only first match captured
- Issue number can be any length (no validation)

---

### 9. Strikethrough Tasks (DEPRECATED)

**Pattern**:
```regex
^- \[ \] ~~.+~~
```

**Purpose**: Identify cancelled/not-needed tasks (deprecated)

**Explanation**:
- `^- \[ \]` - Unchecked checkbox at line start
- `~~.+~~` - Text wrapped in strikethrough markers

**Status**: DEPRECATED - Use standard checkboxes instead

**Scripts Using This**:
- session_complete.py (lines 119, 178) - Progress calculation (still counts as complete)
- plan_to_issues.py (line 132) - Skip in task extraction

**Line References**:
```python
# session_complete.py, line 119
not_applicable = len(re.findall(r"^- \[ \] ~~[^~]+~~", plan_content, re.MULTILINE))
completed += not_applicable  # Counts as complete

# plan_to_issues.py, line 132
if re.match(r"^~~.+~~", description):
    return None  # Skip in task extraction
```

**Example (Deprecated Pattern)**:
```markdown
- [ ] ~~Old approach that won't work~~ (superseded by new method)
- [ ] ~~Cancelled task~~ (no longer needed)
```

**Migration Path** (preferred):
```markdown
# Instead of: - [ ] ~~Cancelled task~~
- [x] ~~Cancelled~~ (superseded by other approach)
```

**Why Deprecated**:
- Unclear semantics (pending but strikethrough is confusing)
- Ambiguous: is it cancelled or blocked?
- Checkboxes provide clearer state representation

**Current Handling**:
- Still recognized for backward compatibility
- Counted as "completed" for progress calculation
- Not extracted as tasks in GitHub issues

**Example Non-Matches**:
```markdown
- [x] ~~Done~~        ❌ Already checked
- [ ] Not strikethrough ❌ Missing markers
~~- [ ] Task~~        ❌ Strikethrough on whole line
```

**Edge Cases**:
- Pattern uses `[^~]+` to prevent nested tildes: `~~text~~` matches, `~~~~` doesn't
- Whitespace inside strikethrough allowed: `~~text with spaces~~`
- Must be exact pattern: space after dash, space between brackets

---

### 10. Subsection Tasks (DEPRECATED)

**Pattern**:
```regex
^####\s+(?:\d+\.)?(\d+)\s+(.+)$
```

**Purpose**: Use subsection headers (H4) as tasks (deprecated)

**Status**: DEPRECATED - Use standard checkboxes instead

**Explanation**:
- `^####\s+` - H4 heading at line start
- `(?:\d+\.)?` - Optional number and dot (non-capturing)
- `(\d+)\s+(.+)` - Number and description (both captured)

**Scripts Using This**:
- plan_to_issues.py (line 138) - Subsection task parsing (for backward compatibility)

**Line References**:
```python
# plan_to_issues.py, line 138-141
subsection_match = re.match(r"^####\s+(?:\d+\.)?(\d+)\s+(.+)$", line)
if subsection_match:
    description = subsection_match.group(2).strip()
    return Task(description=description, completed=False, line_number=line_num)
```

**Example (Deprecated Pattern)**:
```markdown
## Phase 1: Setup

#### 1.1 Create config file
#### 1.2 Initialize database
#### 2 Deploy service
```

**Migration Path** (preferred):
```markdown
## Phase 1: Setup

- [ ] Create config file
- [ ] Initialize database
- [ ] Deploy service
```

**Why Deprecated**:
- Headers shouldn't represent tasks
- No completion state tracking (always "incomplete")
- Confuses hierarchy with progress
- Harder to parse and extract

**Current Handling**:
- Still recognized for backward compatibility
- Converted to tasks for GitHub issues (always pending)
- Not preferred in new plans

**Example Non-Matches**:
```markdown
### 1.1 Subsection      ❌ H3, not H4
#### Subsection        ❌ No number
#### 1. Only one number ❌ Doesn't match pattern
```

**Edge Cases**:
- Optional number prefix: `#### 1.1 Task` or `#### Task` both work
- Non-capturing group `(?:\d+\.)?` doesn't capture the prefix
- Description trimmed of whitespace
- All subsection tasks treated as incomplete

---

## Implementation Guidelines

### Pattern Selection

**Use these patterns in order of preference**:

1. **For parsing checkboxes**: Use `^\s*([-*+]|\d+\.)\s+\[([xX ])\]\s+(.+)$`
   - Handles all checkbox formats
   - Supports indentation and ordered lists

2. **For phase headers**: Use `^##\s+Phase\s+(\d+)[\.:]\s*(.+)$`
   - Strict H2 only (enforced)
   - Separates from subsections

3. **For flexible phase detection**: Use `^#{2,3} (Phase \d+[^#\n]*)`
   - Allows H2 and H3
   - Captures entire header line

4. **For titles**: Use `^#\s+(.+)$`
   - H1 level only
   - Extract after frontmatter parsing

### Pattern Testing

All patterns should be tested with:
- `re.MULTILINE` flag (for `^` and `$` to match line boundaries)
- Sample data from actual plan files
- Edge cases documented above

### Migration from Deprecated Patterns

When updating plans from old format:
1. Replace H4 subsections with standard `- [ ]` checkboxes
2. Replace strikethrough tasks with `- [x]` checked items
3. Preserve content verbatim during migration

---

## Related Documentation

- [Plan File Format Specification](plan-file-format-spec.md) - Complete plan structure
- [Frontmatter Fields Reference](frontmatter-fields-reference.md) - Field definitions
- [GitHub Issue Format](github-issue-format-spec.md) - Issue creation from plans
- [Session Tracking](../planning/SESSION_TRACKING.md) - Plan lifecycle

---

**Last Updated**: 2026-01-28

**Version**: 1.0

**Maintainers**: Plan parsing team
