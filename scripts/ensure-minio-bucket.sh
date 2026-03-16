#!/usr/bin/env bash
set -euo pipefail

# Create the MinIO bucket for pipeline artifacts (idempotent).
# Runs a one-shot Job in the cluster using the mc (MinIO Client) image.

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"
BUCKET="minutes-pipeline"
JOB_NAME="minio-create-bucket"

echo "Ensuring MinIO bucket '${BUCKET}' exists..."

# Delete previous job if it exists (completed jobs linger)
kubectl delete job "$JOB_NAME" -n "$NAMESPACE" --ignore-not-found >/dev/null 2>&1

# Wait for MinIO pod to be ready
echo "Waiting for MinIO to be ready..."
kubectl wait --for=condition=ready pod -l app.kubernetes.io/component=minio -n "$NAMESPACE" --timeout=120s

# Run mc as a one-shot Job
kubectl apply -n "$NAMESPACE" -f - <<EOF
apiVersion: batch/v1
kind: Job
metadata:
  name: ${JOB_NAME}
spec:
  backoffLimit: 3
  ttlSecondsAfterFinished: 60
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: mc
          image: minio/mc:RELEASE.2025-02-21T16-00-46Z
          command:
            - sh
            - -c
            - |
              until mc alias set myminio http://minio.${NAMESPACE}.svc.cluster.local:9000 minioadmin minioadmin; do
                echo "Waiting for MinIO..."
                sleep 2
              done
              mc mb --ignore-existing myminio/${BUCKET}
              echo "Bucket '${BUCKET}' ready."
EOF

# Wait for job completion
kubectl wait --for=condition=complete job/"$JOB_NAME" -n "$NAMESPACE" --timeout=60s
echo "MinIO bucket '${BUCKET}' ready."
