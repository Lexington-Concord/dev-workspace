# Development Commands Reference

> **Workspace-level commands** that apply across all services.
> For service-specific commands, see the service domain files.

**Service-Specific Commands:**
- [react-template.md](./react-template.md) - npm, Vite, Biome, Playwright commands
- [fastapi-template.md](./fastapi-template.md) - uv, pytest, ruff, mypy, Alembic commands

---

## Service Commands (Quick Reference)

### Backend (fastapi-template)
```bash
uv run pytest              # Run tests
uv run ruff check          # Lint (parallel-safe)
uv run mypy                # Type check (serial only!)
devspace run alembic-*     # Database migrations
```
See [fastapi-template.md](./fastapi-template.md) for full command reference.

### Frontend (react-template)
```bash
npm run dev                # Start dev server
npm run dev:mock           # Start with MSW mocks
npm test                   # Run Vitest tests
npm run lint               # Biome lint
```
See [react-template.md](./react-template.md) for full command reference.

---

## Shared Infrastructure

### Development Environment (Devspace)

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

### Component-Chart Ingress Configuration

**Discovery (2026-01-25)**: The component-chart supports ingress natively - no separate manifest files needed!

**Configuration in devspace.yaml**:
```yaml
deployments:
  backend:
    helm:
      values:
        service:
          name: fastapi-template
          ports:
            - port: 80
        ingress:
          ingressClass: traefik
          tls: ${ROOT_DOMAIN}-tls  # or true for auto-gen
          rules:
            - host: api.${ROOT_DOMAIN}
              servicePort: 80
          annotations:  # optional
            key: value
```

**Benefits**:
- ✅ Configuration colocated with service definition
- ✅ Managed lifecycle (devspace purge removes ingress)
- ✅ No external kubectl apply needed
- ✅ Supports TLS, annotations, multiple rules

**Creates**: Standard Kubernetes Ingress resources (not Traefik IngressRoute CRDs)

**References**:
- [Ingress Docs](https://www.devspace.sh/component-chart/docs/configuration/ingress)
- [Config Reference](https://www.devspace.sh/component-chart/docs/configuration/reference)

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

## Quick Reference: Workspace Commands

```bash
# Start session
/domain-context              # Load all domain context

# Search memory
/recall "keyword"            # Find in memory files

# Create PR
gh pr create

# View logs
devspace logs -f

# Start dev environment
devspace dev

# Worktree for parallel work
/worktree-create feature/xyz
```

**For service-specific commands:**
- Backend: See [fastapi-template.md](./fastapi-template.md)
- Frontend: See [react-template.md](./react-template.md)

---

## Git Commit Pattern

```bash
git status && git diff
git add .
git commit -m "$(cat <<'EOF'
Commit message here.

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
EOF
)"
```

---

## Bash Aliases

- `gckm` = `git checkout master`
- `gca` = `git commit -a`
- `gp` = `git pull`
- `gpsh` = `git push`
- `gpo` = Push current branch to origin with tracking

---

**Last Updated**: 2026-01-25
**Maintainer**: Matthew / workspace-template team

*Update this file when adding new workspace-level commands or skills.*
