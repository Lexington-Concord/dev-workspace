#!/bin/bash
# Install script for plug-n-brain
# Creates symlink from ~/.claude/plug-n-brain to this directory

set -e

# Resolve the directory where this script lives
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_DIR="$HOME/.claude/plug-n-brain"

# Ensure ~/.claude exists
if [ ! -d "$HOME/.claude" ]; then
    echo "Creating ~/.claude directory..."
    mkdir -p "$HOME/.claude"
fi

# Remove existing symlink or directory if present
if [ -L "$TARGET_DIR" ]; then
    echo "Removing existing symlink at $TARGET_DIR..."
    rm "$TARGET_DIR"
elif [ -d "$TARGET_DIR" ]; then
    echo "Warning: $TARGET_DIR exists as a directory, not a symlink."
    echo "Please back up and remove it manually, then re-run this script."
    exit 1
elif [ -e "$TARGET_DIR" ]; then
    echo "Warning: $TARGET_DIR exists but is not a symlink or directory."
    echo "Please remove it manually, then re-run this script."
    exit 1
fi

# Create the symlink
echo "Creating symlink: $TARGET_DIR -> $SCRIPT_DIR"
ln -s "$SCRIPT_DIR" "$TARGET_DIR"

echo ""
echo "Installation complete!"
echo ""
echo "Verify with:"
echo "  ls -la ~/.claude/plug-n-brain"
echo ""
echo "=========================================="
echo "MANUAL CONFIGURATION REQUIRED"
echo "=========================================="
echo ""
echo "Add the following to your project's .claude/settings.local.json:"
echo ""
echo '{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "$HOME/.claude/plug-n-brain/hooks/pre-edit-inject.sh",
            "timeout": 10
          }
        ]
      }
    ]
  }
}'
echo ""
echo "This will inject relevant coding patterns before Edit/Write operations."
echo ""
