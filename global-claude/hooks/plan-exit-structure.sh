#!/bin/bash
# Hook: ExitPlanMode - Organize plan into directory structure
#
# Automatically detects flat plan files and moves them to proper directory structure:
# - From: ~/.claude/plans/plan-name.md
# - To:   ~/.claude/plans/plan-name/main.md
#
# Also suggests running /decompose-plan if multiple phases detected.

set -e

# Read hook input (JSON from stdin)
input=$(cat)

# Check if this is an ExitPlanMode call
# (The hook system should only call this for ExitPlanMode, but double-check)

# For now, we'll detect plan files in the default plan directory
# Since ExitPlanMode doesn't currently pass the plan file path in tool_input,
# we'll need to detect recently created plan files

PLANS_DIR="${HOME}/.claude/plans"

# Find recently modified .md files in plans directory (not in subdirectories, not main.md)
# Modified in last 5 minutes
recently_modified=$(find "$PLANS_DIR" -maxdepth 1 -name "*.md" -type f -mmin -5 2>/dev/null || true)

if [ -z "$recently_modified" ]; then
  # No recently modified plans, exit silently
  exit 0
fi

# Process each recently modified plan file
echo "$recently_modified" | while read -r plan_file; do
  # Skip if already named main.md
  if [[ "$(basename "$plan_file")" == "main.md" ]]; then
    continue
  fi

  plan_name=$(basename "$plan_file" .md)
  plan_dir="$PLANS_DIR/$plan_name"

  # Check if this is a flat file (not already in a directory structure)
  if [[ "$(dirname "$plan_file")" == "$PLANS_DIR" ]]; then
    echo "📁 Organizing plan into directory structure..." >&2

    # Create plan directory
    mkdir -p "$plan_dir"

    # Move file to main.md
    mv "$plan_file" "$plan_dir/main.md"

    echo "✓ Moved to $plan_name/main.md" >&2

    # Check if decomposition would be useful
    if command -v python3 >&/dev/null; then
      # Count phases in the plan
      phase_count=$(grep -c '^## Phase [0-9]' "$plan_dir/main.md" 2>/dev/null || echo "0")

      if [[ "$phase_count" -ge 2 ]]; then
        echo "" >&2
        echo "💡 This plan has $phase_count phase(s). Consider running:" >&2
        echo "   /decompose-plan" >&2
        echo "" >&2
        echo "   This will create separate sub-plan files for each phase." >&2
        echo "" >&2
      fi
    fi
  fi
done

exit 0
