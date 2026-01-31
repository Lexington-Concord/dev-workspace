# Claude Code Configuration

Configuration for working with Claude Code AI assistant.

**For universal Python coding standards, see [PYTHON-PATTERNS.md](PYTHON-PATTERNS.md)**

**For workspace organization and development workflows, see [WORKSPACE-PATTERNS.md](WORKSPACE-PATTERNS.md)**

**For template interface specifications, see [docs/TEMPLATE_INTERFACE.md](docs/TEMPLATE_INTERFACE.md)**

---

# Template Philosophy

meta-work is the **canonical template source**. All implementations (like lgbtqplus.map) inherit from it.

## Core Principles

1. **Templates are generic**: Use `backend-template`, `frontend-template` naming, not implementation-specific names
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
| `backend` | `./fastapi-template` | ✅ Implemented | Yes |
| `frontend` | `./react-template` | ✅ Implemented | No |
| `worker` | `./worker-template` | 📋 Planned | Optional |
| `library` | `./library-template` | 📋 Planned | No |
| `cli` | `./cli-template` | 📋 Planned | No |
| `mobile` | `./mobile-template` | 📋 Planned | No |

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
   backend-template:
     enabled: false
   frontend-template:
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

# DevSpace Configuration Architecture

## Dual-Mode Template Design

Templates use **dependencies approach** for flexible deployment:

**Root orchestration** (`/home/matthew/workspace/meta-work/devspace.yaml`):
- Creates `meta-workspace` cluster
- Deploys infrastructure (Postgres, Kratos, Oathkeeper, MCP servers)
- Deploys services from `services.yaml` registry via `scripts/deploy-services.sh`
- Manages image builds and k3d imports
- Configures dev mode (port forwarding, sync)

**Template dual-mode operation**:
- **Standalone mode** (`cd fastapi-template && devspace dev`):
  - Creates own cluster (`fastapi-template` or `react-template`)
  - Deploys own dependencies (e.g., Postgres for backend)
  - Full development environment
