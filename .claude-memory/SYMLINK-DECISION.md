# Symlink Approach Decision (Day 6)

## Testing Summary

Validated symlink approach for distributing `.claude/` configuration from workspace-template to microservices.

**Test Date**: 2026-01-05 (Phase 1, Day 6)

---

## Approach 1: Full Symlink (REJECTED)

### Structure
```
service-repo/
└── .claude -> ../workspace-template/.claude/
```

### Test Results
- ✅ Works for reading shared configuration
- ✅ Git stores symlink correctly (mode 120000)
- ✅ Relative path is portable
- ❌ **CRITICAL FLAW**: Cannot have local `.claude/domain/` directory
- ❌ Services need their own domain-specific memory files

### Verdict: **REJECTED** - Incompatible with per-service memory requirement

---

## Approach 2: Selective Symlinks (RECOMMENDED)

### Structure
```
service-repo/
├── .claude/
│   ├── agents -> ../../workspace-template/.claude/agents/     (symlink)
│   ├── commands -> ../../workspace-template/.claude/commands/ (symlink)
│   ├── shared -> ../../workspace-template/.claude/shared/     (symlink)
│   └── domain/                                                 (local directory)
│       ├── dev-commands.md
│       ├── domain-glossary.md
│       ├── database-schema.md
│       ├── architecture.md
│       └── common-mistakes.md
```

### Test Results
- ✅ Shared configuration accessible via symlinks
- ✅ Local `.claude/domain/` directory works perfectly
- ✅ Git preserves symlinks and local files correctly
- ✅ Can read/write domain files independently
- ✅ Relative paths are portable

### Requirements
**Directory Layout** (STRICT):
```
workspace/
├── workspace-template/     # Central configuration repo
│   └── .claude/
│       ├── agents/
│       ├── commands/
│       └── shared/
└── service-name/           # Microservice repo (sibling)
    └── .claude/
        ├── agents -> ../../workspace-template/.claude/agents/
        ├── commands -> ../../workspace-template/.claude/commands/
        ├── shared -> ../../workspace-template/.claude/shared/
        └── domain/         # Service-specific memory
```

**Critical**: Repos MUST be siblings in the same parent directory.

### When Symlinks Break
Symlinks become broken (dangling) when:
1. Service repo cloned without workspace-template in sibling location
2. Repos moved to different parent directories
3. Service copied to location without workspace-template

**Solution**: Clone/place workspace-template as sibling to service repos.

### Git Behavior
```bash
# What git stores
$ git ls-tree HEAD:.claude
120000 blob agents         # Symlink to ../../workspace-template/.claude/agents
120000 blob commands       # Symlink to ../../workspace-template/.claude/commands
040000 tree domain         # Actual directory with files
120000 blob shared         # Symlink to ../../workspace-template/.claude/shared

# On clone
$ git clone service-repo
# Symlinks are preserved, but may be broken if workspace-template missing
# domain/ directory and files are copied normally
```

### Verdict: **RECOMMENDED** - Meets all requirements with manageable constraints

---

## Approach 3: Copy with Sync (FALLBACK)

### Structure
```
service-repo/
└── .claude/                  # Entire directory copied
    ├── agents/               # Copied from template
    ├── commands/             # Copied from template
    ├── shared/               # Copied from template
    └── domain/               # Service-specific (not from template)
```

### Benefits
- ✅ No symlink dependency
- ✅ Works anywhere (no directory layout constraints)
- ✅ Repo is fully self-contained

### Drawbacks
- ❌ Configuration can drift out of sync
- ❌ Requires `/sync-templates` skill to propagate updates
- ❌ Manual sync step needed after workspace-template changes
- ❌ Multiple copies of same configuration

### Verdict: **FALLBACK** - Use only if symlinks fail on user's filesystem

---

## Decision for `/init-microservice` Implementation

### Primary Approach: Selective Symlinks

**Reasons**:
1. Zero drift - changes to workspace-template immediately available to all services
2. Single source of truth for agents, commands, shared docs
3. Local domain/ for service-specific memory
4. Proven to work on current filesystem

**Implementation in `/init-microservice`**:
```bash
# Create service directory
mkdir -p $SERVICE_NAME/.claude/domain

# Create selective symlinks
cd $SERVICE_NAME/.claude
ln -s ../../workspace-template/.claude/agents agents
ln -s ../../workspace-template/.claude/commands commands
ln -s ../../workspace-template/.claude/shared shared

# Copy memory templates to domain/
cp ../../workspace-template/.claude-memory/templates/template-*.md domain/
# Rename template-*.md → *.md in domain/

# Initialize git
cd $SERVICE_NAME
git init
git add .claude
```

### Fallback Detection

If symlinks fail (filesystem doesn't support them), `/init-microservice` should:
1. Detect symlink failure (test with `test -L .claude/agents`)
2. Fall back to copy approach
3. Warn user that `/sync-templates` will be needed for updates
4. Document sync requirement in service README

---

## Validation Checklist (Completed)

- [x] Test full symlink approach → Rejected
- [x] Test selective symlinks → Works perfectly
- [x] Verify git preserves symlinks → Confirmed (mode 120000)
- [x] Test clone behavior → Symlinks preserved, may be broken
- [x] Test with workspace-template present → Symlinks work
- [x] Verify local domain/ write access → Confirmed
- [x] Document directory layout requirements → Above
- [x] Plan fallback approach → Copy with `/sync-templates`

---

## Recommendation for Day 7-8 Implementation

**Use selective symlinks** for `/init-microservice` skill with:

1. **Directory structure validation**:
   - Check if workspace-template exists as sibling
   - Warn if not in expected location

2. **Symlink creation**:
   - Create `.claude/domain/` as local directory
   - Symlink `agents/`, `commands/`, `shared/` to workspace-template

3. **Fallback handling**:
   - Test if symlinks work after creation
   - If broken, offer to switch to copy approach

4. **Documentation**:
   - Add note to service README about directory layout requirement
   - Include troubleshooting for broken symlinks

---

**Created**: 2026-01-05 (Day 6 - Phase 1.6)
**Status**: Decision approved, ready for implementation

**Next**: Implement `/init-microservice` skill (Days 7-8) using selective symlink approach.
