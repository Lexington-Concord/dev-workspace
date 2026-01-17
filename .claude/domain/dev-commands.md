# Development Commands Reference

> **This is the key file that solves command repetition!** ⭐
> All commands you use regularly for workspace-template and backend services.

---

## Python Environment

### Testing
- `uv run pytest` - Run full test suite
- `uv run pytest -v` - Run tests with verbose output
- `uv run pytest -v -s` - Run tests with print output visible
- `uv run pytest --cov` - Run tests with coverage report
- `uv run pytest --cov --cov-report=html` - Generate HTML coverage report (opens in browser)
- `uv run pytest tests/path/to/test_file.py` - Run specific test file
- `uv run pytest tests/path/to/test_file.py::test_function` - Run specific test function
- `uv run pytest -k "test_name_pattern"` - Run tests matching pattern

### Linting & Type Checking
- `uv run ruff check` - Lint code (fast, parallel-safe) ⭐ **RUN FIRST**
- `uv run ruff check --fix` - Auto-fix linting issues
- `uv run ruff format` - Format code
- `uv run mypy` - Type check (run serially, NOT in parallel) ⚠️
- `uv run mypy --strict` - Strict type checking
- `uv run ruff check /path/to/dir` - Lint specific directory
- `uv run mypy /path/to/dir` - Type check specific directory

**CRITICAL**:
- Always run `ruff check` before `mypy`. Ruff is parallel-safe, mypy is NOT.
- **ALWAYS use `uv run` prefix** for Python tools (ruff, mypy, pytest, etc.) - never run them directly!

### Pre-commit Hooks
- `uv run pre-commit run --all-files` - Run all pre-commit hooks
- `uv run pre-commit run ruff` - Run specific hook (ruff)
- `uv run pre-commit run mypy` - Run specific hook (mypy)

### Package Management
- `uv pip list` - List installed packages
- `uv pip show <package>` - Show package details
- `uv tree` - Show dependency tree
- `uv sync` - Sync dependencies from pyproject.toml

---

## Database Migrations (Alembic)

### Creating Migrations
- `devspace run alembic-revision "migration message"` - Create new migration ⭐ **MOST USED**
- `devspace run alembic-revision --autogenerate -m "message"` - Auto-generate from model changes

### Applying Migrations
- `devspace run alembic-upgrade head` - Apply all pending migrations ⭐
- `devspace run alembic-upgrade +1` - Apply one migration forward
- `devspace run alembic-downgrade -1` - Rollback one migration
- `devspace run alembic-downgrade <revision>` - Downgrade to specific revision
- `devspace run alembic-downgrade base` - Rollback all migrations (DANGEROUS)

### Migration Info
- `devspace run alembic-history` - View migration history
- `devspace run alembic current` - Show current revision
- `devspace run alembic heads` - Show head revisions
- `devspace run alembic show <revision>` - Show specific migration details

---

## Development Environment (Devspace)

### Starting/Stopping
- `devspace dev` - Start local development environment ⭐ **START HERE**
- `devspace dev --no-sync` - Start without file syncing
- `devspace purge` - Stop and remove dev environment
- `devspace purge --all` - Remove all devspace resources

### Logs & Debugging
- `devspace logs` - Tail service logs ⭐ **MOST USED**
- `devspace logs -f` - Follow logs continuously
- `devspace logs --pod <pod-name>` - Logs from specific pod
- `devspace logs --container <container-name>` - Logs from specific container

### Running Commands
- `devspace run <command-name>` - Run predefined command from devspace.yaml
- `devspace enter` - Open shell in development container
- `devspace enter --container <container>` - Enter specific container

### Useful Devspace Commands
- `devspace list profiles` - Show available profiles
- `devspace use profile <profile-name>` - Switch profile
- `devspace print` - Print rendered Kubernetes manifests
- `devspace reset pods` - Restart all pods

---

## Kubernetes (kubectl)

### Pods & Services
- `kubectl get pods` - List pods
- `kubectl get pods -w` - Watch pod status changes
- `kubectl describe pod <pod-name>` - Pod details
- `kubectl logs <pod-name>` - View pod logs
- `kubectl logs <pod-name> -f` - Follow pod logs
- `kubectl logs <pod-name> --previous` - Logs from previous crashed container
- `kubectl exec -it <pod-name> -- /bin/bash` - Shell into pod

### Status & Debugging
- `kubectl get svc` - List services
- `kubectl get ing` - List ingresses
- `kubectl get events` - Show recent cluster events
- `kubectl get events --sort-by='.lastTimestamp'` - Events sorted by time
- `kubectl top pods` - Show pod resource usage
- `kubectl top nodes` - Show node resource usage

### Port Forwarding
- `kubectl port-forward <pod-name> 8000:8000` - Forward port to local machine
- `kubectl port-forward svc/<service-name> 8000:80` - Forward service port

---

## Docker (if not using Devspace)

### Build & Run
- `docker build -t <image-name> .` - Build image
- `docker build -t <image-name> --no-cache .` - Build without cache
- `docker run -p 8000:8000 <image-name>` - Run container
- `docker compose up` - Start services via docker-compose
- `docker compose up -d` - Start in detached mode
- `docker compose down` - Stop and remove containers

### Debugging
- `docker ps` - List running containers
- `docker ps -a` - List all containers (including stopped)
- `docker logs <container-id>` - View container logs
- `docker logs <container-id> -f` - Follow container logs
- `docker exec -it <container-id> /bin/bash` - Shell into container
- `docker inspect <container-id>` - Full container details

### Cleanup
- `docker system prune` - Remove unused images/containers
- `docker system prune -a` - Remove ALL unused images
- `docker volume prune` - Remove unused volumes
- `docker image prune` - Remove dangling images

