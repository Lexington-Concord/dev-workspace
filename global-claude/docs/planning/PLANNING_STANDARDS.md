# Planning Standards: Fresh-Context Execution

## Core Principle

**Every plan must be executable by a fresh Claude session with zero conversation history.**

This means:
- Complete background context in plan file
- All file paths explicit and absolute
- Dependencies clearly stated
- No references to "as discussed above"
- Verification steps included
- Success criteria defined

## Required Plan Sections

### 1. Background Context
- Why this work is needed
- What problem it solves
- Current state analysis
- Prior work completed (with file paths)

### 2. Implementation Details
- Files to create/modify (absolute paths)
- Specific code changes required
- Configuration updates needed
- Dependencies to install

### 3. Verification Steps
- Commands to run for testing
- Expected output
- Success criteria
- Rollback procedure if needed

### 4. Integration Points
- How this work relates to other systems
- Files that depend on these changes
- Backward compatibility considerations

## Plan Checklist

Before marking a plan complete, verify:

- [ ] Can someone with zero context understand the goal?
- [ ] Are all file paths absolute (not relative)?
- [ ] Are dependencies explicitly listed?
- [ ] Can the plan be executed without asking questions?
- [ ] Is verification procedure included?
- [ ] Are success criteria measurable?

## Examples

### ❌ Bad: Context-Dependent Plan

```markdown
## Task
Fix the bug we discussed in the authentication flow.

## Approach
Update the validation logic as mentioned above.

## Files
- auth.py (the one in services)
```

### ✅ Good: Fresh-Context Plan

```markdown
## Background
The authentication flow in `~/.claude/scripts/auth.py` has a bug where
expired tokens are not properly validated, causing 500 errors on login.

**Current behavior:** Expired token → 500 error
**Expected behavior:** Expired token → 401 error with refresh prompt

**Related files:**
- `~/.claude/scripts/auth.py:42` - Token validation function
- `~/.claude/tests/test_auth.py:15` - Existing test coverage

## Task
Add expiration check before token validation.

## Implementation

**File:** `~/.claude/scripts/auth.py`

**Change in `validate_token()` function (line 42):**
```python
def validate_token(token: str) -> bool:
    # ADD THIS: Check expiration first
    if is_token_expired(token):
        raise TokenExpiredError("Token has expired")

    # Existing validation logic
    return jwt.decode(token, SECRET_KEY)
```

**New function to add:**
```python
def is_token_expired(token: str) -> bool:
    """Check if token is expired."""
    try:
        payload = jwt.decode(token, options={"verify_signature": False})
        exp = payload.get("exp")
        return exp and datetime.now() > datetime.fromtimestamp(exp)
    except Exception:
        return True
```

## Verification

```bash
# Run auth tests
pytest ~/.claude/tests/test_auth.py -v

# Expected: All tests pass including new expiration test
# Test coverage should be >90%

# Manual test
python3 -c "from auth import validate_token; validate_token('expired-token')"
# Expected: TokenExpiredError raised
```

## Success Criteria

- [ ] `validate_token()` raises `TokenExpiredError` for expired tokens
- [ ] All existing tests still pass
- [ ] New test added for expiration check
- [ ] Documentation updated in auth.py docstrings
```

## Validation Criteria

Plans are scored 0-100 based on these checks:

### Critical (20 points each)
- **Has Background Section:** Plan includes "Background", "Context", or "Problem" section
- **No Context References:** No phrases like "as discussed", "mentioned above", "as we talked about"
- **Has Verification:** Includes verification steps, commands, or testing procedures
- **Has Success Criteria:** Clear, measurable success criteria defined

### Important (10 points each)
- **Absolute Paths:** All file references use absolute paths (starting with `/` or `~`)
- **Dependencies Listed:** External dependencies, libraries, or tools explicitly mentioned
- **Integration Points:** Describes how this work relates to other systems
- **Error Handling:** Includes rollback procedure or error recovery steps

