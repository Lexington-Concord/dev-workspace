# Documentation Index

Quick navigation for all documentation in the meta-work workspace.

---

## Quick Reference (Start Here)

| Document | Purpose |
|----------|---------|
| [CLAUDE.md](../CLAUDE.md) | Core configuration and coding standards |
| [PYTHON-PATTERNS.md](../PYTHON-PATTERNS.md) | Python best practices |
| [WORKSPACE-PATTERNS.md](../WORKSPACE-PATTERNS.md) | Multi-service development patterns |

---

## Multi-Service Navigation

**CRITICAL:** See [WORKSPACE-PATTERNS.md → Multi-Service Command Patterns](../WORKSPACE-PATTERNS.md#multi-service-command-patterns) for how to run commands without `cd`.

| Service | Path | Commands |
|---------|------|----------|
| Backend (FastAPI) | `/home/matthew/workspace/meta-work/fastapi-template` | `uv --directory` |
| Frontend (React) | `/home/matthew/workspace/meta-work/react-template` | `npm --prefix` |

---

## Code Review

| Document | Purpose |
|----------|---------|
| [SUBMODULE-REVIEW.md](SUBMODULE-REVIEW.md) | Complete submodule review guide |
| [SUBMODULE-REVIEW-QUICK-REF.md](SUBMODULE-REVIEW-QUICK-REF.md) | Quick reference card |

---

## Global Documentation (~/.claude/docs/)

| Document | Purpose |
|----------|---------|
| `~/.claude/docs/SESSION_TRACKING.md` | Session handoff system |
| `~/.claude/docs/PLANNING_STANDARDS.md` | Plan quality requirements |
| `~/.claude/docs/RALPH_LOOP.md` | Iterative development plugin |

---

## Skills & Commands

| Skill | Purpose |
|-------|---------|
| `/decompose-plan` | Break plans into sub-plans |
| `/session-done` | End session with handoff |
| `/review-standard` | Standard code review |
| `/review-thorough` | Comprehensive code review |
| `/simplify` | Simplify code after implementation |
| `/verify` | End-to-end verification |

See `.claude/commands/` for full documentation of each skill.

---

## Service Templates

| Service | Documentation |
|---------|---------------|
| [fastapi-template/](../fastapi-template/) | Backend (Python/FastAPI) |
| [react-template/](../react-template/) | Frontend (React/TypeScript) |

Each template has its own CLAUDE.md with service-specific patterns.

---

## Archived Documentation

Consolidated or deprecated docs are in `.claude/.archived/`.
