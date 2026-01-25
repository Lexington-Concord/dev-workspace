# Planning System Lessons Learned

This document captures critical lessons learned from building and using the planning system (session tracking, plan decomposition, plan execution). These lessons inform future improvements and help avoid repeating mistakes.

## Lesson 1: Plan Mode Creates New Plans

**Date Learned:** 2026-01-19
**Context:** Phase 3 of session-tracking-implementation
**Severity:** 🔴 Critical - Causes work tracking issues

### Problem

EnterPlanMode always creates new plan files and doesn't continue existing plans.

### What Happened

- Phase 3 work was initiated using EnterPlanMode
- Instead of continuing in session-tracking-implementation/main.md
- Created orphaned plan (twinkly-yawning-leaf.md)
- Broke hierarchical tracking in parent plan
- Required manual integration work to fix (synthetic-hatching-petal Phase 1)

### Why This Matters

- Loses context of parent plan structure
- Breaks execution_history tracking
- Creates duplicate/conflicting plans
- Requires manual reconciliation later
- Wastes time on organizational overhead

### Solution

**Don't use plan mode for implementing existing plan phases.**

When working on a phase from an existing plan:
1. ✅ Read the phase content directly
2. ✅ Create todos based on phase tasks
3. ✅ Implement directly without entering plan mode
4. ❌ Don't use EnterPlanMode for phase implementation

### When to Use Plan Mode

- ✅ Creating new root plans from scratch
- ✅ Initial design/exploration for new features
- ✅ When no existing plan structure exists
- ❌ NOT for implementing phases of existing plans
- ❌ NOT for continuing decomposed sub-plans

### Future Fix

**Plan:** synthetic-hatching-petal/main.md Phase 3 - Auto-detection of active plans

**Proposed enhancement:**
- EnterPlanMode detects if there's an active plan marker (📍 Working on: plan-name)
- Prompts user: "Continue in existing plan or create new?"
- If continuing, loads existing plan context instead of creating new file
- Prevents orphaned plan creation

### Related Issues

- Phase tracking broken (fixed in synthetic-hatching-petal Phase 1)
- execution_history missing (fixed in synthetic-hatching-petal Phase 1)
- Handoff generation for wrong plan

---

## Lesson 2: Decompose-Plan H3 Limitation

**Date Learned:** 2026-01-19
**Context:** Attempting to decompose Phase 3 sub-phases
**Severity:** 🟡 Medium - Limits decomposition flexibility

### Problem

`/decompose-plan` only detects H2 headers (`## Phase N:`), not H3 headers (`### Phase Na:`).

### What Happened

- twinkly-yawning-leaf.md had Phase 3 broken down as:
  - `### Phase 3a: Core Execution Engine`
  - `### Phase 3b: Integration Testing`
  - `### Phase 3c: Handoff Generation`
  - `### Phase 3d: Documentation`
- Running `/decompose-plan` on this file failed to detect sub-phases
- Had to manually structure phases or restructure to H2 headers

### Why This Matters

- Can't decompose multi-level hierarchies automatically
- Forces flat phase structure (limits organization)
- Prevents "phases within phases" pattern
- Reduces flexibility in plan design

### Impact

**Current limitation:**
```
✅ Supported:
## Phase 1: Setup
## Phase 2: Implementation
## Phase 3: Testing

❌ Not supported:
## Phase 2: Implementation
### Phase 2a: Backend
### Phase 2b: Frontend
### Phase 2c: Integration
```

### Workaround

**Option 1:** Use H2 for all decomposition levels
```
## Phase 2: Implementation
## Phase 2a: Backend
## Phase 2b: Frontend
```

**Option 2:** Manually create sub-plan files for H3 sections

**Option 3:** Wait for multi-level support (Phase 2 of synthetic-hatching-petal)

### Future Fix

**Plan:** synthetic-hatching-petal/main.md Phase 2 - Multi-level decomposition support

**Proposed enhancement:**
- Detect both H2 and H3 headers
- Create nested directory structure:
  ```
  implementation/
    phase-2-implementation/
      main.md (Phase 2 root)
      phase-2a-backend.md
      phase-2b-frontend.md
  ```
- Support recursive decomposition to arbitrary depth
- Update frontmatter with nested sub_plans arrays

### Related Issues

- Forced flat phase structure
- Manual sub-plan creation required
- Less flexible organization

