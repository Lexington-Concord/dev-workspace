# Claude Memory System

**Persistent context for agentic-first development**

This directory contains memory templates that provide persistent context to Claude Code across sessions. Never explain dev commands, database schema, or domain concepts again.

**See also**: [SYMLINK-DECISION.md](SYMLINK-DECISION.md) - Implementation approach for distributing `.claude/` to microservices

---

## Quick Start

### For New Services

1. Run `/init-microservice` skill (when available, Day 7-8)
   - OR manually: copy `templates/*.md` to your service's `.claude/domain/` directory
2. Customize each file with your project specifics
3. Run `/domain-context` skill to load all context

### Loading Context

```bash
# Load all domain context into conversation
/domain-context

# Search for specific information
/recall "database migration"
/recall "alembic"
```

---

## Directory Structure

```
.claude-memory/
├── README.md                           # This file
├── SKILL-FORMAT-SPEC.md                # Skill format documentation
└── templates/                          # Memory templates
    ├── template-dev-commands.md        # Development commands reference
    ├── template-domain-glossary.md     # Business terms & concepts
    ├── template-database-schema.md     # Database structure (static)
    ├── template-architecture.md        # Architecture decisions
    └── template-common-mistakes.md     # Lessons learned
```

### Per-Service Memory (Not in This Repo)

Each microservice has its own `.claude/domain/` directory:

```
your-service/
└── .claude/
    └── domain/
        ├── dev-commands.md        # Service-specific commands
        ├── domain-glossary.md     # Service domain concepts
        ├── database-schema.md     # Service database schema
        ├── architecture.md        # Service architecture
        └── common-mistakes.md     # Service-specific gotchas
```

---

## Memory Files Explained

### 1. dev-commands.md ⭐ **HIGHEST VALUE**

**Purpose**: Eliminate repetitive command explanations

**Contains**:
- Python testing commands (`uv run pytest`, `uv run ruff check`)
- Database migration commands (`devspace run alembic-revision`)
- Development environment commands (`devspace dev`, `devspace logs`)
- Git, Docker, Kubernetes common operations
- Project-specific scripts

**Update When**:
- Adding new tools or scripts
- Changing command patterns
- Discovering useful command flags

**Example Usage**:
```
Claude: "How do I run tests with coverage?"
→ Loads dev-commands.md
→ Shows: `uv run pytest --cov`
```

---

### 2. domain-glossary.md

**Purpose**: Document business terminology and service responsibilities

**Contains**:
- Business term definitions
- Service responsibilities and ownership
- Key workflows and processes
- Common acronyms
- External integrations

**Update When**:
- New business concepts emerge
- Service responsibilities change
- New integrations added
- Team members ask "what does X mean?"

---

### 3. database-schema.md

**Purpose**: Provide database structure reference (static snapshot)

⚠️ **IMPORTANT**: This is a STATIC document requiring manual updates.
Phase 2 Database Schema MCP will replace this with live introspection.

**Contains**:
- Table structures (columns, types, constraints)
- Relationships and foreign keys
- Indexes and performance notes
- Migration patterns
- Common query patterns

**Update When**:
- After EVERY database migration
- Adding/modifying indexes
- Changing relationships

**Staleness Warning**: `/domain-context` will warn if this file is >30 days old.

---

### 4. architecture.md

**Purpose**: Document design decisions and patterns

**Contains**:
- System architecture overview
- Architecture Decision Records (ADRs)
- Design patterns used
- Code organization principles
- Error handling strategy
- Authentication/authorization
- Performance considerations

**Update When**:
- Making architectural changes
- Adding new design pattern
- Recording important decisions
- Changing deployment strategy

---

### 5. common-mistakes.md

**Purpose**: Help avoid repeating past mistakes

**Contains**:
- Bugs that wasted significant time
- Anti-patterns to avoid
- Edge cases and gotchas
- Debugging tips
- Security issues

**Update When**:
- Fixing a non-obvious bug
- Discovering an anti-pattern
- Learning a hard lesson
- Security issue found

---

## Skills (Available After Day 2+)

### `/domain-context` (Day 2)

Loads all `.claude/domain/*.md` files into the conversation.

