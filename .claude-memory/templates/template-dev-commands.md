# Development Commands Reference

> **Template for documenting project-specific development commands.**
> Copy this file to `.claude/domain/dev-commands.md` in your service and customize with actual commands.

---

## Python Environment

### Testing
- `uv run pytest` - Run full test suite
- `uv run pytest -v` - Run tests with verbose output
- `uv run pytest -v -s` - Run tests with print output visible
- `uv run pytest --cov` - Run tests with coverage report
- `uv run pytest --cov --cov-report=html` - Generate HTML coverage report
- `uv run pytest tests/path/to/test_file.py` - Run specific test file
- `uv run pytest tests/path/to/test_file.py::test_function` - Run specific test function

### Linting & Type Checking
- `uv run ruff check` - Lint code (fast, parallel-safe)
- `uv run ruff check --fix` - Auto-fix linting issues
- `uv run ruff format` - Format code
- `uv run mypy` - Type check (run serially, not in parallel)
- `uv run mypy --strict` - Strict type checking

### Pre-commit
- `uv run pre-commit run --all-files` - Run all pre-commit hooks
- `uv run pre-commit run ruff` - Run specific hook

### Package Management
- `uv pip list` - List installed packages
- `uv pip show <package>` - Show package details
- `uv tree` - Show dependency tree

---

## Database Migrations (Alembic)

### Creating Migrations
- `devspace run alembic-revision "migration message"` - Create new migration
- `devspace run alembic-revision --autogenerate -m "message"` - Auto-generate from model changes

### Applying Migrations
- `devspace run alembic-upgrade head` - Apply all pending migrations
- `devspace run alembic-upgrade +1` - Apply one migration forward
- `devspace run alembic-downgrade -1` - Rollback one migration
- `devspace run alembic-downgrade <revision>` - Downgrade to specific revision

### Migration Info
- `devspace run alembic-history` - View migration history
- `devspace run alembic current` - Show current revision
- `devspace run alembic heads` - Show head revisions

---

## Development Environment (Devspace)

### Starting/Stopping
- `devspace dev` - Start local development environment
- `devspace dev --no-sync` - Start without file syncing
- `devspace purge` - Stop and remove dev environment

### Logs & Debugging
- `devspace logs` - Tail service logs
- `devspace logs -f` - Follow logs continuously
- `devspace logs --pod <pod-name>` - Logs from specific pod

### Running Commands
- `devspace run <command-name>` - Run predefined command from devspace.yaml
- `devspace enter` - Open shell in development container

### Useful Devspace Commands
- `devspace list profiles` - Show available profiles
- `devspace use profile <profile-name>` - Switch profile
- `devspace print` - Print rendered Kubernetes manifests

---

## Kubernetes (kubectl)

### Pods & Services
- `kubectl get pods` - List pods
- `kubectl get pods -w` - Watch pod status changes
- `kubectl describe pod <pod-name>` - Pod details
- `kubectl logs <pod-name>` - View pod logs
- `kubectl logs <pod-name> -f` - Follow pod logs
- `kubectl exec -it <pod-name> -- /bin/bash` - Shell into pod

### Status & Debugging
- `kubectl get svc` - List services
- `kubectl get ing` - List ingresses
- `kubectl get events` - Show recent cluster events
- `kubectl top pods` - Show pod resource usage

---

## Docker (if not using Devspace)

### Build & Run
- `docker build -t <image-name> .` - Build image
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

### Cleanup
- `docker system prune` - Remove unused images/containers
- `docker volume prune` - Remove unused volumes

---

## Git (Common Operations)

### Branch Management
- `git checkout -b <branch-name>` - Create and switch to new branch
- `git checkout <branch-name>` - Switch to existing branch
- `git branch -d <branch-name>` - Delete local branch
- `git push origin --delete <branch-name>` - Delete remote branch

### Committing
- `git add .` - Stage all changes
- `git commit -m "message"` - Commit with message
- `git commit --amend` - Amend last commit (use carefully)

### Syncing
- `git pull` - Pull latest changes
- `git pull --rebase` - Pull and rebase local commits
- `git push` - Push commits to remote
- `git push -u origin <branch-name>` - Push new branch with tracking

### Status & History
- `git status` - Show working tree status
- `git diff` - Show unstaged changes
- `git diff --staged` - Show staged changes
- `git log --oneline` - Compact commit history
- `git log --graph --all` - Visual branch history

---

## GitHub CLI (gh)

### Pull Requests
- `gh pr list` - List pull requests
- `gh pr view <number>` - View PR details
- `gh pr create` - Create new PR interactively
- `gh pr create --title "Title" --body "Description"` - Create PR with details
- `gh pr checks` - Show PR check status
- `gh pr diff` - View PR diff

### Issues
- `gh issue list` - List issues
- `gh issue view <number>` - View issue details
- `gh issue create` - Create new issue interactively

### Workflows
- `gh run list` - List workflow runs
- `gh run view <run-id>` - View workflow run details
- `gh run watch` - Watch a workflow run in real-time

---

## Project-Specific Commands

> **Add your service-specific commands here**

### Custom Scripts
- `[command]` - [Description]

### Service-Specific Tools
- `[command]` - [Description]

### Deployment Commands
- `[command]` - [Description]

---

## Quick Reference: Most Used Commands

```bash
# Start development
devspace dev

# Run tests with coverage
uv run pytest --cov

# Create migration
devspace run alembic-revision "add user table"

# Apply migrations
devspace run alembic-upgrade head

# Lint and type check
uv run ruff check && uv run mypy

# View logs
devspace logs -f

# Create PR
gh pr create
```

---

**Last Updated**: [YYYY-MM-DD]
**Maintainer**: [Your Name/Team]

*Update this file when adding new tools, scripts, or changing command patterns.*
