# Python Development Patterns

Universal best practices for writing clean, maintainable Python code.

---

# Code Quality Principles

## 🚫 Critical Rules - NEVER Do These

### 1. NEVER Use `noqa` or `type: ignore` Suppressions

**Always fix the root cause of linter/type warnings.** Suppressions hide problems.

**Only exception:** Security test fixtures with intentional violations need justification:
```python
test_paths = ["/etc/passwd"]  # noqa: S108 - intentional for security test
```

**Common scenarios and fixes:**

**UUID Type Confusion with SQLAlchemy:**
```python
# ❌ WRONG
statement = select(Model).where(Model.id == record_id)  # type: ignore[arg-type]

# ✅ CORRECT - Option 1: Cast to PostgreSQL UUID
from sqlalchemy import cast as sa_cast
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

statement = select(Model).where(Model.id == sa_cast(record_id, PG_UUID))

# ✅ CORRECT - Option 2: Fix column type definition
class Model(SQLModel, table=True):
    id: UUID = Field(sa_column=Column(PG_UUID(as_uuid=True), primary_key=True))
```

**Cloud SDK Types:**
```python
# ❌ WRONG
def process(blob: object):  # type: ignore[attr-defined]
    name = blob.name

# ✅ CORRECT
from cloud_provider.storage import BlobProperties

def process(blob: BlobProperties):
    name = blob.name
```

### Approved Upstream Exceptions

These upstream typing gaps require `# type: ignore` suppressions. Each MUST include a comment citing the upstream issue. Remove when upstream fixes land.

**SQLModel `Field()` with `sa_type`/`sa_column` kwargs:**
```python
# SQLModel mypy plugin doesn't generate overloads for sa_type/sa_column.
# Upstream: https://github.com/fastapi/sqlmodel/issues/896
id: UUID = Field(sa_type=PG_UUID(as_uuid=True))  # type: ignore[call-overload]
```

**TaskIQ `on_event()` decorator:** RESOLVED — use `TaskiqEvents.WORKER_STARTUP` enum instead of raw strings. No `type: ignore` needed.

**SQLAlchemy AsyncSession proxy methods:**
```python
# AsyncSession.flush() not fully typed in SQLAlchemy's async proxy layer.
# Upstream: https://github.com/sqlalchemy/sqlalchemy/issues/XXX
await session.flush()  # type: ignore[attr-defined]
```

### 2. NEVER Create Custom Constants for Stdlib/Dependency Values

**Always check stdlib and existing dependencies BEFORE creating custom constants.**

```python
# ❌ WRONG
HTTP_TOO_MANY_REQUESTS = 429
CACHE_TTL_SECONDS = 86400

# ✅ CORRECT
from http import HTTPStatus
from datetime import timedelta

# Use HTTPStatus.TOO_MANY_REQUESTS (value is 429)
# Use timedelta(hours=24).total_seconds() for TTL
```

**Check these sources first:**
1. **Stdlib modules:** `http.HTTPStatus`, `datetime.timedelta`, `os.*`, `signal.*`
2. **Project dependencies:** Check what's already imported
3. **Only then:** Create custom constant if truly novel

### 3. NEVER Add Dependencies Without Exhausting Existing Solutions

**Before adding a new dependency, verify:**
1. Can stdlib handle this? (`json`, `datetime`, `pathlib`, `hashlib`, etc.)
2. Is functionality already in project dependencies? (`pydantic`, `sqlalchemy`, etc.)
3. Can existing dependency be used differently?

