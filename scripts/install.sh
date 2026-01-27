#!/usr/bin/env bash
#
# Agentic Development Environment Installer
#
# Installs all required tools and sets up the development environment.
# Run from the meta-work directory.
#
set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

info() { echo -e "${GREEN}[INFO]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*" >&2; }

# Detect OS
detect_os() {
  case "$(uname -s)" in
    Linux*)  OS=linux ;;
    Darwin*) OS=macos ;;
    *)       error "Unsupported OS: $(uname -s)"; exit 1 ;;
  esac
  info "Detected OS: $OS"
}

# Check Docker is running
check_docker() {
  if ! command -v docker &>/dev/null; then
    error "Docker is required but not installed."
    error "Install from: https://docs.docker.com/get-docker/"
    exit 1
  fi

  if ! docker info &>/dev/null; then
    error "Docker is not running. Please start Docker Desktop."
    exit 1
  fi

  info "Docker: OK"
}

# Check Git
check_git() {
  if ! command -v git &>/dev/null; then
    error "Git is required but not installed."
    exit 1
  fi
  info "Git: OK"
}

# Install uv (Python package manager)
install_uv() {
  if command -v uv &>/dev/null; then
    info "uv: Already installed ($(uv --version))"
    return
  fi

  info "Installing uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh

  # Source the env for current session
  export PATH="$HOME/.local/bin:$PATH"
  info "uv: Installed"
}

