#!/usr/bin/env bash
# MCP Tool: fastapi_health
# Check FastAPI service health status with pod readiness and HTTP response

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"

# Parse input
SERVICE=$(echo "$1" | jq -r '.service // "backend"')

# Validate service
validate_service "$SERVICE"

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"

# Get pod status
SELECTOR=$(get_service_selector "$SERVICE")
POD_NAME=$(kubectl get pods -n "$NAMESPACE" -l "$SELECTOR" -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "N/A")
POD_PHASE=$(kubectl get pods -n "$NAMESPACE" -l "$SELECTOR" -o jsonpath='{.items[0].status.phase}' 2>/dev/null || echo "Unknown")
POD_READY=$(kubectl get pods -n "$NAMESPACE" -l "$SELECTOR" -o jsonpath='{.items[0].status.conditions[?(@.type=="Ready")].status}' 2>/dev/null || echo "Unknown")
RESTARTS=$(kubectl get pods -n "$NAMESPACE" -l "$SELECTOR" -o jsonpath='{.items[0].status.containerStatuses[0].restartCount}' 2>/dev/null || echo "0")

# Get service URL based on service type
case "$SERVICE" in
    backend)
        SERVICE_URL="http://fastapi-template.${NAMESPACE}.svc.cluster.local"
        ;;
    *)
        echo "=== FastAPI Health Check ==="
        echo ""
        echo "Service: $SERVICE"
        echo "Error: Health check only supported for 'backend' service"
        echo ""
        echo "--- Pod Status ---"
        echo "Pod: $POD_NAME"
        echo "Phase: $POD_PHASE"
        echo "Ready: $POD_READY"
        echo "Restarts: $RESTARTS"
        exit 0
        ;;
esac

# Call health endpoint using a temporary curl pod
# Use --quiet to suppress pod lifecycle messages
HEALTH_BODY=$(kubectl run health-check-$$ --image=curlimages/curl --rm -i --restart=Never --quiet --namespace="$NAMESPACE" -- \
    curl -s --max-time 5 "${SERVICE_URL}/health" 2>/dev/null || echo '{"status":"error","message":"connection failed"}')

# Determine health status from response
if echo "$HEALTH_BODY" | grep -q '"status":"ok"'; then
    HEALTH_STATUS="healthy"
    HTTP_CODE="200"
elif [[ "$HEALTH_BODY" == *"connection failed"* ]]; then
    HEALTH_STATUS="unreachable"
    HTTP_CODE="0"
else
    HEALTH_STATUS="unhealthy"
    HTTP_CODE="non-200"
fi

# Output results
echo "=== FastAPI Health Check ==="
echo ""
echo "Service: $SERVICE"
echo "Health Status: $HEALTH_STATUS"
echo ""
echo "--- Pod Status ---"
echo "Pod: $POD_NAME"
echo "Phase: $POD_PHASE"
echo "Ready: $POD_READY"
echo "Restarts: $RESTARTS"
echo ""
echo "--- HTTP Health ---"
echo "Endpoint: ${SERVICE_URL}/health"
echo "HTTP Status: $HTTP_CODE"
echo "Response: $HEALTH_BODY"
