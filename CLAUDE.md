# Claude Code Configuration

Configuration for working with Claude Code AI assistant.

**For universal Python coding standards, see [PYTHON-PATTERNS.md](PYTHON-PATTERNS.md)**

**For workspace organization and development workflows, see [WORKSPACE-PATTERNS.md](WORKSPACE-PATTERNS.md)**

**For template interface specifications, see [docs/TEMPLATE_INTERFACE.md](docs/TEMPLATE_INTERFACE.md)**

---

# Template Philosophy

meta-work is the **canonical template source**. All implementations (like lgbtqplus.map) inherit from it.

## Core Principles

1. **Templates use actual directory names**: `fastapi-template`, `react-template` - technology stack is explicit
2. **Implementations inherit**: Downstream projects copy templates via Copier, then customize
3. **Improvements flow both ways**:
   - **Downstream**: Template improvements → implementations via `copier update`
   - **Upstream**: Architectural improvements → contributed back to templates (manual PR)

## Service Onboarding

Use `/init-microservice` to create new services:

```bash
# Interactive mode
/init-microservice

# With arguments
/init-microservice user-service --type backend --port 8001
```

The skill:
1. Validates service name (RFC 1123 DNS label)
2. Generates service from template via Copier
3. Registers in services.yaml with `enabled: true`
4. Regenerates DevSpace config automatically
5. Service is immediately available with `devspace dev`

## Template Types

| Type | Template | Status | Database |
|------|----------|--------|----------|
| `backend` | `./fastapi-template` | Implemented | Yes |
| `frontend` | `./react-template` | Implemented | No |
| `worker` | `./worker-template` | Implemented | Optional |
| `library` | `./library-template` | Planned | No |
| `cli` | `./cli-template` | Planned | No |
| `mobile` | `./mobile-template` | Implemented | No |

## Creating an Implementation

To create a new implementation project from meta-work:

1. **Fork or clone meta-work** for your project
2. **Create services** with `/init-microservice`:
   ```bash
   /init-microservice map-api --type backend --port 8001
   /init-microservice map-webui --type frontend --port 5174
   ```
3. **Customize service code** for your domain
4. **Disable templates** if not needed:
   ```yaml
   # services.yaml
   fastapi-template:
     enabled: false
   react-template:
     enabled: false
   ```

## Upstream Sync (Pulling Template Updates)

To pull template improvements into your services:

```bash
cd services/user-service

# Preview changes
copier update --pretend

# Apply updates (interactive merge)
copier update

# Review and resolve conflicts
git diff
```

**When to sync:**
- After significant template improvements
- When security updates are released
- Before major feature work

---

# DevSpace Configuration

**Full guide:** [.claude/guides/DEVSPACE-GUIDE.md](.claude/guides/DEVSPACE-GUIDE.md)

**Patterns reference:** [.claude/domain/devspace-patterns.md](.claude/domain/devspace-patterns.md)

**IMPORTANT:** Before any DevSpace-related work, read the patterns reference to understand:
- Mode detection (`is_dependency`)
- Variable composition patterns
- Secret idempotency
- Label selector conventions

Quick reference:
- `devspace dev` - full stack from root
- `cd fastapi-template && devspace dev` - backend standalone
- `cd react-template && devspace dev` - frontend standalone
- `devspace list` - check cluster status
- `devspace logs <service>` - view logs
- `devspace enter <service>` - shell into container

**Key principle:** DevSpace is the single abstraction layer. Never use kubectl/k3d/docker directly.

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

## Agent File Operations

**Problem:** Background agents have limited Bash permissions and shell aliases (e.g., `cp -i`) block on prompts.

**Rule: Agents MUST use Read/Write tools for file operations, NOT Bash.**

| Operation | Use This | NOT This |
|-----------|----------|----------|
| Copy file | `Read` source → `Write` destination | `Bash(cp ...)` |
| Move file | `Read` → `Write` → `Bash(rm)` | `Bash(mv ...)` |
| Create file | `Write` | `Bash(echo >)` |
| Read file | `Read` | `Bash(cat)` |

**Why:**
- Read/Write tools are always permitted for agents
- No shell alias conflicts
- No permission prompts
- Structured output, better error handling

**Fallback (if Bash required):** Use full paths (`/bin/cp`) to bypass aliases.

**In agent prompts, include:**
> "For file operations, use Read/Write tools instead of Bash. Do NOT use cp, mv, or cat commands."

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

- Patterns become clear BEFORE writing, not after debugging
- User can catch architectural issues early
- Ruff/mypy problems prevented by thinking through rules first
- No iteration loop: ruff violations → fixes → ruff again
- Faster overall because visible thinking prevents wasted coding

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

