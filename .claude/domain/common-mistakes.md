# Common Mistakes & Lessons Learned

> **Purpose**: Help future developers (and Claude!) avoid repeating mistakes.

---

## Code Quality & Testing

### Dismissing Test Failures as "Pre-existing" (2026-01-29)

**Problem**: When tests fail, dismissing them as "pre-existing" or "unrelated to my changes" instead of fixing them.

**Why This Is Wrong**:
- Broken tests indicate broken code - someone needs to fix them
- "Not my problem" attitude leaves technical debt for others
- The codebase should always be in a clean state

**Correct Approach**:
1. If tests fail, flag them to the user
2. Investigate and fix the failures
3. Don't leave a mess behind - clean up what you find

**Example**:
```
# ❌ WRONG attitude
"These 2 failing tests are pre-existing issues unrelated to my changes."

# ✅ CORRECT attitude
"I found 2 failing tests. Let me investigate and fix them."
```

**Lesson**: If it's broken, fix it. Don't rationalize leaving broken tests.

**Source**: Code review feedback

---

### Not Using Available DevSpace Tools (2026-01-29)

**Problem**: Saying "I can't do this, database isn't running" instead of using available DevSpace commands to start infrastructure.

**Why This Is Wrong**:
- DevSpace skills (`/devspace-status`, `devspace dev`) exist to manage infrastructure
- Claiming inability when tools are available wastes time
- Creates unnecessary back-and-forth with user

**Correct Approach**:
1. Check what infrastructure tools are available
2. Use `devspace dev` or relevant skills to start what's needed
3. Don't work harder than necessary - use the tools

**Example**:
```
# ❌ WRONG
"The alembic check requires a running database. I can't proceed."

# ✅ CORRECT
"Let me start the database with devspace dev, then run the migration check."
```

**Lesson**: Use the tools available. Don't declare inability when infrastructure can be started.

**Source**: User feedback

---

## Project-Specific Mistakes

### Contorting Models to Match Migrations (2026-01-29)

**Problem**: When schema drift occurs between models and migrations, modifying the model's `__table_args__` to match what a migration created, instead of using Alembic to generate correct migrations.

**Why This Is Wrong**:
- Models are the source of truth, not migrations
- Hand-editing models to match migration artifacts is backwards
- Creates fragile, confusing model definitions
- Alembic exists to sync DB schema TO models, not the other way around

**Correct Approach**:
1. Keep model definitions clean and semantic
2. Use `alembic revision --autogenerate` to detect drift
3. Let Alembic generate migrations that bring DB in line with models
4. Don't hand-roll constraint names in models to match existing DB

**Example**:
```python
# ❌ WRONG - Contorting model to match migration
class User(SQLModel, table=True):
    __table_args__ = (
        sa.UniqueConstraint("kratos_identity_id", name="uq_app_user_kratos_identity_id"),
        sa.Index("idx_app_user_kratos_identity_id", "kratos_identity_id"),
    )

# ✅ CORRECT - Clean model definition
class User(SQLModel, table=True):
    kratos_identity_id: UUID | None = Field(unique=True, index=True)
# Then use `alembic revision --autogenerate` to fix drift
```

**Lesson**: Models define intent. Alembic syncs DB to models. Never work backwards.

**Source**: User feedback after incorrect schema fix

---

### Sacrificing Quality for Speed (2026-01-30)

**Problem**: When debugging or fixing issues, patching symptoms one-by-one instead of understanding and fixing the root cause. Adding quick hacks to multiple files instead of designing a proper solution.

**Why This Is Wrong**:
- Creates spaghetti code and technical debt
- Each patch creates new edge cases that need more patches
- Leads to inconsistent behavior across the codebase
- Makes the system harder to understand and maintain
- We are building production-ready software, not prototypes

**Correct Approach**:
1. Stop and understand the root cause before writing any fix
2. Research the proper solution (check docs, known issues, patterns)
3. Design a fix that addresses the root cause, not symptoms
4. Apply the fix consistently across all affected areas
5. Test thoroughly before moving on

**Example**:
```
# ❌ WRONG - Patching symptoms
"Port 80 is in use → change to 8080 in this script"
".env not loading → add source .env to this hook"
"Namespace invalid → add validation here"
... repeat for every file that has the same issue

# ✅ CORRECT - Fix root cause
"DevSpace vars with defaults ignore .env files (GitHub #2248).
 Let me understand why and design a solution that works everywhere."
```

**Lesson**: Precision over speed. One proper fix is better than five quick hacks.

**Source**: Debug session feedback

---

### Using skipPush with localRegistry (2026-03-29)

**Problem**: Generated service configs had `skipPush: true`, bypassing the in-cluster local registry. Images got static `:dev` tags, and `imagePullPolicy: IfNotPresent` meant k8s cached the first build forever.

**Why This Is Wrong**:
- `localRegistry: enabled: true` generates unique content-hash tags per build
- `skipPush: true` says "don't push to any registry" — completely bypasses localRegistry
- `imagePullPolicy: IfNotPresent` + static tag = k8s never pulls updates
- The `k3d image import` hooks imported the stale local tag, compounding it

**Correct Approach**: Remove `skipPush`, remove explicit `tags: [dev]`, use `imagePullPolicy: Always`, remove k3d import hooks. localRegistry handles everything.

**Lesson**: If `localRegistry` is enabled, don't fight it with `skipPush`.

**Source**: Cross-project audit (commonwealth-minutes + definitely-not-digimon)

---

### Hardcoded RabbitMQ guest:guest in Generated Configs (2026-03-29)

**Problem**: `generate-service-config.sh` emitted `amqp://guest:guest@rabbitmq...` for worker deployments while the worker-template's own `devspace.yaml` used proper Kubernetes secret refs.

**Why This Is Wrong**:
- The standalone template already does it right with `secretKeyRef`
- The generator should match the template's pattern, not use a weaker one
- Changing the password in the secret left the generated config using the old hardcoded one

**Correct Approach**: Generator emits `secretKeyRef` for RABBITMQ_USER, RABBITMQ_PASSWORD, REDIS_PASSWORD. Compose URLs from secret-injected env vars.

**Lesson**: If the template does it right, the generator must too.

**Source**: Cross-project audit

---

*(Add new mistakes here as they're discovered)*

---

**Last Updated**: 2026-03-29
