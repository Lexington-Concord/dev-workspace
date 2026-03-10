---
title: "Socket.IO Real-Time Events Across Templates"
status: draft
created: 2026-03-09
scope: cross-template
estimated_phases: 6
---

## Context

The workspace has four templates (fastapi, worker, react, mobile) but no real-time communication. When a worker completes a task, clients must poll to discover status changes. The user wants **python-socketio** for real-time events with rooms for multi-tenant isolation.

**Architecture: Shared AsyncRedisManager**

```
Worker (write-only AsyncServer + AsyncRedisManager)
  → sio.emit("task_status_changed", data, room="org:{tenant_id}")
    → AsyncRedisManager handles Redis pub/sub automatically
      → FastAPI (full AsyncServer + same AsyncRedisManager)
        → Delivers to connected clients in room
          → React / React Native clients
```

**Key decisions:**
- `python-socketio` AsyncServer with ASGI mounting on FastAPI (full server)
- `python-socketio` AsyncServer on Worker in **write-only mode** (emit only, no connections)
- Both share `AsyncRedisManager` -- no custom pub/sub code needed
- Rooms keyed by `org:{tenant_id}` for multi-tenant isolation
- JWT auth on Socket.IO `connect` event (FastAPI side only)
- React and React Native both use `socket.io-client` (same package)

---

## Phase 0: Shared Event Contracts (FastAPI Template)

Define Pydantic models for all Socket.IO event payloads. Exposed in the OpenAPI spec so `openapi-typescript` generates TypeScript types for React and Mobile clients.

### Files to create

**`fastapi_template/realtime/contracts.py`**
- Event name constants: `TASK_STATUS_CHANGED`, `TASK_PROGRESS`, `TASK_COMPLETED`, `TASK_FAILED`
- Pydantic models for each event payload:

```python
class TaskStatusEvent(BaseModel):
    """Emitted when a task's status changes."""
    task_id: UUID
    task_name: str
    status: str  # TaskStatus enum value
    total_steps: int | None = None
    completed_steps: int = 0
    status_message: str | None = None
    error_detail: str | None = None
    tenant_id: UUID

class TaskProgressEvent(BaseModel):
    """Emitted on step completion within a running task."""
    task_id: UUID
    completed_steps: int
    total_steps: int | None = None
    status_message: str | None = None

class TaskCompletedEvent(BaseModel):
    """Emitted when a task finishes successfully."""
    task_id: UUID
    task_name: str
    result_url: str | None = None
    tenant_id: UUID

class TaskFailedEvent(BaseModel):
    """Emitted when a task fails permanently."""
    task_id: UUID
    task_name: str
    error_detail: str | None = None
    tenant_id: UUID
```

**`fastapi_template/api/routes/realtime_schemas.py`**
- Read-only endpoint `GET /realtime/events` that returns the event schema catalog
- Uses FastAPI's `response_model` to expose all event models in OpenAPI spec:

```python
class RealtimeEventCatalog(BaseModel):
    """Schema catalog for Socket.IO events. Not called at runtime -- exists to publish event schemas in OpenAPI."""
    task_status_changed: TaskStatusEvent
    task_progress: TaskProgressEvent
    task_completed: TaskCompletedEvent
    task_failed: TaskFailedEvent

@router.get("/realtime/events", response_model=RealtimeEventCatalog)
```

### How clients consume

1. FastAPI serves OpenAPI spec with event models included
2. `openapi-typescript` generates TypeScript types (already used by react-template and mobile-template)
3. Client `useTaskEvents` hook types event callbacks with generated types
4. Worker imports `contracts.py` as a **shared dependency** or duplicates the models (see Phase 2 note)

### Worker access to contracts

Two options (decide during implementation):
- **Option A**: Worker imports from fastapi-template as a dependency (tight coupling)
- **Option B**: Worker duplicates the Pydantic models locally (decoupled, slight duplication)

Recommendation: **Option B** -- worker has its own `realtime/contracts.py` with identical models. The OpenAPI spec is the single source of truth for clients. Worker models validated by integration tests.

### Verification
- [ ] Event models appear in OpenAPI spec (`/openapi.json`)
- [ ] `openapi-typescript` generates usable TypeScript types
- [ ] `ruff check .` + `mypy .` pass

---

## Phase 1: FastAPI Template -- Socket.IO Server

Add python-socketio to the FastAPI template, mounted as an ASGI sub-app.

### Dependencies

Add to `fastapi-template/pyproject.toml`:
```toml
"python-socketio[asyncio]>=5.12.0"
```

### Files to create

**`fastapi_template/realtime/__init__.py`**
- Package init

**`fastapi_template/realtime/server.py`**
- `sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins=...)`
- `sio_app = socketio.ASGIApp(sio)` for mounting
- `@sio.event async def connect(sid, environ, auth)` -- JWT validation using existing `verify_token()` from `core/auth.py`, join room `org:{org_id}`
- `@sio.event async def disconnect(sid)` -- cleanup, leave rooms
- `get_sio()` accessor for use by other modules
- Room join: extract `org_id` from JWT claims or auth dict, call `sio.enter_room(sid, f"org:{org_id}")`

