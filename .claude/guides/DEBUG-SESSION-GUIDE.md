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
