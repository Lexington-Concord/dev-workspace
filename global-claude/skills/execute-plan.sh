#!/usr/bin/env bash
set -euo pipefail

# /execute-plan skill
# Execute plan phase by:
# 1. Resolving phase from sub-plans or main plan
# 2. Extracting parallelizable tasks
# 3. Updating frontmatter to mark phase in progress
# 4. Instructing Claude to spawn agents for tasks

SCRIPTS_DIR="$HOME/.claude/scripts"
PLANS_DIR="$HOME/.claude/plans"

# Parse arguments
PLAN_FILE=""
PHASE_NAME=""
DRY_RUN=false
FORCE=false
LIST_PHASES=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --plan)
            PLAN_FILE="$2"
            shift 2
            ;;
        --phase)
            PHASE_NAME="$2"
            shift 2
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --force)
            FORCE=true
            shift
            ;;
        --list)
            LIST_PHASES=true
            shift
            ;;
        *)
            # Assume first positional arg is phase name
            if [[ -z "$PHASE_NAME" ]]; then
                PHASE_NAME="$1"
            fi
            shift
            ;;
    esac
done

# Find active plan file if not specified
if [[ -z "$PLAN_FILE" ]]; then
    echo "Looking for active plan file..."

    # Method 1: Check for plan marker in todos
    TODOS_DIR="$HOME/.claude/todos"
    if [[ -d "$TODOS_DIR" ]]; then
        LATEST_TODO=$(ls -t "$TODOS_DIR"/*.json 2>/dev/null | head -1)
        if [[ -n "$LATEST_TODO" ]]; then
            PLAN_MARKER=$(jq -r '.todos[]? | select(.content | test("📍 Working on:|Active plan:|Plan:"; "i")) | .content' "$LATEST_TODO" 2>/dev/null | head -1 || echo "")

            if [[ -n "$PLAN_MARKER" ]]; then
                PLAN_NAME=$(echo "$PLAN_MARKER" | sed -E 's/.*📍 *Working on: *//i' | sed -E 's/.*Active plan: *//i' | sed -E 's/.*Plan: *//i' | xargs)

                if [[ -n "$PLAN_NAME" ]]; then
                    echo "✓ Found plan marker: $PLAN_NAME"

                    if [[ -f "$PLANS_DIR/$PLAN_NAME/main.md" ]]; then
                        PLAN_FILE="$PLANS_DIR/$PLAN_NAME/main.md"
                    elif [[ -f "$PLANS_DIR/$PLAN_NAME.md" ]]; then
                        PLAN_FILE="$PLANS_DIR/$PLAN_NAME.md"
                    else
                        PLAN_FILE=$(find "$PLANS_DIR" -path "*/$PLAN_NAME/main.md" -o -path "*/$PLAN_NAME.md" 2>/dev/null | head -1 || echo "")
                    fi
                fi
            fi
        fi
    fi

    # Method 2: Fall back to recently modified plan
    if [[ -z "$PLAN_FILE" ]]; then
        echo "⚠️  No plan marker found, falling back to recently modified plan..."
        PLAN_FILE=$(find "$PLANS_DIR" -name "main.md" -type f -mmin -120 -print0 | \
            xargs -0 ls -t 2>/dev/null | head -1 || echo "")
    fi

    if [[ -z "$PLAN_FILE" ]]; then
        echo "❌ No active plan file found"
        echo "   Add a todo marker like: 📍 Working on: plan-name"
        echo "   Or specify plan with: /execute-plan --plan path/to/plan.md"
        exit 1
    fi

    echo "✓ Using plan: $(basename "$(dirname "$PLAN_FILE")")/$(basename "$PLAN_FILE")"
fi

# Expand tilde in plan path
PLAN_FILE="${PLAN_FILE/#\~/$HOME}"

# Verify plan file exists
if [[ ! -f "$PLAN_FILE" ]]; then
    echo "❌ Plan file not found: $PLAN_FILE"
    exit 1
fi

echo ""

# Build Python script arguments
ARGS=("$PLAN_FILE")

if [[ -n "$PHASE_NAME" ]]; then
    ARGS+=("$PHASE_NAME")
fi

if [[ "$DRY_RUN" == "true" ]]; then
    ARGS+=("--dry-run")
fi

if [[ "$FORCE" == "true" ]]; then
    ARGS+=("--force")
fi

if [[ "$LIST_PHASES" == "true" ]]; then
    ARGS+=("--list")
fi

# Execute Python script
python3 "$SCRIPTS_DIR/execute_plan.py" "${ARGS[@]}"
EXIT_CODE=$?

if [[ $EXIT_CODE -ne 0 ]]; then
    echo ""
    echo "❌ Phase execution failed"
    exit 1
fi

# If successful and not dry-run/list, provide next steps
if [[ "$DRY_RUN" != "true" ]] && [[ "$LIST_PHASES" != "true" ]]; then
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "Phase Execution Workflow"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "The phase has been prepared for execution."
    echo "The execution plan (JSON above) contains agent_instructions."
    echo ""
    echo "📋 Claude should now follow these steps:"
    echo ""
    echo "Step 1: Spawn Background Agents"
    echo "  - Use Task tool with run_in_background=true"
    echo "  - Create one agent per task from agent_instructions"
    echo "  - Capture agent IDs for tracking"
    echo "  - Max 6 agents (as per execution plan)"
    echo ""
    echo "Step 2: Update Frontmatter with Agent IDs"
    echo "  - Add agent_ids to current_phase.agent_ids array"
    echo "  - Keep frontmatter in sync with spawned agents"
    echo ""
    echo "Step 3: Monitor Agent Progress"
    echo "  - Agents work autonomously in background"
    echo "  - Use TaskOutput or /tasks to check status"
    echo "  - Wait for all agents to complete"
    echo ""
    echo "Step 4: Run Integration Tests (CRITICAL)"
    echo "  - After ALL agents complete"
    echo "  - Run: pytest (100% pass required)"
    echo "  - Run: mypy (0 errors required)"
    echo "  - Run: ruff check (0 violations required)"
    echo "  - ⚠️  DO NOT run mypy in parallel with agents!"
    echo ""
    echo "Step 5: Update Phase Status"
    echo "  - If tests pass: status = 'completed'"
    echo "  - If tests fail: status = 'blocked'"
    echo "  - Add entry to execution_history"
    echo "  - Clear current_phase field"
    echo ""
    echo "Step 6: Generate Phase Handoff"
    echo "  - Summarize agent results"
    echo "  - Include test results"
    echo "  - Suggest next phase"
    echo "  - Save to .handoffs/ directory"
    echo ""
    echo "💡 Tips:"
    echo "  - Use /session-done to wrap up work"
    echo "  - Run /clear between phases to avoid context bloat"
    echo "  - Check CLAUDE.md for parallel execution constraints"
    echo ""
fi

exit 0
