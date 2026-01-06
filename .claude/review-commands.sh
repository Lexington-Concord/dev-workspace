#!/bin/bash
# Enhanced review commands for submodule-aware reviews

# Pre-review linting check (handles submodules)
review_lint() {
  local target=${1:-.}

  echo "Checking ruff in $target..."
  if [ "$target" = "." ]; then
    # Run in all submodules
    git config --file .gitmodules --get-regexp path | awk '{print $2}' | while read submodule; do
      if [ -f "$submodule/pyproject.toml" ]; then
        echo "  → $submodule"
        (cd "$submodule" && uv run ruff check . 2>&1 | tail -1)
      fi
    done
  else
    (cd "$target" && uv run ruff check .)
  fi
}

# Pre-review type checking (handles submodules)
review_types() {
  local target=${1:-.}

  echo "Checking mypy in $target..."
  if [ "$target" = "." ]; then
    # Run in all submodules
    git config --file .gitmodules --get-regexp path | awk '{print $2}' | while read submodule; do
      if [ -f "$submodule/pyproject.toml" ]; then
        echo "  → $submodule"
        (cd "$submodule" && uv run mypy . 2>&1 | tail -1)
      fi
    done
  else
    (cd "$target" && uv run mypy .)
  fi
}

# Pre-review test check (handles submodules)
review_tests() {
  local target=${1:-.}

  echo "Running tests in $target..."
  if [ "$target" = "." ]; then
    # Run in all submodules
    git config --file .gitmodules --get-regexp path | awk '{print $2}' | while read submodule; do
      if [ -f "$submodule/pyproject.toml" ]; then
        echo "  → $submodule"
        (cd "$submodule" && uv run pytest --tb=short 2>&1 | tail -5)
      fi
    done
  else
    (cd "$target" && uv run pytest --tb=short)
  fi
}

# Get diff for submodule changes (for review)
review_diff() {
  local target=${1:-backend-template}

  if [ "$target" = "." ]; then
    # Show all submodule diffs
    echo "Showing diffs for all modified submodules:"
    git diff --submodule=diff | head -500
  else
    echo "Showing diff for: $target"
    (cd "$target" && git diff HEAD | head -500)
  fi
}

# Get stat summary of changes
review_stat() {
  local target=${1:-backend-template}

  if [ "$target" = "." ]; then
    echo "Summary of all submodule changes:"
    git diff --stat --submodule=short
  else
    echo "Summary for: $target"
    (cd "$target" && git diff --stat HEAD)
  fi
}

# Print usage
if [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
  cat << 'EOF'
Enhanced review commands for submodule workflows

Usage: source review-commands.sh
Then call:

  review_lint [target]      - Check ruff (target: . or submodule path)
  review_types [target]     - Check mypy (target: . or submodule path)
  review_tests [target]     - Run tests (target: . or submodule path)
  review_diff [target]      - Show code diffs (target: . or submodule path)
  review_stat [target]      - Show change summary (target: . or submodule path)

Examples:
  review_lint backend-template        # Lint a specific submodule
  review_types .                      # Type check all submodules
  review_tests backend-template       # Test one submodule
  review_diff .                       # See all changes
  review_stat backend-template        # Summary of one submodule

Default target is 'backend-template' for single submodule, '.' for all.
EOF
  exit 0
fi