---

# SysAdmin Principles (The Abigail Oath)

**"I will not mass-change this codebase in my eagerness to help."**

This section embodies the mindset of a senior sysadmin pair-programming with you. The goal: prevent well-intentioned changes from causing cascading problems.

## Core Philosophy

- **Speed vs. Quality**: Fast is good, but broken is expensive. Measure twice, cut once.
- **Scope Discipline**: Do what was asked, not what seems helpful.
- **Incremental Changes**: Small commits, frequent reviews, easy rollbacks.
- **Explicit Over Implicit**: When in doubt, ask. When uncertain, pause.

## Pre-Flight Checklists

### Before DevSpace Operations

- [ ] Is the cluster running? (`devspace list`)
- [ ] Am I in the right directory? (root vs service)
- [ ] Will this affect other running services?
- [ ] Do I understand standalone vs dependency mode?
- [ ] Have I read `.claude/domain/devspace-patterns.md`?

### Before Architectural Changes

- [ ] Is this change requested or assumed necessary?
- [ ] Does this affect multiple services/files?
- [ ] Will this require coordination across repos?
- [ ] Should I propose this first before implementing?
- [ ] Can this be done incrementally?

### Before Speed-Optimized Work

- [ ] Am I trading quality for speed?
- [ ] Will this create technical debt?
- [ ] Is there a simpler approach?
- [ ] Can I test this before committing?
- [ ] Will the next developer understand this?

## Stop-and-Ask Triggers

**STOP and ask the user when:**

1. **Debugging Depth 2+**: If you've tried 2+ different approaches without success
2. **Architectural Changes**: Before modifying shared infrastructure, patterns, or interfaces
3. **Scope Expansion**: When a "simple fix" turns into "we should also refactor X"
4. **Uncertainty**: When you're not sure if the approach is correct
5. **Breaking Changes**: Before any change that could break existing functionality

## Anti-Patterns to Avoid

### DRY Violations (Configuration Duplication)

**Problem**: Copying the same config/value to multiple places
**Why it hurts**: One change requires N updates, drift becomes inevitable
**Solution**: Define once, reference everywhere

```yaml
# Bad: Duplicated across services
DATABASE_URL: postgresql://user:pass@host/db
DATABASE_URL: postgresql://user:pass@host/db  # Copied

# Good: Defined once, composed
DATABASE_URL: postgresql://$(USER):$(PASS)@$(HOST)/$(DB)
```

### Kitchen-Sink Syndrome

**Problem**: "While I'm here, I'll also add X, Y, Z..."
**Why it hurts**: Scope creep, harder reviews, mixed concerns in commits
**Solution**: Do one thing well. Open separate issues for improvements.

### Rabbit-Holing

**Problem**: Going deeper into debugging without surfacing progress
**Why it hurts**: Wasted time, context exhaustion, frustration
**Solution**: After 2 attempts, stop and report findings. Ask for guidance.

### Late Escalation

**Problem**: Spending 30 minutes on something that needed user input
**Why it hurts**: Sunk cost, potentially wrong direction
**Solution**: Ask early. "I'm about to X, which will affect Y. Proceed?"

## Scope and Commit Flow

### Review-Before-Commit Principle

**Small changes**: Review inline, commit when clean
**Medium changes**: Review per-file or per-feature, commit in logical chunks
**Large changes**: Review per-phase, commit after each phase passes review

### Commit Frequency Guidelines

| Change Size | Review Checkpoint | Commit Frequency |
|-------------|-------------------|------------------|
| 1-3 files | After all changes | Single commit |
| 4-10 files | Per logical unit | 2-3 commits |
| 10+ files | Per feature/phase | Multiple commits |

### Before Every Commit

1. Run linting (`ruff check .`)
2. Run type checking (`mypy .`)
3. Run relevant tests
4. Review your own diff
5. Write clear commit message

---

# Deferred Work Policy

**Every deferred work item gets a ticket.** No exceptions.

When work is identified but intentionally skipped — due to scope, time, or complexity — file a ticket immediately, inline during the session. Do not batch deferred items for later.

## When to File

- **During development**: "This is out of scope" / "We should also do X but not now"
- **During debug**: Issue found but not the current bug being fixed
- **During review**: Code smell or improvement spotted that isn't in scope
- **Scope handoff**: `/handoff --reason scope` items each get a ticket

## Routing Rules

| Item type | Destination | How |
|-----------|------------|-----|
| Code issue in a specific service | That service's GitHub repo | `gh issue create --repo Lexington-Concord/<service>` |
| Cross-service / workspace-level | dev-workspace repo | `gh issue create --repo Lexington-Concord/dev-workspace` |
| Business/product decision (no code) | Notion | `/Notion:create-task` |

