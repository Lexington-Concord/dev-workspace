#!/usr/bin/env bash
set -euo pipefail

# /session-done skill
# Wrap up work session by:
# 1. Updating plan frontmatter with session metadata
# 2. Generating session handoff document
# 3. Optionally syncing to GitHub Issues (if github_sync: true in frontmatter)

SCRIPTS_DIR="$HOME/.claude/scripts"
PLANS_DIR="$HOME/.claude/plans"
TEMPLATES_DIR="$HOME/.claude/templates"

# Function to show manual fallback instructions
show_manual_fallback() {
    local plan_file="$1"
    local plan_dir=$(dirname "$plan_file")
    local timestamp=$(date +%Y-%m-%d-%H%M)

    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "Manual Fallback Instructions"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "Automated session wrap-up failed. Follow these steps to complete manually:"
    echo ""
    echo "1. Update plan frontmatter:"
    echo "   - Add/update 'last_session' section in: $plan_file"
    echo "   - Set date: $(date -u +%Y-%m-%dT%H:%M:%S%z)"
    echo "   - Set handoff_path: .handoffs/session-$timestamp.md"
    echo ""
    echo "2. Create handoff document:"
    echo "   - Location: $plan_dir/.handoffs/session-$timestamp.md"
    echo "   - Use template: $TEMPLATES_DIR/session-handoff-template.md"
    echo "   - Copy template: cp $TEMPLATES_DIR/session-handoff-template.md $plan_dir/.handoffs/session-$timestamp.md"
    echo ""
    echo "3. Edit handoff document with session details:"
    echo "   - What was accomplished"
    echo "   - Current progress percentage"
    echo "   - Next actions"
    echo "   - Resumption prompt for next session"
    echo ""
    echo "Template available at: $TEMPLATES_DIR/session-handoff-template.md"
    echo ""
}

# Parse arguments
PLAN_FILE=""
DEBUG=false
SUMMARY=""
ISSUE_NUMBER=""
COMPLETED_TASKS=""

while [[ $# -gt 0 ]]; do
    case $1 in
        --plan)
            PLAN_FILE="$2"
            shift 2
            ;;
        --summary)
            SUMMARY="$2"
            shift 2
            ;;
        --issue)
            ISSUE_NUMBER="${2#\#}"  # Strip # prefix if present
            shift 2
            ;;
        --completed)
            COMPLETED_TASKS="$2"
            shift 2
            ;;
        --debug)
            DEBUG=true
            shift
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: /session-done [--plan PLAN_FILE] [--issue NUMBER] [--summary TEXT] [--completed TASKS] [--debug]"
            exit 1
            ;;
    esac
done

