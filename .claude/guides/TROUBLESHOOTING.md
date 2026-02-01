# Troubleshooting

## Service Onboarding Issues

### Service not appearing in `devspace dev`

**Problem**: Created a service but it doesn't start with `devspace dev`.

**Solution**:
1. Check services.yaml has `enabled: true`:
   ```bash
   yq '.services["<name>"].enabled' services.yaml
   ```
2. Regenerate DevSpace config:
   ```bash
   ./scripts/generate-service-config.sh
   ```
3. Verify services-generated.yaml includes service:
   ```bash
   grep "<name>" services-generated.yaml
   ```
4. Restart DevSpace:
   ```bash
   devspace purge && devspace dev
   ```

### Database not created for backend service

**Problem**: Backend service can't connect to database.

**Solution**:
1. Ensure postgres is running: `devspace list`
2. Create database:
   ```bash
   kubectl exec -it postgres -- createdb <database_name>
   ```
3. Run migrations:
   ```bash
   devspace run alembic-upgrade
   ```

### Port conflict when adding service

**Problem**: Port already in use by another service.

**Solution**:
1. Let script auto-assign (omit `--port`):
   ```bash
   ./scripts/add-service.sh user-service backend
   ```
2. Or check used ports:
   ```bash
   yq '.services[].dev_port' services.yaml
   ```

### Service validation fails

**Problem**: `validate-service.sh` reports errors.

**Solution**:
1. Read the error output carefully
2. Common fixes:
   - Missing Dockerfile: Check template generated correctly
   - Missing services.yaml entry: Re-run add-service.sh
   - Not in services-generated.yaml: Run generate-service-config.sh

### Copier fails during service generation

**Problem**: `copier copy` fails with template errors.

**Solution**:
1. Check Copier is installed: `copier --version`
2. Check yq is installed: `yq --version`
3. Ensure template directory exists
4. Try with explicit defaults:
   ```bash
   copier copy ./fastapi-template ./services/test-service --defaults
   ```

## Template Sync Issues

### Copier update fails

**Problem**: `copier update` has merge conflicts.

**Solution**:
1. Preview changes first: `copier update --pretend`
2. Apply with conflict markers: `copier update`
3. Resolve conflicts manually in your editor
4. Verify with: `git diff`

### Lost customizations after update

**Problem**: Template sync overwrote custom changes.

**Solution**:
1. Check git history: `git log --oneline -10`
2. Restore from previous commit: `git checkout HEAD~1 -- <file>`
3. Future: Mark files as "skip" in .copier-answers.yml
