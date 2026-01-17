# Architecture Decisions

> **Template for documenting architectural patterns and design decisions.**
> Copy this file to `.claude/domain/architecture.md` in your service and customize.

---

## Service Architecture Overview

**Pattern**: [e.g., FastAPI microservices, monolithic Django, serverless functions]
**Communication**: [e.g., HTTP/REST, gRPC, async message queues, GraphQL]
**Data Storage**: [e.g., PostgreSQL, MongoDB, Redis, S3]
**Deployment**: [e.g., Kubernetes, Docker Compose, AWS Lambda]

---

## System Context

### This Service

**Name**: [Service Name]
**Purpose**: [What this service does in the larger system]
**Primary Responsibilities**:
- [Responsibility 1]
- [Responsibility 2]

### Upstream Dependencies

Services this service depends on:

1. **[Service Name]**
   - Purpose: [What we use it for]
   - Communication: [HTTP, gRPC, message queue]
   - Endpoint(s): [Key endpoints or topics]
   - Failure Mode: [What happens if it's down]

### Downstream Consumers

Services that depend on this service:

1. **[Service Name]**
   - Uses: [What they consume from us]
   - Critical Path: [Yes/No - is this on critical user path]

---

## Architecture Decisions Records (ADRs)

### ADR-001: [Decision Title] (YYYY-MM-DD)

**Status**: [Accepted | Proposed | Deprecated | Superseded]

**Context**:
- [What problem needed solving]
- [Constraints or requirements]
- [Key stakeholders or business drivers]

**Decision**:
We will [description of decision made].

**Rationale**:
- [Reason 1 for this choice]
- [Reason 2 for this choice]
- [How it aligns with requirements]

**Alternatives Considered**:
1. **[Alternative 1]**
   - Pros: [Advantages]
   - Cons: [Disadvantages]
   - Rejected because: [Reason]

2. **[Alternative 2]**
   - Pros: [Advantages]
   - Cons: [Disadvantages]
   - Rejected because: [Reason]

**Consequences**:
- ✅ Positive: [Benefit gained]
- ⚠️ Neutral: [Trade-off accepted]
- ❌ Negative: [Cost incurred]

**Implementation Notes**:
- [How to implement this decision]
- [What needs to be changed]

**Related Decisions**: [Links to related ADRs]

---

### ADR-002: [Another Decision] (YYYY-MM-DD)

**Status**: [Status]

**Context**: [Problem statement]

**Decision**: [What was decided]

**Rationale**: [Why]

**Consequences**: [Impact]

---

## Design Patterns

### Patterns Used

1. **[Pattern Name]** (e.g., Repository Pattern, Service Layer, CQRS)
   - **Where**: [Which part of codebase]
   - **Purpose**: [Why we use this pattern]
   - **Implementation**: [How it's implemented]
   - **Example**: [File path or code reference]

2. **[Another Pattern]**
   - **Where**: [Location]
   - **Purpose**: [Rationale]

### Patterns to Avoid

- **[Anti-Pattern Name]**: [Why we avoid this]

---

## Code Organization

### Directory Structure

```
service-name/
├── app/
│   ├── api/              # API endpoints (routes)
│   ├── models/           # Database models
│   ├── schemas/          # Pydantic schemas
│   ├── services/         # Business logic layer
│   ├── repositories/     # Data access layer
│   └── core/             # Config, dependencies
├── tests/
│   ├── unit/             # Unit tests
│   ├── integration/      # Integration tests
│   └── e2e/              # End-to-end tests
├── alembic/              # Database migrations
└── scripts/              # Utility scripts
```

### Layer Responsibilities

- **API Layer** (`app/api/`): HTTP request/response handling, validation
  - Depends on: Service layer
  - No direct database access

- **Service Layer** (`app/services/`): Business logic, orchestration
  - Depends on: Repository layer
  - No direct database access (use repositories)

- **Repository Layer** (`app/repositories/`): Data access, ORM queries
  - Depends on: Models
  - Only layer that touches database

- **Models** (`app/models/`): SQLAlchemy models, database schema
  - No dependencies on other layers

---

## Data Flow

### Request Flow

```
Client Request
  ↓
API Endpoint (FastAPI route)
  ↓
Pydantic Schema Validation
  ↓
Service Layer (business logic)
  ↓
Repository Layer (data access)
  ↓
Database
  ↓
← Response (reverse flow)
```

### Event Flow (if applicable)

```
[Triggering Event]
  ↓
Message Queue (Kafka, RabbitMQ, etc.)
  ↓
Event Consumer
  ↓
Service Layer
  ↓
Database/External API
```

---

## Error Handling Strategy

### Error Categories

1. **Client Errors (4xx)**
   - Validation errors → 400 Bad Request
   - Not found → 404 Not Found
   - Unauthorized → 401 Unauthorized
   - Forbidden → 403 Forbidden

2. **Server Errors (5xx)**
   - Unhandled exceptions → 500 Internal Server Error
   - Dependency failures → 503 Service Unavailable
   - Timeouts → 504 Gateway Timeout

### Error Response Format

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable message",
    "details": {
      "field": "validation error details"
    }
  }
}
```

---

## Authentication & Authorization

**Authentication Method**: [JWT, OAuth2, API Keys, etc.]
**Authorization**: [RBAC, ABAC, simple role checks]

**Implementation**:
- Auth handled by: [Middleware, dependency injection, decorator]
- Token storage: [Where tokens are stored]
- Token expiry: [Duration]

---

## Caching Strategy

### What We Cache

1. **[Data Type]**
   - Cache: [Redis, in-memory, CDN]
   - TTL: [Duration]
   - Invalidation: [When cache is cleared]

2. **[Another Data Type]**
   - Cache: [Where]
   - Strategy: [Write-through, write-behind, cache-aside]

---

## Asynchronous Processing

**Async Library**: [asyncio, Celery, etc.]

**Use Cases**:
- [Long-running task type]: Handled by [worker queue]
- [Background job type]: Triggered by [event/schedule]

**Worker Configuration**:
- Queue: [RabbitMQ, Redis, Kafka]
- Workers: [Number of workers]
- Retry Policy: [Max retries, backoff strategy]

---

## Performance Considerations

### Scalability

**Current Load**: [Requests/second, concurrent users]
**Bottlenecks**:
- [Known bottleneck]: [Mitigation strategy]

**Scaling Strategy**:
- Horizontal: [Can scale by adding instances]
- Vertical: [Resource limits]

### Optimization Techniques

1. **Database**
   - Connection pooling: [Pool size]
   - Query optimization: [N+1 prevention, eager loading]
   - Indexing: [Critical indexes documented in schema.md]

2. **API**
   - Rate limiting: [Limits per endpoint]
   - Pagination: [Default page size]
   - Response compression: [gzip enabled]

---

## Security Practices

### Input Validation

- All inputs validated via [Pydantic schemas, validators]
- SQL injection prevented by [ORM parameterization]
- XSS prevented by [response sanitization]

### Secrets Management

- Secrets stored in: [Environment variables, Kubernetes secrets, Vault]
- Never committed to git
- Rotation policy: [How often secrets rotate]

### Security Headers

- CORS: [Configuration]
- CSP: [Content Security Policy]
- HTTPS: [Enforced in production]

---

## Testing Strategy

**Coverage Target**: [e.g., 80%+ line coverage]

**Test Levels**:
1. **Unit Tests**: Test individual functions/methods in isolation
2. **Integration Tests**: Test service layer + repository + database
3. **E2E Tests**: Test full API endpoints

**Mocking Strategy**:
- External APIs: Always mocked in unit tests
- Database: Use test database in integration tests
- Time/randomness: Mocked for determinism

---

## Deployment Architecture

**Environment**:
- Local: [Docker Compose, Devspace]
- Staging: [Kubernetes cluster details]
- Production: [Kubernetes cluster details]

**CI/CD Pipeline**:
1. Lint (ruff)
2. Type check (mypy)
3. Unit tests
4. Integration tests
5. Build Docker image
6. Push to registry
7. Deploy to [environment]

**Rollback Strategy**: [How to rollback bad deployments]

---

## Monitoring & Observability

### Metrics

- **Request Rate**: [How measured]
- **Error Rate**: [Threshold for alerts]
- **Latency**: [P50, P95, P99 targets]

### Logging

- **Log Level**: [INFO in prod, DEBUG in dev]
- **Log Format**: [JSON structured logging]
- **Log Destination**: [CloudWatch, Elasticsearch, etc.]

### Tracing

- **Tool**: [OpenTelemetry, Jaeger, etc.]
- **Trace Context**: [Propagated across services]

### Alerts

- **Critical**: [Database down, error rate >5%]
- **Warning**: [High latency, elevated error rate]

---

## Dependencies

### Core Libraries

- **FastAPI**: [Version] - Web framework
- **SQLAlchemy**: [Version] - ORM
- **Alembic**: [Version] - Migrations
- **Pydantic**: [Version] - Validation
- **[Library]**: [Version] - [Purpose]

### Update Policy

- Security patches: Applied immediately
- Minor versions: Reviewed quarterly
- Major versions: Planned upgrades with testing

---

## Future Improvements

### Planned

- [ ] [Improvement]: [Why and when]
- [ ] [Feature]: [Business justification]

### Under Consideration

- [ ] [Idea]: [Needs research/approval]

---

**Last Updated**: [YYYY-MM-DD]
**Maintainer**: [Your Name/Team]

*Update this file when making architectural changes, adding ADRs, or changing patterns.*
