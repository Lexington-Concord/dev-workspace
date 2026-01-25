# Module Organization Guidelines

Guidelines for organizing code into appropriately-sized, cohesive modules.

## Module Size Guidelines

### File Size Limits

**Recommended:**
- **Python**: 200-400 lines per file
- **TypeScript**: 200-300 lines per file

**Hard limits:**
- **Python**: 500 lines maximum
- **TypeScript**: 400 lines maximum

**When to split:**
- File exceeds recommended size
- Multiple unrelated classes in one file
- God object (class doing too many things)
- Low cohesion (unrelated functions)

### Class Size Limits

**Recommended:**
- **Methods**: 20-50 lines per method
- **Classes**: 200-300 lines per class

**When to extract:**
- Method exceeds 50 lines
- Class exceeds 300 lines
- Class has more than 10-15 methods
- Class has multiple responsibilities

## Cohesion Rules

### High Cohesion (Good)

```python
# ✅ user_service.py - All user-related operations
class UserService:
    def create_user(self, data: UserCreate) -> User: ...
    def get_user(self, user_id: int) -> User | None: ...
    def update_user(self, user_id: int, data: UserUpdate) -> User: ...
    def delete_user(self, user_id: int) -> None: ...
```

### Low Cohesion (Bad)

```python
# ❌ utils.py - Unrelated functions
def send_email(to: str, subject: str, body: str): ...
def calculate_tax(amount: float) -> float: ...
def validate_password(password: str) -> bool: ...
def resize_image(image: bytes, width: int, height: int): ...
# These should be in separate modules!
```

## Directory Structure

### Backend (Python FastAPI)

```
app/
├── api/
│   └── v1/
│       ├── endpoints/        # API route handlers
│       │   ├── users.py      # ~100-200 lines
│       │   ├── products.py
│       │   └── orders.py
│       └── dependencies.py   # Shared dependencies
├── models/
│   ├── user.py               # Pydantic models
│   ├── product.py
│   └── order.py
├── schemas/                  # Alternative naming
│   └── ...
├── services/                 # Business logic
│   ├── user_service.py       # ~150-300 lines
│   ├── email_service.py
│   └── payment_service.py
├── repositories/             # Data access (optional)
│   └── user_repository.py
└── core/
    ├── config.py             # Configuration
    ├── security.py           # Auth helpers
    └── exceptions.py         # Custom exceptions
```

### Frontend (TypeScript React)

```
src/
├── components/
│   ├── User/
│   │   ├── UserProfile.tsx    # ~100-200 lines
│   │   ├── UserList.tsx
│   │   └── UserForm.tsx
│   └── Product/
│       ├── ProductCard.tsx
│       └── ProductList.tsx
├── hooks/
│   ├── useAuth.ts             # ~50-100 lines
│   ├── useUser.ts
│   └── useProduct.ts
├── services/
│   ├── api.ts                 # API client
│   ├── userService.ts         # User API calls
│   └── productService.ts
├── types/
│   ├── user.ts                # Type definitions
│   └── product.ts
└── utils/
    ├── validation.ts          # Validation helpers
    └── formatting.ts          # Formatting utilities
```

## Splitting Large Files

### When File Grows Too Large

**Before (400+ lines):**
```python
# user_service.py - TOO LARGE
class UserService:
    # User CRUD (100 lines)
    def create_user(...): ...
    def get_user(...): ...
    def update_user(...): ...
    def delete_user(...): ...

    # Authentication (100 lines)
    def login(...): ...
    def logout(...): ...
    def reset_password(...): ...
    def verify_email(...): ...

    # Permissions (100 lines)
    def check_permission(...): ...
    def add_role(...): ...
    def remove_role(...): ...

    # User preferences (100 lines)
    def get_preferences(...): ...
    def update_preferences(...): ...
```

**After (Split into cohesive modules):**
```python
# user_service.py - User CRUD only
class UserService:
    def create_user(...): ...
    def get_user(...): ...
    def update_user(...): ...
    def delete_user(...): ...

# auth_service.py - Authentication
class AuthService:
    def login(...): ...
    def logout(...): ...
    def reset_password(...): ...
    def verify_email(...): ...

# permission_service.py - Permissions
class PermissionService:
    def check_permission(...): ...
    def add_role(...): ...
    def remove_role(...): ...

# user_preferences_service.py - Preferences
class UserPreferencesService:
    def get_preferences(...): ...
    def update_preferences(...): ...
```

## Naming Conventions

### Files

- **Python**: `snake_case.py`
  - `user_service.py`, `email_service.py`
- **TypeScript**: `PascalCase.tsx` for components, `camelCase.ts` for utilities
  - `UserProfile.tsx`, `userService.ts`

### Classes/Interfaces

- **Python**: `PascalCase`
  - `class UserService`, `class EmailSender`
- **TypeScript**: `PascalCase`
  - `interface User`, `class UserService`

### Directories

- **Python**: `snake_case/`
  - `services/`, `api/endpoints/`
- **TypeScript**: `PascalCase/` for components, `camelCase/` for utilities
  - `components/User/`, `hooks/`, `utils/`

## Review Checklist

- [ ] No file exceeds 500 lines (Python) or 400 lines (TypeScript)
- [ ] Files have high cohesion (related functionality together)
- [ ] Classes have single responsibility
- [ ] No "god objects" with 10+ methods
- [ ] No "utils.py" dumping ground
- [ ] Directory structure reflects domain organization
- [ ] Naming conventions consistent
- [ ] Easy to find where functionality lives

---

**Golden Rule:** If you can't describe a file's purpose in one sentence, it's doing too much.
