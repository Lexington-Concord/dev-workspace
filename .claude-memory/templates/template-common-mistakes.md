# Common Mistakes & Lessons Learned

> **Template for documenting bugs, gotchas, and lessons learned.**
> Copy this file to `.claude/domain/common-mistakes.md` in your service and customize.
>
> **Purpose**: Help future developers (and Claude!) avoid repeating mistakes.

---

## Mistake Categories

### Database & Migrations

#### Missing Async/Await on Database Calls

**Problem**: Forgot `await` on async database query, causing runtime errors.

```python
# ❌ WRONG
result = session.execute(query)  # Missing await!

# ✅ CORRECT
result = await session.execute(query)
```

**How to Avoid**:
- Always use `await` with async database operations
- Enable mypy strict mode to catch missing awaits
- Look for `RuntimeWarning: coroutine was never awaited`

**First Occurred**: [YYYY-MM-DD] - [Issue/PR link]

---

#### Adding NOT NULL Column Without Default

**Problem**: Added NOT NULL column to large table without default value, causing migration to fail on production.

**Solution**:
1. Add column as nullable with default
2. Backfill existing rows
3. Add NOT NULL constraint in separate migration

```python
# ❌ WRONG (one migration)
op.add_column('users', sa.Column('email', sa.String(), nullable=False))

# ✅ CORRECT (three migrations)
# Migration 1: Add nullable column with default
op.add_column('users', sa.Column('email', sa.String(), nullable=True, server_default=''))

# Migration 2: Backfill data
# (run UPDATE statement or Python script)

# Migration 3: Add NOT NULL constraint
op.alter_column('users', 'email', nullable=False)
```

**First Occurred**: [YYYY-MM-DD] - [Issue/PR link]

---

#### N+1 Query Problem

**Problem**: Fetching related objects in a loop, causing hundreds of database queries.

```python
# ❌ WRONG (N+1 queries)
users = await session.execute(select(User))
for user in users:
    orders = await session.execute(select(Order).where(Order.user_id == user.id))
    # This runs one query per user!

# ✅ CORRECT (2 queries or 1 with JOIN)
users = await session.execute(
    select(User).options(selectinload(User.orders))
)
# OR use a JOIN to get everything in one query
```

**How to Avoid**:
- Use `selectinload()` or `joinedload()` for relationships
- Monitor query counts in tests
- Use SQLAlchemy query logging in development

**First Occurred**: [YYYY-MM-DD] - [Issue/PR link]

---

### API & Validation

#### Missing Error Messages in Variables (EM101)

**Problem**: Inline error messages in exceptions fail ruff EM101 check.

```python
# ❌ WRONG (ruff EM101 violation)
raise ValueError(f"User {user_id} not found")

# ✅ CORRECT
msg = f"User {user_id} not found"
raise ValueError(msg)
```

**How to Avoid**:
- Always assign error messages to variables before raising
- Run `ruff check` before committing

**First Occurred**: [Pattern documented in PYTHON-PATTERNS.md]

---

#### Using `Any` Instead of `object`

**Problem**: Used `Any` type hint instead of `object`, bypassing type safety.

```python
# ❌ WRONG
def process_data(data: Any) -> None:
    pass  # Type checker won't catch errors

# ✅ CORRECT
def process_data(data: object) -> None:
    pass  # Type checker still active
```

**How to Avoid**:
- Use `object` when you don't know the type
- Reserve `Any` for truly dynamic cases (JSON parsing, etc.)
- Enable mypy's `disallow_any_explicit` in strict mode

**First Occurred**: [Pattern documented in PYTHON-PATTERNS.md]

---

### Pydantic & Validation

#### Missing `ValidationInfo` in `field_validator`

**Problem**: Used old Pydantic v1 validator syntax, causing errors in v2.

```python
# ❌ WRONG (Pydantic v1 style)
@field_validator('email')
def validate_email(cls, value):
    # Missing ValidationInfo parameter
    return value

# ✅ CORRECT (Pydantic v2)
@field_validator('email')
def validate_email(cls, value: str, info: ValidationInfo) -> str:
    return value
```

**How to Avoid**:
- Always include `info: ValidationInfo` parameter
- Follow Pydantic v2 migration guide
- Check PYTHON-PATTERNS.md for current patterns

**First Occurred**: [YYYY-MM-DD] - [Issue/PR link]

---

### Testing

#### Tests Passing Locally, Failing in CI

**Problem**: Tests depend on local environment state (files, env vars, time).

**Common Causes**:
1. Hardcoded file paths (use `tmp_path` fixture)
2. Time-dependent logic (mock `datetime.now()`)
3. Missing test dependencies in requirements
4. Different Python versions

**Solution**:
```python
# ❌ WRONG
def test_file_read():
    with open('/tmp/test.txt') as f:  # Hardcoded path
        pass

# ✅ CORRECT
def test_file_read(tmp_path):
    test_file = tmp_path / 'test.txt'
    test_file.write_text('content')
    with open(test_file) as f:
        pass
```

