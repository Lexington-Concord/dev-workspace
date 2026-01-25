# React Template - Domain Context

> Production-ready React frontend template for consuming FastAPI backends with modern patterns.

**Repository**: `/home/matthew/workspace/meta-work/react-template`
**Related**: [fastapi-template](./fastapi-template.md) (backend counterpart)

---

## Tech Stack Summary

| Layer | Technology | Version |
|-------|------------|---------|
| Build | Vite | 7.x |
| Framework | React | 19.x |
| Language | TypeScript | 5.9 (strict) |
| Styling | Tailwind CSS + shadcn/ui | 4.x |
| Server State | TanStack Query | 5.x |
| Routing | React Router | 7.x |
| Forms | React Hook Form + Zod | 7.x / 4.x |
| Mocks | MSW + Faker.js | 2.x / 10.x |
| Linting | Biome | 2.x |
| Testing | Vitest + Playwright | 4.x / 1.x |

---

## Quick Commands

### Development
- `npm run dev` - Start Vite dev server (http://localhost:5173)
- `npm run dev:mock` - Start with MSW mocks (no backend needed)
- `npm run preview` - Preview production build

### Testing
- `npm test` - Run Vitest unit tests
- `npm run test:ui` - Vitest UI mode
- `npm run test:coverage` - Coverage report
- `npm run test:e2e` - Playwright E2E tests

### Linting & Types
- `npm run lint` - Biome check (fast linter)
- `npm run lint:fix` - Auto-fix with Biome
- `npm run typecheck` - TypeScript check (`tsc --noEmit`)

### Building
- `npm run build` - Production build (tsc + vite)
- `npm run docker:dev` - Build dev Docker image
- `npm run docker:prod` - Build nginx production image

### Code Generation
- `npm run generate:types` - Generate types from `../specs/openapi.json`

---

## Development Workflow

### Start Development (with mocks)
```bash
npm run dev:mock     # No backend required
```

### Start Development (with backend)
```bash
# Terminal 1: Start fastapi-template
devspace dev

# Terminal 2: Start react-template
npm run dev
```

### After OpenAPI Spec Changes
```bash
npm run generate:types   # Regenerate @/api/generated/types.ts
npm run typecheck        # Verify no type errors
```

---

## Project Structure

```
src/
├── api/              # API layer + generated types
│   ├── generated/    # AUTO-GENERATED from OpenAPI (don't edit)
│   └── *.ts          # API client functions
├── auth/             # Auth context + providers (ory, auth0, etc.)
├── components/
│   ├── ui/           # shadcn/ui components
│   ├── layout/       # Header, Sidebar, Layout
│   └── shared/       # Pagination, ErrorBoundary, DataTable
├── features/         # Page-level feature modules
│   ├── dashboard/
│   ├── users/        # CRUD pages
│   └── auth/         # Login, ProtectedRoute
├── mocks/
│   ├── factories/    # Faker.js data factories (seeded)
│   └── handlers/     # MSW request handlers
└── hooks/            # Custom React hooks
```

---

## Key Patterns

### Type-Safe API Calls
Use type aliases from `@/api/types` (wraps generated OpenAPI types). TanStack Query for all server state.
See [CLAUDE.md - Type-Safe API Calls](../../../react-template/CLAUDE.md#type-safe-api-calls)

### Seeded Mock Factories
Faker.js with `seed(12345)` for reproducible test data. Pre-generated dataset: 25 users, 5 orgs, 50 docs.
See [CLAUDE.md - Mock Data Factories](../../../react-template/CLAUDE.md#mock-data-factories)

### MSW Handlers
Full CRUD mocks with mutable state. Handlers support pagination, filtering, error simulation.
See [CLAUDE.md - MSW Handlers](../../../react-template/CLAUDE.md#msw-handlers)

### Form Validation
Zod schemas mirror backend Pydantic models. React Hook Form for form state.
See [CLAUDE.md - Form Validation](../../../react-template/CLAUDE.md#form-validation-mirrors-pydantic)

### Auth Provider Abstraction
Pluggable auth providers (mock, ory, auth0, keycloak, cognito). Context-based auth state.
See [CLAUDE.md - Protected Routes](../../../react-template/CLAUDE.md#protected-routes)

---

## Skills & Agents

### Skills (`.claude/commands/`)
| Skill | Purpose |
|-------|---------|
| `/react-implement` | Full feature implementation workflow |
| `/react-component` | Generate component + test + story |
| `/react-e2e` | Generate Playwright E2E test |
| `/react-msw` | Generate MSW handler from OpenAPI |

### Agents (`.claude/agents/`)
| Agent | Focus |
|-------|-------|
| `component-reviewer` | React patterns, hooks, accessibility |
| `test-writer` | Testing Library + Playwright tests |
| `performance-reviewer` | Rendering perf, bundle size |
| `api-integration-reviewer` | TanStack Query + MSW patterns |
| `accessibility-reviewer` | WCAG 2.1 AA compliance |
| `tailwind-reviewer` | Tailwind + shadcn/ui patterns |

---

## Environment Variables

```bash
# .env.development
VITE_USE_MOCKS=true           # Enable MSW mocks
VITE_API_URL=http://localhost:8000

# .env.production
VITE_USE_MOCKS=false
VITE_API_URL=https://api.example.com

# Auth (when auth_enabled)
VITE_ORY_URL=https://...
VITE_AUTH0_DOMAIN=...
VITE_AUTH0_CLIENT_ID=...
```

See `.env.example` for full list.

---

## Links

**Documentation:**
- [CLAUDE.md](../../../react-template/CLAUDE.md) - Full patterns and code examples
- [README.md](../../../react-template/README.md) - Setup and architecture
- [CONFIGURATION-GUIDE.md](../../../react-template/CONFIGURATION-GUIDE.md) - Environment setup

**Related Services:**
- [fastapi-template](./fastapi-template.md) - Backend service
- Shared OpenAPI spec: `../specs/openapi.json`

**Workspace:**
- [WORKSPACE-PATTERNS.md](../../WORKSPACE-PATTERNS.md) - Cross-service workflows

---

**Last Updated**: 2026-01-25
**Maintainer**: Matthew / workspace-template team

*Update this file when:*
*- Adding new npm scripts*
*- Major dependency upgrades (React 19→20)*
*- New skills/agents added*
*- Changing development workflow*
