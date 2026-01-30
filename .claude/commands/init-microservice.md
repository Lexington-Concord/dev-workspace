---
description: Bootstrap new microservice from template
argument-hint: [service-name]
---

# Initialize Microservice

Create a new microservice with Claude Code configuration, memory templates, and optional backend-template structure.

## Usage

```bash
# Interactive mode (prompts for details)
/init-microservice

# With service name (still prompts for other details)
/init-microservice my-service
```

## Arguments

- **service-name**: Name for the new service (optional, will prompt if not provided)

## When to Use

- Starting a new FastAPI microservice as **standalone repo** (sibling to workspace-template)
- Need standardized project structure with symlinks to shared config
- Want Claude Code configuration pre-configured
- Need memory system set up from start

## When NOT to Use

- **Service inside meta-work** → Use `./scripts/add-service.sh` instead (see below)
- Adding Claude config to existing service → Manually copy `.claude/` structure
- Non-Python services → Adapt manually, templates are Python-focused
- Don't want git initialization → Use manual setup instead

## Alternative: Services Inside meta-work

For services that should be orchestrated by meta-work (share infrastructure, run together):

```bash
cd /home/matthew/workspace/meta-work
./scripts/add-service.sh user-service backend --port 8001
```

This creates the service in `services/user-service/` and registers it in `services.yaml`.
See CLAUDE.md "Multi-Service Architecture" section for details.

## What It Does

### 1. Gather Service Information

Prompts user for:
- **Service name** (validates: lowercase, hyphens only, no spaces)
- **Port number** (default: 8000)
- **Description** (brief service purpose)
- **Include backend-template?** (optional FastAPI starter)

### 2. Validate Environment

- Checks if `workspace-template/` exists as sibling directory
- Validates service name format
- Checks if target directory already exists
- Warns if directory layout won't support symlinks

### 3. Create Service Structure

Creates directory structure:
```
../service-name/
├── .claude/
│   ├── agents -> ../../workspace-template/.claude/agents/
│   ├── commands -> ../../workspace-template/.claude/commands/
│   ├── shared -> ../../workspace-template/.claude/shared/
│   └── domain/
│       ├── dev-commands.md
│       ├── domain-glossary.md
│       ├── database-schema.md
│       ├── architecture.md
│       └── common-mistakes.md
├── README.md
└── (backend-template files if requested)
```

### 4. Set Up Selective Symlinks

Creates symlinks to workspace-template for:
- `.claude/agents/` → shared agent definitions
- `.claude/commands/` → shared skills
- `.claude/shared/` → shared documentation

**Note**: Requires workspace-template as sibling directory (see SYMLINK-DECISION.md)

### 5. Copy Memory Templates

Copies templates from `workspace-template/.claude-memory/templates/`:
- `template-dev-commands.md` → `dev-commands.md`
- `template-domain-glossary.md` → `domain-glossary.md`
- `template-database-schema.md` → `database-schema.md`
- `template-architecture.md` → `architecture.md`
- `template-common-mistakes.md` → `common-mistakes.md`

### 6. Customize Templates

Updates template placeholders:
- Replaces `[SERVICE_NAME]` with actual service name
- Updates port numbers in dev-commands.md
- Sets creation date to today
- Fills in service description

### 7. Copy Backend Template (Optional)

If user requests backend-template:
- Copies FastAPI project structure
- Updates service name in configs
- Configures port numbers
- Sets up pyproject.toml with service name

### 8. Initialize Git Repository

```bash
git init
git add .
git commit -m "Initial commit: Bootstrap [service-name] from workspace-template"
```

### 9. Generate README

Creates service README.md with:
- Service name and description
- Quick start instructions
- Development commands
- Port information
- Link to workspace-template

## Directory Layout Requirement

**CRITICAL**: For symlinks to work, directory layout must be:

```
workspace/
├── workspace-template/     # Central configuration repo
└── service-name/           # New microservice (created here)
```

Services **must be siblings** to workspace-template.

**If not using sibling layout**: Skill will warn and offer to use copy approach instead of symlinks.

## Examples

### Example 1: Basic Microservice

```bash
/init-microservice

# Prompts will ask:
# Service name: user-auth-service
# Port: 8001
# Description: User authentication and authorization
# Include backend-template? No
```