**Features**:
- Shows last-modified timestamps
- Warns if files >30 days old (staleness detection)
- Displays all context in scannable format

**When to Use**:
- Starting a new coding session
- Need full project context
- Working on unfamiliar area

### `/recall <query>` (Day 3)

Searches all memory files for specific keywords.

**Features**:
- Grep-based search across all `.claude/domain/*.md` files
- Shows matching lines with context (3 lines before/after)
- Groups results by file
- Limits to top 10 matches

**When to Use**:
- Need specific information quickly
- Can't remember which file contains info
- Want to see all mentions of a concept

**Examples**:
```bash
/recall "alembic-revision"
/recall "postgres"
/recall "user lifecycle"
```

### `/remember` (Day 9)

Captures learnings from conversation into memory files.

**Features**:
- Prompts for category (commands, database, domain, architecture, mistakes)
- Appends to appropriate file with timestamp
- Maintains chronological log

**When to Use**:
- Just fixed an interesting bug
- Learned a new command or pattern
- Want to document a decision
- Discovered a gotcha

### `/init-microservice` (Days 7-8)

Bootstrap a new microservice from template.

**Features**:
- Copies fastapi-template or react-template structure
- Sets up `.claude/domain/` with memory templates
- Initializes git repository
- Configures service-specific settings

**When to Use**:
- Creating a new microservice
- Want consistent project structure

---

## Workflow

### Daily Development Workflow

1. **Start of Session**
   ```bash
   /domain-context  # Load full context
   ```

2. **During Development**
   ```bash
   /recall "specific term"  # Find info quickly
   ```

3. **After Fixing Bug/Learning Something**
   ```bash
   /remember  # Capture learning
   ```

4. **After Schema Migration**
   - Manually update `database-schema.md`
   - Add migration notes

---

## Best Practices

### Keeping Memory Fresh

✅ **DO**:
- Update `dev-commands.md` when adding new tools/scripts
- Update `database-schema.md` after EVERY migration
- Run `/domain-context` at start of each session
- Use `/remember` to capture learnings as you go
- Review staleness warnings from `/domain-context`

❌ **DON'T**:
- Let files go stale for months
- Ignore staleness warnings
- Forget to document new patterns
- Skip updating after schema changes

### File Size

- Keep files scannable (< 500 lines ideal)
- Use clear headers and sections
- Link to external docs for deep dives
- Remove outdated information

### Git Workflow

**Branching**:
- Memory files are git-tracked in `.claude/domain/`
- Changes merge across branches like code

**Merge Conflicts**:
- Day 5 testing will add `.gitattributes` for automatic merge
- OR document manual merge strategies
- `common-mistakes.md` most likely to conflict (everyone appends)

**Collaboration**:
- Keep memory files in sync with main branch
- Review memory changes in PRs
- Onboard new developers with memory files

---

## Architecture Alignment

This memory system aligns with **ROADMAP.md Phase 3** architecture:

**Level 1: Universal Templates** (this directory)
- Reusable templates in `.claude-memory/templates/`
- Distributed via `/init-microservice` skill

**Level 2: Project-Specific Context** (per service)
- Instances in `.claude/domain/`
- Customized for each service

**Future: Phase 2 MCP Servers** (live context)
- Database Schema MCP will replace static `database-schema.md`
- Service Monitor MCP will provide live service status
- Federated Memory MCP will enable knowledge sharing

---

## Git Workflow & Merge Behavior

### Union Merge Strategy

Memory files use **union merge strategy** to automatically combine changes from multiple branches.

**Configuration**: `.gitattributes` file specifies:
```
.claude/domain/*.md merge=union
.claude-memory/templates/*.md merge=union
```

**How It Works**:
- When two developers modify the same section, git keeps BOTH changes
- No manual conflict resolution needed for append-only content
- Perfect for command lists, glossary entries, and mistake logs

**Example**:
```bash
# Developer 1 adds command
git checkout -b feature/add-command-1
# Edit dev-commands.md, add "# Check database connection"
git commit -am "Add database connection check"

# Developer 2 adds different command (from main)
git checkout main
git checkout -b feature/add-command-2
# Edit dev-commands.md, add "# Reset local database"
git commit -am "Add database reset command"

# Merge both branches
git checkout main
git merge feature/add-command-1  # Fast-forward
git merge feature/add-command-2  # Union merge - both commands preserved!
```

