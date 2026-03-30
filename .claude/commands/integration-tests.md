---
description: "Run integration tests for a service (requires cluster infrastructure)"
argument-name: "service"
---

# Integration Tests

Run integration tests that require live infrastructure (PostgreSQL, RabbitMQ, Redis, MinIO).

## Usage

- `/integration-tests` — run for all enabled services
- `/integration-tests minutes-worker` — run for a specific service

## Procedure

1. **Check cluster health**:
   ```bash
   devspace run status
   ```
   If not running, tell the user to start with `devspace dev` or `devspace deploy`.

2. **Determine target service(s)**:
   - If argument given: test that service only
   - If no argument: test all services with a `tests/integration/` directory

3. **Run integration tests** from the host (services must be port-forwarded or accessible):
   ```bash
   cd services/<service>
   uv run pytest -m integration --tb=short -v
   ```

   Or inside the container via DevSpace:
   ```bash
   devspace enter --container <container> \
     --namespace "${NAMESPACE}" \
     --label-selector "app.kubernetes.io/name=<service>" \
     -- uv run pytest -m integration --tb=short -v
   ```

4. **Report results** with pass/fail counts and any failures.

## Container Names by Service Type

| Service type | Container name | Example |
|-------------|---------------|---------|
| backend | `api` | `devspace enter --container api` |
| worker | `worker` | `devspace enter --container worker` |
| frontend | `app` | N/A (no Python tests) |

## Notes

- Integration tests are **excluded by default** (`-m 'not integration'` in pyproject.toml)
- They require real database connections, RabbitMQ, Redis
- `pytest-docker` fixtures in templates can spin up services via docker-compose for local runs
- Coverage thresholds: backend templates target 90%, worker templates target 60% (unit only)
- For worker services, ensure RabbitMQ and Redis pods are healthy before running
- MinIO must have the pipeline bucket created (`ensure-minio-bucket.sh`)