**`fastapi_template/realtime/events.py`**
- `async def emit_to_org(org_id: UUID, event: str, data: BaseModel)` -- calls `data.model_dump(mode="json")` then emits to room `org:{org_id}`
- Uses event contract models from `realtime/contracts.py` for type safety

### Files to modify

**`fastapi_template/main.py`**
- Import `sio_app` from `realtime.server`
- Mount: `app.mount("/ws", sio_app)` (after all routes)
- In lifespan startup: initialize Redis manager if `REDIS_URL` configured
- In lifespan shutdown: close Redis manager

**`fastapi_template/core/config.py`**
- Add `redis_url: str | None = None` (alias: `REDIS_URL`) -- optional, enables real-time
- Add `socketio_cors_origins: str | None = None` -- defaults to `CORS_ALLOWED_ORIGINS`

### Key patterns

- Auth reuse: `connect` handler calls existing `verify_token(auth.get("token"))` from `core/auth.py`
- No new auth system -- Socket.IO uses same JWT as HTTP
- `AsyncRedisManager` only created when `redis_url` is configured (graceful degradation)
- **Shared manager**: This same `AsyncRedisManager` is what makes the worker's write-only emits arrive here
- Socket.IO path: clients connect to `/ws/socket.io/`

### Verification
- [ ] `sio_app` mounts without breaking existing routes
- [ ] Connect with valid JWT → joins correct room
- [ ] Connect with invalid/missing JWT → rejected
- [ ] `ruff check .` + `mypy .` pass

---

## Phase 2: Worker Template -- Write-Only Socket.IO Emitter

Add a write-only `python-socketio` AsyncServer to the worker so it can emit events through the shared `AsyncRedisManager`. No custom pub/sub code needed.

### Dependencies

Add to `worker-template/pyproject.toml`:
```toml
"python-socketio[asyncio]>=5.12.0"
```

### Files to create

**`worker_template/realtime/__init__.py`**
- Package init

**`worker_template/realtime/contracts.py`**
- Duplicate of FastAPI's event contract models (`TaskStatusEvent`, `TaskProgressEvent`, `TaskCompletedEvent`, `TaskFailedEvent`)
- Kept in sync via integration tests against the OpenAPI spec
- Worker emits `model.model_dump(mode="json")` to ensure serialization matches