### Scoring

- **90-100:** Excellent - Ready for fresh-context execution
- **70-89:** Good - Minor improvements needed
- **50-69:** Acceptable - Missing some key sections
- **Below 50:** Poor - Not executable without context

## Enforcement

Tools that generate plans should validate against this standard:
- `/decompose-plan` - Ensure sub-plans have complete context
- `/execute-plan` - Validate plan has required sections before execution
- `/session-done` - Handoffs must include resumption context

**Validation script:** `~/.claude/scripts/validate_plan_standard.py`

## Common Violations

### 1. Context References
❌ "As discussed in the previous section"
❌ "The bug we talked about earlier"
❌ "Update the file mentioned above"

✅ "The authentication bug in `~/.claude/scripts/auth.py:42`"

### 2. Relative Paths
❌ "Update `auth.py` in the services folder"
❌ "Create `test.py` next to the main file"

✅ "Update `~/.claude/scripts/auth.py`"
✅ "Create `~/.claude/tests/test_auth.py`"

### 3. Missing Background
❌ Starting with "Implement feature X" without context

✅ Include:
- Why is this needed?
- What problem does it solve?
- What's the current state?

### 4. Vague Success Criteria
❌ "Make sure it works"
❌ "Test the feature"

✅ "All tests pass (100% pass rate)"
✅ "`validate_token()` raises `TokenExpiredError` for expired tokens"

## Plan Templates

### Basic Task Plan Template

```markdown
---
plan_id: task-name
plan_type: root
status: not_started
created: 'YYYY-MM-DDTHH:MM:SS+00:00'
---

# Plan: [Task Name]

## Background Context

**Problem:** [What problem are we solving?]

**Current state:** [What exists now?]

**Desired state:** [What should exist after this work?]

**Related files:**
- `[absolute/path/to/file.py:123]` - [Description]

## Implementation

**Files to create:**
- `[absolute/path]` - [Purpose]

**Files to modify:**
- `[absolute/path:line]` - [Change description]

**Code changes:**
[Specific changes with examples]

## Verification Steps

```bash
# Command to test
[specific command]

# Expected output
[what should happen]
```

## Success Criteria

- [ ] [Measurable criterion 1]
- [ ] [Measurable criterion 2]
- [ ] [Measurable criterion 3]

## Integration Points

- **Dependencies:** [List external dependencies]
- **Affected systems:** [What else depends on this?]
- **Backward compatibility:** [Any breaking changes?]
```

## Migration Guide

### For Existing Plans

1. **Add Background Section:**
   - Why is this work needed?
   - What problem does it solve?
   - What's the current state?

2. **Convert Relative Paths:**
   ```bash
   # Find relative path references
   grep -n 'auth\.py\|services/\|\.\./' plan.md

   # Convert to absolute
   # Before: auth.py
   # After: ~/.claude/scripts/auth.py
   ```

3. **Add Verification:**
   - What commands verify the work?
   - What's the expected output?
   - How to test end-to-end?

4. **Add Success Criteria:**
   - Make them measurable
   - Make them testable
   - Make them clear

5. **Remove Context References:**
   ```bash
   # Find problematic phrases
   grep -i 'as discussed\|mentioned above\|we talked\|earlier' plan.md

   # Replace with specific references
   # Before: "The bug mentioned above"
   # After: "The authentication bug in ~/.claude/scripts/auth.py:42"
   ```

6. **Run Validation:**
   ```bash
   ~/.claude/scripts/validate_plan_standard.py plan.md
   ```

## Best Practices

1. **Write for a stranger:** Assume the reader knows nothing about the conversation
2. **Be explicit:** Better to over-explain than assume knowledge
3. **Use absolute paths:** Always reference files with full paths
4. **Include examples:** Show what the code should look like
5. **Define success:** Make criteria testable and measurable
6. **Think verification:** How would someone verify this worked?
7. **Document dependencies:** List everything needed to execute
8. **Consider integration:** How does this affect other systems?

