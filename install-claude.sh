#!/bin/bash
# install-claude.sh - Install global Claude infrastructure from workspace/global-claude/ to ~/.claude/

set -e

WORKSPACE_ROOT="$(cd "$(dirname "$0")" && pwd)"
GLOBAL_CLAUDE_SRC="$WORKSPACE_ROOT/global-claude"
GLOBAL_CLAUDE_DEST="$HOME/.claude"

# Parse arguments
DRY_RUN=false
UNINSTALL=false
FORCE=false

while [[ $# -gt 0 ]]; do
  case $1 in
    --dry-run) DRY_RUN=true; shift ;;
    --uninstall) UNINSTALL=true; shift ;;
    --force) FORCE=true; shift ;;
    -h|--help)
      echo "Usage: $0 [OPTIONS]"
      echo ""
      echo "Install global Claude infrastructure from workspace to ~/.claude/"
      echo ""
      echo "Options:"
      echo "  --dry-run    Preview changes without making them"
      echo "  --uninstall  Remove symlinks (preserves runtime state)"
      echo "  --force      Override existing files/directories"
      echo "  -h, --help   Show this help message"
      exit 0
      ;;
    *) echo "Unknown option: $1"; exit 1 ;;
  esac
done

# Items to symlink from global-claude/ to ~/.claude/
SYMLINK_ITEMS="scripts skills docs commands hooks templates settings.json plans"

# Runtime directories to preserve (never symlink or remove)
RUNTIME_DIRS="projects file-history shell-snapshots todos debug plugins cache session-env statsig telemetry paste-cache ide"

# Function: Create symlink (with dry-run support and idempotency)
create_symlink() {
  local target=$1
  local link=$2

  # Check if symlink already exists and points to correct target (idempotent)
  if [[ -L "$link" ]]; then
    local current_target
    current_target=$(readlink "$link")
    if [[ "$current_target" == "$target" ]]; then
      echo "✓ Already linked: $link → $target"
      return
    fi
    # Symlink exists but points to wrong target
    if [[ $DRY_RUN == true ]]; then
      echo "[DRY-RUN] Would update symlink: $link → $target (was: $current_target)"
      return
    fi
    if [[ $FORCE == false ]]; then
      echo "⚠️  Symlink exists but points to: $current_target"
      echo "    Use --force to update to: $target"
      return
    fi
    rm "$link"
  elif [[ -e "$link" ]]; then
    # Regular file or directory exists (not a symlink)
    if [[ $DRY_RUN == true ]]; then
      echo "[DRY-RUN] Would replace: $link → $target"
      return
    fi
    if [[ $FORCE == false ]]; then
      echo "⚠️  Skipping $link (exists as file/directory, use --force to override)"
      return
    fi
    rm -rf "$link"
  fi

  if [[ $DRY_RUN == true ]]; then
    echo "[DRY-RUN] Would create symlink: $link → $target"
    return
  fi

  ln -s "$target" "$link"
  echo "✓ Created symlink: $link → $target"
}

# Function: Uninstall (remove symlinks)
uninstall() {
  echo "Uninstalling global Claude infrastructure..."
  echo ""

  for item in $SYMLINK_ITEMS; do
    local link="$GLOBAL_CLAUDE_DEST/$item"
    if [[ -L "$link" ]]; then
      if [[ $DRY_RUN == true ]]; then
        echo "[DRY-RUN] Would remove symlink: $link"
      else
        rm "$link"
        echo "✓ Removed symlink: $link"
      fi
    elif [[ -e "$link" ]]; then
      echo "⚠️  Skipping $link (not a symlink)"
    fi
  done

  echo ""
  if [[ $DRY_RUN == true ]]; then
    echo "[DRY-RUN] No changes made."
  else
    echo "Uninstall complete!"
  fi
  echo ""
  echo "Note: Runtime state preserved in ~/.claude/"
  echo "      (projects, file-history, cache, etc.)"
}

# Function: Main installation logic
install() {
  echo "Installing global Claude infrastructure..."
  echo "Source: $GLOBAL_CLAUDE_SRC"
  echo "Target: $GLOBAL_CLAUDE_DEST"
  echo ""

  # Verify source exists
  if [[ ! -d "$GLOBAL_CLAUDE_SRC" ]]; then
    echo "❌ Error: Source directory not found: $GLOBAL_CLAUDE_SRC"
    exit 1
  fi

  # Create ~/.claude if it doesn't exist
  if [[ ! -d "$GLOBAL_CLAUDE_DEST" ]]; then
    if [[ $DRY_RUN == true ]]; then
      echo "[DRY-RUN] Would create directory: $GLOBAL_CLAUDE_DEST"
    else
      mkdir -p "$GLOBAL_CLAUDE_DEST"
      echo "✓ Created directory: $GLOBAL_CLAUDE_DEST"
    fi
  fi

  # Preserve runtime state directories (create if missing)
  echo "Ensuring runtime directories exist..."
  for dir in $RUNTIME_DIRS; do
    local path="$GLOBAL_CLAUDE_DEST/$dir"
    if [[ ! -d "$path" ]]; then
      if [[ $DRY_RUN == true ]]; then
        echo "[DRY-RUN] Would create runtime directory: $path"
      else
        mkdir -p "$path"
        echo "✓ Created runtime directory: $dir/"
      fi
    fi
  done
  echo ""

  # Create symlinks for global infrastructure
  echo "Creating symlinks..."
  for item in $SYMLINK_ITEMS; do
    local target="$GLOBAL_CLAUDE_SRC/$item"
    local link="$GLOBAL_CLAUDE_DEST/$item"

    if [[ -e "$target" || -d "$target" ]]; then
      create_symlink "$target" "$link"
    else
      echo "⚠️  Skipping $item (not found in source)"
    fi
  done

  echo ""
  if [[ $DRY_RUN == true ]]; then
    echo "[DRY-RUN] No changes made. Run without --dry-run to install."
  else
    echo "Installation complete!"
    echo ""
    echo "~/.claude/ now symlinks to workspace/global-claude/"
    echo "Workspace-specific configs remain in workspace/.claude/"
  fi
}

# Run appropriate function
if [[ $UNINSTALL == true ]]; then
  uninstall
else
  install
fi
