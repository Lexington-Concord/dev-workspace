#!/usr/bin/env bash
set -euo pipefail

# Generate devspace service configuration from services.yaml
# This creates services-generated.yaml which is imported by devspace.yaml
#
# Run this after adding/removing services:
#   ./scripts/generate-service-config.sh
#
# The generated file contains:
#   - Image build definitions for each enabled service
#   - Deployment definitions for each enabled service
#   - Dev mode definitions for each enabled service

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
SERVICES_FILE="$ROOT_DIR/services.yaml"
OUTPUT_FILE="$ROOT_DIR/services-generated.yaml"

if ! command -v yq &> /dev/null; then
  echo "ERROR: yq is required. Install via: brew install yq" >&2
  exit 1
fi

if [ ! -f "$SERVICES_FILE" ]; then
  echo "ERROR: services.yaml not found" >&2
  exit 1
fi

echo "Generating service configuration from services.yaml..."

# Helper: emit extra_env entries from services.yaml into the deployment.
# Replaces the sentinel "__NAMESPACE__" in values with the DevSpace variable.
emit_extra_env() {
  local service_json="$1"
  local extra_env
  extra_env=$(echo "$service_json" | jq -r '.value.extra_env // empty | to_entries[] | @json' 2>/dev/null) || return 0
  if [ -z "$extra_env" ]; then
    return 0
  fi
  echo "$extra_env" | while read -r env_entry; do
    local env_name env_value
    env_name=$(echo "$env_entry" | jq -r '.key')
    env_value=$(echo "$env_entry" | jq -r '.value')
    # Replace __NAMESPACE__ sentinel with DevSpace variable reference
    env_value="${env_value//__NAMESPACE__/\${NAMESPACE\}}"
    cat >> "$OUTPUT_FILE" << ENVEOF
              - name: ${env_name}
                value: "${env_value}"
ENVEOF
  done
}

# Start the output file
cat > "$OUTPUT_FILE" << 'EOF'
# AUTO-GENERATED - Do not edit manually
# Regenerate with: ./scripts/generate-service-config.sh
# Source: services.yaml

version: v2beta1
name: services-config

images:
EOF

# Generate images section
yq -r '.services | to_entries[] | select(.value.enabled == true) | @json' "$SERVICES_FILE" | while read -r service_json; do
  name=$(echo "$service_json" | jq -r '.key')
  path=$(echo "$service_json" | jq -r '.value.path')
  type=$(echo "$service_json" | jq -r '.value.type')

  # Mobile services are not deployed to Kubernetes
  if [ "$type" = "mobile" ]; then
    continue
  fi

  if [ "$type" = "backend" ]; then
    cat >> "$OUTPUT_FILE" << EOF
  ${name}:
    image: ${name}
    dockerfile: ${path}/Dockerfile
    context: ${path}
    skipPush: true
EOF
  elif [ "$type" = "frontend" ]; then
    cat >> "$OUTPUT_FILE" << EOF
  ${name}:
    image: ${name}
    dockerfile: ${path}/docker/Dockerfile
    context: ${path}
    target: dev
    skipPush: true
EOF
  elif [ "$type" = "worker" ]; then
    cat >> "$OUTPUT_FILE" << EOF
  ${name}:
    image: ${name}
    dockerfile: ${path}/Dockerfile
    context: ${path}
    skipPush: true
EOF
  fi
done

# Generate deployments section
cat >> "$OUTPUT_FILE" << 'EOF'

deployments:
EOF

yq -r '.services | to_entries[] | select(.value.enabled == true) | @json' "$SERVICES_FILE" | while read -r service_json; do
  name=$(echo "$service_json" | jq -r '.key')
  path=$(echo "$service_json" | jq -r '.value.path')
  type=$(echo "$service_json" | jq -r '.value.type')
  database=$(echo "$service_json" | jq -r '.value.database // empty')
  hostname=$(echo "$service_json" | jq -r '.value.hostname // empty')

  # Mobile services are not deployed to Kubernetes
  if [ "$type" = "mobile" ]; then
    continue
  fi

  if [ "$type" = "backend" ]; then
    cat >> "$OUTPUT_FILE" << EOF
  ${name}:
    namespace: \${NAMESPACE}
    helm:
      chart:
        name: component-chart
        repo: https://charts.devspace.sh
      values:
        containers:
          - name: api
            image: \${runtime.images.${name}.image}:\${runtime.images.${name}.tag}
            imagePullPolicy: IfNotPresent
            ports:
              - containerPort: 8000
            env:
              - name: POSTGRES_USER
                valueFrom:
                  secretKeyRef:
                    name: postgres-secret
                    key: POSTGRES_USER
              - name: POSTGRES_PASSWORD
                valueFrom:
                  secretKeyRef:
                    name: postgres-secret
                    key: POSTGRES_PASSWORD
              - name: POSTGRES_DB
                value: "${database:-app}"
              - name: APP_NAME
                value: "${name}"
              - name: ENVIRONMENT
                value: \${ENVIRONMENT}
              - name: LOG_LEVEL
                value: \${LOG_LEVEL}
              - name: DATABASE_URL
                value: postgresql+asyncpg://\$(POSTGRES_USER):\$(POSTGRES_PASSWORD)@postgres.\${NAMESPACE}.svc.cluster.local:5432/${database:-app}
