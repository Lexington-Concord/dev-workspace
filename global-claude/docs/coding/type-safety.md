# Type Safety Patterns

Guidelines for type annotations and handling type safety in Python and TypeScript.

## Python Type Safety

### Required Type Annotations

**All functions need:**
- Parameter types
- Return type (including `-> None`)
- Generic types fully specified

```python
# ✅ Good
def get_user(user_id: int) -> User | None:
    ...

async def create_user(data: UserCreate) -> User:
    ...

def process_items(items: list[Item]) -> None:
    ...

# ❌ Bad
def get_user(user_id):  # Missing types
    ...

def process_items(items) -> None:  # Missing parameter type
    ...

async def create_user(data: UserCreate):  # Missing return type
    ...
```

### Avoid `Any`

Use `object` for unknown types, specific types when possible:

```python
# ✅ Preferred
def process_data(data: dict[str, object]) -> None:
    ...

def log_value(value: object) -> None:
    ...

# ❌ Avoid
def process_data(data: Any) -> None:  # Too permissive
    ...
```

### Optional vs None

```python
from typing import Optional

# ✅ Use Optional for nullable returns
def find_user(email: str) -> Optional[User]:
    ...

# ✅ Use | None (Python 3.10+)
def find_user(email: str) -> User | None:
    ...

# ❌ Don't use Any
def find_user(email: str) -> Any:  # Wrong
    ...
```

### Generic Collections

```python
# ✅ Specific types
items: list[Item] = []
mapping: dict[str, User] = {}
ids: set[int] = set()

# ❌ Untyped collections
items: list = []  # What's in the list?
mapping: dict = {}  # Key/value types unknown
```

### Type Narrowing

```python
def process_user(user: User | None) -> str:
    # ✅ Narrow type with guard
    if user is None:
        return "No user"

    # Now mypy knows user is User, not User | None
    return user.email

# ❌ No guard
def process_user(user: User | None) -> str:
    return user.email  # Error: 'None' has no attribute 'email'
```

## TypeScript Type Safety

### Interface vs Type

```typescript
// ✅ Use interface for objects
interface User {
    id: number;
    email: string;
    name?: string;  // Optional
}

// ✅ Use type for unions, primitives, utilities
type UserId = number;
type Status = "active" | "inactive" | "pending";
type UserOrGuest = User | Guest;
```

### Avoid `any`

```typescript
// ✅ Use unknown for truly unknown types
function processData(data: unknown): void {
    if (typeof data === "string") {
        console.log(data.toUpperCase());
    }
}

// ❌ Avoid any
function processData(data: any): void {  // Unsafe
    console.log(data.toUpperCase());
}
```

### Null Safety

```typescript
// ✅ Handle null/undefined explicitly
function getUser(id: number): User | null {
    ...
}

function displayUser(user: User | null): string {
    // Type guard
    if (user === null) {
        return "No user";
    }

    return user.name;  // TypeScript knows user is User here
}

// ❌ Non-null assertion (avoid unless certain)
function displayUser(user: User | null): string {
    return user!.name;  // ❌ Dangerous if user is actually null
}
```

### Array Types

```typescript
// ✅ Specific types
const ids: number[] = [1, 2, 3];
const users: User[] = [];

// Alternative syntax
const ids: Array<number> = [1, 2, 3];

// ❌ any[]
const data: any[] = [];  // Avoid
```

## Type Suppressions

### When to Suppress

**Only suppress when:**
1. External library has incorrect types
2. TypeScript/MyPy limitation (proven bug)
3. Temporary migration step (with plan to fix)

**Never suppress for:**
- Actual type errors in your code
- Missing annotations you should add
- Incorrect typing you can fix

### Python Suppressions

```python
# ✅ Suppression with explanation
def call_external_lib():
    # External library has wrong type hints
    result = third_party.function()  # type: ignore[attr-defined]  # lib bug #123
    return result

# ❌ Blanket suppression
def buggy_code():
    return some_variable  # type: ignore  # No explanation!
```

### TypeScript Suppressions

```typescript
// ✅ Suppression with explanation
const data = externalLibrary.getData();
// @ts-ignore: Library types are incorrect - PR#456 pending
const value = data.unknownProperty;

// ❌ Blanket suppression
// @ts-ignore
const value = data.unknownProperty;  // Why ignored?
```

## Type Checking Commands

### Python (MyPy)

```bash
# Run type checking
mypy .

# Strict mode
mypy --strict .

# Specific files
mypy path/to/file.py
```

**Target:** Zero mypy errors

### TypeScript

```bash
# Run type checking
npx tsc --noEmit

# Strict mode (in tsconfig.json)
{
    "compilerOptions": {
        "strict": true
    }
}
```

**Target:** Zero TypeScript errors

## Common Type Errors

### Missing Return Type

```python
# ❌ Error
async def create_user(data: UserCreate):  # Missing return type
    ...

# ✅ Fix
async def create_user(data: UserCreate) -> User:
    ...
```

### Incompatible Types

```python
# ❌ Error
def get_age(user: User) -> int:
    return user.age  # user.age is Optional[int]

# ✅ Fix
def get_age(user: User) -> int:
    if user.age is None:
        return 0
    return user.age
```

### Untyped Dict

```python
# ❌ Too vague
config: dict = load_config()

# ✅ Specific
config: dict[str, Any] = load_config()

# ✅ Even better - typed model
config: Config = Config.model_validate(load_config())
```

---

**Rule:** Zero type errors, minimal suppressions, clear annotations everywhere.