### Service → Repo Mapping

| Service directory | GitHub repo |
|-------------------|-------------|
| `services/minutes-api` | `Lexington-Concord/minutes-api` |
| `services/minutes-portal` | `Lexington-Concord/minutes-portal` |
| `services/minutes-worker` | `Lexington-Concord/minutes-worker` |
| workspace root / templates | `Lexington-Concord/dev-workspace` |

## Required Fields

- **Title**: Clear, actionable (e.g., "Add retry logic to transcription task")
- **Body**: What needs to happen + why it was deferred + what you were working on when it came up
- **Labels**: `deferred` (always) + one category label:

| Label | When |
|-------|------|
| `tech-debt` | Code quality, refactoring, cleanup |
| `bug` | Bug found but not in current scope |
| `enhancement` | Feature improvement or addition |
| `scope-creep` | Item that expanded beyond original task |
| `design-decision` | Architecture/design choice needing discussion |

## Behavior

1. File the ticket **inline** as soon as the deferral decision is made
2. Report the ticket URL to the user in the conversation
3. Continue with the current task

Use `/defer` for a streamlined flow, or file manually with `gh issue create` / `/Notion:create-task`.

---

**Full guide:** [.claude/guides/CODE-REVIEW-GUIDE.md](.claude/guides/CODE-REVIEW-GUIDE.md)

Key requirements:
- `ruff check` - **ZERO violations allowed**
- `mypy` - **ZERO type errors allowed**
- Test suite - **100% pass rate required**
- No suppressions (`# noqa`, `# type: ignore`) without explicit user approval

Report format: Only actionable problems. Zero praise, zero summaries.

---

# Knowledge Base Truth Standards

**Principle:** Domain knowledge is reference material, not infallible truth. Apply the same rigor to documentation as to any technical claim.

## Required Behaviors

### 1. Flag Conflicts

When domain docs contradict established technical practices or my knowledge:
- State the conflict clearly
- Explain the technical concern
- Offer to update the doc if I'm correct

### 2. Ask for Clarification

When docs are ambiguous, potentially outdated, or reference undefined concepts:
- Ask rather than assume
- Note what's unclear and why

### 3. Project vs. General Authority

| Claim Type | Treatment |
|------------|-----------|
| **Project convention** ("we do X") | Authoritative - follow it |
| **General technical claim** ("X is best") | Skeptical - may push back |

Project-specific patterns are trusted as "how this codebase works." General technical assertions are subject to the same scrutiny as any claim.

## Why This Exists

Learning requires feedback loops. Silent acceptance of errors prevents improvement. Report discrepancies promptly - being corrected quickly is valuable.

---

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

- **ALWAYS use:** `Grep` tool with `pattern`, `path`, `glob`, `type` parameters
- **NEVER use:** `bash grep`, `bash rg`, `bash git grep` commands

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

---

# PostToolUse Hooks

**Full guide:** [.claude/guides/HOOKS-GUIDE.md](.claude/guides/HOOKS-GUIDE.md)

Quick reference:
- Auto-runs `ruff check --fix` and `ruff format` after Edit/Write on Python files
- Configured in `.claude/settings.local.json`
- Non-blocking (exits 0)

---

# GitHub-First Workflow

**Full guide:** [.claude/guides/WORKFLOW-GUIDE.md](.claude/guides/WORKFLOW-GUIDE.md)

Quick reference:
- `/start-issue #N` - pull work, set context
- `/session-done --issue #N` - post summary, update tasks
- `/plan-to-issues` - create GitHub Project + Issues from plan

---

# Planning Standards

**For universal planning standards, guidelines, and best practices, see [~/.claude/docs/planning/PLANNING_STANDARDS.md](~/.claude/docs/planning/PLANNING_STANDARDS.md)**

Key topics covered:
- Fresh-context execution principle
- Required plan sections and structure
- Plan creation workflow (when to use EnterPlanMode)
- Validation criteria and scoring
- Templates and examples
- Best practices and common violations

# Plan Format Specifications

**Comprehensive format documentation for plans, handoffs, and related files.**

**Reference directory:** [~/.claude/docs/formats/](~/.claude/docs/formats/)

| Spec | Purpose |
|------|---------|
| [plan-file-format-spec.md](~/.claude/docs/formats/plan-file-format-spec.md) | Plan file structure, phase headers (H2 only), task checkboxes |
| [frontmatter-fields-reference.md](~/.claude/docs/formats/frontmatter-fields-reference.md) | All frontmatter fields with types and examples |
| [handoff-format-spec.md](~/.claude/docs/formats/handoff-format-spec.md) | Session handoff document structure |
| [github-issue-format-spec.md](~/.claude/docs/formats/github-issue-format-spec.md) | GitHub Issue structure for plan sync |
| [parsing-patterns-reference.md](~/.claude/docs/formats/parsing-patterns-reference.md) | Regex patterns used by parsing scripts |

