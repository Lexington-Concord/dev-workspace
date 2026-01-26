# Agent Delegation Guidelines

When and how to delegate work to specialized agents.

## Core Principle

**Default: Work directly. Delegate only when it adds value.**

## When NOT to Delegate

Don't spawn agents for:
- **Single file reads** - Use Read tool directly
- **Simple searches** - Use Grep/Glob directly
- **1-3 related file reads** - Read them in parallel yourself
- **Single commands** - Execute directly with Bash
- **Questions answerable from recent context** - You already have the info

## When TO Delegate

Spawn agents for:
- **Complex exploration** - Unfamiliar codebase, multiple search patterns
- **Parallel independent tasks** - Can work simultaneously
- **Specialized reviews** - Architecture, performance, security analysis
- **Long-running background work** - Tests, builds while you do other things
- **Multi-step research** - Requires multiple rounds of searching/reading

## Agent Count Guidelines

### Simple Tasks (0 agents)
- Finding specific file
- Reading known files
- Running single command
- Answering from context

**Do directly with tools**

### Exploration (1 haiku agent)
- Exploring unfamiliar codebase
- Finding files by concept (not name)
- Understanding architecture
- Locating specific functionality

**Spawn 1 haiku Explore agent**

### Implementation (0-1 sonnet agent)
- Simple feature: 0 agents (implement directly)
- Complex feature: 1 sonnet agent for planning
- Multi-part feature: 1 sonnet planner + optional parallel workers

### Code Review (0-4 agents)
- **Quick review (<5 files)**: 0 agents (review directly)
- **Standard review (5-20 files)**: 0-2 agents (selective delegation)
- **Thorough review (20+ files)**: 3-4 agents (code, arch, perf, tests)

## Model Selection

### Use Haiku for:
- File/content searches
- Quick exploration
- Simple queries
- Fast operations

### Use Sonnet for:
- Code reviews
- Implementation
- Complex analysis
- Planning

### Use Opus:
- Rarely (only if Sonnet fails or user requests)

## Parallel vs Sequential

### Parallel (run_in_background=True):
```python
# ✅ Independent reviews
Task(subagent_type="code-reviewer", run_in_background=True, ...)
Task(subagent_type="performance-reviewer", run_in_background=True, ...)
Task(subagent_type="test-reviewer", run_in_background=True, ...)
```

**When:**
- Tasks are independent
- No shared file modifications
- Can execute simultaneously

**Max parallel:** 6 agents

### Sequential:
```python
# ✅ Dependent tasks
explore_result = Task(subagent_type="Explore", ...)  # Find files first
# Use explore_result to inform next step
implement_result = Task(subagent_type="general-purpose", ...)  # Then implement
```

**When:**
- Task B depends on Task A's output
- Sequential logic required
- Resource constraints

## Delegation Decision Tree

```
Task arrives
    ├─ Can I do it directly with tools? → Do it directly
    ├─ Single area exploration needed? → 1 haiku Explore agent
    ├─ Complex multi-file changes? → 1 sonnet Plan agent
    ├─ Parallel independent subtasks? → N background agents (max 6)
    └─ Comprehensive review needed? → 3-4 parallel review agents
```

## Examples

### ❌ Over-Delegation

```python
# Bad: Spawning agent for simple file read
Task(subagent_type="general-purpose", prompt="Read config.py")

# Good: Direct tool use
Read(file_path="/path/to/config.py")
```

### ❌ Under-Delegation

```python
# Bad: Trying to explore complex codebase directly
Glob(pattern="**/models/**")
Grep(pattern="class User")
Read(file_path="...")  # Repeat 20 times manually

# Good: Delegate exploration
Task(
    subagent_type="Explore",
    model="haiku",
    prompt="Find all user-related models in the codebase"
)
```

### ✅ Appropriate Delegation

```python
# ✅ Parallel code review for large PR
Task(subagent_type="code-reviewer", run_in_background=True, prompt="Review code quality")
Task(subagent_type="architecture-reviewer", run_in_background=True, prompt="Review architecture")
Task(subagent_type="performance-reviewer", run_in_background=True, prompt="Review performance")
Task(subagent_type="test-reviewer", run_in_background=True, prompt="Review tests")

# Wait for all, then consolidate findings
```

## Cost Optimization

### Pre-Delegation Checklist

Before spawning an agent, ask:
1. Can I use direct tool calls? (Read, Grep, Glob)
2. Can Haiku handle this vs Sonnet?
3. Can 1 agent do what I planned for 2?
4. Do I need all files or just specific ones?
5. Is there a more targeted approach?

### Token Usage

- **Direct tools**: Minimal tokens
- **Haiku agent**: ~10k-50k tokens
- **Sonnet agent**: ~50k-200k tokens
- **Opus agent**: Avoid unless necessary

### Parallel Execution Rules

**Do run in parallel:**
- Ruff checks (fast, thread-safe)
- Pytest (test isolation handles it)
- Independent code reviews

**Don't run in parallel:**
- MyPy (type caches conflict)
- File modifications to same files
- Dependent tasks

**Max simultaneous agents:** 6 (resource limits)

## Integration After Parallel Work

When using parallel agents:

1. **Wait for ALL agents** to complete
2. **Run integration tests** immediately
3. **Run mypy** on integrated code
4. **Check for conflicts** between agent changes
5. **Verify API contracts** weren't broken

**Agent completion ≠ task completion. Integration verification is mandatory.**

---

**Golden Rule:** If you can do it faster/better directly, don't delegate. Delegate when it genuinely helps.
