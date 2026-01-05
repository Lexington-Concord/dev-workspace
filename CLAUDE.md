# Claude Code Configuration

Configuration for working with Claude Code AI assistant.

**For universal Python coding standards, see [PYTHON-PATTERNS.md](PYTHON-PATTERNS.md)**

**For workspace organization and development workflows, see [WORKSPACE-PATTERNS.md](WORKSPACE-PATTERNS.md)**

---

# Model Usage & Cost Optimization

**Cost per 1M tokens:** Haiku $0.25/$1.25 | Sonnet $3/$15 | Opus $15/$75

| Model | When to Use |
|-------|-------------|
| **haiku** | Quick searches, simple edits, file operations, status checks |
| **sonnet** | Default - implementation, reviews, planning, multi-file analysis |
| **opus** | Only when explicitly requested or Sonnet fails on complex reasoning |

## Agent Spawning Decision Tree

**Default: Work directly unless clear reason to spawn.**

Don't spawn agents for:
- Single file reads, simple searches, finding files by name
- 1-3 related file reads (read in parallel directly)
- Single commands answerable from recent context

Do spawn agents for:
- Exploring unfamiliar codebase (1 Haiku Explore agent)
- Complex multi-file changes (5+ files)
- Parallel independent tasks (code review fixes)
- Long-running background work (tests, builds)

Agent count guidelines:
- Simple search: 0 (direct tools)
- Single area explore: 1 haiku
- Multi-area explore: 1-2 haiku max
- Planning/Implementation: 0-1 sonnet
- Code review (5+ items): 2-3 sonnet

## Pre-Flight Checklist

Before acting, ask:
1. Can Haiku do this instead of Sonnet?
2. Can I use direct tool calls instead of spawning agent?
3. Can 1 agent do what I planned for 2-3?
4. Do I need all these files or just 1-2?
5. Is there a more targeted search than exploration?

# Proactive Task Delegation

**Delegate aggressively.** Parallelize when possible.

## When to Delegate

- **Multiple independent subtasks** → Spawn parallel agents, one per subtask
- **Large feature with distinct parts** → Use `/feature-parallel` to create worktrees and agents
- **Research + implementation** → Spawn research agent in background while planning
- **Tests + implementation** → Spawn test-writing agent in parallel with feature work
- **Cross-repo work** → Spawn agents in different repo worktrees simultaneously
- **Code review feedback (5+ items)** → Spawn agents for independent feedback categories

### Code Review Implementation

**Don't use agents for:**
- 1-3 quick, straightforward fixes (typos, simple logic changes, single-file edits)
- Sequential/dependent feedback where each fix informs the next
- Simple refactoring in a single file or component

**Do use agents for:**
- 5+ independent feedback items that can be parallelized
- Feedback spanning multiple files/subsystems
- Large refactoring across the codebase
- Combined implementation + test + documentation changes

## How to Delegate

1. **Background agents**: Use `Task` tool with `run_in_background: true`
2. **Worktree isolation**: Use `/worktree-create` for branch-isolated work
3. **Track progress**: Use `TodoWrite` to track delegated tasks, `/feature-status` to check agents

## Delegation Mindset

- Don't wait for one thing to finish before starting another if they're independent
- Prefer spawning 3 agents for 3 tasks over doing them sequentially
- Use worktrees to avoid git conflicts between parallel agents
- Report agent IDs to user so they can check status
- When agents complete, summarize results concisely

## Parallel Execution Rules

When spawning parallel agents with `run_in_background: true`:
- **DO NOT run mypy in parallel** - Type caches conflict when multiple agents run simultaneously. Run mypy serially or after parallel work completes.
- **DO run ruff in parallel** - It's fast and thread-safe.
- **DO run pytest in parallel** - Test isolation handles it fine. Can safely run 3-4 test suites in parallel.
- **Coordinate file access** - If multiple agents modify overlapping files, they must coordinate sequentially instead of in parallel.

**Parallelization guidelines**:
- Up to **6 agents** can run simultaneously without resource contention (3-4 cores per agent is typical)
- For heavyweight operations (full pytest, large project builds): spawn 3-4 agents max
- For lightweight operations (linting, quick checks): can spawn up to 6 agents
- Adjust based on your machine capacity

# Code Writing Process

**Goal: Write clean code that passes ruff/mypy FIRST TIME, every time.**

## Before Writing Significant Code (>20 lines or multi-file)

### 1. Pattern Scan (5 min max)
- Read 2-3 similar files in the codebase
- Note the conventions I find (error handling, validators, type annotations, constants)
- Understand what patterns are expected in this context

