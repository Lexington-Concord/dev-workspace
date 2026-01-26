# Edge Cases to Test

Common edge cases to consider when testing software.

## Input Validation

- **Null/None values** - Required vs optional fields
- **Empty strings** - `""` vs `" "` vs `"\t"`
- **Boundary values**:
  - Min/max integers (0, 1, -1, sys.maxsize)
  - Float boundaries (inf, -inf, nan)
  - String lengths (0, 1, at limit, over limit)
  - Empty vs single-item vs large collections
- **Type coercion** - String "123" vs int 123
- **Unicode** - Emoji, special symbols, RTL text
- **SQL injection patterns** - Quotes, semicolons, comments
- **Path traversal** - `../`, `..\\`, encoded sequences

## Date/Time

- **Leap years** - February 29th
- **Month boundaries** - Last day of month
- **Timezone issues** - Aware vs naive datetime
- **Unix epoch** - 1970-01-01 00:00:00
- **Year 2038 problem** - 32-bit timestamp overflow
- **DST transitions** - Spring forward, fall back

## Concurrency

- **Race conditions** - Concurrent writes to same resource
- **Deadlocks** - Circular lock dependencies
- **Timeout edge cases** - Exactly at timeout vs after
- **Resource exhaustion** - Too many connections, files, memory

## Database

- **NULL semantics** - NULL != NULL in SQL
- **Concurrent modifications** - Two updates to same row
- **Transaction boundaries** - Rollback behavior
- **Missing indexes** - Performance on large datasets
- **Foreign key violations** - Cascade deletes

## API/Network

- **Empty request body** - No content-length
- **Large payloads** - Exceeding limits
- **Duplicate query parameters** - `?id=1&id=2`
- **Missing headers** - Required headers absent
- **Timeout scenarios** - Connection, read, write timeouts
- **Retry exhaustion** - All retries failed

## Authentication/Authorization

- **Expired tokens** - Just expired vs long expired
- **Missing credentials** - None vs empty string
- **Invalid token format** - Malformed JWT
- **Permission edge cases** - User with no roles

---

Reference this when writing tests to ensure comprehensive coverage.