EOF
    emit_extra_env "$service_json"
    cat >> "$OUTPUT_FILE" << EOF
            readinessProbe:
              httpGet:
                path: /health
                port: 8000
              initialDelaySeconds: 5
              periodSeconds: 10
            livenessProbe:
              httpGet:
                path: /health
                port: 8000
              initialDelaySeconds: 10
              periodSeconds: 20
        service:
          ports:
            - port: 80
              containerPort: 8000
        ingress:
          ingressClass: traefik
          tls: \${ROOT_DOMAIN}-tls
          rules:
            - host: ${hostname}.\${ROOT_DOMAIN}
              servicePort: 80
EOF
  elif [ "$type" = "frontend" ]; then
    cat >> "$OUTPUT_FILE" << EOF
  ${name}:
    namespace: \${NAMESPACE}
    helm:
      chart:
        name: component-chart
        repo: https://charts.devspace.sh
      values:
        containers:
          - name: app
            image: \${runtime.images.${name}.image}:\${runtime.images.${name}.tag}
            imagePullPolicy: IfNotPresent
            ports:
              - containerPort: 5173
        service:
          ports:
            - port: 80
              containerPort: 5173
        ingress:
          ingressClass: traefik
          tls: \${ROOT_DOMAIN}-tls
          rules:
            - host: ${hostname}.\${ROOT_DOMAIN}
              servicePort: 80
EOF
  elif [ "$type" = "worker" ]; then
    cat >> "$OUTPUT_FILE" << EOF
  ${name}:
    namespace: \${NAMESPACE}
    helm:
      chart:
        name: component-chart
        repo: https://charts.devspace.sh
      values:
        containers:
          - name: worker
            image: \${runtime.images.${name}.image}:\${runtime.images.${name}.tag}
            imagePullPolicy: IfNotPresent
            ports:
              - containerPort: 8080
            env:
              - name: POSTGRES_USER
                valueFrom:
                  secretKeyRef:
                    name: postgres-secret
                    key: POSTGRES_USER
              - name: POSTGRES_PASSWORD
                valueFrom:
                  secretKeyRef:
                    name: postgres-secret
                    key: POSTGRES_PASSWORD
              - name: RABBITMQ_USER
                valueFrom:
                  secretKeyRef:
                    name: rabbitmq-secret
                    key: RABBITMQ_USER
              - name: RABBITMQ_PASSWORD
                valueFrom:
                  secretKeyRef:
                    name: rabbitmq-secret
                    key: RABBITMQ_PASSWORD
              - name: REDIS_PASSWORD
                valueFrom:
                  secretKeyRef:
                    name: redis-secret
                    key: REDIS_PASSWORD
              - name: POSTGRES_DB
                value: "${database:-app}"
              - name: APP_NAME
                value: "${name}"
              - name: ENVIRONMENT
                value: \${ENVIRONMENT}
              - name: LOG_LEVEL
                value: \${LOG_LEVEL}
              - name: DATABASE_URL
                value: postgresql+asyncpg://\$(POSTGRES_USER):\$(POSTGRES_PASSWORD)@postgres.\${NAMESPACE}.svc.cluster.local:5432/${database:-app}
              - name: RABBITMQ_URL
                value: amqp://\$(RABBITMQ_USER):\$(RABBITMQ_PASSWORD)@rabbitmq.\${NAMESPACE}.svc.cluster.local:5672/
              - name: REDIS_URL
                value: redis://:\$(REDIS_PASSWORD)@redis.\${NAMESPACE}.svc.cluster.local:6379/0
EOF
    emit_extra_env "$service_json"
    cat >> "$OUTPUT_FILE" << EOF
            readinessProbe:
              httpGet:
                path: /health
                port: 8080
              initialDelaySeconds: 5
              periodSeconds: 10
            livenessProbe:
              httpGet:
                path: /health
                port: 8080
              initialDelaySeconds: 10
              periodSeconds: 20
        service:
          ports:
            - port: 8080
              containerPort: 8080