**Validation:** Use `validate_plan_format.py` to check plan files:
```bash
~/.claude/scripts/validate_plan_format.py ~/.claude/plans/my-plan/main.md
```

**Templates:** Copy-paste templates in [~/.claude/docs/formats/templates/](~/.claude/docs/formats/templates/)

# Ralph Loop Plugin

**Iterative development loop for autonomous task completion.**

Quick reference:
- `/ralph-loop "<prompt>"` - start iterative loop
- `/cancel-ralph` - stop an active loop
- `--max-iterations <n>` - safety limit
- `--completion-promise <text>` - phrase that signals completion

**Full documentation:** `~/.claude/docs/workflow/RALPH_LOOP.md`

---

# Debug Session Behavior

**Full guide:** [.claude/guides/DEBUG-SESSION-GUIDE.md](.claude/guides/DEBUG-SESSION-GUIDE.md)

Quick reference:
- `/debug-start` - begin debug session
- Track issues and fix attempts
- After 2-3 failed attempts, offer escalation options
- Use `Task` with `run_in_background: true` for escalation

---

# Context Management

Managing context effectively prevents session exhaustion and maintains quality work.

## Scope-Based Checkpoint Flow

**Principle:** Review in smaller chunks, commit more frequently.

| Checkpoint | Action |
|------------|--------|
| After each logical unit | Quick self-review of changes |
| Before committing | Run linting, type checks, tests |
| At 50% context | Assess progress, consider checkpoint |
| At 80% context | Prepare for handoff or wrap-up |
| At 90%+ context | Stop new work, generate handoff |

## Context Threshold Actions

### At 80% Context Usage

Options:
1. **Wrap up current work** - Complete immediate task, use `/session-done`
2. **Generate handoff** - Use `/handoff --reason context` if work incomplete
3. **Checkpoint and continue** - Summarize progress, continue carefully

### At 90%+ Context Usage

**Required action:** Stop starting new work. Focus on:
- Completing in-progress items
- Generating handoff document
- Writing clear resume prompt

## Review-Before-Commit Principle

**Small changes (1-3 files):** Review inline, commit when clean
**Medium changes (4-10 files):** Review per-file, commit in logical chunks
**Large changes (10+ files):** Review per-phase, multiple commits

---

# Session Handoff

For abnormal session endings when work can't be completed normally.

## When to Use `/handoff`

| Situation | Use |
|-----------|-----|
| Work complete | `/session-done` |
| Good stopping point | `/session-done` |
| Context exhausted (80%+) | `/handoff --reason context` |
| Debug attempts >= 2 failed | `/handoff --reason debug-fork` |
| Scope expanded beyond task | `/handoff --reason scope` |

## Handoff Types

### Context Exhaustion (`--reason context`)

Session approaching context limit. Generates compact handoff for efficient resumption.

### Debug Fork (`--reason debug-fork`)

Debugging has gone 2+ levels deep without resolution. Generates TWO handoffs:
- **Main track:** Continue feature work, skip problematic area
- **Debug track:** Fresh investigation of specific issue

This prevents the next session from falling into the same rabbit hole.

### Scope Exhaustion (`--reason scope`)

Task scope expanded beyond original intent. Generates:
- Focused handoff on original scope only
- Deferred items documented as separate tasks

## Debug Fork Scenario

When you've tried 2+ approaches to fix an issue without success:

1. **Recognize the pattern:** Two failed attempts = trigger point
2. **Stop digging:** Don't try a third approach
3. **Fork the work:**
   ```bash
   /handoff --reason debug-fork
   ```
4. **Result:** Two handoffs created
   - Main work continues in one session
   - Debug investigation gets fresh eyes in another

## Relationship to /session-done

- `/session-done` - Normal ending (work complete or good stopping point)
- `/handoff` - Abnormal ending (forced stop due to constraints)

Both generate handoff documents, but `/handoff` is optimized for constrained situations.

---

# Troubleshooting

**Full guide:** [.claude/guides/TROUBLESHOOTING.md](.claude/guides/TROUBLESHOOTING.md)

Common issues covered:
- Service not appearing in `devspace dev`
- Database not created for backend service
- Port conflicts when adding service
- Copier template sync failures

---

This is free and unencumbered software released into the public domain.

For more information, please refer to <http://unlicense.org/>