---

## Lesson 3: Implementation ≠ Validation

**Date Learned:** 2026-01-19
**Context:** Phase 3 completion status
**Severity:** 🔴 Critical - Causes false completion claims

### Problem

Code complete doesn't mean workflow tested. Implementation ≠ Validation.

### What Happened

Phase 3 of session-tracking-implementation:
- ✅ All scripts written (execute_plan.py, generate_phase_handoff.py, etc.)
- ✅ Documentation created
- ✅ Files structured correctly
- ❌ **NOT tested end-to-end**
- ❌ Agent spawning not validated
- ❌ Integration testing not run
- ❌ Error handling not verified

Initial impulse: Mark phase as "complete"
Correct status: "Implementation complete, validation pending"

### Why This Matters

- False confidence in untested code
- Hidden bugs discovered much later
- Integration issues not caught early
- Wastes time on "complete" features that don't work

### Real-World Example

From Phase 3:
- execute_plan.py: 687 lines written
- generate_phase_handoff.py: 359 lines written
- execute-plan.sh: 193 lines written
- Documentation: 370 lines written

**Total: 1,609 lines of code**

But NONE of it had been executed in a real scenario!

What was missing:
- Create test plan with 3 phases
- Run `/decompose-plan` on test plan
- Execute each phase with `/execute-plan`
- Verify agents spawn and complete work
- Check integration tests run
- Validate frontmatter updates
- Test error scenarios

### Solution

**Always distinguish implementation from validation:**

1. **Implementation complete** means:
   - Code written and saved
   - Files created in correct locations
   - Documentation drafted
   - Syntax/import errors resolved

2. **Validation complete** means:
   - End-to-end execution tested
   - All workflows verified
   - Integration tests pass
   - Error handling validated
   - Real-world scenarios tested

### Status Marking Standards

**Use these precise status descriptions:**

✅ **"Implementation complete, validation pending"**
- Code exists but not tested
- Scripts written but not executed
- Workflows documented but not verified

✅ **"Validation complete"**
- End-to-end testing done
- All scenarios verified
- Integration tests passing
- Error handling tested

❌ **Never say:**
- "Feature complete" when only code written
- "Done" without testing
- "Ready to use" without validation

### Validation Checklist

Before marking ANY feature as "complete", verify:

- [ ] End-to-end workflow tested
- [ ] Integration tests pass (pytest, mypy, ruff)
- [ ] Error scenarios tested
- [ ] Documentation matches actual behavior
- [ ] Real-world use case validated
- [ ] All command flags/options work
- [ ] Handoffs generated correctly
- [ ] Notion sync works (if applicable)

### Future Enforcement

**Add to CLAUDE.md standards:**
- Require validation section in all phase handoffs
- Distinguish "Implementation Status" from "Validation Status" in frontmatter
- Block phase completion without validation evidence

### Related Issues

- Phase 3 marked "complete" without testing
- Unknown bugs lurking in execute_plan.py
- Integration issues not discovered
- False progress reporting

---

## Lesson 4: Plans Must Be Self-Contained

**Date Learned:** 2026-01-19
**Context:** Orphaned plan created in different session
**Severity:** 🟡 Medium - Reduces plan reusability

### Problem

Plans that reference "conversation context" can't be executed in fresh sessions.

### What Happened

- twinkly-yawning-leaf.md contained references like:
  - "As discussed earlier in the conversation..."
  - "Based on the requirements you mentioned..."
  - "Following the approach we agreed on..."
- When trying to execute the plan in a new session (without conversation history):
  - Missing context about why certain decisions were made
  - Unclear what "the approach" refers to
  - Can't understand assumptions or constraints
  - Plan incomplete without conversation context

### Why This Matters

- Plans can't be executed in fresh sessions
- Can't hand off work to another person/agent
- Requires reading prior conversation transcripts
- Reduces plan portability and reusability
- Breaks the "session handoff" workflow

### What Makes a Plan Self-Contained

**Include in every plan:**

1. **Complete Background Context**
   - Why this plan exists
   - What problem it solves
   - How it fits into larger system
   - Any relevant history

2. **Design Decisions Made**
   - Architectural choices and rationale
   - Alternatives considered and rejected
   - Trade-offs accepted
   - Constraints imposed