**New dependencies require:**
- Strong justification (stdlib/existing can't solve it)
- Maintenance status check
- Security review
- License compatibility

## Keep It Simple (KISS)

**Default to the simplest solution that works:**
- Solve the immediate problem, not hypothetical future ones
- Three similar lines of code > premature abstraction
- Simple duplication > complex DRY extraction
- Local variables > state management for simple cases
- Direct code > configuration-driven for one-off uses
- Inline logic > extracted function (for truly simple cases)

**Question complexity at every level:**
- Is this review proportional to the change size?
- Does this pattern/abstraction earn its weight?
- Can this be done more simply?
- Would a junior developer understand this easily?

**Red flags for over-engineering:**
- Adding configuration for things that rarely/never change
- Creating abstractions before you have 3+ use cases
- Using design patterns without clear, demonstrable benefit
- Adding features "for later" that aren't currently requested
- Making code "more flexible" without specific requirements
- Building frameworks when libraries exist
- Premature optimization without profiling data

**When complexity IS justified:**
- Clear, demonstrated need (not hypothetical)
- Simplifies multiple existing use cases (not future ones)
- Reduces actual duplication (not potential duplication)
- Makes code clearer (not just "more flexible")

## DRY Guidelines - When to Extract Duplicate Patterns

**Pattern extraction thresholds:**
- **2 occurrences:** Consider extraction if complex (>10 lines)
- **3 occurrences:** MUST extract (no exceptions)
- **Simple patterns (<5 lines):** Can wait until 3-4 occurrences

**Solution patterns:**
- Async context manager (`__aenter__`, `__aexit__`)
- Helper methods for repeated logic
- Decorators for cross-cutting concerns

## Prefer Built-ins and Libraries

**Default to using existing solutions:**
- Use standard library functions over custom implementations
- Use well-maintained libraries for common problems (date handling, parsing, validation, crypto, etc.)
- Don't suffer from NIH (Not Invented Here) syndrome
- Favor battle-tested code over writing it ourselves

**When custom implementations ARE justified:**
- No suitable library exists for the specific use case
- Library is unmaintained or has known security vulnerabilities
- Performance critical path where library is demonstrably insufficient (profile first!)
- Truly unique requirements that no library addresses
- Library adds significant dependency weight for a trivial use case

**Requirements for custom implementations:**
- Must document in code comments WHY custom over library
- Must include comprehensive tests (edge cases, error conditions)
- For performance reasons, must include benchmarks proving necessity
- Should be reviewed more thoroughly than library usage

**Examples of what to prefer:**

**Backend (Python):**
- Date/time: `datetime`, `dateutil` (not custom parsing)
- JSON: `json`, `orjson`, Pydantic (not custom parsers)
- UUIDs: `uuid` module (not time-based concatenation)
- Crypto: `bcrypt`, `cryptography`, `hashlib` (NEVER custom crypto)
- Async: `asyncio`, `aiofiles`, `httpx` (not blocking equivalents)

**Red flags to question:**
- Custom date parsing or formatting
- Custom UUID generation
- Custom JSON parsing
- Custom cryptography or hashing (for passwords)
- Custom validation that duplicates library features
- Custom retry/backoff logic
- Custom debouncing/throttling

# Python & Pydantic Conventions

**Strict ruff configuration patterns:**

## Type Annotations

- **All functions need return types**: Including test methods (`-> None`)
- **Avoid `Any` in annotations**: Use `object` for generic catch-all types (ANN401)
- **List variance:** `list[SubType]` cannot be assigned to `list[Union[...]]`. Use explicit annotation
- **Pydantic ValidationInfo**: Import directly from `pydantic`, not submodules
  ```python
  from pydantic import Field, ValidationInfo, field_validator

  @field_validator("field_name")
  @classmethod
  def validate_field(cls, value: str, info: ValidationInfo) -> str:
      ...
  ```

## PEP 563 and FastAPI Dependencies

**Never use `from __future__ import annotations` in modules that define:**
- `Annotated[Type, Depends(factory)]` type aliases
- Dependency factory functions with nested `Depends()` in signatures

**Safe to use PEP 563 in:**
- Route files that only import/use dependency aliases
- Model files
- Service files
- Test files

**Reason**: FastAPI's dependency injection evaluates annotations at runtime. PEP 563 converts them to strings, breaking Pydantic's TypeAdapter resolution for nested dependencies.

```python
# ❌ WRONG - PEP 563 breaks dependency resolution
from __future__ import annotations
from typing import Annotated
from fastapi import Depends

SessionDep = Annotated[AsyncSession, Depends(get_session)]  # Becomes string!

# ✅ CORRECT - No PEP 563 in dependency-defining modules
from typing import Annotated
from fastapi import Depends

SessionDep = Annotated[AsyncSession, Depends(get_session)]  # Evaluated at runtime
```

**Files that must NOT use PEP 563:**
- `core/auth.py` (defines `CurrentUserFromHeaders`, `CurrentUserDep`)
- `core/tenants.py` (defines `TenantDep`)
- `core/permissions.py` (defines `RequireOwner`, `RequireAdmin`, `RequireMember`)
- `db/session.py` (defines `SessionDep`)
- Any API file that defines `Annotated[..., Depends(...)]` inline

**For TYPE_CHECKING imports without PEP 563**, use string literals:
```python
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey

# Use string literal for type hints
def get_key() -> "RSAPublicKey | None":
    ...
```

## Enums

- **Use `StrEnum` for string enums** (UP037):
  ```python
  from enum import StrEnum

  class MyEnum(StrEnum):  # ✅ Correct
      VALUE = "value"

  class MyEnum(str, Enum):  # ❌ Outdated pattern
      VALUE = "value"
  ```

## Error Handling

- **Store error messages in variables** (EM101):
  ```python
  # ✅ Good
  msg = "Invalid input"
  raise ValueError(msg)

  # ❌ Bad
  raise ValueError("Invalid input")
  ```

- **Chain exceptions properly** (TRY003):
  ```python
  try:
      UUID(value)
  except ValueError as err:
      msg = "Must be a valid UUID"
      raise ValidationError(msg) from err  # Preserve traceback
  ```

## Constants Over Magic Values

- **Extract magic numbers/strings to constants** (PLR2004):
  ```python
  # ✅ Good
  MAX_NAME_LENGTH = 80
  if len(value) > MAX_NAME_LENGTH:
      msg = f"Name must be {MAX_NAME_LENGTH} characters or less"

  # ❌ Bad
  if len(value) > 80:
      raise ValueError("Name must be 80 characters or less")
  ```

## Test Patterns

- **Combine nested context managers** (SIM117):
  ```python
  # ✅ Good - Single parenthesized with
  with (
      patch.object(service, "method1"),
      patch.object(service, "method2"),
      pytest.raises(ValueError),
  ):
      await service.do_something()

  # ❌ Bad - Nested with statements
  with patch.object(service, "method1"):
      with patch.object(service, "method2"):
          with pytest.raises(ValueError):
              await service.do_something()
  ```

- **Return type annotations on all test methods**:
  ```python
  @pytest.mark.asyncio
  async def test_something(self) -> None:  # ✅ Add -> None
      ...
  ```

- **Use `object` for mock side effects** (ANN401):
  ```python
  def side_effect(*_args: object, **_kwargs: object) -> object:  # ✅
      return mock_value

  def side_effect(*_args: Any, **_kwargs: Any) -> Any:  # ❌
      return mock_value
  ```

## Security Test Patterns

When testing security validations, use `noqa` comments for intentional violations:

```python
absolute_paths = [
    "/etc/passwd",
    "/tmp/malicious.ova",  # noqa: S108 (hardcoded /tmp path)
]

test_password = "password"  # noqa: S105 (test fixture)
```

# Test Architecture Principles

## Separation of Concerns

**Global fixtures should be minimal and self-contained:**
- Base fixtures provide only essential setup
- Domain-specific fixtures extend base fixtures with additional configuration
- Never add features to global fixtures if only needed by a subset of tests
- Test files can override inherited fixtures to compose the setup they need

**Example Structure:**
```python
# Global fixture - minimal setup
@pytest.fixture
async def api_client(async_session):
    # Only essential setup
    async_session.add(Organization(id=ORG_ID))
    async_session.add(User(id=USER_ID))
    await async_session.commit()
    yield TestClient(app)

# Domain-specific fixture - extends base
@pytest.fixture
async def api_client_with_resources(api_client, async_session):
    # Adds domain-specific configuration
    resource = Resource(id=RESOURCE_ID, org_id=ORG_ID)
    async_session.add(resource)
    await async_session.commit()
    yield api_client

# Test file overrides to compose requirements
@pytest.fixture
def api_client(api_client_with_resources):
    """All tests in this file need resource setup."""
    return api_client_with_resources
```

## Database Data Strategy

**NEVER mock database calls. Put data in the database.**

```python
# ❌ WRONG
@pytest.fixture
def api_client(mocker):
    mocker.patch("app.db.get_resource", return_value=mock_resource)
    yield TestClient(app)

# ✅ CORRECT
@pytest.fixture
async def api_client(async_session):
    # Create real database records
    resource = Resource(id=RESOURCE_ID, org_id=ORG_ID)
    async_session.add(resource)
    await async_session.commit()
    yield TestClient(app)
```

**Why this matters:**
- Database mocks hide integration bugs
- Foreign key constraints, triggers, and database features don't run with mocks
- Real data tests the actual query logic
- Only mock external services (cloud SDKs, message queues, HTTP clients)

## Fixture Isolation Problems

**Common pitfall:** Adding setup to global fixtures breaks unrelated tests.

**Symptom:** Tests that previously passed now fail because they see unexpected data.

**Solution:** Move specific setup to domain-specific fixture, use fixture override pattern.

## Public vs Private Methods

**Tests should ONLY mock/reference public APIs.**

```python
# ❌ WRONG
mocker.patch("app.services.MyService._internal_helper")

# ✅ CORRECT
mocker.patch("app.services.MyService.public_method")
```

**Why:**
- Private methods (prefix `_`) are implementation details
- Tests coupling to private methods break when refactoring internals
- Public methods are the contract - tests should validate the contract
- If you need to mock a private method, it should probably be public or refactored

**When changing method visibility (private → public):**
1. Update the method name (remove `_` prefix)
2. Update ALL test mocks/references to use the new public name
3. Document the method as part of the public API

# Async Optimization Patterns

## Identifying N+1 Async Patterns

**Anti-pattern:** Serial async calls in a loop
```python
# ❌ BAD: N+1 async calls
results = []
for item in items:
    result = await async_operation(item)  # Each call waits for previous
    results.append(result)
```

**Pattern:** Parallelize with asyncio.gather
```python
# ✅ GOOD: All calls run concurrently
tasks = [async_operation(item) for item in items]
results = await asyncio.gather(*tasks)
```

**Common scenarios to check:**
- Fetching related records from database (though consider using joinedload)
- Making multiple API calls to external services
- Processing multiple files/blobs in cloud storage

**When to parallelize:**
- Operations are independent (no shared mutable state)
- Order doesn't matter or can be preserved via result mapping
- External I/O bound operations (network, database, file system)
- Not CPU-intensive work (use thread/process pools for that)

# Security Validation Testing

## Minimum Standards for Path/Input Validation

For security-critical fields (filenames, paths, user inputs):

**Minimum 20+ test cases covering:**

### 1. Path Traversal (5+ tests)
- Forward slash `/`
- Backslash `\\`
- Parent directory `..`
- Relative paths `./`, `../..`
- Absolute paths `/etc/passwd`, `C:\Windows\`

### 2. Hidden Files (2+ tests)
- Dot prefix `.hidden`
- Multiple leading dots `..hidden`

### 3. Character Ranges (5+ tests)
- Non-ASCII characters
- Control characters (null byte, etc.)
- Character below printable range (< chr 32)
- First printable character (chr 32, space)
- Character above printable range (>= chr 127)

### 4. Boundary Conditions (4+ tests)
- Empty string
- Whitespace-only (becomes empty after strip)
- Max length (e.g., 1024 chars)
- Over max length (e.g., 1025 chars)

### 5. Valid Cases (4+ tests)
- Simple alphanumeric
- Spaces
- Dashes and underscores
- Special chars (parens, brackets, etc.)

**Document security threats in test docstrings:**
```python
def test_reject_parent_directory_reference(self):
    """Parent directory reference (..) should be rejected (prevents path traversal)."""
    with pytest.raises(ValidationError, match="parent directory"):
        validate_filename("../../etc/passwd")
```

# Service Layer Principles

## When to Extract Business Logic

**Extract to service layer when:**
- Helper method appears in 2+ endpoints → Extract immediately
- Endpoint has 3+ distinct responsibilities → Extract to service
- Business logic mixes with HTTP concerns → Extract to service

## What Counts as Business Logic?

**Service Layer:**
- Iteration loops (`for`, `while`)
- Conditional branching beyond error handling (`if` for business rules)
- Data transformation (parsing, formatting, aggregation)
- Calculations, algorithms
- Workflow orchestration (calling multiple operations)
- Security checks (authorization, validation)

**API Layer:**
- Query parameter extraction
- Exception → HTTP status translation
- Request/response serialization
- Routing and endpoint registration

**Benefits:**
- Business logic testable independently of web framework
- No HTTP mocking needed in service tests
- Service reusable by multiple endpoints, background tasks, CLI
- Clear separation of concerns

# Test Suite Verification

## Post-Implementation Checklist

**ALWAYS run full test suite, not just changed files.**

**Why run all tests:**
- Fixture changes affect tests across entire project
- Shared utilities, base classes, models impact many test files
- Database schema changes affect unrelated test modules
- Import side effects can break distant tests

**Exit criteria:**
- All tests passing
- Coverage report shows expected coverage levels
- Zero failures in any test file
- If any test fails: investigate root cause before declaring done

## Test Coverage Requirements

**API Endpoints (90%+ coverage):**
- Happy path for each endpoint
- All exception handlers tested (mock only the SOURCE, never inside handler)
- Generic `except Exception` fallback
- Each error → HTTP status translation
- Query parameter validation
- Security boundaries (cross-org access attempts)

**Service Layer (90%+ coverage):**
- Public method happy paths
- Private method edge cases (malformed input, partial failures)
- Business rule validation
- Security checks
- Async optimization paths (parallel operations)

**Models (95%+ coverage):**
- All validators tested
- Edge cases for security validators (20+ test cases as listed above)

# Shared Constants Location

**Constants that multiple layers need:**

```python
# ✅ CORRECT - Shared location
# app/models/constants.py
from cloud_provider.storage import BlobPermissions

READ_ONLY_PERMS = BlobPermissions(read=True)
UPLOAD_PERMS = BlobPermissions(create=True, write=True)
SAS_URL_EXPIRY_MINUTES = 60
CACHE_TTL_SECONDS = 3600

# Both service and other layers import from here
from app.models.constants import READ_ONLY_PERMS, SAS_URL_EXPIRY_MINUTES
```

**Guideline:**
- Configuration constants → `models/constants.py` or domain-specific constants module
- Business constants → Service layer
- HTTP constants → API layer (status codes, headers)

# Test Mocking Best Practices

## Mocking Instance Methods

```python
# ❌ WRONG - Requires type: ignore suppression
obj._method = mock_func  # type: ignore[method-assign]

# ✅ CORRECT - No suppression needed
mocker.patch.object(obj, "_method", mock_func)
```

**Why:** pytest-mock's `patch.object()` properly handles the mock assignment while respecting the type system.

## Unused Test Parameters

```python
# ❌ WRONG
def helper(param: str) -> None:  # noqa: ARG002

# ✅ CORRECT
def helper(_param: str) -> None:  # Underscore prefix signals intentionally unused
```

## Exception Handler Testing - CRITICAL

**NEVER mock inside exception handlers. Mock the SOURCE of the exception, test the handler.**

```python
# ❌ WRONG - Mocks the fallback inside except block
mocker.patch.object(client, "fetch", side_effect=Error())
mocker.patch.object(cache, "get_stale", return_value=data)  # Don't mock this!

# ✅ CORRECT - Only mock external service, test actual handler
async def test_fallback(async_session):
    # Put real data in database/cache
    async_session.add(CachedData(key="test", value="cached"))
    await async_session.commit()

    # Mock only external service that fails
    with patch.object(client, "fetch", side_effect=Error()):
        result = await service.operation()  # Handler runs for real
    assert result == "cached"  # Verify fallback worked
```

## When Bare Exception Catches Are Acceptable

**Valid Pattern:** Non-critical operations that must not interrupt critical paths

```python
try:
    await self._save_checkpoint(...)  # Best-effort, non-critical
except Exception:  # noqa: BLE001 - Checkpoint saves are non-critical, operation must continue
    LOGGER.warning("Failed to save checkpoint", exc_info=True)
```

**Requirements for bare Exception catches:**
1. **Clear justification** in comment explaining WHY bare catch is necessary
2. **Tests verify resilience** - operation continues despite failure
3. **Logged with full context** using `exc_info=True` for debugging
4. **Non-critical operation** - failure doesn't compromise core functionality

**Common valid use cases:**
- Best-effort checkpoint/progress saves during long operations
- Telemetry/metrics collection (don't break app if metrics fail)
- Background cleanup tasks (cache eviction, temp file deletion)
- Optional feature enhancement (don't fail if enhancement unavailable)

**Invalid use cases:**
- Core business logic (catch specific exceptions instead)
- Data validation (need to know what failed)
- Database operations (catch specific DB exceptions)
- API calls (catch HTTP/network exceptions specifically)

# Suppression Strategy

## Default: Fix Root Cause, Never Suppress

**The Rule:** Suppressions hide problems. Always fix the root cause first.

When you encounter a linter/type checker warning:
1. **First:** Understand what the tool is warning about
2. **Second:** Fix the code to eliminate the warning
3. **Last Resort:** If truly impossible to fix, add suppression with justification

## Valid Suppression Scenarios

Only add suppressions when ALL these conditions are met:
- ✅ Intentional design decision (not a workaround)
- ✅ Clear justification comment explaining WHY
- ✅ Tests verify the behavior being suppressed
- ✅ No way to fix the root cause

# Database & Async Patterns

## Async Context Manager Anti-Pattern

**DON'T:** Return a service created within an async context manager

```python
# ❌ WRONG - Service used after context exit
async def _get_service(self) -> MyService:
    async with db_session() as session:
        return MyService(session, self._other_dep)
    # session is closed here, but service still holds reference

# ✅ CORRECT - Service created and used within same context
async with db_session() as session:
    service = MyService(session, self._other_dep)
    await service.complete_operation(...)
```

**Why:** The service holds a reference to the session. If created outside the context where it's used, the session may be closed or committed before the service operates on it.

## N+1 Database Session Pattern

**Problem:** Creating a new database session for every operation

```python
# ❌ WRONG - Many sessions created
for item in items:
    await self._process_with_new_session(item)

# ✅ CORRECT - Single session per logical operation
async with db_session() as session:
    service = MyService(session)
    for item in items:
        await service.process(item)
```

**Impact:**
- Reduces connection pool churn
- Maintains transaction boundaries
- Prevents inconsistent state
- Especially critical for long-running operations

## Polling and State Update Throttling

**Pattern:** Explicitly define throttle constants for long-running operations

```python
# ✅ CORRECT - Make throttling explicit and central
POLLING_UPDATE_THROTTLE = 10  # Update every 10 polls (5 minutes at 30s interval)

# Then use consistently:
if poll_count % POLLING_UPDATE_THROTTLE == 0:
    await self._save_checkpoint(...)
    await service.update_progress(...)
```

**Why:**
- Makes intent clear
- Centralizes configuration
- Prevents excessive database writes
- Critical for long-running operations

## Protected Attribute Access

**DON'T:** Use suppressions to hide protected attribute access

```python
# ❌ WRONG - Suppression hides encapsulation violation
await self._emitter._internal.emit(...)  # noqa: SLF001

# ✅ CORRECT - Create public method
# In EventEmitter class:
async def emit_event(self, event_name: str, data: str, namespace: str) -> None:
    """Public method for emitting events."""
    try:
        await self._internal.emit(event_name, data, namespace=namespace)
    except Exception:
        LOGGER.debug("Failed to emit event", exc_info=True)

# Usage - no suppression needed:
await self._emitter.emit_event("event", msg, namespace=f"/{org_id}")
```

**Benefits:**
- No suppressions
- Proper encapsulation
- Exception handling centralized
- Reusable

## JSONB Access Patterns

**DON'T:** Scatter JSONB access patterns throughout code

```python
# ❌ WRONG - Duplicated pattern
existing = record.metadata.get("state", {}) if record.metadata else {}
parsed = StateModel(**existing) if existing else StateModel()

# ✅ CORRECT - Create helper method
def _get_state(self, record: Record) -> StateModel:
    """Safely extract state from record, handling None cases."""
    if not record.metadata:
        return StateModel()
    state_dict = record.metadata.get("state", {})
    return StateModel(**state_dict) if state_dict else StateModel()

# Usage:
current_state = self._get_state(record)
```

**Benefits:**
- Single source of truth
- Handles edge cases
- Prevents bugs from inconsistent access
- Easier to refactor

# Verification Patterns

## Observability

Check existing instrumentation before recommending:
- OpenTelemetry auto-instruments: Redis, PostgreSQL, HTTP clients, message queues
- Cache libraries have built-in plugins for hit/miss ratios, timing
- Error tracking services capture errors, traces, performance

Only add custom metrics for:
- Business-specific measurements (not infrastructure)
- Metrics not covered by existing instrumentation
- Application-level KPIs

## Cloud SDK Pagination

**Common misconception:** Server-side filtering means bounded iteration

**Reality:** Still loads ALL matching items into memory via async iteration

**Unbounded pattern (loads everything):**
```python
items = [item async for item in client.list_items(filter=prefix)]
# Filters at service, but still yields ALL matching items
```

**Bounded pattern (true pagination):**
```python
pages = client.list_items(filter=prefix).by_page(page_size=100)
page = await pages.__anext__()
items = [item async for item in page]  # Only loads 100 items
next_token = pages.continuation_token
```

**CRITICAL: Continuation Token Pagination**

```python
# ❌ WRONG - O(n) performance
async def list_resources(self, page: int):
    token = None
    for _ in range(page - 1):  # Fetches and discards all previous pages!
        _, token = await service.list_page(token)
    results, _ = await service.list_page(token)
    return results

# ✅ CORRECT - Expose continuation tokens to clients (O(1))
async def list_resources(self, continuation_token: str | None):
    results, next_token = await service.list_page(continuation_token)
    return {
        "items": results,
        "next_cursor": next_token  # Client stores and returns this
    }
```

## Database Index Analysis

**Don't recommend indexes speculatively. Verify query patterns first.**

**Process:**
1. Grep for actual query patterns in codebase
2. Read query code to see filter columns and order
3. Check if existing indexes cover the pattern
4. Understand PostgreSQL index prefix usage

**PostgreSQL index prefix rules:**
- Index `(a, b, c)` covers queries filtering on:
  - `WHERE a = ?` ✅
  - `WHERE a = ? AND b = ?` ✅
  - `WHERE a = ? AND b = ? AND c = ?` ✅
- Index `(a, b, c)` does NOT efficiently cover:
  - `WHERE b = ?` ❌ (skips first column)
  - `WHERE c = ?` ❌ (skips first two columns)
  - `WHERE b = ? AND c = ?` ❌

**Only recommend new index if:**
- Query pattern exists in code (not hypothetical)
- Existing indexes don't cover it (check prefix rules)
- Table has >10k rows (small tables don't need optimization)
- Profiling shows query is slow (use `EXPLAIN ANALYZE`)

**When to keep existing indexes:**
- Active queries depend on them
- Composite indexes serving multiple query patterns
- Unique constraints (can't remove)

**When to remove indexes:**
- No queries found using them
- Redundant (covered by another index)
- Table is small (<1k rows)

---

This is free and unencumbered software released into the public domain.

For more information, please refer to <http://unlicense.org/>
