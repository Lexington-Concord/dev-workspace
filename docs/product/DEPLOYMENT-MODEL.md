# Deployment Model

**Decision (Jul 2026): hybrid — two delivery channels, one codebase.**
Data sensitivity picks the channel; the software is identical. This extends
(does not replace) the Mar 2026 full-open-source decision: the code is public,
the service is the product.

## Channel 1 — Hosted SaaS (Warren Computing-run)

- Multi-tenant platform we operate; towns log in.
- Cartridges are toggled **per tenant** via entitlement flags.
- Fits cartridges whose inputs are already public or low-sensitivity:
  minutes (recordings are public meetings), bylaw copilot, agenda/packet
  generation, accessibility remediation.
- Commercial wrapper: onboarding, clerk support, uptime, auto-ingestion from
  town video sources, auto-publish, compliance reporting (per the Product
  Planning managed-service list).

## Channel 2 — On-prem appliance (town-deployed box)

- Required where cloud is structurally blocked — redaction is the canonical
  case: the unredacted document is the thing being protected, so it cannot
  transit anyone's API, including ours.
- Same stack, deployed at the town: cartridges toggled via `services.yaml`
  `enabled` flags.
- **Updates: versioned appliance releases on a periodic channel** (quarterly
  target). A release = pinned image bundle + migration set + Ansible playbook
  (delivery mechanics live in `Lexington-Concord/ansible-deploy`). Towns are
  never expected to track main; they take releases.
- Support contract sells the update channel + monitoring; the software itself
  is free (open source) — self-hosting from GitHub is possible and fine, it
  just isn't supported.

## Mixing

A town can be on both channels at once (hosted minutes + on-prem redaction
box). Tenancy/identity is shared conceptually but each appliance is its own
trust domain — no appliance phones home with document content, ever.
Telemetry from appliances is opt-in and metrics-only.

## Rules of thumb

- New cartridge design must state which channels it supports and why.
- Anything touching un-redacted, sealed, or personnel records: appliance-only.
- Anything already public record: hosted-first (cheaper to operate, faster to
  iterate), appliance as an option for towns that insist.
