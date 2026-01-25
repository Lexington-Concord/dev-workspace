# Model Selection Guidelines

Guidelines for choosing between Haiku, Sonnet, and Opus models for agents and tasks.

## Cost Reference

**Per 1M tokens:**
- Haiku: $0.25 (input) / $1.25 (output)
- Sonnet: $3 (input) / $15 (output)
- Opus: $15 (input) / $75 (output)

**Sonnet is 12x more expensive than Haiku, Opus is 5x more expensive than Sonnet.**

## Decision Tree

### Use Haiku When:

- **Simple searches** (finding files, grepping for patterns)
- **Quick file reads** (checking a specific file)
- **Status checks** (git status, file listing)
- **Straightforward edits** (simple find-and-replace)
- **Fast exploration** (initial codebase scanning)

**Examples:**
- "Find all Python files"
- "Read config.py"
- "Check git status"
- "List files in directory"

### Use Sonnet When:

- **Code review** (analyzing quality, architecture)
- **Implementation** (writing new features)
- **Complex refactoring** (multi-file changes)
- **Planning** (designing solutions)
- **Multi-file analysis** (understanding interactions)

**Examples:**
- "Review this PR"
- "Implement user authentication"
- "Refactor service layer"
- "Plan database migration"

### Use Opus When:

- **Very complex reasoning** (when Sonnet fails)
- **Explicitly requested** by user
- **Multi-system architecture** decisions
- **Critical security analysis**

**Examples:**
- "Design distributed system architecture"
- "Analyze complex security vulnerability"
- User says "use opus for this"

## Agent Model Selection

### Default: `inherit`

Most agents should use `model: inherit` in frontmatter, which inherits from parent.

### Explicit Haiku:

```yaml
---
name: file-finder
model: haiku
---
```

**Use for:**
- Simple search agents
- File operation agents
- Quick status agents

### Explicit Sonnet:

```yaml
---
name: code-reviewer
model: sonnet
---
```

**Use for:**
- Review agents
- Implementation agents
- Analysis agents

### Explicit Opus:

Rarely needed. Only use if:
- User explicitly requests
- Task repeatedly fails with Sonnet
- Extremely complex reasoning required

## Task Tool Model Parameter

```python
# Quick search - use Haiku
Task(
    subagent_type="general-purpose",
    model="haiku",
    prompt="Find all test files"
)

# Code review - use Sonnet (or inherit)
Task(
    subagent_type="code-reviewer",
    # model omitted = inherits from parent
    prompt="Review this PR"
)

# Very complex - use Opus
Task(
    subagent_type="general-purpose",
    model="opus",  # Only if necessary
    prompt="Design enterprise-scale microservices architecture"
)
```

## Cost Optimization Tips

1. **Prefer Haiku for exploration** before delegating to Sonnet
2. **Use direct tools** instead of agents when possible
3. **Spawn fewer agents** - can 1 agent do what you planned for 2?
4. **Limit agent scope** - specific prompts reduce token usage
5. **Inherit model** unless explicit need for different one

## Pre-Flight Checklist

Before spawning an agent, ask:
- Can I use direct tool calls instead? (Grep, Glob, Read)
- Can Haiku handle this? (searches, simple operations)
- Do I really need Sonnet? (complex reasoning, implementation)
- Should I spawn an agent at all? (maybe direct work is faster)

---

**Default Rule:** Use Haiku for speed/cost, Sonnet for quality/complexity, Opus rarely.