Result: Service created at `../user-auth-service/` with memory templates only.

### Example 2: FastAPI Microservice

```bash
/init-microservice api-gateway

# Prompts will ask:
# Port: 8000
# Description: API gateway for microservices
# Include backend-template? Yes
```

Result: Full FastAPI service at `../api-gateway/` with backend-template code.

### Example 3: Custom Port

```bash
/init-microservice

# Prompts:
# Service name: notification-service
# Port: 8003
# Description: Email and SMS notifications
# Include backend-template? Yes
```

Result: Service at `../notification-service/` with port 8003 configured.

## Validation Rules

### Service Name

**Valid**:
- `user-service` ✅
- `api-gateway` ✅
- `notification-worker` ✅
- `auth` ✅

**Invalid**:
- `UserService` ❌ (uppercase)
- `user_service` ❌ (underscores)
- `user service` ❌ (spaces)
- `123-service` ❌ (starts with number)

**Format**: lowercase letters, hyphens only, must start with letter

### Port Number

- Range: 1024-65535
- Common: 8000-8010 for local development
- Default: 8000 if not specified

## After Execution

1. **Verify symlinks work**:
   ```bash
   cd ../service-name
   ls .claude/commands/  # Should show workspace-template skills
   ```

2. **Customize memory files**:
   ```bash
   # Edit service-specific context
   vi .claude/domain/dev-commands.md
   vi .claude/domain/domain-glossary.md
   ```

3. **Load context in Claude**:
   ```bash
   /domain-context  # Load all memory for this service
   ```

4. **Start development** (if using backend-template):
   ```bash
   cd ../service-name
   devspace dev
   ```

## Troubleshooting

### "workspace-template not found as sibling"

**Problem**: workspace-template is not in expected location

**Solution**:
1. Clone workspace-template to parent directory:
   ```bash
   cd ..
   git clone <workspace-template-url>
   cd -
   ```
2. Run `/init-microservice` again

**Alternative**: Skill will offer copy approach instead of symlinks

### "Directory already exists"

**Problem**: Target service directory already exists

**Solution**:
1. Choose different service name
2. OR remove existing directory (careful!)
3. OR manually add Claude config to existing service

### Symlinks appear broken

**Problem**: Symlinks created but can't access files

**Solution**:
1. Verify directory layout (must be siblings)
2. Check workspace-template path:
   ```bash
   readlink .claude/commands
   # Should show: ../../workspace-template/.claude/commands
   ```
3. See SYMLINK-DECISION.md for details

## Output Format

```markdown
# Initializing Microservice: user-auth-service

## Configuration
- Name: user-auth-service
- Port: 8001
- Description: User authentication and authorization
- Backend template: No

## Progress

✅ Validated service name
✅ Checked workspace-template exists (../../workspace-template)
✅ Created service directory (../user-auth-service)
✅ Created .claude/ structure
✅ Created selective symlinks:
   - agents -> ../../workspace-template/.claude/agents
   - commands -> ../../workspace-template/.claude/commands
   - shared -> ../../workspace-template/.claude/shared
✅ Copied 5 memory templates to .claude/domain/
✅ Customized templates with service details
✅ Initialized git repository
✅ Generated README.md

## Next Steps

1. Navigate to service:
   cd ../user-auth-service

2. Customize memory files:
   - .claude/domain/dev-commands.md
   - .claude/domain/domain-glossary.md
   - .claude/domain/database-schema.md

3. Load context:
   /domain-context

4. Start development!

Service created successfully at: ./user-auth-service
```

## Related Skills

- `/domain-context` - Load all memory files for the new service
- `/recall` - Search memory files
- `/remember` - Add new learnings to memory

## Implementation Notes

**For Claude Code**: This skill requires:
1. AskUserQuestion tool for gathering service details
2. Bash tool for directory/file operations
3. Write tool for README and customized templates
4. Edit tool for updating placeholders

**Execution order**:
1. Prompt for service details
2. Validate inputs
3. Create directory structure
4. Set up symlinks
5. Copy and customize templates
6. Optional: Copy backend-template
7. Initialize git
8. Generate README

---

**Tip**: After creating a service, immediately run `/domain-context` to load the memory templates and start customizing them for your specific service.
