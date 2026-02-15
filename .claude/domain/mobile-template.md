# Mobile Template - Domain Context

> React Native mobile template for consuming FastAPI backends with Expo managed workflow.

**Repository**: `/home/matthew/workspace/meta-work/mobile-template`
**Related**: [fastapi-template](./fastapi-template.md) (backend), [react-template](./react-template.md) (web frontend)

---

## Tech Stack Summary

| Layer | Technology | Version |
|-------|------------|---------|
| Framework | Expo | ~52.0 |
| UI | React Native | 0.76.x |
| Language | TypeScript | ~5.3 (strict) |
| Navigation | Expo Router | ~4.0 |
| Server State | TanStack Query | 5.x |
| Forms | React Hook Form + Zod | 7.x / 4.x |
| Token Storage | expo-secure-store | 15.x |
| Types | openapi-typescript | 7.x |
| Linting | Biome | 2.x |
| Testing | Jest (expo-jest preset) | - |

---

## Quick Commands

### Development
- `npm start` - Start Expo dev server (QR code for Expo Go)
- `npx expo start --ios` - Start iOS simulator
- `npx expo start --android` - Start Android emulator

### Testing
- `npm test` - Run Jest tests

### Linting & Types
- `npm run lint` - Biome check
- `npm run lint:fix` - Auto-fix with Biome
- `npm run typecheck` - TypeScript check (`tsc --noEmit`)

### Code Generation
- `npm run generate:types` - Generate types from `../specs/openapi.json`

---

## Development Workflow

### Start Development (with mocks)
```bash
EXPO_PUBLIC_USE_MOCKS=true npm start
```

### Start Development (with backend)
```bash
# Terminal 1: Start fastapi-template
devspace dev

# Terminal 2: Start mobile-template
npm start
```

### After OpenAPI Spec Changes
```bash
npm run generate:types   # Regenerate src/api/generated/types.ts
npm run typecheck        # Verify no type errors
```

---

## Project Structure

```
app/                        # Expo Router (file-based routes only)
├── _layout.tsx             # Root layout (providers, auth redirect)
├── index.tsx               # Entry redirect
├── (auth)/                 # Auth group (unauthenticated)
├── (tabs)/                 # Tab navigation (authenticated)
│   ├── index.tsx           # Dashboard
│   ├── items.tsx           # Items list
│   └── settings.tsx        # Settings
└── items/                  # Item detail routes
    ├── [id].tsx            # Detail (dynamic)
    └── create.tsx          # Create form
src/
├── api/                    # API layer + generated types
│   ├── generated/          # AUTO-GENERATED from OpenAPI (don't edit)
│   ├── client.ts           # Fetch wrapper with Bearer token auth
│   ├── items.ts            # Item CRUD API functions
│   └── types.ts            # Type aliases
├── auth/                   # Pluggable auth providers (mock, ory, auth0, etc.)
├── components/ui/          # Shared UI components
├── hooks/                  # TanStack Query hooks
├── lib/theme.ts            # Colors, spacing, fontSize, borderRadius
└── mocks/                  # Mock data factories (Faker.js, seeded)
```

---

## Key Patterns

### Type-Safe API Calls
Use type aliases from `@/api/types` (wraps generated OpenAPI types). TanStack Query for all server state.
See [CLAUDE.md](../../../mobile-template/CLAUDE.md#type-safe-api-calls)

### Mock Data (No MSW!)
React Native does NOT support MSW. Instead:
- Mock at API client level (`jest.mock` for `src/api/client.ts`)
- `EXPO_PUBLIC_USE_MOCKS=true` swaps API client for mock implementation
- Faker.js with `seed(12345)` for reproducible test data

### Form Validation
Zod schemas validate client-side. React Hook Form for form state.
See [CLAUDE.md](../../../mobile-template/CLAUDE.md#code-conventions)

### Auth Provider Abstraction
Pluggable auth providers (mock, ory, auth0, keycloak, cognito). Context-based auth state.
Token storage via `expo-secure-store` (never AsyncStorage for tokens).
See [CLAUDE.md](../../../mobile-template/CLAUDE.md#auth-patterns)

---

## Environment Variables

```bash
# .env
EXPO_PUBLIC_API_URL=http://localhost:8000
EXPO_PUBLIC_USE_MOCKS=true
EXPO_PUBLIC_AUTH_PROVIDER=mock
```

---

## Links

**Documentation:**
- [CLAUDE.md](../../../mobile-template/CLAUDE.md) - Full patterns and code examples
- [README.md](../../../mobile-template/README.md) - Setup and architecture
- [QUICKSTART.md](../../../mobile-template/QUICKSTART.md) - Getting started guide

**Related Services:**
- [fastapi-template](./fastapi-template.md) - Backend service
- [react-template](./react-template.md) - Web frontend
- Shared OpenAPI spec: `../specs/openapi.json`

---

**Last Updated**: 2026-02-14
**Maintainer**: Matthew / workspace-template team

*Update this file when:*
*- Adding new npm scripts*
*- Major dependency upgrades*
*- New skills/agents added*
*- Changing development workflow*
