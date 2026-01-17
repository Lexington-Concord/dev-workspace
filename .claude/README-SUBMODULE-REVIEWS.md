# Submodule Code Review Suite

Complete toolkit for reviewing git submodules (like `backend-template`) across your microservices.

## What's Included

You now have everything needed to conduct professional code reviews on submodule changes:

| Document | Purpose | When to Use |
|----------|---------|------------|
| **[SUBMODULE-REVIEW-QUICK-REF.md](SUBMODULE-REVIEW-QUICK-REF.md)** | Quick reference card | During reviews (bookmark this) |
| **[REVIEW-SUBMODULE-WORKFLOW.md](REVIEW-SUBMODULE-WORKFLOW.md)** | Complete workflow | Planning a comprehensive review |
| **[SUBMODULE-REVIEW-GUIDE.md](SUBMODULE-REVIEW-GUIDE.md)** | Detailed guide | Learning how to review submodules |
| **[SUBMODULE-WITH-CLAUDE-CODE.md](SUBMODULE-WITH-CLAUDE-CODE.md)** | Claude Code integration | When using `/review-standard` with submodules |
| **[review-commands.sh](review-commands.sh)** | Helper functions | Automating pre-checks |

## Quick Start

### For Your First Submodule Review

1. **Read**: [SUBMODULE-REVIEW-QUICK-REF.md](SUBMODULE-REVIEW-QUICK-REF.md) (5 min)
2. **Run pre-checks:**
   ```bash
   cd backend-template
   uv run ruff check .   # Must pass
   uv run mypy .         # Must pass
   uv run pytest         # Must pass
   ```
3. **Review changes:**
   ```bash
   git diff HEAD --stat                  # See what changed
   git diff HEAD -- app/api/             # Review APIs
   git diff HEAD -- app/services/        # Review services
   git diff HEAD -- app/models/          # Review models
   ```
4. **Use your judgment** or involve Claude Code

## Where to Find What

### "I want to review a submodule quickly"
→ Use [SUBMODULE-REVIEW-QUICK-REF.md](SUBMODULE-REVIEW-QUICK-REF.md)
- Pre-checks that MUST pass
- Key commands
- Review categories

### "I need a complete review workflow"
→ Use [REVIEW-SUBMODULE-WORKFLOW.md](REVIEW-SUBMODULE-WORKFLOW.md)
- Step-by-step process
- Pre-review checks
- Direct review guidance
- When to use agents
- Report formatting
- Exit criteria

### "I don't understand how submodules work"
→ Use [SUBMODULE-REVIEW-GUIDE.md](SUBMODULE-REVIEW-GUIDE.md)
- Explanation of submodule issues
- Common git commands
- Troubleshooting
- Automation examples

### "I want to use `/review-standard` with submodules"
→ Use [SUBMODULE-WITH-CLAUDE-CODE.md](SUBMODULE-WITH-CLAUDE-CODE.md)
- How to prepare for Claude Code review
- File path conventions
- Hybrid manual + Claude approach
- Integration checklist

### "I want to automate checks across multiple submodules"
→ Use [review-commands.sh](review-commands.sh)
- Helper functions for ruff, mypy, pytest
- Run across all submodules
- Parallel checking examples

## Key Principles

### 1. Pre-Checks are Mandatory
Before ANY code review can happen:

```bash
cd backend-template

uv run ruff check .     # MUST be 0 violations
uv run mypy .           # MUST be 0 errors
uv run pytest           # MUST be 100% passing
```

If ANY fail: **STOP** - this is a blocker. Fix before proceeding.

### 2. Review by Category
Don't just read code randomly:

```bash
git diff HEAD -- app/api/        # API endpoints
git diff HEAD -- app/services/   # Business logic
git diff HEAD -- app/models/     # Data models
git diff HEAD -- app/db/         # Database layer
git diff HEAD -- Dockerfile      # Infrastructure
```

### 3. Three Severity Levels

```
🚨 CRITICAL (Must fix)    - Type errors, security, linting violations
⚠️ MAJOR (Should fix)     - Logic errors, missing tests, architecture
ℹ️ LOW (Nice to have)     - Style, docs, minor improvements
```

Only approve code with zero CRITICAL and MAJOR issues.

### 4. Findings Format

```markdown
## Findings by Severity

### 🚨 Critical Issues

#### [Title]
- **File**: `backend-template/path/to/file.py:123`
- **Problem**: [What is wrong]
- **Impact**: [Why it matters]
- **Fix**: [How to resolve]
```

## Common Commands

### See What Changed
```bash
cd backend-template
git status -s                    # Quick overview
git diff --stat HEAD             # Files and line counts
git log --oneline -5             # Recent commits
```

### Review Code
```bash
git diff HEAD                    # All changes
git diff HEAD -- app/api/        # Specific area
git diff HEAD -- app/api/orders.py  # Specific file
```

