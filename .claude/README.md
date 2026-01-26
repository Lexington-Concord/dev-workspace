# Workspace-Specific Claude Configuration

This directory contains Claude Code configuration specific to **this workspace only**. For global planning and session tools, see [global-claude/](../global-claude/README.md).

## Separation of Concerns

| Directory | Purpose | Scope |
|-----------|---------|-------|
| `.claude/` (this) | Workspace agents, domain context, local commands | This workspace |
| `global-claude/` | Planning, sessions, workflow tools | All workspaces |

**Use `.claude/` for:**
- Review agents customized for this project's tech stack
- Domain-specific context (database schema, architecture)
- Workspace commands (devspace, alembic, microservice init)

**Use `global-claude/` for:**
- Session tracking (`/session-done`, `/start-issue`)
- Plan management (`/plan-to-issues`, lifecycle)
- Global hooks and settings

## What's Included

### Agents (`agents/`)
Specialized review agents for code quality, architecture, performance, testing, and deployment:

- **code-reviewer.md** - Code quality, SOLID principles, DRY violations, naming, complexity
- **architecture-reviewer.md** - Separation of concerns, coupling, cohesion, design patterns
- **performance-reviewer.md** - N+1 queries, inefficient algorithms, caching opportunities
- **test-reviewer.md** - Test quality, coverage, AAA pattern, mocking strategy
- **api-contract-validator.md** - API contract validation and synchronization
- **deployment-reviewer.md** - Deployment configs, Kubernetes manifests, CI/CD pipelines

### Commands (`commands/`)
Workflow automation commands for development:

**Review Commands:**
- **review-quick.md** - Quick inline review (<5 files, <200 lines)
- **review-standard.md** - Standard review (5-20 files) with selective agent delegation
- **review-thorough.md** - Comprehensive cross-repo review

**Worktree Commands:**
- **worktree-create.md** - Create worktree for parallel development
- **worktree-list.md** - List worktrees for current repo
- **worktree-task.md** - Run task in specific worktree
- **worktree-remove.md** - Remove a worktree
- **worktree-status.md** - Check status of all worktrees

**Feature Commands:**
- **feature-parallel.md** - Execute feature plan with parallel agents
- **feature-merge.md** - Merge completed parallel work
- **feature-status.md** - Check status of parallel feature work

### Shared Documentation (`shared/`)
Reusable patterns and guidelines:

- **testing-philosophy.md** - Comprehensive testing best practices (Python/TypeScript)
- **bash-commands.md** - Common bash command patterns for code analysis
- **edge-cases.md** - Edge case patterns to test
- **output-formats.md** - Standard review output formats
- **review-tone-guide.md** - Tone and style for code reviews
- **model-selection.md** - Guidelines for choosing Haiku/Sonnet/Opus
- **review-implementation.md** - How to implement review feedback
- **type-safety.md** - Type safety patterns and suppressions
- **module-organization.md** - Module size and organization guidelines
- **python-conventions.md** - Python/Pydantic coding conventions
- **typescript-conventions.md** - TypeScript/React coding conventions
- **agent-delegation.md** - When and how to delegate to agents

## How to Use

### Option 1: Copy to Your Project

```bash
# Copy entire .claude directory to your project
cp -r .claude /path/to/your/project/.claude

# Or copy specific agents/commands you need
cp .claude/agents/code-reviewer.md /path/to/your/project/.claude/agents/
cp .claude/commands/review-quick.md /path/to/your/project/.claude/commands/
```

### Option 2: Reference from Central Location

Keep templates in one place and symlink to projects:

```bash
# In your project
ln -s /path/to/.claude /path/to/your/project/.claude
```

### Option 3: Pick and Choose

Select only the agents and commands relevant to your tech stack:

- **Python projects**: Use code-reviewer, test-reviewer, python-conventions
- **TypeScript projects**: Use code-reviewer, test-reviewer, typescript-conventions
- **Microservices**: Use architecture-reviewer, performance-reviewer, api-contract-validator
- **Kubernetes**: Use deployment-reviewer

## Customization

These templates are designed to be generic. Customize for your project by:

1. **Update paths**: Replace `/path/to/project` with your actual project paths
2. **Adjust tech stack**: Modify examples for your specific frameworks/libraries
3. **Add domain knowledge**: Include business-specific patterns and rules
4. **Configure agents**: Adjust agent `tools` and `model` in frontmatter as needed

## Agent Frontmatter Format

Each agent has YAML frontmatter:

```yaml
---
name: agent-name
description: What this agent does and when to use it
tools: Read, Grep, Glob, Bash  # Tools the agent can use
model: inherit  # or sonnet, haiku, opus
---
```

## Cost Optimization

**Model selection matters:**
- **haiku** - Use for simple searches, quick checks ($0.25/$1.25 per 1M tokens)
- **sonnet** - Default for reviews, implementation ($3/$15 per 1M tokens)
- **opus** - Only for very complex reasoning ($15/$75 per 1M tokens)

**Agent delegation:**
- 1-3 files: Direct review (no agents)
- 5-20 files: 1-2 sonnet agents
- 20+ files: 3-4 sonnet agents max

See `shared/model-selection.md` for detailed guidance.

## Philosophy

These templates enforce:
- **Zero tolerance for linter violations** - No `# noqa` or `# type: ignore` without justification
- **Fix root causes** - No shortcuts, no suppressions
- **Test everything** - Unit, integration, E2E coverage
- **Prefer built-ins** - Stdlib over custom implementations
- **Keep it simple** - KISS over premature abstraction
- **Be proactive** - Delegate to agents for parallel work

## Related

- [global-claude/README.md](../global-claude/README.md) - Global planning and session tools
- [CLAUDE.md](../CLAUDE.md) - Main project instructions
- [global-claude/MIGRATION.md](../global-claude/MIGRATION.md) - Migration documentation

## License

This is free and unencumbered software released into the public domain.

For more information, please refer to <http://unlicense.org/>
