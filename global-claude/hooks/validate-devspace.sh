#!/bin/bash
set -e

# Check if devspace is installed
if ! command -v devspace &> /dev/null; then
  echo "⚠️  devspace not installed - skipping validation"
  exit 0
fi

CONFIGS=(
  "devspace.yaml"
  "fastapi-template/devspace.yaml"
  "react-template/devspace.yaml"
)

for config in "${CONFIGS[@]}"; do
  echo "Validating $config..."
  if ! devspace print --config "$config" > /dev/null 2>&1; then
    echo "✗ DevSpace validation failed: $config"
    devspace print --config "$config" 2>&1
    exit 1
  fi
done

echo "✓ All DevSpace configs validated"
exit 0