### Run Checks
```bash
uv run ruff check .              # Linting
uv run mypy .                    # Type checking
uv run pytest                    # Tests
uv run pytest -v                 # Verbose tests
```

### See New Files
```bash
git ls-files --others --exclude-standard
```

### View Old Version
```bash
git show HEAD:app/api/orders.py
```

## Review Checklist

Before approving any submodule change:

- [ ] All pre-checks pass (ruff, mypy, pytest)
- [ ] Code reviewed by category (api, services, models, config)
- [ ] New files reviewed for pattern consistency
- [ ] CRITICAL issues: 0
- [ ] MAJOR issues: resolved or approved
- [ ] Test coverage adequate
- [ ] No security concerns
- [ ] No hardcoded secrets
- [ ] Comments/docs adequate for complex changes
- [ ] Patterns match existing code

## For Multiple Microservices

These guides work for ANY submodule structure:

```
myproject/
├── backend-template/        ← Review using these guides
├── frontend-template/       ← Same process
├── mobile-app/              ← Same process
└── shared-services/         ← Same process
```

Each submodule uses the same review workflow. Just `cd` into the right one.

## Integration with Your Project

### Add to Your Git Config

```bash
# Make reviewing easier
git config --global alias.submodule-status 'diff --stat --submodule=short'
git config --global alias.submodule-diff 'diff --submodule=diff'

# Then use:
git submodule-status
git submodule-diff
```

### Add to Your Shell

```bash
# Add to ~/.bashrc or ~/.zshrc
source /home/matthew/workspace/interviews/genhealth/.claude/review-commands.sh

# Then use:
review_lint backend-template
review_types backend-template
review_tests backend-template
```

### Use with Claude Code

When using `/review-standard`:

```
I want to review code in backend-template.

Pre-checks:
✅ Ruff: 0 violations
✅ MyPy: 0 errors
✅ Pytest: 100% passing (24/24)

Changes:
- Modified: 12 files
- Added: 23 files
- Deleted: 1 file

Please review using /review-standard.
File references use: backend-template/app/api/orders.py
```

Then invoke: `/review-standard`

## FAQs

### Q: Why don't I see code changes with `git diff`?
**A:** By default git only shows commit hashes in submodules. Use `git diff --submodule=diff` to see actual code.

### Q: Can I review before running tests?
**A:** No. If tests fail, the review is BLOCKED. This is non-negotiable - tests must pass first.

### Q: How long does a review take?
**A:** Depends on scope:
- **Quick check**: 5-10 min (read diffs, verify patterns)
- **Standard review**: 15-30 min (detailed code review)
- **Thorough review**: 30-60 min (with Claude Code agents)

### Q: What if the scope is too large?
**A:** Switch to `/review-thorough` instead of `/review-standard`. Use agents for specialized analysis.

### Q: Should I review if tests fail?
**A:** **No.** This is a CRITICAL BLOCKER. Code must pass ruff, mypy, and pytest before any code review.

### Q: How do I handle database migrations?
**A:** Check `alembic/versions/` for new migration files. Review for:
- Backward compatibility
- Data safety
- Index creation performance

### Q: What about configuration changes?
**A:** Always review:
- `Dockerfile` - security (root user, secrets, caching)
- `pyproject.toml` - dependency changes, versions
- `devspace.yaml` - dev environment consistency
- `app/core/config.py` - feature flags, settings

## Next Steps

1. **Pick a submodule** to review (or use `backend-template` as practice)
2. **Read the quick reference**: [SUBMODULE-REVIEW-QUICK-REF.md](SUBMODULE-REVIEW-QUICK-REF.md)
3. **Run pre-checks** in the submodule directory
4. **Follow the workflow** in [REVIEW-SUBMODULE-WORKFLOW.md](REVIEW-SUBMODULE-WORKFLOW.md)
5. **Use helper commands** from [review-commands.sh](review-commands.sh)
6. **Leverage Claude Code** as described in [SUBMODULE-WITH-CLAUDE-CODE.md](SUBMODULE-WITH-CLAUDE-CODE.md)

## Support

- **Quick questions?** → Check [SUBMODULE-REVIEW-QUICK-REF.md](SUBMODULE-REVIEW-QUICK-REF.md)
- **How to do X?** → Check [SUBMODULE-REVIEW-GUIDE.md](SUBMODULE-REVIEW-GUIDE.md)
- **Full process?** → Follow [REVIEW-SUBMODULE-WORKFLOW.md](REVIEW-SUBMODULE-WORKFLOW.md)
- **Using Claude Code?** → See [SUBMODULE-WITH-CLAUDE-CODE.md](SUBMODULE-WITH-CLAUDE-CODE.md)
- **Scripting reviews?** → Use [review-commands.sh](review-commands.sh)

---

**Last Updated**: 2026-01-05
**Applies to**: Any git submodule review across all microservices