**How to Avoid**:
- Use pytest fixtures (`tmp_path`, `monkeypatch`)
- Mock time/randomness for determinism
- Run tests in isolated environments (Docker)

**First Occurred**: [YYYY-MM-DD] - [Issue/PR link]

---

### Git & Deployment

#### Force Pushing to Main

**Problem**: Used `git push --force` on main branch, rewriting shared history.

**Consequence**: Other developers lost commits, caused merge conflicts.

**How to Avoid**:
- NEVER force push to main/master
- Use branch protection rules
- If you must rewrite history, use `--force-with-lease`

**First Occurred**: [YYYY-MM-DD] - [Incident]

---

#### Deploying Without Migrating Database First

**Problem**: Deployed new code that expects schema changes before running migrations.

**Consequence**: App crashed because columns didn't exist yet.

**Solution**:
1. Always run migrations BEFORE deploying new code
2. Use backward-compatible migrations
3. Deploy in two phases if breaking change:
   - Phase 1: Deploy code compatible with old and new schema
   - Phase 2: Run migration
   - Phase 3: Deploy code using new schema only

**First Occurred**: [YYYY-MM-DD] - [Incident]

---

### Performance

#### Synchronous I/O in Async Function

**Problem**: Used blocking I/O operations in async functions, blocking the event loop.

```python
# ❌ WRONG (blocks event loop)
async def fetch_data():
    response = requests.get('https://api.example.com')  # Blocking!
    return response.json()

# ✅ CORRECT (async HTTP client)
async def fetch_data():
    async with httpx.AsyncClient() as client:
        response = await client.get('https://api.example.com')
    return response.json()
```

**How to Avoid**:
- Use async libraries: `httpx`, `aiohttp`, `asyncpg`
- Never use `requests`, `psycopg2`, `time.sleep()` in async code
- Use `asyncio.to_thread()` for unavoidable sync operations

**First Occurred**: [YYYY-MM-DD] - [Issue/PR link]

---

### Security

#### Logging Sensitive Data

**Problem**: Accidentally logged user passwords, API keys, or PII.

```python
# ❌ WRONG
logger.info(f"User login: {username} / {password}")  # Leaks password!

# ✅ CORRECT
logger.info(f"User login attempt: {username}")
```

**How to Avoid**:
- Never log passwords, tokens, credit cards
- Use structured logging with field filtering
- Review logs before going to production

**First Occurred**: [YYYY-MM-DD] - [Security audit]

---

## Project-Specific Mistakes

### [Mistake Title]

**Problem**: [What went wrong]

**Root Cause**: [Why it happened]

**Solution**: [How to fix it]

**How to Avoid**: [Prevention strategy]

**Example**:
```python
# ❌ WRONG
[bad code]

# ✅ CORRECT
[good code]
```

**First Occurred**: [YYYY-MM-DD] - [Link to issue/PR]

---

## Anti-Patterns

### Using `except Exception` Without Logging

**Problem**: Silently swallowing exceptions makes debugging impossible.

```python
# ❌ WRONG
try:
    risky_operation()
except Exception:
    pass  # What went wrong? Who knows!

# ✅ CORRECT
try:
    risky_operation()
except Exception as e:
    logger.error(f"Risky operation failed: {e}")
    raise  # Re-raise or handle appropriately
```

---

### Mutable Default Arguments

**Problem**: Using mutable defaults causes shared state bugs.

```python
# ❌ WRONG
def add_item(item, items=[]):
    items.append(item)
    return items
# All calls share the same list!

# ✅ CORRECT
def add_item(item, items=None):
    if items is None:
        items = []
    items.append(item)
    return items
```

---

## Debugging Tips

### When Tests Fail

1. Read the full error message (don't just glance)
2. Check if it's a known issue in this file
3. Run with `-v -s` for full output
4. Add print statements or use debugger
5. Check if test database is clean

### When Production Fails

1. Check logs first (CloudWatch, Elasticsearch)
2. Look for recent deployments/migrations
3. Check monitoring dashboards
4. Review recent code changes
5. Check for known issues in this file

---

## Lessons Learned

### General Principles

1. **Always run tests before pushing**: Saves time catching issues early
2. **Read error messages carefully**: Most contain the solution
3. **Use type hints everywhere**: Catches bugs at development time
4. **Test with production-like data**: Edge cases show up in real data
5. **Document when you fix a bug**: Help future you and teammates

---

**Last Updated**: [YYYY-MM-DD]
**Contributors**: [Team members who added to this doc]

*Add to this file whenever you:*
*- Fix a bug that wasted significant time*
*- Discover a gotcha or edge case*
*- Learn something that would help others*
*- Encounter a pattern that should be avoided*