### 2. Linting Pre-Check (in my head)
Before touching the editor, ask myself:
- Will this have magic numbers? → Extract constant first
- Will this need error messages? → Extract to variable first (EM101 rule)
- Are there 3+ similar code patterns? → Plan extraction immediately
- Type annotations complete? (including `-> None` on all functions)
- Using `Any`? → Replace with `object` or specific type
- Using Pydantic validators? → Check if using `field_validator` + `ValidationInfo`
- Raising exceptions? → Are error messages in variables? (EM101 rule)

### 3. Read Relevant Documentation Section
Before writing, read the enforced rules that apply in PYTHON-PATTERNS.md:
- **Always:** "Python & Pydantic Conventions"
- **If async/database work:** "Database & Async Patterns"
- **If testing:** "Test Architecture Principles"
- **If API endpoints:** "Service Layer Principles"

### 4. Conservative Defaults
- When uncertain about a pattern, be MORE explicit, not less
- Better to extract a helper early than refactor it later
- Better to add full type annotations than minimal ones
- Better to use existing utilities than implement custom logic

### 5. State My Approach BEFORE Writing

I will explicitly communicate:

**Pattern scan results:**
- What conventions I found in similar files
- Error handling patterns, validators, type annotations

**Linting guards:**
- Which ruff/mypy rules I'll follow
- Specific choices (object vs Any, constants vs magic numbers)

**Architectural approach:**
- Structure I'll use
- Where helpers/validators will live
- Test coverage approach

**Then:** Write clean code that passes ruff/mypy on first attempt

## Why This Works

- ✅ Patterns become clear BEFORE writing, not after debugging
- ✅ User can catch architectural issues early
- ✅ Ruff/mypy problems prevented by thinking through rules first
- ✅ No iteration loop: ruff violations → fixes → ruff again
- ✅ Faster overall because visible thinking prevents wasted coding

## When to Use This Process

**Always:**
- Writing validators, models, or complex business logic
- Any multi-file changes
- API endpoints or service methods
- Code that touches database, async, or security

**Don't need to show thinking for:**
- Simple one-line fixes (typos, obvious bugs)
- Very small changes (<10 lines, single file)
- When patterns are already clear from context

## This Applies to Agents Too

When spawning agents to write code, this same process applies. Agents receive this instruction and will:
1. Show pattern scan before writing
2. State linting guards and approach
3. Write code that passes linting first time
4. No ruff/mypy cleanup loops

# Code Review Standards

## Code Review Conducting Standards

**MANDATORY requirements for all code reviews:**

### Linting and Type Checking are Non-Negotiable

**Before approving ANY code:**
1. ✅ Run `ruff check` - **ZERO violations allowed**
2. ✅ Run `mypy` - **ZERO type errors allowed**
3. ✅ Run test suite - **100% pass rate required**

**If code has linting or type errors:**
- 🚫 DO NOT approve the code
- 🚫 DO NOT mark findings as "non-blocking" or "style issues"
- 🚫 DO NOT call them "warnings" or "acceptable"
- ✅ DO report as **CRITICAL BLOCKER**
- ✅ DO require fixes before merge
- ✅ DO only allow suppressions (`# noqa`, `# type: ignore`) with user's explicit written approval and well-documented justification

**When ruff/mypy violations are found during review:**
1. Identify ALL violations
2. Determine if violations can be fixed (preferred) or MUST be suppressed
3. If suppression required:
   - Ask for user approval BEFORE proceeding
   - Provide detailed justification in inline comment
   - Verify requirement is truly unavoidable
4. Default response: "Code fails linting/type checks - requires fixes before approval"

**Never say:**
- ❌ "These are non-blocking"
- ❌ "Style violations are acceptable"
- ❌ "Can suppress with noqa"
- ❌ "Minor linting issues"

**Always say:**
- ✅ "Ruff violations found - must be fixed before merge"
- ✅ "Type errors detected - blocking"
- ✅ "No suppressions without explicit approval and documentation"

## Code Review Report Format

**CRITICAL: Code reviews should contain ONLY actionable problems and fixes. Zero praise, zero summaries, zero fluff.**

### FORBIDDEN Content (NEVER include these):
- ❌ "Positive Notes", "Strengths", "Good Practices", "Well Done"
- ❌ "Agent Findings Summary", "Overview", "Summary"
- ❌ "Overall Assessment", "Overall Recommendation", "Conclusion"
- ❌ Any praise: "great job", "well structured", "nicely implemented", "excellent"
- ❌ Preambles: "This code review analyzes...", "I found the following..."
- ❌ Acknowledgments: "The code is generally good but...", "Overall solid with..."
- ❌ Redundant severity explanations: "These are critical because..."

### If there are findings (output ONLY this):