3. **Assumptions and Constraints**
   - Technical limitations
   - Resource constraints
   - External dependencies
   - Timeline considerations

4. **Links to Related Documents**
   - Parent plans
   - Related features
   - Reference documentation
   - Prior art

### Example: Bad vs. Good

**❌ Bad (not self-contained):**
```markdown
## Phase 3: Plan Execution

As we discussed, implement the execution feature using the approach
we agreed on. Make sure to handle the edge cases we identified.
```

**✅ Good (self-contained):**
```markdown
## Phase 3: Plan Execution

**Goal:** Implement `/execute-plan` command for controlled phase execution

**Background:**
- Phases 1-2 complete (session tracking, decomposition)
- Need way to execute decomposed phases sequentially
- Must avoid "parallel parallels" (laptop overload)

**Approach Decision:**
- Execute ONE phase at a time (default)
- Use Task tool for background agent spawning
- Manual handoff between phases (copy → /clear → paste)
- Alternative considered: Parallel phases (rejected - too complex)

**Constraints:**
- Laptop-friendly (max 6 agents)
- No mypy in parallel (cache conflicts)
- Integration testing required after phase completion

**Related Plans:**
- Parent: ~/.claude/plans/session-tracking-implementation/main.md
- Phase 1: .handoffs/phase-1-complete.md
- Phase 2: .handoffs/phase-2-complete.md
```

### Self-Containment Checklist

Before considering a plan complete, verify:

- [ ] Background context included (why this exists)
- [ ] Design decisions documented with rationale
- [ ] Assumptions explicitly stated
- [ ] Constraints clearly listed
- [ ] Links to related documents provided
- [ ] No references to "the conversation" or "as discussed"
- [ ] Someone with no prior context could execute this plan
- [ ] All abbreviations/jargon explained

### Solution

**Add to planning standards:**

1. **Plan Review Checklist** - Verify self-containment before approval
2. **Template Enhancement** - Include self-containment sections in plan templates
3. **Automated Checks** - Scan for phrases like "as discussed", "we agreed", etc.

### Enforcement in CLAUDE.md

Add to plan mode standards:
```markdown
## Plan Self-Containment Requirement

All plans MUST be executable in a fresh session with zero conversation history.

Required sections:
- Background: Why this plan exists
- Design Decisions: Choices made and rationale
- Assumptions: What we're taking for granted
- Constraints: Limitations to work within
- Related Documents: Links to parent plans, related features

Forbidden phrases:
- "As discussed earlier..."
- "Based on what we talked about..."
- "The approach we agreed on..."
- Any reference to conversation context
```

### Future Fix

**Plan:** Add to synthetic-hatching-petal planning standards enforcement

**Automated checks:**
- Scan plan content for conversation references
- Require Background/Decisions/Assumptions sections
- Validate all links resolve
- Check for unexplained acronyms/jargon

### Related Issues

- Orphaned plan incomplete without conversation
- Phase 3 implementation needed context reconstruction
- Handoff prompts had to recreate missing context
- Reduced plan reusability

---

## Summary: Critical Takeaways

### Don't Do This

1. ❌ Use plan mode to implement existing plan phases
2. ❌ Rely on H3 headers for decomposition (use H2 only)
3. ❌ Mark features "complete" without end-to-end testing
4. ❌ Reference conversation context in plans

### Always Do This

1. ✅ Implement phases directly (read phase, create todos, execute)
2. ✅ Use H2 headers for all decomposition levels
3. ✅ Distinguish "implementation complete" from "validation complete"
4. ✅ Make plans self-contained (background, decisions, assumptions, links)

### Future Improvements

| Issue | Fix Plan | Status |
|-------|----------|--------|
| Plan mode creates orphans | synthetic-hatching-petal Phase 3 | Planned |
| H3 decomposition unsupported | synthetic-hatching-petal Phase 2 | Planned |
| Implementation ≠ validation | Add validation checklist to standards | To-do |
| Plans not self-contained | Add self-containment requirements to standards | To-do |

### Integration with Existing Standards

These lessons should be integrated into:
- **CLAUDE.md** - Planning standards section
- **Plan templates** - Add required sections
- **Code review standards** - Validation requirements
- **Handoff templates** - Self-containment checklist

---

**Last Updated:** 2026-01-19
**Next Review:** After Phase 2 of synthetic-hatching-petal completes