# Install nvm and Node.js
install_node() {
  # Check if Node.js 22+ is already available
  if command -v node &>/dev/null; then
    NODE_VERSION=$(node --version | cut -d'v' -f2 | cut -d'.' -f1)
    if [ "$NODE_VERSION" -ge 22 ]; then
      info "Node.js: Already installed (v$NODE_VERSION)"
      return
    fi
  fi

  # Install nvm if not present
  if [ ! -d "$HOME/.nvm" ]; then
    info "Installing nvm..."
    curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.1/install.sh | bash
  fi

  # Source nvm
  export NVM_DIR="$HOME/.nvm"
  [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"

  info "Installing Node.js 22..."
  nvm install 22
  nvm use 22
  nvm alias default 22

  info "Node.js: Installed ($(node --version))"
}

# Install k3d
install_k3d() {
  if command -v k3d &>/dev/null; then
    info "k3d: Already installed ($(k3d --version | head -1))"
    return
  fi

  info "Installing k3d..."
  curl -s https://raw.githubusercontent.com/k3d-io/k3d/main/install.sh | bash
  info "k3d: Installed"
}

# Install DevSpace
install_devspace() {
  if command -v devspace &>/dev/null; then
    info "DevSpace: Already installed ($(devspace version 2>/dev/null | head -1))"
    return
  fi

  info "Installing DevSpace..."
  if [ "$OS" = "macos" ]; then
    brew install devspace
  else
    curl -L -o devspace "https://github.com/loft-sh/devspace/releases/latest/download/devspace-linux-amd64"
    chmod +x devspace
    sudo mv devspace /usr/local/bin/
  fi
  info "DevSpace: Installed"
}

# Install kubectl
install_kubectl() {
  if command -v kubectl &>/dev/null; then
    info "kubectl: Already installed ($(kubectl version --client -o yaml 2>/dev/null | grep gitVersion | head -1 | awk '{print $2}'))"
    return
  fi

  info "Installing kubectl..."
  if [ "$OS" = "macos" ]; then
    brew install kubectl
  else
    curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
    chmod +x kubectl
    sudo mv kubectl /usr/local/bin/
  fi
  info "kubectl: Installed"
}

# Install jq
install_jq() {
  if command -v jq &>/dev/null; then
    info "jq: Already installed ($(jq --version))"
    return
  fi

  info "Installing jq..."
  if [ "$OS" = "macos" ]; then
    brew install jq
  else
    sudo apt-get update && sudo apt-get install -y jq || \
    sudo dnf install -y jq || \
    sudo pacman -S --noconfirm jq
  fi
  info "jq: Installed"
}

# Make scripts executable
setup_permissions() {
  info "Setting script permissions..."

  find scripts -name "*.sh" -exec chmod +x {} \; 2>/dev/null || true
  find mcp-servers -name "*.sh" -exec chmod +x {} \; 2>/dev/null || true
  find .claude/hooks -name "*.sh" -exec chmod +x {} \; 2>/dev/null || true

  info "Permissions: Set"
}

# Initialize git submodules
setup_submodules() {
  if [ -f ".gitmodules" ]; then
    info "Initializing git submodules..."
    git submodule update --init --recursive
    info "Submodules: Initialized"
  fi
}

# Create k3d cluster
setup_cluster() {
  if k3d cluster list 2>/dev/null | grep -q "^meta-workspace\\b"; then
    info "k3d cluster: Already exists"
    return
  fi

  info "Creating k3d cluster..."
  ./scripts/k3d-up.sh
  info "k3d cluster: Created"
}

# Setup Python environment for fastapi-template
setup_python() {
  if [ -d "fastapi-template" ]; then
    info "Setting up Python environment for fastapi-template..."
    (cd fastapi-template && uv sync)
    info "Python environment: Ready"
  fi
}

# Setup Node environment for react-template
setup_node() {
  if [ -d "react-template" ]; then
    info "Setting up Node environment for react-template..."
    (cd react-template && npm install)
    info "Node environment: Ready"
  fi
}

# Setup Claude Code global config symlinks
setup_claude_config() {
  info "Setting up Claude Code configuration..."

  local GLOBAL_CLAUDE_DIR
  GLOBAL_CLAUDE_DIR="$(cd "$(dirname "$0")/.." && pwd)/global-claude"

  # Ensure ~/.claude directory exists
  mkdir -p "$HOME/.claude"

  # Symlink settings.json
  if [ -L "$HOME/.claude/settings.json" ]; then
    info "Claude settings.json: Already symlinked"
  elif [ -f "$HOME/.claude/settings.json" ]; then
    # Backup existing settings
    mv "$HOME/.claude/settings.json" "$HOME/.claude/settings.json.backup"
    warn "Backed up existing settings.json to settings.json.backup"
    ln -s "$GLOBAL_CLAUDE_DIR/settings.json" "$HOME/.claude/settings.json"
    info "Claude settings.json: Symlinked"
  else
    ln -s "$GLOBAL_CLAUDE_DIR/settings.json" "$HOME/.claude/settings.json"
    info "Claude settings.json: Symlinked"
  fi

  # Symlink commands directory
  if [ -L "$HOME/.claude/commands" ]; then
    info "Claude commands: Already symlinked"
  elif [ -d "$HOME/.claude/commands" ]; then
    mv "$HOME/.claude/commands" "$HOME/.claude/commands.backup"
    warn "Backed up existing commands to commands.backup"
    ln -s "$GLOBAL_CLAUDE_DIR/commands" "$HOME/.claude/commands"
    info "Claude commands: Symlinked"
  else
    ln -s "$GLOBAL_CLAUDE_DIR/commands" "$HOME/.claude/commands"
    info "Claude commands: Symlinked"
  fi

  # Symlink docs directory
  if [ -L "$HOME/.claude/docs" ]; then
    info "Claude docs: Already symlinked"
  elif [ -d "$HOME/.claude/docs" ]; then
    mv "$HOME/.claude/docs" "$HOME/.claude/docs.backup"
    warn "Backed up existing docs to docs.backup"
    ln -s "$GLOBAL_CLAUDE_DIR/docs" "$HOME/.claude/docs"
    info "Claude docs: Symlinked"
  else
    ln -s "$GLOBAL_CLAUDE_DIR/docs" "$HOME/.claude/docs"
    info "Claude docs: Symlinked"
  fi

  info "Claude Code configuration: Ready"
}

# Verify installation
verify_installation() {
  echo ""
  info "=== Installation Summary ==="
  echo ""

  local all_ok=true

  for cmd in docker git uv node k3d devspace kubectl jq; do
    if command -v "$cmd" &>/dev/null; then
      echo -e "  ${GREEN}✓${NC} $cmd"
    else
      echo -e "  ${RED}✗${NC} $cmd"
      all_ok=false
    fi
  done

  # Check Claude Code config symlinks
  if [ -L "$HOME/.claude/settings.json" ]; then
    echo -e "  ${GREEN}✓${NC} Claude settings.json (symlink)"
  else
    echo -e "  ${YELLOW}○${NC} Claude settings.json (not symlinked)"
  fi

  echo ""

  if [ "$all_ok" = true ]; then
    info "All tools installed successfully!"
    echo ""
    echo "Next steps:"
    echo "  1. Run 'devspace dev' to start the development environment"
    echo "  2. Open VSCode: 'code .'"
    echo "  3. Configure MCP servers in VSCode MCP panel"
    echo "  4. Run '/domain-context' in Claude Code"
    echo ""
    echo "See GETTING-STARTED.md for more details."
  else
    warn "Some tools failed to install. Please install them manually."
  fi
}

# Main
main() {
  echo ""
  echo "======================================"
  echo " Agentic Development Environment Setup"
  echo "======================================"
  echo ""

  # Ensure we're in the right directory
  if [ ! -f "CLAUDE.md" ]; then
    error "Please run this script from the meta-work directory"
    exit 1
  fi

  detect_os
  echo ""

  info "Checking prerequisites..."
  check_docker
  check_git
  echo ""

  info "Installing tools..."
  install_uv
  install_node
  install_k3d
  install_kubectl
  install_devspace
  install_jq
  echo ""

  info "Setting up environment..."
  setup_permissions
  setup_submodules
  echo ""

  info "Setting up language environments..."
  setup_python
  setup_node
  echo ""

  info "Setting up Claude Code configuration..."
  setup_claude_config
  echo ""

  info "Creating Kubernetes cluster..."
  setup_cluster
  echo ""

  verify_installation
}

main "$@"