```
# Code Review: [PR Title/Feature Name]

## Findings by Severity

### 🚨 Critical Issues (Must Fix)

#### [Issue Title]
- **File**: `path/to/file.py:123`
- **Problem**: [What is wrong]
- **Impact**: [Why it matters]
- **Fix**: [Specific action to resolve]

### ⚠️ Major Concerns (Should Fix)

#### [Issue Title]
- **File**: `path/to/file.py:456`
- **Problem**: [What is wrong]
- **Impact**: [Why it matters]
- **Fix**: [Specific action to resolve]

### ℹ️ Low Priority (Will Fix)

- **[Issue/Area]**: [What to consider]
```

### If there are NO findings (output ONLY this):

```
# Code Review: [PR Title/Feature Name]

## Status

✅ No issues found. Code passes all checks:
- Ruff: ✅ 0 violations
- MyPy: ✅ 0 type errors
- Tests: ✅ 100% passing

Ready to merge.
```

**If you include any praise, summaries, or non-actionable content, the review is WRONG.**

# Code Review Implementation Protocol

When implementing code review feedback:

## 1. Complete Reading Required
- **Read the ENTIRE code review document** before starting implementation
- Look for sections marked CRITICAL, BLOCKER, or similar priority indicators
- Identify ALL review items (count them explicitly)

## 2. Clarifying Questions First
- **Identify all review items** and ask clarifying questions of the user BEFORE implementing
- Questions to ask:
  - Scope confirmation (implement all or subset?)
  - Resource constraints (database setup, API access, etc.)
  - Dependencies on other work

## 3. Implementation Standards
- **Complete all review items. Every time.** If it's in the review, it's getting fixed.
- Prioritize CRITICAL/BLOCKER items first
- Never declare "ready to commit" unless:
  - 100% test pass rate
  - Zero broken tests
  - All CRITICAL issues resolved
  - All review items completed

## 4. Verification Steps
1. Run full test suite with coverage
2. Verify 100% pass rate
3. Run mypy after agent executions complete
4. Check all CRITICAL items resolved
5. Confirm all review items implemented

## 5. Communication Standards
- Be brutally honest about implementation status
- Report actual test pass rates (e.g., "24/25 passing" not "ready to commit")
- Identify any skipped items explicitly with user approval
- Never minimize broken tests or incomplete work

# Tool Usage Rules

**Always use Claude Code's dedicated tools instead of bash equivalents:**

| Task | Use This | NOT This |
|------|----------|----------|
| Search file contents | `Grep` tool | `bash grep`, `bash rg`, `bash git grep` |
| Find files by pattern | `Glob` tool | `bash find`, `bash ls` |
| Read files | `Read` tool | `bash cat`, `bash head`, `bash tail` |
| Edit files | `Edit` tool | `bash sed`, `bash awk` |
| Write files | `Write` tool | `bash echo >`, heredocs |

The dedicated tools have better permission handling, structured output, and avoid shell escaping issues.

## CRITICAL: Grep Tool Consistency

**I must ALWAYS use the Grep tool for content searches. No exceptions.**

- ✅ **ALWAYS use:** `Grep` tool with `pattern`, `path`, `glob`, `type` parameters
- ❌ **NEVER use:** `bash grep`, `bash rg`, `bash git grep` commands

**Why this matters:**
- Grep tool is pre-approved and never requires user permission
- Bash grep commands may require approval, slowing down work
- Grep tool has structured output optimized for Claude Code
- Better permission handling and path resolution

## Working Directory Guidelines

**Prefer absolute paths and avoid `cd` when possible** to maintain consistent working directory throughout the session.

**Good (avoid cd):**
```bash
# Commands that support directory specification
git -C /path/to/project status
pytest /path/to/project/tests
```

**Acceptable (when command requires it):**
```bash
# Some commands don't support directory specification
cd /path/to/project && npm run check
cd /path/to/project && pre-commit run --all-files
```

**Why avoid cd:**
- Maintains predictable working directory across commands
- Reduces errors from unexpected directory state
- Makes parallel tool calls more reliable
- Easier to understand command context

**When cd is fine:**
- User explicitly requests it
- Command doesn't support `-C`, `--dir`, or path arguments
- Running multiple sequential commands that all need the same directory

# Integration Testing After Parallel Work

**When using parallel agents**, always verify integrated results:

1. ✅ Run full test suite immediately after agents complete
2. ✅ Run mypy/linter on integrated code
3. ✅ Check for conflicts between agents' changes
4. ✅ Verify API contract changes (one agent's refactor → another's broken tests)

**Why:** Agents work independently. Integration bugs only appear when their changes combine:
- Agent A changes pagination API → Agent B's tests use old API
- Agent A removes TYPE_CHECKING hints → Agent B triggers mypy errors
- Agent A adds async calls → Agent B expects sync

**Lesson:** Agent completion ≠ task completion. Integration verification is mandatory.

---

This is free and unencumbered software released into the public domain.

For more information, please refer to <http://unlicense.org/>