EOF

    # Generate scheduler deployment for this worker (same image, scheduler entrypoint)
    cat >> "$OUTPUT_FILE" << EOF
  ${name}-scheduler:
    namespace: \${NAMESPACE}
    helm:
      chart:
        name: component-chart
        repo: https://charts.devspace.sh
      values:
        replicas: 1
        containers:
          - name: scheduler
            image: \${runtime.images.${name}.image}:\${runtime.images.${name}.tag}
            imagePullPolicy: IfNotPresent
            command: ["sh", "scripts/start-scheduler.sh"]
            env:
              - name: RABBITMQ_USER
                valueFrom:
                  secretKeyRef:
                    name: rabbitmq-secret
                    key: RABBITMQ_USER
              - name: RABBITMQ_PASSWORD
                valueFrom:
                  secretKeyRef:
                    name: rabbitmq-secret
                    key: RABBITMQ_PASSWORD
              - name: REDIS_PASSWORD
                valueFrom:
                  secretKeyRef:
                    name: redis-secret
                    key: REDIS_PASSWORD
              - name: APP_NAME
                value: "${name}"
              - name: ENVIRONMENT
                value: \${ENVIRONMENT}
              - name: LOG_LEVEL
                value: \${LOG_LEVEL}
              - name: RABBITMQ_URL
                value: amqp://\$(RABBITMQ_USER):\$(RABBITMQ_PASSWORD)@rabbitmq.\${NAMESPACE}.svc.cluster.local:5672/
              - name: REDIS_URL
                value: redis://:\$(REDIS_PASSWORD)@redis.\${NAMESPACE}.svc.cluster.local:6379/0
            resources:
              requests:
                cpu: "50m"
                memory: "64Mi"
              limits:
                cpu: "200m"
                memory: "256Mi"
        labels:
          app.kubernetes.io/component: scheduler
EOF
  fi
done

# Generate dev section
cat >> "$OUTPUT_FILE" << 'EOF'

dev:
EOF

yq -r '.services | to_entries[] | select(.value.enabled == true) | @json' "$SERVICES_FILE" | while read -r service_json; do
  name=$(echo "$service_json" | jq -r '.key')
  path=$(echo "$service_json" | jq -r '.value.path')
  type=$(echo "$service_json" | jq -r '.value.type')
  dev_port=$(echo "$service_json" | jq -r '.value.dev_port')

  # Mobile services are not deployed to Kubernetes
  if [ "$type" = "mobile" ]; then
    continue
  fi

  if [ "$type" = "backend" ]; then
    cat >> "$OUTPUT_FILE" << EOF
  ${name}:
    namespace: \${NAMESPACE}
    imageSelector: ${name}:dev
    ports:
      - port: "${dev_port}:8000"
    sync:
      - path: ${path}:/app
        excludePaths:
          - .venv
          - .python
          - .git
          - __pycache__
          - "*.pyc"
          - .ruff_cache
          - .mypy_cache
          - .pytest_cache
EOF
  elif [ "$type" = "frontend" ]; then
    cat >> "$OUTPUT_FILE" << EOF
  ${name}:
    namespace: \${NAMESPACE}
    imageSelector: ${name}:dev
    ports:
      - port: "${dev_port}:5173"
    sync:
      - path: ${path}/src:/app/src
      - path: ${path}/public:/app/public
      - path: ${path}/index.html:/app/index.html
        file: true
EOF
  elif [ "$type" = "worker" ]; then
    cat >> "$OUTPUT_FILE" << EOF
  ${name}:
    namespace: \${NAMESPACE}
    imageSelector: ${name}:dev
    ports:
      - port: "${dev_port}:8080"
    sync:
      - path: ${path}:/app
        excludePaths:
          - .venv
          - .python
          - .git
          - __pycache__
          - "*.pyc"
          - .ruff_cache
          - .mypy_cache
          - .pytest_cache
EOF
  fi
done

# Generate hooks section for k3d image import
cat >> "$OUTPUT_FILE" << 'EOF'

hooks:
EOF

yq -r '.services | to_entries[] | select(.value.enabled == true and .value.type != "mobile") | .key' "$SERVICES_FILE" | while read -r name; do
  cat >> "$OUTPUT_FILE" << EOF
  - events: ["after:build:${name}"]
    command: |-
      k3d image import \${runtime.images.${name}.image}:\${runtime.images.${name}.tag} -c \${CLUSTER_NAME} 2>/dev/null || true
EOF
done

# Generate postgres-init-configmap.yaml with databases for all enabled services
INIT_CONFIGMAP="$ROOT_DIR/k8s/postgres-init-configmap.yaml"
cat > "$INIT_CONFIGMAP" << 'EOF'
# AUTO-GENERATED - Do not edit manually
# Regenerate with: ./scripts/generate-service-config.sh
apiVersion: v1
kind: ConfigMap
metadata:
  name: postgres-init
data:
  init.sql: |
    -- Create kratos database if it doesn't exist
    SELECT 'CREATE DATABASE kratos' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'kratos')\gexec
EOF

# Add a CREATE DATABASE line for each unique database (deduplicated via sort -u)
yq -r '.services | to_entries[] | select(.value.enabled == true and .value.database != null) | .value.database' "$SERVICES_FILE" | sort -u | while read -r dbname; do
  cat >> "$INIT_CONFIGMAP" << EOF
    -- Create ${dbname} database if it doesn't exist
    SELECT 'CREATE DATABASE ${dbname}' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '${dbname}')\gexec
EOF
done

echo "Generated: $OUTPUT_FILE"
echo "Generated: $INIT_CONFIGMAP"
echo ""
echo "Services configured:"
yq -r '.services | to_entries[] | select(.value.enabled == true) | "  - \(.key) (\(.value.type))"' "$SERVICES_FILE"
