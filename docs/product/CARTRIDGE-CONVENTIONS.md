# Cartridge Conventions

How a cartridge plugs into the appliance. See [PRODUCT.md](PRODUCT.md)'s
"What 'cartridge' means technically" section for the concept; this doc is the
mechanics. `redact-api` ([REDACTION-SPEC.md](REDACTION-SPEC.md)) is the first
non-minutes cartridge and the worked example throughout.

## services.yaml entry

A cartridge is one or more entries in `services.yaml` (header comment,
`services.yaml:1-18`), each with seven fields:

- `path` — service directory, relative to repo root.
- `type` — `backend | frontend | worker | library | cli | mobile`.
- `hostname` — Traefik subdomain.
- `dev_port` — local dev port forward.
- `database` — database name (backend/worker services only).
- `enabled` — **the appliance module toggle.** `false` = not orchestrated,
  not deployed. This is the on/off switch a town's box exposes per cartridge.
- `extra_env` — service-specific env vars, composed into DevSpace.

Worked example, `minutes-api`:

```yaml
minutes-api:
  path: ./services/minutes-api
  type: backend
  hostname: minutes-api
  dev_port: 8001
  database: minutes_api
  enabled: true
  extra_env:
    RABBITMQ_URL: amqp://guest:guest@rabbitmq.__NAMESPACE__.svc.cluster.local:5672/
    MINIO_BUCKET: minutes-pipeline
    # ...additional extra_env vars (REDIS_URL, MINIO_ENDPOINT, etc.) omitted here — see services.yaml
```

`minutes-worker` is the same shape with `type: worker`. A cartridge that's a
service pair (API + worker, or API + frontend) is two `services.yaml` entries
sharing a `database` where relevant — see `minutes-api` / `minutes-worker`.

## Hosted entitlement flag (per-tenant)

**Proposed — not yet implemented.** `Organization` today
(`services/minutes-api/minutes_api/models/organization.py`) has only
`id`, `name`, `created_at`, `updated_at` — no entitlement fields exist.

Hosted (Channel 1, see [DEPLOYMENT-MODEL.md](DEPLOYMENT-MODEL.md)) needs the
`services.yaml` `enabled` toggle mirrored per-tenant: one box serves many
orgs, so the switch can't live at the box level. Convention to adopt when a
second hosted cartridge lands: add a field on `Organization`, e.g.
`enabled_cartridges: list[str]`, keyed by `services.yaml` service name (the
`backend`-typed entry's key — `minutes-api`, not a worker/frontend pair
member). A cartridge service checks this on request, not at startup: look up
the caller's org, confirm its service key is in `enabled_cartridges`, 403 if
not. Appliance deployments skip this check entirely — `services.yaml`
`enabled` is already the only gate.

## Portal integration

`minutes-portal` today is a static, single-cartridge shell — no plugin
registry:

- `navigation.ts` exports a hardcoded `NavItem[]`
  (`{ name: string; to: string; icon: LucideIcon }`).
- `Sidebar.tsx` renders that array directly.
- `App.tsx` hand-registers each route with `lazy()` imports.

**No cartridge-registration mechanism exists yet.** Convention until one
does: a cartridge's frontend contributes a `NavItem[]` and a route list, and
the cartridge's PR manually appends both into `navigation.ts` and `App.tsx`.
A real plugin registry (portal discovers cartridges instead of being edited
per-cartridge) is future debt, consistent with the portal rename noted in
[PRODUCT.md](PRODUCT.md).

## Shared substrate contract

Every cartridge gets, for free, from the templates and root `devspace.yaml`:

- **Postgres** — one database per backend/worker service (`database` field).
- **RabbitMQ/Redis (TaskIQ)** — async task queue, wired via `extra_env`.
- **MinIO** — object storage, bucket-per-cartridge by convention.
- **Kratos/Oathkeeper auth** — backend-template concern; wired via root
  `devspace.yaml` and `fastapi-template/k8s/kratos-config.yaml`. A cartridge
  backend inherits this by generating from `fastapi-template` — no per-
  cartridge auth wiring.
- **Prometheus** — `fastapi-template` and `worker-template` instrument with
  `prometheus_client` out of the box. No Prometheus server or scraper is
  deployed today: cartridges expose Prometheus-format metrics, and scraping
  infra is a deployment-time concern, not something a cartridge sets up
  itself.

## Channel declaration

Every cartridge spec doc states which channel(s) it supports — hosted,
appliance, or both — and why, in a `## Deployment` section. Don't restate
[DEPLOYMENT-MODEL.md](DEPLOYMENT-MODEL.md)'s rules; cross-link it and name
the services involved. Worked example,
[REDACTION-SPEC.md](REDACTION-SPEC.md)'s `## Deployment`:

> Appliance-only channel (see DEPLOYMENT-MODEL.md). Services: `redact-api`
> (FastAPI + TaskIQ tasks following minutes-worker middleware patterns), OCR,
> LLM via the box's existing Ollama, Postgres, MinIO.

That shape — one line naming the channel and why, one line listing services
and the patterns they follow — is the recommendation, not a fixed template.
