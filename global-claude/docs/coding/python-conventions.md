# Python & Pydantic Conventions

Python and Pydantic coding standards for backend development.

## Python Code Style

### Naming Conventions

```python
# Variables and functions: snake_case
user_count = 10
def get_user_by_id(user_id: int) -> User: ...

# Classes: PascalCase
class UserService: ...
class EmailSender: ...

# Constants: UPPER_SNAKE_CASE
MAX_RETRIES = 3
DEFAULT_TIMEOUT = 30

# Private: leading underscore
def _internal_helper(): ...
class _PrivateClass: ...
```

### Type Annotations

**Required everywhere:**

```python
# ✅ All parameters and returns typed
def create_user(email: str, password: str) -> User:
    ...

async def get_users(limit: int = 20) -> list[User]:
    ...

def process_data(data: dict[str, Any]) -> None:
    ...

# ❌ Missing types
def create_user(email, password):  # Wrong
    ...
```

### Imports

**Order:** stdlib, third-party, local

```python
# Standard library
import asyncio
import sys
from datetime import datetime
from typing import Optional

# Third-party
from fastapi import FastAPI, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

# Local
from app.models import User
from app.services import UserService
```

## Pydantic Models

### Field Definitions

```python
from pydantic import BaseModel, Field, field_validator

class UserCreate(BaseModel):
    # Required field
    email: str = Field(..., min_length=5, max_length=255)

    # Optional field with default
    name: str | None = None

    # Field with constraints
    age: int = Field(..., ge=0, le=150)

    # Field with description (for OpenAPI)
    phone: str | None = Field(None, description="User's phone number")
```

### Validators

```python
from pydantic import field_validator, model_validator

class UserCreate(BaseModel):
    email: str
    password: str
    password_confirm: str

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        if "@" not in v:
            raise ValueError("Invalid email format")
        return v.lower()

    @model_validator(mode="after")
    def validate_passwords_match(self) -> "UserCreate":
        if self.password != self.password_confirm:
            raise ValueError("Passwords do not match")
        return self
```

### Config

```python
class User(BaseModel):
    id: int
    email: str
    created_at: datetime

    model_config = {
        "from_attributes": True,  # Allow ORM mode
        "populate_by_name": True,  # Allow field aliases
    }
```

## Async Patterns

### Async Functions

```python
# ✅ Proper async
async def get_user(user_id: int, db: AsyncSession) -> User | None:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()

# ✅ Async with error handling
async def create_user(data: UserCreate, db: AsyncSession) -> User:
    try:
        user = User(**data.model_dump())
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user
    except IntegrityError:
        await db.rollback()
        raise DuplicateError("Email already exists")
```

### Async Iteration

```python
# ✅ Async for
async for user in db.stream(select(User)):
    await process_user(user)

# ✅ Async comprehension
users = [user async for user in db.stream(select(User))]
```

## Error Handling

### Custom Exceptions

```python
# exceptions.py
class AppException(Exception):
    """Base exception for application errors."""
    pass

class NotFoundError(AppException):
    """Resource not found."""
    pass

class DuplicateError(AppException):
    """Duplicate resource."""
    pass
```

### Error Messages

```python
# ✅ Error message in variable (ruff EM101 rule)
def validate_age(age: int) -> None:
    min_age = 18
    error_msg = f"Age must be at least {min_age}"
    if age < min_age:
        raise ValueError(error_msg)

# ❌ Inline error message (ruff violation)
def validate_age(age: int) -> None:
    if age < 18:
        raise ValueError(f"Age must be at least 18")  # EM101 violation
```

## Constants & Magic Numbers

```python
# ✅ Extract constants
MAX_LOGIN_ATTEMPTS = 5
DEFAULT_PAGE_SIZE = 20
TOKEN_EXPIRY_HOURS = 24

def check_login_attempts(attempts: int) -> bool:
    return attempts < MAX_LOGIN_ATTEMPTS

# ❌ Magic numbers
def check_login_attempts(attempts: int) -> bool:
    return attempts < 5  # What is 5?
```

## FastAPI Patterns

### Route Definitions

```python
from fastapi import APIRouter, Depends, HTTPException, status

router = APIRouter(prefix="/users", tags=["users"])

@router.post("/", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def create_user(
    user: UserCreate,
    db: AsyncSession = Depends(get_db),
) -> UserRead:
    service = UserService(db)
    return await service.create(user)

@router.get("/{user_id}", response_model=UserRead)
async def get_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
) -> UserRead:
    service = UserService(db)
    user = await service.get(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user
```

### Dependency Injection

```python
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        yield session

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    user = await auth_service.get_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user
```

## Linting Rules

### Ruff Configuration

Must pass with zero violations:

```toml
# pyproject.toml or ruff.toml
[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W", "UP", "B", "A", "C4", "EM", "ISC", "PIE", "T20", "RET", "SIM", "ARG"]

[tool.ruff.lint.per-file-ignores]
"tests/*" = ["ARG"]  # Allow unused arguments in tests
```

### Common Ruff Rules

- **EM101**: Error messages in variables, not inline
- **ARG**: No unused arguments
- **PIE**: Simplify expressions
- **SIM**: Simplify code patterns
- **RET**: Simplify returns
- **B**: Avoid common bugs (mutable defaults, etc.)

## Type Checking (MyPy)

Must pass with zero errors:

```ini
# pyproject.toml
[tool.mypy]
python_version = "3.11"
strict = true
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
```

---

**Target:** Zero ruff violations, zero mypy errors, 100% test pass rate.
