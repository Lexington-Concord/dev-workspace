#!/usr/bin/env bash
set -euo pipefail

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"
SECRET_NAME="oathkeeper-jwt-keys"

if kubectl get secret "$SECRET_NAME" -n "$NAMESPACE" &>/dev/null; then
  echo "Secret $SECRET_NAME already exists"
  exit 0
fi

# Create temporary directory for key generation
TEMP_DIR=$(mktemp -d)
trap 'rm -rf "$TEMP_DIR"' EXIT

# Generate RSA private key (2048-bit)
openssl genrsa -out "$TEMP_DIR/private.pem" 2048

# Extract public key
openssl rsa -in "$TEMP_DIR/private.pem" -pubout -out "$TEMP_DIR/public.pem"

# Generate JWKS format (JSON Web Key Set) for Ory Oathkeeper
# Ory Oathkeeper needs the private key in JWKS format for signing
# We'll create a simple JWK with the RSA key components
MODULUS=$(openssl rsa -in "$TEMP_DIR/private.pem" -noout -modulus | sed 's/^Modulus=//')
EXPONENT="AQAB"  # Standard RSA exponent (65537)

# For simplicity, we'll store the PEM-encoded keys and let Ory Oathkeeper parse them
# Ory Oathkeeper's JWT mutator supports PEM format directly
cat > "$TEMP_DIR/jwks.json" <<EOF
{
  "keys": [
    {
      "use": "sig",
      "kty": "RSA",
      "kid": "oathkeeper-jwt-key",
      "alg": "RS256",
      "n": "$MODULUS",
      "e": "$EXPONENT"
    }
  ]
}
EOF

# Create Kubernetes secret with both private and public keys
kubectl create secret generic "$SECRET_NAME" \
  --namespace="$NAMESPACE" \
  --from-file=private.pem="$TEMP_DIR/private.pem" \
  --from-file=public.pem="$TEMP_DIR/public.pem" \
  --from-file=jwks.json="$TEMP_DIR/jwks.json"

echo "✓ Created secret $SECRET_NAME with RSA key pair for JWT signing"