## FAQ

**Q: What if the plan is very simple?**
A: Even simple plans need background. A one-line change can have important context.

**Q: Can I reference other plan files?**
A: Yes, but use absolute paths and summarize key points. Don't assume they've read it.

**Q: What about multi-phase plans?**
A: Each phase should be independently executable with its own background context.

**Q: Do handoff documents need this too?**
A: Yes! Resumption prompts must include complete context for the next session.

**Q: What if I'm iterating on a plan?**
A: Update the background to reflect what's been completed. Keep it current.

## Plan Creation Workflow

### When to Use EnterPlanMode

EnterPlanMode is a powerful tool for initial planning and architectural design, but using it for implementing existing plan phases can create organizational problems (orphaned tracking, lost hierarchy).

**Use EnterPlanMode for:**
- ✅ **New planning work** - Creating a new plan from scratch
- ✅ **Initial project planning** - Designing approach for new feature/project
- ✅ **Architectural decisions** - Need to explore options before choosing approach

**Do NOT use EnterPlanMode for:**
- ❌ **Implementing existing plan phases** - Work directly from plan with TodoWrite
- ❌ **Continuing phase work** - Use session tracking and handoffs
- ❌ **Iterative refinement** - Use /ralph-loop or direct implementation

### Alternative Workflows

**For implementing existing plan phases:**
1. Add plan marker: `📍 Working on: plan-name`
2. Read the phase content from main.md or sub-plan
3. Work directly with TodoWrite for tracking
4. Use /session-done to generate handoff

**For multi-session phase work:**
1. Copy resumption prompt from previous handoff
2. Paste into new session
3. Continue work (plan context preserved)
4. Generate phase-complete handoff when done

**Why this matters:**
Using EnterPlanMode during phase implementation creates orphaned plans that break hierarchical tracking. The plan marker system (`📍 Working on:`) combined with TodoWrite and /session-done provides proper phase tracking without creating new plan files.

## Plan Lifecycle Management

Plans automatically update their status based on progress.

### Automatic Status Transitions

| Trigger | Action |
|---------|--------|
| Progress reaches 100% | Plan marked `status: completed` |
| Phase todos all complete | `current_phase` advances to next |
| All sub-plans complete | Parent plan marked complete |
| Status changes | Notion database auto-synced |

### Integration Points

Lifecycle management runs automatically via:

1. **`/session-done`** - Checks lifecycle after session metadata update
2. **`post_todo_complete.sh`** - Checks lifecycle after every TodoWrite

### How Completion is Detected

**Plans with sub-plans:**
- All sub-plans must have `status: completed`
- Individual todo progress is not counted

**Plans without sub-plans:**
- All `- [ ]` checkboxes must be `- [x]`
- 100% progress triggers completion

### Phase Transitions

Phase completion triggers:
1. Review request logged (run `/review-quick`)
2. `current_phase` updated to next phase
3. Notion status synced

### Manual Lifecycle Check

```bash
# Check status
python ~/.claude/scripts/plan_lifecycle.py --check ~/.claude/plans/my-plan/main.md

# Update lifecycle
python ~/.claude/scripts/plan_lifecycle.py --update ~/.claude/plans/my-plan/main.md

# Scan for stale plans
python ~/.claude/scripts/plan_lifecycle.py --scan ~/.claude/plans/
```

**Full documentation:** [Plan Lifecycle](~/.claude/commands/plan-lifecycle.md)

## Related Documentation

- [Session Tracking](global-claude/docs/planning/SESSION_TRACKING.md) - How to track work across sessions
- [Plan Decomposition](~/.claude/commands/decompose-plan.md) - How to break plans into phases
- [Execute Plan](~/.claude/commands/execute-plan.md) - How to execute plan phases
- [Plan Lifecycle](~/.claude/commands/plan-lifecycle.md) - Automatic status management
- [CLAUDE.md](CLAUDE.md) - Overall workflow and standards