---

## Git (Common Operations)

### Branch Management
- `git checkout -b <branch-name>` - Create and switch to new branch
- `git checkout <branch-name>` - Switch to existing branch
- `git checkout main` - Switch to main branch (alias: `gckm`)
- `git branch -d <branch-name>` - Delete local branch
- `git push origin --delete <branch-name>` - Delete remote branch

### Committing
- `git add .` - Stage all changes
- `git add -p` - Stage changes interactively
- `git commit -m "message"` - Commit with message
- `git commit -a` - Stage and commit all changes (alias: `gca`)
- `git commit --amend` - Amend last commit (use carefully, see CLAUDE.md)

### Syncing
- `git pull` - Pull latest changes (alias: `gp`)
- `git pull --rebase` - Pull and rebase local commits
- `git push` - Push commits to remote (alias: `gpsh`)
- `git push -u origin <branch-name>` - Push new branch with tracking (alias: `gpo`)

### Status & History
- `git status` - Show working tree status
- `git diff` - Show unstaged changes
- `git diff --staged` - Show staged changes
- `git diff main...HEAD` - Show all changes since branching from main
- `git log --oneline` - Compact commit history
- `git log --graph --all --oneline` - Visual branch history
- `git blame <file>` - Show who changed each line

### Worktrees (for parallel work)
- `/worktree-create <branch-name>` - Create worktree for parallel development
- `/worktree-list` - List all worktrees
- `/worktree-status` - Check status of all worktrees
- `/worktree-remove <branch-name>` - Remove worktree

---

## GitHub CLI (gh)

### Pull Requests
- `gh pr list` - List pull requests
- `gh pr view <number>` - View PR details
- `gh pr view <number> --web` - Open PR in browser
- `gh pr create` - Create new PR interactively ⭐
- `gh pr create --title "Title" --body "Description"` - Create PR with details
- `gh pr create --draft` - Create draft PR
- `gh pr checks` - Show PR check status
- `gh pr diff` - View PR diff
- `gh pr merge` - Merge PR (interactive)

### Issues
- `gh issue list` - List issues
- `gh issue view <number>` - View issue details
- `gh issue create` - Create new issue interactively
- `gh issue close <number>` - Close issue

### Workflows & CI
- `gh run list` - List workflow runs
- `gh run view <run-id>` - View workflow run details
- `gh run watch` - Watch a workflow run in real-time
- `gh workflow list` - List workflows
- `gh workflow view <workflow-name>` - View workflow details

### Repository
- `gh repo view` - View current repository
- `gh repo view --web` - Open repo in browser

---

## Code Review Skills

### Running Reviews
- `/review-quick` - Quick review for small PRs (<5 files, <200 lines)
- `/review-standard` - Standard review for medium PRs (5-20 files)
- `/review-thorough` - Comprehensive cross-repo review

**CRITICAL**: All reviews enforce zero ruff/mypy violations and 100% test pass rate.

---

## Parallel Development Skills

### Worktree Management
- `/worktree-create <branch>` - Create worktree for parallel work
- `/worktree-list` - List all worktrees
- `/worktree-status` - Check status of all worktrees
- `/worktree-remove <branch>` - Remove worktree

### Feature Parallel Execution
- `/feature-parallel` - Execute feature plan with parallel agents
- `/feature-status` - Check status of parallel feature work
- `/feature-merge` - Merge completed parallel work

---

## Memory & Context Skills

### Context Management
- `/domain-context` - Load all domain context into conversation ⭐ **USE AT SESSION START**
- `/recall <query>` - Search memory files for specific keywords
- `/remember` - Capture learnings to memory files (Day 9)
- `/init-microservice` - Bootstrap new microservice (Days 7-8)

---

## Quick Reference: Most Used Commands

```bash
# Start development
devspace dev

# Run tests with coverage
uv run pytest --cov

# Lint and type check (in order!)
uv run ruff check
uv run mypy

# Create migration
devspace run alembic-revision "add user table"

# Apply migrations
devspace run alembic-upgrade head

# View logs
devspace logs -f

# Create PR
gh pr create

# Load domain context (start of session)
/domain-context

# Search for specific info
/recall "pytest"

# Check database connection
devspace run python -c "from app.db import engine; print(engine.url)"
# Reset local database (DANGEROUS)
devspace run alembic-downgrade base && devspace run alembic-upgrade head
```

---

## Command Patterns from CLAUDE.md

### Parallel vs Sequential

**✅ Run in PARALLEL** (single message, multiple tool calls):
```bash
# These are independent
uv run ruff check &
uv run pytest &
# Wait for both to complete
```

**❌ Run SERIALLY** (one at a time):
```bash
# These depend on each other
uv run ruff check && uv run mypy
# OR mypy conflicts with parallel execution
```

**NEVER run mypy in parallel** - type caches conflict!

### Git Commit Pattern

```bash
# Check status and diff
git status
git diff

# Stage and commit
git add .
git commit -m "$(cat <<'EOF'
Commit message here.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude Sonnet 4.5 <noreply@anthropic.com>
EOF
)"
```

---

## Aliases from ~/.claude/CLAUDE.md

Your bash aliases (from user's CLAUDE.md):
- `gckm` = `git checkout master`
- `gca` = `git commit -a`
- `gp` = `git pull`
- `gpsh` = `git push`
- `gpo` = Push current branch to origin with tracking

---

**Last Updated**: 2026-01-05 (Day 4 - Phase 1.4)
**Maintainer**: Matthew / workspace-template team

*This file contains EVERY command you use regularly. Update when discovering new useful commands or flags.*

**Next update**: When adding new MCP servers (Phase 2) or discovering new devspace/kubectl patterns.
