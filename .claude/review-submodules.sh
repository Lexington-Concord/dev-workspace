#!/bin/bash
# Comprehensive submodule review helper
# Usage: review-submodules.sh [--stat] [--staged] [submodule-path]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Defaults
SHOW_STAT=false
SHOW_STAGED=false
SUBMODULE_PATH=""

# Parse arguments
while [[ $# -gt 0 ]]; do
  case $1 in
    --stat)
      SHOW_STAT=true
      shift
      ;;
    --staged)
      SHOW_STAGED=true
      shift
      ;;
    *)
      SUBMODULE_PATH=$1
      shift
      ;;
  esac
done

# If no submodule specified, find all modified submodules
if [ -z "$SUBMODULE_PATH" ]; then
  # Get all submodules with changes
  MODIFIED_SUBMODULES=$(git diff --name-only --diff-filter=M | grep -E '^[^/]+$' || true)

  if [ -z "$MODIFIED_SUBMODULES" ]; then
    echo -e "${YELLOW}No modified submodules found${NC}"
    exit 0
  fi

  SUBMODULE_PATH="."
fi

echo -e "${BLUE}=== Submodule Review ===${NC}"
echo ""

# Function to review a submodule
review_submodule() {
  local submodule=$1
  local work_dir="$submodule"

  # Handle current directory case
  if [ "$submodule" = "." ]; then
    work_dir="."
  elif [ ! -d "$submodule" ]; then
    echo -e "${RED}Submodule not found: $submodule${NC}"
    return 1
  fi

  pushd "$work_dir" > /dev/null

  echo -e "${BLUE}## Submodule: $(basename $(pwd))${NC}"
  echo "Path: $(pwd)"
  echo ""

  # Show status
  echo -e "${YELLOW}### Status${NC}"
  git status --short
  echo ""

  if [ "$SHOW_STAT" = true ]; then
    echo -e "${YELLOW}### Change Summary${NC}"
    if git diff --quiet HEAD; then
      echo "No unstaged changes"
    else
      git diff --stat HEAD
    fi
    echo ""
  fi

  # Show changes with full diff
  echo -e "${YELLOW}### Changes${NC}"

  # Unstaged changes
  if ! git diff --quiet HEAD; then
    echo -e "${BLUE}#### Unstaged Changes${NC}"
    git diff --submodule=no -- . | head -200
    echo ""
  fi

  # Untracked files summary
  UNTRACKED=$(git ls-files --others --exclude-standard)
  if [ ! -z "$UNTRACKED" ]; then
    echo -e "${BLUE}#### Untracked Files${NC}"
    echo "$UNTRACKED" | sort
    echo ""
  fi

  # Staged changes
  if [ "$SHOW_STAGED" = true ] && ! git diff --cached --quiet; then
    echo -e "${BLUE}#### Staged Changes${NC}"
    git diff --cached --submodule=no -- . | head -200
    echo ""
  fi

  # Commit log
  echo -e "${YELLOW}### Recent Commits${NC}"
  git log --oneline -5
  echo ""

  popd > /dev/null
}

# Review the specified submodule or all
if [ "$SUBMODULE_PATH" = "." ]; then
  # Review all dirty submodules
  git config --file .gitmodules --get-regexp path | awk '{print $2}' | while read submodule; do
    if [ -d "$submodule/.git" ]; then
      # Check if submodule is dirty
      STATUS=$(git diff --submodule=short "$submodule" 2>/dev/null | head -1 || echo "")
      if [ ! -z "$STATUS" ]; then
        review_submodule "$submodule"
      fi
    fi
  done
else
  review_submodule "$SUBMODULE_PATH"
fi

echo -e "${GREEN}=== Review Complete ===${NC}"
