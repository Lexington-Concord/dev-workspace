#!/usr/bin/env bash
set -euo pipefail

# Hook triggered after TodoWrite tool execution
# Input: JSON on stdin with tool execution details
#
# Enhanced with session completion detection:
# - Detects "Session complete" marker todos
# - Auto-generates session handoffs when detected
# - Updates Notion checkboxes (if plan has notion_page_id)

# Read JSON input
input=$(cat)

# Extract completed todos
completed_todos=$(echo "$input" | jq -r '.tool_input.todos[]? | select(.status == "completed") | .content' 2>/dev/null || echo "")

# Extract all todos (for session detection)
all_todos=$(echo "$input" | jq -r '.tool_input.todos[]? | "\(.status):\(.content)"' 2>/dev/null || echo "")

# If no completed todos or jq parsing failed, exit early
if [[ -z "$completed_todos" ]]; then
    exit 0
fi

# Try to determine which plan we're working on
# Look for explicit plan marker todo (e.g., "📍 Working on: plan-name")

plans_dir="$HOME/.claude/plans"
recent_plan=""

# Method 1: Look for explicit plan marker in todos
plan_marker=$(echo "$all_todos" | grep -i "📍 Working on:\|Active plan:\|Plan:" | head -1 || echo "")

if [[ -n "$plan_marker" ]]; then
    # Extract plan name after the marker (case insensitive)
    plan_name=$(echo "$plan_marker" | sed -E 's/^[^:]*:(pending|in_progress|completed)://i' | sed -E 's/.*📍 *Working on: *//i' | sed -E 's/.*Active plan: *//i' | sed -E 's/.*Plan: *//i' | xargs)

    if [[ -n "$plan_name" ]]; then
        echo "[post_todo_complete] 📍 Detected active plan: $plan_name" >&2

        # Try to find the plan file
        # Check for directory-based plan first (main.md)
        if [[ -f "$plans_dir/$plan_name/main.md" ]]; then
            recent_plan="$plans_dir/$plan_name/main.md"
        # Check for single-file plan
        elif [[ -f "$plans_dir/$plan_name.md" ]]; then
            recent_plan="$plans_dir/$plan_name.md"
        # Try finding it recursively
        else
            recent_plan=$(find "$plans_dir" -path "*/$plan_name/main.md" -o -path "*/$plan_name.md" 2>/dev/null | head -1 || echo "")
        fi
    fi
fi

# Method 2: Fall back to recently modified plan (less reliable)
if [[ -z "$recent_plan" ]]; then
    echo "[post_todo_complete] ⚠️  No plan marker found, falling back to recently modified plan" >&2
    recent_plan=$(find "$plans_dir" -name "*.md" -type f -mmin -10 -print0 | \
        xargs -0 ls -t 2>/dev/null | head -1 || echo "")
fi

if [[ -z "$recent_plan" ]]; then
    # No plan found, exit
    echo "[post_todo_complete] ⚠️  No active plan detected - add a marker todo like '📍 Working on: plan-name'" >&2
    exit 0
fi

echo "[post_todo_complete] 📝 Using plan: $recent_plan" >&2

# ============================================================
# Session Completion Detection (Part B)
# ============================================================
# This runs BEFORE Notion updates so it works even without Notion sync

# Check for session completion signals
session_complete=false

# Signal 1: "Session complete" marker todo
if echo "$completed_todos" | grep -iq "session complete\|session done\|wrap.*up"; then
    session_complete=true
    echo "[post_todo_complete] 🎯 Detected session completion marker" >&2
fi

# Signal 2: Check plan progress after todo completion
# Run lifecycle check to auto-complete plans at 100%
python3 "$HOME/.claude/scripts/plan_lifecycle.py" --update "$recent_plan" 2>&1 | \
    sed 's/^/[post_todo_complete] /' >&2 || true

# If session completion detected, generate handoff
if [[ "$session_complete" == "true" ]]; then
    echo "[post_todo_complete] 📝 Auto-generating session handoff..." >&2

    # Run session_complete.py to update metadata
    if python3 "$HOME/.claude/scripts/session_complete.py" "$recent_plan" 2>&1 | \
        sed 's/^/[post_todo_complete] /' >&2; then

        # Generate handoff document
        python3 "$HOME/.claude/scripts/generate_handoff.py" "$recent_plan" 2>&1 | \
            sed 's/^/[post_todo_complete] /' >&2

        echo "[post_todo_complete] ✨ Session handoff auto-generated!" >&2
        echo "[post_todo_complete] 💡 Run /session-done --sync to push to Notion" >&2
    else
        echo "[post_todo_complete] ⚠️  Session handoff generation failed" >&2
    fi
fi

# ============================================================
# Notion Updates (Original Functionality)
# ============================================================
# Only runs if plan has been synced to Notion

# Extract notion_page_id from plan frontmatter
notion_page_id=$(grep "^notion_page_id:" "$recent_plan" | head -1 | awk '{print $2}' || echo "")

# Check if this is a real Notion page ID (not a placeholder)
if [[ -z "$notion_page_id" ]] || \
   [[ "$notion_page_id" == "null" ]] || \
   [[ "$notion_page_id" =~ ^xxx- ]]; then
    # Plan not synced to Notion yet, or has placeholder ID
    exit 0
fi

# Update Notion checkboxes for each completed todo
while IFS= read -r todo_text; do
    if [[ -n "$todo_text" ]]; then
        # Run update in background to avoid blocking
        python3 "$HOME/.claude/scripts/sync_notion_plan.py" \
            --update-checkbox "$notion_page_id" "$todo_text" 2>&1 | \
            sed 's/^/[post_todo_complete] /' >&2 &
    fi
done <<< "$completed_todos"

# Wait for all checkbox updates to complete
wait

# Calculate overall progress and update database (also in background)
python3 "$HOME/.claude/scripts/sync_notion_plan.py" \
    --update-progress "$recent_plan" 2>&1 | \
    sed 's/^/[post_todo_complete] /' >&2 &

exit 0
