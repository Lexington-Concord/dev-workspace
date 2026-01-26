# Ralph Loop Plugin

**Iterative development loop for autonomous task completion.**

Ralph Loop implements the "Ralph Wiggum technique" - an iterative methodology where the same prompt is fed to Claude repeatedly until a task is complete. Each iteration, Claude sees its previous work in files and git history, enabling systematic refinement.

## Installation

The plugin is installed via:
```
/plugin install ralph-loop@claude-plugin-directory
```

Configuration in `.claude/settings.json`:
```json
{
  "enabledPlugins": {
    "ralph-loop@claude-plugins-official": true
  }
}
```

## Commands

| Command | Purpose |
|---------|---------|
| `/ralph-loop "<prompt>"` | Start iterative development loop |
| `/cancel-ralph` | Stop an active loop |
| `/ralph-loop:help` | Show detailed help |

## How It Works

```
1. You run /ralph-loop with your task and completion promise
2. Claude works on the task, modifying files
3. Claude tries to exit
4. Stop hook intercepts, feeds same prompt back
5. Claude sees previous work in files/git
6. Repeats until completion promise detected or max iterations
```

The "loop" comes from files persisting between iterations - Claude builds on its own previous work.

## Usage

```bash
# Basic usage with completion promise
/ralph-loop "Fix all failing tests. Output <promise>TESTS PASSING</promise> when done." --completion-promise "TESTS PASSING" --max-iterations 20

# Refactoring task
/ralph-loop "Refactor auth module to use dependency injection. Output <promise>REFACTOR COMPLETE</promise> when all tests pass." --completion-promise "REFACTOR COMPLETE" --max-iterations 15
```

**Options:**
- `--max-iterations <n>` - Safety limit (always set this)
- `--completion-promise <text>` - Phrase that signals completion

## Writing Good Ralph Prompts

### Include Clear Completion Criteria

❌ Bad:
```
Fix the authentication bugs.
```

✅ Good:
```
Fix authentication bugs in auth.py.

Completion criteria:
- All auth tests passing
- No ruff violations
- No mypy errors
- Output: <promise>AUTH FIXED</promise>
```

### Use Incremental Goals

```
Implement user dashboard:

Phase 1: Create dashboard component skeleton
Phase 2: Add data fetching hooks
Phase 3: Implement chart visualizations
Phase 4: Add tests (>80% coverage)

Output <promise>DASHBOARD COMPLETE</promise> when all phases done.
```

### Build in Self-Correction

```
Implement feature X using TDD:

1. Write failing tests first
2. Implement minimal code to pass
3. Run tests - if any fail, debug and fix
4. Refactor if needed
5. Repeat until all green
6. Output: <promise>FEATURE COMPLETE</promise>
```

## Ralph Loop vs Parallel Agents

| Aspect | Ralph Loop | Parallel Agents (`/feature-parallel`) |
|--------|------------|---------------------------------------|
| **Execution** | Single session, iterative | Multiple sessions, simultaneous |
| **Best for** | Tasks needing refinement | Independent subtasks |
| **Self-correction** | Built-in (sees previous work) | Requires integration testing |
| **Resource usage** | One agent at a time | Multiple agents (up to 6) |
| **State** | `.claude/.ralph-loop.local.md` | Separate worktrees |

**Use Ralph Loop for:**
- Iterative refinement ("fix until tests pass")
- Tasks with clear success criteria
- Single-focus deep work
- Greenfield implementations

**Use Parallel Agents for:**
- Multiple independent features
- Frontend + backend simultaneously
- Large features with distinct parts

## `/feature-parallel` Known Limitations

**File conflicts**: If multiple agents modify the same file, merge conflicts will occur during integration. Assign distinct files to each agent when possible.

**Commit behavior**: Agents may not commit if uncertain. Verify and complete commits after agent completion.

**Integration testing mandatory**: Run full test suite after merging parallel work - agents work independently and can't detect cross-agent conflicts.

**Bash scripts with Jinja2 syntax**: Scripts handling `{{ project_slug }}` require special handling:
- Process files BEFORE renaming directories to avoid curly braces in paths
- Use hex codes in sed patterns: `\x7B\x7B project_slug \x7D\x7D`
- `((count++))` returns exit code 1 when count is 0 with `set -e` - use `((count++)) || true`

**GitHub Actions files**: Exclude from Copier/Jinja2 processing - `${{ github.xxx }}` syntax conflicts with template variables.

## Combining Ralph Loop with Parallel Development

You can use both approaches together:

```bash
# Terminal 1: Ralph loop for iterative bug fixing
/ralph-loop "Fix all type errors in API layer. Output <promise>TYPES CLEAN</promise> when mypy passes." --max-iterations 15

# Terminal 2: Parallel feature work
/feature-parallel "Add user notifications with email and in-app alerts"
```

Or use Ralph Loop after parallel work completes:

```bash
# After /feature-parallel completes and /feature-merge integrates:
/ralph-loop "Fix any integration issues from merged features. Output <promise>INTEGRATION COMPLETE</promise> when all tests pass." --max-iterations 10
```

## When NOT to Use Ralph Loop

- **Unclear requirements** - You'll waste iterations on wrong approaches
- **Tasks requiring human judgment** - Loop can't make design decisions
- **One-shot operations** - No benefit from iteration
- **Production debugging** - Use targeted debugging instead

## Safety Notes

- **Always set `--max-iterations`** - Prevents infinite loops on impossible tasks
- **Use `/cancel-ralph`** to stop early if needed
- **Loop state stored in `.claude/.ralph-loop.local.md`** - Delete to manually reset

## Learn More

- Original technique: https://ghuntley.com/ralph/
- Community orchestrator: https://github.com/mikeyobrien/ralph-orchestrator