- **Dependency mode** (called from root via `scripts/deploy-services.sh`):
  - Skips cluster creation (uses parent's cluster)
  - Deploys app only (assumes infrastructure exists)
  - Minimal setup for integration

**Mode detection**: Conditional pipelines use `is_dependency` function:
```yaml
if is_dependency; then
  create_deployments app      # Dependency: app only
else
  bash scripts/k3d-up.sh      # Standalone: full setup
  create_deployments --all
fi
```

## When to Use Each Mode

| Mode | Command | Use Case |
|------|---------|----------|
| Root | `cd meta-work && devspace dev` | Full-stack development, integration testing |
| Backend standalone | `cd fastapi-template && devspace dev` | Backend-only development, API testing |
| Frontend standalone | `cd react-template && devspace dev` | Frontend-only development, UI testing |
| Service standalone | `cd services/<name> && devspace dev` | Single service development |
| Root deploy | `cd meta-work && devspace deploy` | Production-like deployment without dev mode |

## Image Building Strategy

- **Root builds images**: Backend and frontend images built at root level
- **k3d import**: After build, images imported into cluster via hooks
- **Templates reference**: Subdirectories use `${runtime.images.app.image}` (works in both modes)
- **Standalone builds**: Templates can build own images when run independently

## Common Commands

```bash
# Full stack (meta-workspace)
cd /home/matthew/workspace/meta-work
devspace dev                         # Full stack with logs
devspace build                       # Build images only
devspace deploy                      # Deploy without logs
devspace purge                       # Remove all deployments

# Service management
devspace run list-services           # List all registered services
devspace run add-service -- user-service backend --port 8001  # Add new service

# Backend standalone
cd /home/matthew/workspace/meta-work/fastapi-template
devspace dev                         # Backend + Postgres

# Frontend standalone
cd /home/matthew/workspace/meta-work/react-template
devspace dev                         # Frontend only

# Generated service standalone
cd /home/matthew/workspace/meta-work/services/user-service
devspace dev                         # Service + its own dependencies
```

## For Template Users

When you generate a service from fastapi-template or react-template using Copier:
- You get a standalone `devspace.yaml` in your service repo
- That config creates its own cluster and deployments
- Dual-mode logic allows both standalone and coordinated operation

**This meta-workspace pattern is for template development, not production services.**

## Multi-Service Architecture

**Services Registry**: `services.yaml` defines which services to orchestrate.

```yaml
# services.yaml structure
services:
  backend-template:
    path: ./fastapi-template
    type: backend
    hostname: api              # → api.${ROOT_DOMAIN}
    dev_port: 8000
    database: app
    enabled: true

  user-service:
    path: ./services/user-service
    type: backend
    hostname: user-service
    dev_port: 8001
    database: user_service
    enabled: true
```

**Adding a new service:**

Use the `/init-microservice` skill (recommended) or the script directly:

```bash
# Via Claude skill (recommended)
/init-microservice user-service --type backend --port 8001

# Or via script directly
./scripts/add-service.sh user-service backend --port 8001
```

Both methods:
1. Generate `services/user-service/` from template via Copier
2. Add entry to services.yaml
3. Regenerate DevSpace config (services-generated.yaml)
4. Make service available immediately

```bash
devspace dev  # Now includes user-service
```

**Disabling a service temporarily:**
```yaml
# In services.yaml
user-service:
  enabled: false  # Won't start with devspace dev from root
```

**Service directory structure:**
```
meta-work/
├── services.yaml              # Service registry
├── services/                  # Generated services
│   ├── user-service/
│   └── billing-service/
├── fastapi-template/          # Template (for development)
├── react-template/            # Template (for development)
└── scripts/
    ├── add-service.sh         # Generate + register service
    ├── list-services.sh       # Show registry
    └── deploy-services.sh     # Deploy all enabled services
```

## DevSpace Abstraction Rules

**Core Principle**: DevSpace is the single abstraction layer. All other tools (kubectl, k3d, docker) are implementation details.

### Forbidden Commands

**Never use these commands directly**:

| Forbidden Command | Why | Use Instead |
|-------------------|-----|-------------|
| `kubectl get pods` | Implementation detail | `devspace list` or `/devspace-status` |
| `kubectl logs <pod>` | Implementation detail | `devspace logs` or `/devspace-logs` |
| `kubectl exec -it <pod>` | Implementation detail | `devspace enter` or `/devspace-exec` |
| `kubectl port-forward` | Implementation detail | `devspace dev` (automatic port forwarding) |
| `kubectl apply -f` | Bypasses DevSpace | Add to `devspace.yaml` deployments |
| `k3d cluster create` | Conflicts with DevSpace | `devspace dev` (creates cluster automatically) |
| `k3d cluster delete` | Incomplete cleanup | `devspace run k3d-down` |
| `docker build` | Bypasses DevSpace | `devspace build` |
| `docker exec` | Implementation detail | `devspace enter` |
| `docker logs` | Implementation detail | `devspace logs` |

### Approved DevSpace Alternatives

| Task | DevSpace Command | Skill/Tool |
|------|------------------|------------|
| **Check cluster status** | `devspace list` | `/devspace-status` |
| **View logs** | `devspace logs <service>` | `/devspace-logs <service>` |
| **Shell into container** | `devspace enter <service>` | `/devspace-exec <service>` |
| **Restart service** | `devspace purge && devspace deploy` | `/devspace-restart <service>` |
| **Rebuild and redeploy** | `devspace build && devspace deploy` | `/devspace-redeploy <service>` |
| **Run tests** | `devspace run integration-tests` | N/A |
| **Clean up cluster** | `devspace run k3d-down` | N/A |
| **Full rebuild** | `devspace run k3d-down && devspace dev` | `/cluster-rebuild` |

### When Direct kubectl IS Allowed

Only in these 3 scenarios:

1. **Debugging DevSpace itself**: If DevSpace commands are broken or hanging
   - Start debug session: `/debug-start`
   - Use raw kubectl for diagnosis only
   - Document findings in debug session

2. **Emergency cluster recovery**: If cluster is in broken state
   - Get approval from user first
   - Document what raw commands are needed and why

3. **MCP server operations**: Database schema inspection via MCP
   - Allowed: `/db-schema` skill (uses kubectl internally)
   - Allowed: `/db-migrations` skill (uses kubectl internally)

### Why Abstraction Matters

**Cognitive Load Reduction**:
- Don't hold context of "what's k3d, kubectl, devspace, docker"
- Single entry point: DevSpace
- Consistent command patterns

**Configuration as Code**:
- All infrastructure in `devspace.yaml`
- Reproducible deployments
- No manual kubectl apply commands

**Mode Awareness**:
- DevSpace handles standalone vs dependency mode
- Prevents cluster conflicts
- Automatic image imports, port forwarding, file sync

### Anti-Patterns to Avoid

❌ **Anti-pattern**: `kubectl apply -f postgres.yaml`
✅ **Correct**: Add postgres to `devspace.yaml` deployments section

❌ **Anti-pattern**: `docker build -t myapp . && k3d image import myapp`
✅ **Correct**: Add to `devspace.yaml` images section, use `devspace build`

❌ **Anti-pattern**: `kubectl port-forward svc/backend 8000:8000`
✅ **Correct**: Add to `devspace.yaml` dev section, use `devspace dev`

❌ **Anti-pattern**: `kubectl exec -it backend-pod -- bash`
✅ **Correct**: `devspace enter backend`

### Examples

**Wrong approach**:
```bash
# Creates cluster conflicts
k3d cluster create my-cluster
kubectl apply -f deployments/
kubectl port-forward svc/api 8000:8000
```

**Right approach**:
```bash
# DevSpace handles everything
devspace dev
```

**Wrong approach**:
```bash
# Manual debugging
kubectl get pods
kubectl logs backend-7d8f9c-abc123
kubectl exec -it backend-7d8f9c-abc123 -- bash
```

**Right approach**:
```bash
# DevSpace abstractions
devspace list
devspace logs backend
devspace enter backend
```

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

# PostToolUse Hooks

**Auto-formatting and validation hooks run automatically after Edit/Write operations.**

## What Hooks Run

### auto-format.sh (PostToolUse)

**Triggers:** After `Edit` or `Write` tool usage on Python files

**Actions:**
1. Runs `uv run ruff check --fix` (auto-fixes safe violations)
2. Runs `uv run ruff format` (formats code to style guide)

**Behavior:**
- Reads JSON from stdin containing tool execution details
- Extracts `file_path` from `tool_input`
- Only processes Python files (`.py` extension)
- Exits 0 (non-blocking) - reports issues but continues working

**Benefits:**
- Immediate feedback on code quality
- Automatic fixes for common issues
- Consistent code formatting across all edits
- No manual formatting step required

## Hook Configuration

Hooks are configured in [.claude/settings.local.json](.claude/settings.local.json):

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/auto-format.sh",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

## Temporarily Disabling Hooks

If hooks cause issues during development:

1. **Disable in settings.local.json:**
   ```json
   {
     "hooks": {
       "PostToolUse": []
     }
   }
   ```

2. **Or modify hook script** to skip certain files/directories

## Hook Execution Flow

```
1. Claude uses Edit/Write tool on Python file
2. Tool completes successfully
3. Hook receives JSON with file_path
4. Runs ruff check --fix on file
5. Runs ruff format on file
6. Hook exits 0 (non-blocking)
7. Claude continues working
```

## Hook Output

Hooks report results to stderr (visible in Claude Code logs):

```
Running auto-format hook on app/services/user_service.py...
✓ ruff check --fix: 3 violations auto-fixed
✓ ruff format: formatted 1 file
```

## Adding Custom Hooks

See [.claude/hooks/README.md](.claude/hooks/README.md) for:
- Creating custom hooks
- Hook input schema
- Exit codes and error handling
- Best practices
- Troubleshooting

## Integration with Pre-Commit

PostToolUse hooks complement pre-commit hooks:

- **PostToolUse hooks:** Run during development (immediate feedback)
- **Pre-commit hooks:** Run before git commit (final validation)
- **Both use:** Same tools (ruff, mypy) for consistency

## Performance Considerations

- Hooks run synchronously after Edit/Write (blocking)
- Typical execution time: <2 seconds per file
- 30-second timeout prevents hanging
- Only runs on modified Python files (skips other file types)

If hooks become slow on large files, adjust timeout in settings.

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

# GitHub-First Development Workflow

**GitHub Issues are the source of truth for plans and progress tracking.**

## Workflow Overview

```
1. Plan mode → design approach (local file)
2. /plan-to-issues → create GitHub Project + Issues automatically
3. /start-issue #N → pull work, set context
4. Work on tasks
5. /session-done --issue #N → post summary, update tasks
```

## New Skills

| Skill | Purpose |
|-------|---------|
| `/plan-to-issues` | Create GitHub Project (auto) + Issues (one per phase) |
| `/plan-to-issues --project N` | Add issues to existing project N instead |
| `/start-issue #N` | Pull issue, parse tasks, set session context |
| `/start-issue #N --parallel` | Same, with parallel agent execution |
| `/start-phase plan-name N` | Find phase by name, call start-issue |

## Starting Work

```bash
# By issue number
/start-issue 52

# By plan and phase
/start-phase user-auth 2

# With parallel execution
/start-issue 52 --parallel
```

## Ending Sessions

```bash
# Post summary to GitHub Issue
/session-done --issue 52 --completed "Task 1,Task 2"
```

This posts a session summary comment, updates task checkboxes, and auto-closes if complete.

## Legacy: Plan Markers (Deprecated)

The old `📍 Working on: plan-name` marker system still works but is deprecated. Use `/start-issue` instead - GitHub Issue becomes your context automatically.

# Session Tracking

**Session tracking enables seamless work resumption across sessions.**

## Quick Reference

**Start session (preferred):**
```bash
/start-issue 52          # Pull context from GitHub Issue
```

**Start session (legacy):**
- Add plan marker: `📍 Working on: plan-name`

**End session:**
```bash
/session-done --issue 52  # Post to GitHub + generate handoff
/session-done             # Legacy: auto-detect from marker
```

**Resume session:**
- Run `/start-issue` with same issue number, OR
- Copy resumption prompt from `.handoffs/session-YYYY-MM-DD-HHMM.md`

## Documentation

**Full documentation:** `~/.claude/docs/planning/SESSION_TRACKING.md`

**Covers:**
- GitHub-first workflow (recommended)
- Legacy plan marker system
- Handoff document structure
- Integration with TodoWrite, parallel agents, plan mode
- Troubleshooting
- Best practices

# Plan Lifecycle Management

**Plans automatically update their status based on progress.**

## Automatic Status Transitions

| Trigger | Action |
|---------|--------|
| Progress reaches 100% | Plan marked `status: completed` |
| Phase todos all complete | `current_phase` advances to next phase |
| All sub-plans complete | Parent plan marked complete |
| Phase completes | Code review auto-triggered |

## How It Works

**Lifecycle checks run automatically:**
- On `/session-done` - after session metadata update
- On todo completion - via `post_todo_complete.sh` hook

**Completion detection:**
- Plans with sub-plans: All sub-plans must have `status: completed`
- Plans without sub-plans: All `- [ ]` checkboxes must be `- [x]` (100% progress)

## Manual Lifecycle Commands

```bash
# Check plan status
python ~/.claude/scripts/plan_lifecycle.py --check ~/.claude/plans/my-plan/main.md

# Update lifecycle (completion, phase transitions)
python ~/.claude/scripts/plan_lifecycle.py --update ~/.claude/plans/my-plan/main.md

# Scan all plans for stale status
python ~/.claude/scripts/plan_lifecycle.py --scan ~/.claude/plans/

# Dry-run to preview changes
python ~/.claude/scripts/plan_lifecycle.py --update --dry-run ~/.claude/plans/my-plan/main.md
```

## Phase Completion Workflow

When a phase completes (100% progress):
1. Review logged for completed phase (run `/review-quick`)
2. `current_phase` advances to next phase

## Documentation

**Full documentation:** [~/.claude/commands/plan-lifecycle.md](~/.claude/commands/plan-lifecycle.md)

# Plan Decomposition

**Auto-decompose plans into hierarchical sub-plans.**

## Quick Reference

```bash
/decompose-plan                    # Auto-detect from marker
/decompose-plan --dry-run          # Preview without creating files
/decompose-plan --force            # Overwrite existing sub-plans
```

## What It Does

1. Detects phases ("## Phase N:", "### Phase Na:", "#### Phase Na-i:")
2. Creates sub-plan files in category directories (implementation/, verification/, approaches/)
3. Updates frontmatter with hierarchy metadata

## Category Assignment

- **verification/** - test, testing, validation
- **approaches/** - approach, design, analysis, research
- **implementation/** - implement, build, create, develop (default)

## Documentation

**Full documentation:** [~/.claude/commands/decompose-plan.md](~/.claude/commands/decompose-plan.md)

**Covers:** Section detection, category heuristics, file naming, frontmatter structure, troubleshooting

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

## Quick Reference

| Command | Purpose |
|---------|---------|
| `/ralph-loop "<prompt>"` | Start iterative development loop |
| `/cancel-ralph` | Stop an active loop |
| `/ralph-loop:help` | Show detailed help |

## Usage

```bash
/ralph-loop "Fix all failing tests. Output <promise>TESTS PASSING</promise> when done." --completion-promise "TESTS PASSING" --max-iterations 20
```

**Key options:**
- `--max-iterations <n>` - Safety limit (always set this)
- `--completion-promise <text>` - Phrase that signals completion

## When to Use

**Ralph Loop:** Iterative refinement, single-focus deep work, tasks with clear success criteria

**Parallel Agents:** Multiple independent features, frontend + backend simultaneously

## Documentation

**Full documentation:** `~/.claude/docs/workflow/RALPH_LOOP.md`

**Covers:**
- How it works (iterative prompt feeding)
- Writing good prompts with completion criteria
- Ralph Loop vs Parallel Agents comparison
- `/feature-parallel` known limitations
- Combining both approaches
- Safety notes

# Debug Session Behavior

**Soft guidance for debugging sessions started with `/debug-start`.**

When `/debug-start` is active, follow these behavioral guidelines to help the user debug efficiently without blocking their workflow.

## Issue and Attempt Tracking

During a debug session:

1. **Track issues** - Add each issue to the session file as encountered
2. **Attempt tracking** - Note each fix attempt with what was tried and the result
3. **Maintain context** - Keep a running log of hypotheses tested and eliminated

## Soft Guidance Rules

**After 2-3 failed attempts OR extended time on a single issue:**

Suggest options without blocking. The prompt format:

> "This is taking a while. Options:
> 1. **Escalate** - Spawn background agent to investigate while we move on
> 2. **Defer** - Capture what we know and move on
> 3. **Keep trying** - I have another idea..."

**Key principles:**
- Suggest after 2-3 failed fix attempts
- Suggest if spinning on same issue without progress
- **Never force** the user to move on - just offer options
- Let user choose direction

## Escalation Prompt Format

When user chooses to escalate, spawn a background agent:

```
Task: Investigate [issue description]

Context:
- What we tried: [list attempts]
- What we observed: [symptoms, errors]
- Hypotheses eliminated: [list]

Goal: Find root cause or gather more diagnostic info

Report findings when complete.
```

Use `Task` tool with `run_in_background: true` for escalation.

## Background Agent Tracking

When agents are escalated:

1. **Record agent ID** - Note in session file which agents are investigating what
2. **Periodic check** - Mention when escalated agents have finished
3. **Integrate findings** - When agent completes, summarize its findings
4. **Update session** - Add agent findings to the debug session log

**Check-in format:**

> "Background agent investigating [issue] has completed. Findings: [summary]"

---

# Troubleshooting

## Service Onboarding Issues

### Service not appearing in `devspace dev`

**Problem**: Created a service but it doesn't start with `devspace dev`.

**Solution**:
1. Check services.yaml has `enabled: true`:
   ```bash
   yq '.services["<name>"].enabled' services.yaml
   ```
2. Regenerate DevSpace config:
   ```bash
   ./scripts/generate-service-config.sh
   ```
3. Verify services-generated.yaml includes service:
   ```bash
   grep "<name>" services-generated.yaml
   ```
4. Restart DevSpace:
   ```bash
   devspace purge && devspace dev
   ```

### Database not created for backend service

**Problem**: Backend service can't connect to database.

**Solution**:
1. Ensure postgres is running: `devspace list`
2. Create database:
   ```bash
   kubectl exec -it postgres -- createdb <database_name>
   ```
3. Run migrations:
   ```bash
   devspace run alembic-upgrade
   ```

### Port conflict when adding service

**Problem**: Port already in use by another service.

**Solution**:
1. Let script auto-assign (omit `--port`):
   ```bash
   ./scripts/add-service.sh user-service backend
   ```
2. Or check used ports:
   ```bash
   yq '.services[].dev_port' services.yaml
   ```

### Service validation fails

**Problem**: `validate-service.sh` reports errors.

**Solution**:
1. Read the error output carefully
2. Common fixes:
   - Missing Dockerfile: Check template generated correctly
   - Missing services.yaml entry: Re-run add-service.sh
   - Not in services-generated.yaml: Run generate-service-config.sh

### Copier fails during service generation

**Problem**: `copier copy` fails with template errors.

**Solution**:
1. Check Copier is installed: `copier --version`
2. Check yq is installed: `yq --version`
3. Ensure template directory exists
4. Try with explicit defaults:
   ```bash
   copier copy ./fastapi-template ./services/test-service --defaults
   ```

## Template Sync Issues

### Copier update fails

**Problem**: `copier update` has merge conflicts.

**Solution**:
1. Preview changes first: `copier update --pretend`
2. Apply with conflict markers: `copier update`
3. Resolve conflicts manually in your editor
4. Verify with: `git diff`

### Lost customizations after update

**Problem**: Template sync overwrote custom changes.

**Solution**:
1. Check git history: `git log --oneline -10`
2. Restore from previous commit: `git checkout HEAD~1 -- <file>`
3. Future: Mark files as "skip" in .copier-answers.yml

---

This is free and unencumbered software released into the public domain.

For more information, please refer to <http://unlicense.org/>