**Result**: Both commands appear in dev-commands.md automatically!

### When Union Merge Might Cause Issues

**Scenario 1: Conflicting Definitions**
If two developers define the SAME term differently in domain-glossary.md, union merge will keep both definitions.

**Solution**: Review merged content, manually deduplicate

**Scenario 2: Timestamp Updates**
Multiple "Last Updated" lines might appear.

**Solution**: Manually clean up after merge, keep latest timestamp

### Best Practices for Memory File Changes

1. **Pull before editing**: `git pull` to get latest changes
2. **Append when possible**: Add new content at end of sections
3. **One concept per commit**: Makes it easier to review merged content
4. **Review after merge**: Check that union merge produced sensible results
5. **Communicate on large changes**: Coordinate with team if restructuring files

### Manual Conflict Resolution (Rare)

If you need to manually resolve conflicts:
```bash
# View conflict markers
git diff

# Edit file to remove markers and combine content
# <<<<<<< HEAD
# Your changes
# =======
# Their changes
# >>>>>>> branch-name

# Mark as resolved
git add .claude/domain/filename.md
git commit
```

---

## Troubleshooting

### "Directory `.claude/domain/` not found"

**Solution**: Run `/init-microservice` or manually create the directory and copy templates.

### "Files are stale (>30 days old)"

**Solution**: Review and update the indicated files. Pay special attention to `database-schema.md` after migrations.

### "Cannot find information with /recall"

**Possible Causes**:
- Information not documented yet → use `/remember` to add it
- Using wrong search terms → try synonyms or broader terms
- File doesn't exist → check if `.claude/domain/` is set up

### Unexpected Merge Results

**Problem**: After merging branches, memory file has duplicate or conflicting content

**Solution**:
1. This is expected with union merge strategy
2. Review the merged content
3. Manually deduplicate or reconcile conflicts
4. Commit the cleaned-up version
5. Consider coordinating with team on large structural changes

---

## Contributing

### Adding New Templates

1. Create new template in `templates/` directory
2. Document in this README
3. Update `/init-microservice` skill to copy it
4. Update `/domain-context` skill to load it

### Improving Existing Templates

1. Edit template in `templates/` directory
2. Test with real project
3. Update this README if structure changes

---

## Timeline

**Day 1 (Today)**: ✅ Memory templates created
**Day 2**: `/domain-context` skill
**Day 3**: `/recall` skill
**Day 4**: Populate first real memory files
**Day 5**: Git conflict testing
**Days 7-8**: `/init-microservice` skill
**Day 9**: `/remember` skill
**Day 10**: Documentation & polish

**Phase 2** (Weeks 3-4): Database Schema MCP (replaces static schema.md)

---

## Success Metrics

**Immediate Value** (Days 1-2):
- ✅ **No more repeating dev commands to Claude** ⭐

**Short-term Value** (Days 3-5):
- ✅ Context persists across sessions
- ✅ Search works across all memory

**Medium-term Value** (Days 6-10):
- ✅ New services bootstrap in <2 minutes
- ✅ Team shares knowledge via memory files

**Long-term Value** (Phase 2+):
- ✅ Live context via MCP servers
- ✅ Never explain database schema (automated)
- ✅ Cross-repo context sharing

---

## FAQ

**Q: Why markdown instead of a database?**
A: Git-tracked, human-readable, easy to edit, version-controlled, works offline.

**Q: Won't files get out of sync with code?**
A: Yes, that's why we have staleness warnings and Phase 2 MCP for live context.

**Q: How is this different from code comments?**
A: This is conceptual/domain knowledge, not implementation details. Different audience.

**Q: Do I need all 5 memory files?**
A: Start with `dev-commands.md` and add others as needed. Don't over-document.

**Q: Can I add custom memory files?**
A: Yes! Add any `.md` file to `.claude/domain/` and it will be loaded by `/domain-context`.

---

**Last Updated**: 2026-01-05 (Day 1 of Phase 1)
**Status**: Templates complete, skills pending

*Welcome to the future of agentic development. Context that persists.*
