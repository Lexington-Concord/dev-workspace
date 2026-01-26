# TypeScript & React Conventions

TypeScript and React coding standards for frontend development.

## TypeScript Code Style

### Naming Conventions

```typescript
// Variables and functions: camelCase
const userCount = 10;
function getUserById(userId: number): User { ... }

// Interfaces and Types: PascalCase
interface User { ... }
type UserId = number;

// Components: PascalCase
function UserProfile() { ... }
const UserList: React.FC = () => { ... };

// Constants: UPPER_SNAKE_CASE
const MAX_RETRIES = 3;
const API_BASE_URL = "https://api.example.com";

// Private: leading underscore (less common in TS)
function _internalHelper() { ... }
```

### Type Annotations

**Always type everything:**

```typescript
// ✅ All parameters and returns typed
function createUser(email: string, password: string): User {
    ...
}

async function getUsers(limit: number = 20): Promise<User[]> {
    ...
}

// ❌ Implicit any
function createUser(email, password) {  // Wrong
    ...
}
```

### Interfaces vs Types

```typescript
// ✅ Use interface for objects
interface User {
    id: number;
    email: string;
    name?: string;
}

// ✅ Use type for unions, primitives
type UserId = number;
type Status = "active" | "inactive" | "pending";
type UserOrGuest = User | Guest;
```

## React Component Patterns

### Function Components

```typescript
// ✅ Typed props interface
interface UserProfileProps {
    user: User;
    onEdit?: (user: User) => void;
}

function UserProfile({ user, onEdit }: UserProfileProps): JSX.Element {
    const handleEdit = () => {
        if (onEdit) {
            onEdit(user);
        }
    };

    return (
        <div>
            <h2>{user.name}</h2>
            <button onClick={handleEdit}>Edit</button>
        </div>
    );
}

// Alternative: React.FC (includes children automatically)
const UserProfile: React.FC<UserProfileProps> = ({ user, onEdit }) => {
    ...
};
```

### Hooks

```typescript
// useState with type inference
const [user, setUser] = useState<User | null>(null);
const [count, setCount] = useState(0);  // Inferred as number

// useEffect
useEffect(() => {
    fetchUser();

    return () => {
        // Cleanup
    };
}, [dependency]);

// Custom hooks
function useUser(userId: number): { user: User | null; loading: boolean; error: Error | null } {
    const [user, setUser] = useState<User | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<Error | null>(null);

    useEffect(() => {
        fetchUser(userId)
            .then(setUser)
            .catch(setError)
            .finally(() => setLoading(false));
    }, [userId]);

    return { user, loading, error };
}
```

### Event Handlers

```typescript
// ✅ Properly typed event handlers
function handleClick(event: React.MouseEvent<HTMLButtonElement>): void {
    event.preventDefault();
    ...
}

function handleChange(event: React.ChangeEvent<HTMLInputElement>): void {
    setValue(event.target.value);
}

function handleSubmit(event: React.FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    ...
}
```

## Async Patterns

### API Calls

```typescript
// ✅ Proper async/await with error handling
async function fetchUser(userId: number): Promise<User> {
    try {
        const response = await fetch(`/api/users/${userId}`);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data: User = await response.json();
        return data;
    } catch (error) {
        console.error("Failed to fetch user:", error);
        throw error;
    }
}

// ✅ Using React Query
function useUserQuery(userId: number) {
    return useQuery({
        queryKey: ["user", userId],
        queryFn: () => fetchUser(userId),
    });
}
```

## Error Handling

### Custom Errors

```typescript
class AppError extends Error {
    constructor(
        message: string,
        public code: string,
        public status?: number
    ) {
        super(message);
        this.name = "AppError";
    }
}

class NotFoundError extends AppError {
    constructor(message: string = "Resource not found") {
        super(message, "NOT_FOUND", 404);
    }
}
```

### Error Boundaries

```typescript
interface ErrorBoundaryProps {
    children: React.ReactNode;
}

interface ErrorBoundaryState {
    hasError: boolean;
    error: Error | null;
}

class ErrorBoundary extends React.Component<ErrorBoundaryProps, ErrorBoundaryState> {
    constructor(props: ErrorBoundaryProps) {
        super(props);
        this.state = { hasError: false, error: null };
    }

    static getDerivedStateFromError(error: Error): ErrorBoundaryState {
        return { hasError: true, error };
    }

    componentDidCatch(error: Error, errorInfo: React.ErrorInfo): void {
        console.error("Error caught:", error, errorInfo);
    }

    render() {
        if (this.state.hasError) {
            return <div>Something went wrong.</div>;
        }

        return this.props.children;
    }
}
```

## Constants & Magic Values

```typescript
// ✅ Extract constants
const MAX_FILE_SIZE = 5 * 1024 * 1024;  // 5MB
const DEFAULT_PAGE_SIZE = 20;
const API_TIMEOUT = 30000;  // 30 seconds

function validateFileSize(file: File): boolean {
    return file.size <= MAX_FILE_SIZE;
}

// ❌ Magic numbers
function validateFileSize(file: File): boolean {
    return file.size <= 5242880;  // What is this number?
}
```

## Import Organization

```typescript
// 1. React and framework
import React, { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";

// 2. Third-party libraries
import axios from "axios";
import { z } from "zod";

// 3. Local imports (absolute paths)
import { User } from "@/types/user";
import { userService } from "@/services/userService";
import { Button } from "@/components/ui/Button";

// 4. Relative imports
import { UserCard } from "./UserCard";
import styles from "./UserProfile.module.css";
```

## Type Safety Best Practices

### Avoid Any

```typescript
// ❌ Using any
function processData(data: any): void {
    console.log(data.value);  // Unsafe
}

// ✅ Using unknown with type guard
function processData(data: unknown): void {
    if (typeof data === "object" && data !== null && "value" in data) {
        console.log((data as { value: unknown }).value);
    }
}

// ✅ Using specific types
interface DataType {
    value: string;
}

function processData(data: DataType): void {
    console.log(data.value);
}
```

### Utility Types

```typescript
// Partial - Make all properties optional
type PartialUser = Partial<User>;

// Pick - Select specific properties
type UserPreview = Pick<User, "id" | "name">;

// Omit - Exclude specific properties
type UserWithoutPassword = Omit<User, "password">;

// Required - Make all properties required
type RequiredUser = Required<User>;

// Record - Create object type with specific keys
type UserMap = Record<number, User>;
```

## Linting & Formatting

### ESLint Configuration

```json
{
    "extends": [
        "eslint:recommended",
        "plugin:@typescript-eslint/recommended",
        "plugin:react/recommended",
        "plugin:react-hooks/recommended"
    ],
    "rules": {
        "@typescript-eslint/no-explicit-any": "error",
        "@typescript-eslint/explicit-function-return-type": "warn",
        "react-hooks/rules-of-hooks": "error",
        "react-hooks/exhaustive-deps": "warn"
    }
}
```

### TypeScript Strict Mode

```json
// tsconfig.json
{
    "compilerOptions": {
        "strict": true,
        "noImplicitAny": true,
        "strictNullChecks": true,
        "strictFunctionTypes": true,
        "noUnusedLocals": true,
        "noUnusedParameters": true
    }
}
```

---

**Target:** Zero TypeScript errors, zero ESLint violations, 100% type safety.