# Find active plan file if not specified
if [[ -z "$PLAN_FILE" ]]; then
    [[ "$DEBUG" == "true" ]] && echo "━━━ Plan Detection Debug ━━━"
    echo "Looking for active plan file..."

    # Method 1: Check if there's a todo marker in the current session
    # (Read from most recent .claude/todos/*.json file if available)
    TODOS_DIR="$HOME/.claude/todos"
    if [[ -d "$TODOS_DIR" ]]; then
        LATEST_TODO=$(ls -t "$TODOS_DIR"/*.json 2>/dev/null | head -1)
        [[ "$DEBUG" == "true" ]] && echo "→ Latest todo file: $LATEST_TODO"

        if [[ -n "$LATEST_TODO" ]]; then
            # Look for plan marker in todos
            # Try direct array format first (current format)
            PLAN_MARKER=$(jq -r '.[]? | select(.content | test("Working on:"; "i")) | .content' "$LATEST_TODO" 2>/dev/null | head -1 || echo "")

            # If that didn't work, try .todos[] format (older format)
            if [[ -z "$PLAN_MARKER" ]]; then
                PLAN_MARKER=$(jq -r '.todos[]? | select(.content | test("Working on:"; "i")) | .content' "$LATEST_TODO" 2>/dev/null | head -1 || echo "")
            fi
            [[ "$DEBUG" == "true" ]] && echo "→ Plan marker found: $PLAN_MARKER"

            if [[ -n "$PLAN_MARKER" ]]; then
                # Extract plan name
                PLAN_NAME=$(echo "$PLAN_MARKER" | sed -E 's/.*📍 *Working on: *//i' | sed -E 's/.*Active plan: *//i' | sed -E 's/.*Plan: *//i' | xargs)
                [[ "$DEBUG" == "true" ]] && echo "→ Extracted plan name: $PLAN_NAME"

                if [[ -n "$PLAN_NAME" ]]; then
                    echo "✓ Found plan marker: $PLAN_NAME"

                    # Try to find the plan file
                    if [[ -f "$PLANS_DIR/$PLAN_NAME/main.md" ]]; then
                        PLAN_FILE="$PLANS_DIR/$PLAN_NAME/main.md"
                        [[ "$DEBUG" == "true" ]] && echo "→ Found at: $PLAN_FILE"
                    elif [[ -f "$PLANS_DIR/$PLAN_NAME.md" ]]; then
                        PLAN_FILE="$PLANS_DIR/$PLAN_NAME.md"
                        [[ "$DEBUG" == "true" ]] && echo "→ Found at: $PLAN_FILE"
                    else
                        [[ "$DEBUG" == "true" ]] && echo "→ Searching for plan file..."
                        PLAN_FILE=$(find "$PLANS_DIR" -path "*/$PLAN_NAME/main.md" -o -path "*/$PLAN_NAME.md" 2>/dev/null | head -1 || echo "")
                        [[ "$DEBUG" == "true" ]] && echo "→ Find result: $PLAN_FILE"
                    fi
                fi
            else
                [[ "$DEBUG" == "true" ]] && echo "→ No plan marker found in todo file"
            fi
        else
            [[ "$DEBUG" == "true" ]] && echo "→ No todo files found"
        fi
    else
        [[ "$DEBUG" == "true" ]] && echo "→ Todos directory not found: $TODOS_DIR"
    fi

    # Method 2: Check current working directory for plan files
    if [[ -z "$PLAN_FILE" ]] && [[ "$PWD" == "$PLANS_DIR"* ]]; then
        [[ "$DEBUG" == "true" ]] && echo "→ Checking current directory for plan..."

        if [[ -f "$PWD/main.md" ]]; then
            PLAN_FILE="$PWD/main.md"
            echo "✓ Found plan in current directory: $(basename "$PWD")/main.md"
            [[ "$DEBUG" == "true" ]] && echo "→ Full path: $PLAN_FILE"
        fi
    fi

    # Method 3: Fall back to recently modified plan file (main.md only to avoid sub-plans)
    if [[ -z "$PLAN_FILE" ]]; then
        echo "⚠️  No plan marker found, falling back to recently modified plan..."
        [[ "$DEBUG" == "true" ]] && echo "→ Searching for main.md files modified in last 120 minutes..."

        # Prioritize main.md files (root plans) over sub-plan files
        PLAN_FILE=$(find "$PLANS_DIR" -name "main.md" -type f -mmin -120 -print0 2>/dev/null | \
            xargs -0 ls -t 2>/dev/null | head -1 || echo "")

        [[ "$DEBUG" == "true" ]] && echo "→ Most recent main.md: $PLAN_FILE"

        # If no main.md found, try any .md file
        if [[ -z "$PLAN_FILE" ]]; then
            [[ "$DEBUG" == "true" ]] && echo "→ No main.md found, trying any .md file..."
            PLAN_FILE=$(find "$PLANS_DIR" -name "*.md" -type f -mmin -120 -print0 2>/dev/null | \
                xargs -0 ls -t 2>/dev/null | head -1 || echo "")
            [[ "$DEBUG" == "true" ]] && echo "→ Most recent .md: $PLAN_FILE"
        fi
    fi

    if [[ -z "$PLAN_FILE" ]]; then
        echo "❌ No active plan file found"
        echo ""
        echo "   Tried:"
        echo "   1. Looking for plan marker (📍 Working on: plan-name) in todo file"
        echo "   2. Finding recently modified plan files (<120 min)"
        echo ""
        echo "   Solutions:"
        echo "   - Add a todo marker: 📍 Working on: plan-name"
        echo "   - Specify plan explicitly: /session-done --plan path/to/plan.md"
        echo "   - Use --debug flag for more details: /session-done --debug"
        exit 1
    fi

    echo "✓ Using plan: $(basename "$PLAN_FILE")"
    [[ "$DEBUG" == "true" ]] && echo "→ Full path: $PLAN_FILE"
else
    # Plan was explicitly specified
    echo "✓ Using explicitly specified plan: $(basename "$PLAN_FILE")"
fi

# Expand tilde in plan path
PLAN_FILE="${PLAN_FILE/#\~/$HOME}"

# Verify plan file exists
if [[ ! -f "$PLAN_FILE" ]]; then
    echo "❌ Plan file not found: $PLAN_FILE"
    exit 1
fi

# Extract plan name/directory for display
PLAN_DIR=$(dirname "$PLAN_FILE")
PLAN_NAME=$(basename "$PLAN_DIR")
if [[ "$PLAN_NAME" == "plans" ]]; then
    # Single-file plan in plans directory
    PLAN_NAME=$(basename "$PLAN_FILE" .md)
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Session Wrap-Up"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📋 Plan: $PLAN_NAME"
echo "📁 Path: $PLAN_FILE"
echo ""

# Step 1: Update session metadata
echo "Step 1: Updating session metadata..."

# Build command with proper quoting using array
declare -a SESSION_CMD=("$SCRIPTS_DIR/session_complete.py")
[[ "$DEBUG" == "true" ]] && SESSION_CMD+=("--verbose")
[[ -n "$SUMMARY" ]] && SESSION_CMD+=("--summary" "$SUMMARY")
SESSION_CMD+=("$PLAN_FILE")

# Run session_complete.py
if [[ "$DEBUG" == "true" ]]; then
    echo "→ Running: ${SESSION_CMD[*]}"
fi
timeout 30s "${SESSION_CMD[@]}"

if [[ $? -ne 0 ]]; then
    EXIT_CODE=$?
    echo ""
    echo "❌ Failed to update session metadata (exit code: $EXIT_CODE)"

    if [[ $EXIT_CODE -eq 124 ]]; then
        echo "   Error: Script timed out after 30 seconds"
        echo "   This may indicate:"
        echo "   - Large plan file causing slow processing"
        echo "   - Infinite loop in script"
        echo "   - External dependency hanging"
    fi

    show_manual_fallback "$PLAN_FILE"
    exit 1
fi

echo ""

# Step 2: Generate handoff document
echo "Step 2: Generating handoff document..."

# Run with verbose flag if debug enabled
if [[ "$DEBUG" == "true" ]]; then
    [[ "$DEBUG" == "true" ]] && echo "→ Running: $SCRIPTS_DIR/generate_handoff.py --verbose $PLAN_FILE"
    timeout 30s $SCRIPTS_DIR/generate_handoff.py --verbose "$PLAN_FILE"
else
    timeout 30s $SCRIPTS_DIR/generate_handoff.py "$PLAN_FILE"
fi

if [[ $? -ne 0 ]]; then
    EXIT_CODE=$?
    echo ""
    echo "❌ Failed to generate handoff document (exit code: $EXIT_CODE)"

    if [[ $EXIT_CODE -eq 124 ]]; then
        echo "   Error: Script timed out after 30 seconds"
    fi

    show_manual_fallback "$PLAN_FILE"
    exit 1
fi

echo ""

# Extract handoff path from plan frontmatter (needed for GitHub posting)
HANDOFF_PATH=$(grep "handoff_path:" "$PLAN_FILE" | head -1 | awk '{print $2}' | tr -d '"' || echo "")

# Step 3: Post to GitHub Issue if --issue was provided
if [[ -n "$ISSUE_NUMBER" ]]; then
    echo "Step 3: Posting session summary to GitHub Issue #$ISSUE_NUMBER..."

    # Build post command
    POST_CMD=("$SCRIPTS_DIR/post_session_to_issue.py" "$ISSUE_NUMBER")

    if [[ -n "$SUMMARY" ]]; then
        POST_CMD+=("--summary" "$SUMMARY")
    fi

    if [[ -n "$COMPLETED_TASKS" ]]; then
        POST_CMD+=("--completed" "$COMPLETED_TASKS")
        POST_CMD+=("--update-tasks")
    fi

    POST_CMD+=("--auto-close")

    if [[ -n "$HANDOFF_PATH" ]]; then
        POST_CMD+=("--handoff" "$HANDOFF_PATH")
    fi

    [[ "$DEBUG" == "true" ]] && POST_CMD+=("--debug")
    [[ "$DEBUG" == "true" ]] && echo "→ Running: ${POST_CMD[*]}"

    if ! timeout 30s "${POST_CMD[@]}"; then
        EXIT_CODE=$?
        echo "⚠️  GitHub Issue update failed (exit code: $EXIT_CODE) - non-fatal"
    else
        echo "✓ Posted to GitHub Issue #$ISSUE_NUMBER"
    fi
    echo ""
fi

# Step 4: Legacy GitHub sync if enabled in plan frontmatter (deprecated)
GITHUB_SYNC=$(grep "^github_sync:" "$PLAN_FILE" | head -1 | awk '{print $2}' | tr -d '"' || echo "false")
if [[ "$GITHUB_SYNC" == "true" ]]; then
    echo "Step 4: Syncing to GitHub Issues (legacy)..."
    [[ "$DEBUG" == "true" ]] && echo "→ Running: $HOME/.claude/skills/plan-sync.sh --plan $PLAN_FILE"

    if ! timeout 60s bash "$HOME/.claude/skills/plan-sync.sh" --plan "$PLAN_FILE"; then
        EXIT_CODE=$?
        echo "⚠️  GitHub sync failed (exit code: $EXIT_CODE) - non-fatal"

        if [[ $EXIT_CODE -eq 124 ]]; then
            echo "   Error: GitHub sync timed out after 60 seconds"
        fi
    else
        echo "✓ Synced to GitHub Issues"
    fi
    echo ""
fi

# Display completion
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✨ Session complete!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Get plan directory for handoff display
PLAN_DIR=$(dirname "$PLAN_FILE")

if [[ -n "$HANDOFF_PATH" ]]; then
    FULL_HANDOFF_PATH="$PLAN_DIR/$HANDOFF_PATH"
    echo "📄 Handoff document: $FULL_HANDOFF_PATH"
    echo ""

    if [[ -f "$FULL_HANDOFF_PATH" ]]; then
        echo "Next session: Copy the resumption prompt from the handoff doc"
        echo ""

        # Show resumption prompt section (extract content between ``` markers)
        awk '/## Resumption Prompt/,0' "$FULL_HANDOFF_PATH" | \
            sed -n '/^```$/,/^```$/p' | \
            sed '1d;$d'
    fi
fi

echo ""
echo "✨ Ready to resume in a fresh session!"