**`worker_template/realtime/emitter.py`**
- Module-level write-only server: `sio = socketio.AsyncServer(client_manager=AsyncRedisManager(redis_url))`
- `async def init_emitter(redis_url: str)` -- creates the server + manager
- `async def close_emitter()` -- cleanup
- `async def emit_task_event(tenant_id: UUID, event: str, data: BaseModel)` -- calls `sio.emit(event, data.model_dump(mode="json"), room=f"org:{tenant_id}")`
- Emit is fire-and-forget (log errors, don't fail the task)

### Files to modify

**`worker_template/middleware/state_tracking.py`**
- After each `update_task_status()` call (in `post_execute` and `on_error`), call `emit_task_event()` with tenant_id, status, progress
- Import emitter lazily to avoid circular imports
- Wrapped in try/except -- emit failure must never crash the task

**`worker_template/worker.py`**
- In `@broker.on_event("startup")`: call `init_emitter(settings.redis_url)`
- In `@broker.on_event("shutdown")`: call `close_emitter()`

**`worker_template/core/config.py`**
- `redis_url` already exists -- no changes needed

### Key patterns

- **No custom pub/sub** -- `AsyncRedisManager` handles all Redis communication
- Same `AsyncRedisManager` as FastAPI server, so emits arrive at connected clients automatically
- Write-only: worker never accepts Socket.IO connections, only emits
- Graceful degradation: if Redis is down, task still completes (emit logged as warning)

### Verification
- [ ] Emitter initializes on worker startup
- [ ] `sio.emit()` in worker reaches FastAPI's connected clients via shared Redis manager
- [ ] Emit failure doesn't crash the task
- [ ] `ruff check .` + `mypy .` pass

---

## Phase 3: React Template -- Socket.IO Client

Add `socket.io-client` with React context and TanStack Query integration.

### Dependencies

Add to `react-template/package.json`:
```json
"socket.io-client": "^4.8.0"
```

### Files to create

**`src/realtime/SocketContext.tsx`**
- `SocketProvider` component wrapping the app
- Creates `io()` connection on mount with auth token: `io(WS_URL, { auth: { token } })`
- Reconnects when auth state changes (token refresh)
- Provides `socket` instance via React context
- Disconnects on unmount

**`src/realtime/useSocket.ts`**
- `useSocket()` -- returns socket instance from context

**`src/realtime/useTaskEvents.ts`**
- `useTaskEvents(options?: { taskId?: string, onStatusChange?: callback })` -- subscribe to task events
- Listens for `task_status_changed`, `task_progress`, `task_completed`, `task_failed`
- Event callbacks are typed using generated types from `openapi-typescript` (e.g., `TaskStatusEvent`, `TaskCompletedEvent`)
- Calls `queryClient.invalidateQueries()` on relevant query keys when task status changes
- Optional filter by `taskId` for task detail views
- Returns `{ lastEvent, isConnected }`

**`src/realtime/index.ts`**
- Re-exports

### Files to modify

**`src/App.tsx`**
- Wrap with `<SocketProvider>` inside `<AuthProvider>` (needs auth token)
- Only connects when authenticated

**`src/api/client.ts`** or env config
- Add `VITE_WS_URL` env variable (defaults to `VITE_API_URL`)

**`.env.example`** / **`.env.development`**
- Add `VITE_WS_URL=http://localhost:8000`

### Key patterns

- Socket connects to `{VITE_WS_URL}/ws` with `{ auth: { token: getAuthToken() } }`
- Auto-reconnect is built into socket.io-client
- TanStack Query invalidation: when `task_completed` received, invalidate `["tasks"]` query key
- Connection state exposed for UI indicators

### Verification
- [ ] Socket connects when user is authenticated
- [ ] Socket disconnects on logout
- [ ] Task events received and trigger query invalidation
- [ ] Biome lint passes

---

## Phase 4: Mobile Template -- Socket.IO Client

Same pattern as React, adapted for React Native with `expo-secure-store` auth.

### Dependencies

Add to `mobile-template/package.json`:
```json
"socket.io-client": "^4.8.0"
```

### Files to create

**`src/realtime/SocketContext.tsx`**
- Same as React but token from `SecureStore.getItemAsync("auth_token")`
- Auth is `{ auth: { token } }` (Bearer token style, matching mobile API client pattern)
- Handle `AppState` changes: disconnect on background, reconnect on foreground
- Transport: `["websocket"]` only (skip polling for mobile)

**`src/realtime/useSocket.ts`**
- Same as React template

**`src/realtime/useTaskEvents.ts`**
- Same as React template (TanStack Query invalidation)

**`src/realtime/index.ts`**
- Re-exports

### Files to modify

**`app/_layout.tsx`**
- Add `<SocketProvider>` inside `<AuthProvider>` and `<QueryClientProvider>`

**`.env.example`**
- Add `EXPO_PUBLIC_WS_URL=http://localhost:8000`

### Key differences from React

- Token retrieval is async (`SecureStore.getItemAsync`)
- AppState handling for background/foreground lifecycle
- WebSocket-only transport (no HTTP long-polling on mobile)
- No `credentials: "include"` (uses explicit Bearer token)

### Verification
- [ ] Socket connects with SecureStore token
- [ ] Disconnects when app goes to background
- [ ] Reconnects when app comes to foreground
- [ ] Task events trigger query invalidation

---

## Phase 5: Tests

### FastAPI Template Tests

**`tests/unit/test_realtime_server.py`**
- Socket.IO connect with valid JWT → success + correct room
- Socket.IO connect with invalid JWT → rejected
- Socket.IO connect without token → rejected
- `emit_to_org()` sends to correct room only

**`tests/integration/test_realtime_e2e.py`**
- Emit from write-only server → received by full server's connected clients
- Events only reach clients in the correct org room

### Worker Template Tests

**`worker_template/tests/unit/test_emitter.py`**
- `emit_task_event()` calls `sio.emit()` with correct room and data
- Emitter handles Redis connection failure gracefully (logs warning, doesn't raise)
- Init/close lifecycle works correctly

**`worker_template/tests/unit/test_state_tracking_events.py`**
- State transition triggers `emit_task_event()` call
- Event payload contains correct fields (task_id, status, progress, tenant_id)

### React Template Tests

**`src/realtime/__tests__/SocketContext.test.tsx`**
- Provider connects when authenticated
- Provider disconnects on logout
- Reconnects on token change

**`src/realtime/__tests__/useTaskEvents.test.ts`**
- Invalidates queries on task completion
- Filters by taskId when specified

### Mobile Template Tests

- Mirror React tests, adapted for SecureStore mocking

### Verification
- [ ] All template test suites pass
- [ ] `ruff check .` + `mypy .` pass on Python templates
- [ ] Biome lint passes on React template

---

## End-to-End Verification

After all phases:

1. **FastAPI**: Socket.IO server mounts at `/ws` with `AsyncRedisManager`, authenticates via JWT, rooms by org
2. **Worker**: Write-only `AsyncServer` with same `AsyncRedisManager` emits on state transitions
3. **Shared Redis**: Worker's `sio.emit()` automatically reaches FastAPI's connected clients (no custom pub/sub)
4. **React**: Connects via `socket.io-client`, receives events, invalidates TanStack Query cache
5. **Mobile**: Same as React with SecureStore token and AppState handling
6. **Isolation**: Events for org A never reach org B clients (room-based)
7. **Linting**: All templates pass their respective linters with zero violations
