#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "=== meta-work HTTPS Setup ==="

# 1. Check prerequisites
echo "[1/7] Checking prerequisites..."
if ! command -v mkcert &>/dev/null; then
  echo "❌ ERROR: mkcert not installed"
  echo "Install: sudo dnf install mkcert nss-tools"
  exit 1
fi
echo "✓ Prerequisites OK"

# 2. Initialize mkcert CA
echo "[2/7] Initializing mkcert CA..."
if [ ! -f ~/.local/share/mkcert/rootCA.pem ]; then
  mkcert -install
else
  echo "✓ mkcert CA already exists"
fi

# 3. Generate certificates
echo "[3/7] Generating certificates..."
ROOT_DOMAIN="${ROOT_DOMAIN:-mwarren.dev}"
mkdir -p "$PROJECT_ROOT/certs"
cd "$PROJECT_ROOT/certs"
if [ ! -f "${ROOT_DOMAIN}+1.pem" ]; then
  mkcert "$ROOT_DOMAIN" "*.${ROOT_DOMAIN}"
else
  echo "✓ Certificates already exist for $ROOT_DOMAIN"
fi

# 4. Create TLS secret
echo "[4/7] Creating TLS secret..."
"$SCRIPT_DIR/create-tls-secret.sh"

# 5. Update /etc/hosts
echo "[5/7] Updating /etc/hosts..."
"$SCRIPT_DIR/setup-hosts.sh"

# 6. Note about ingress
echo "[6/7] Ingress configuration..."
echo "✓ Ingress configured in devspace.yaml (component-chart values)"
echo "  Run 'devspace purge && devspace dev' to apply ingress changes"

# 7. Verify setup
echo "[7/7] Verifying setup..."
sleep 2
if curl -sk https://127.0.0.1:443 >/dev/null 2>&1; then
  echo "✓ Traefik HTTPS accessible"
fi

echo ""
echo "✓ HTTPS setup complete!"
echo ""
echo "Next steps:"
echo "  1. Update devspace.yaml with Ory URLs"
echo "  2. Register OAuth app in Ory Console"
echo "  3. Run: export ORY_CLIENT_ID='...' && export ORY_CLIENT_SECRET='...'"
echo "  4. Run: ./scripts/create-ory-secret.sh"
echo "  5. Start: devspace dev"
echo ""
echo "Access URLs (with ROOT_DOMAIN=${ROOT_DOMAIN:-mwarren.dev}):"
echo "  - Frontend: https://app.${ROOT_DOMAIN:-mwarren.dev}"
echo "  - Backend:  https://api.${ROOT_DOMAIN:-mwarren.dev}"
