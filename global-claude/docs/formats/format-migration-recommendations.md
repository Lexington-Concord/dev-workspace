# Format Migration Recommendations

Future improvements for the plan format specification. These recommendations capture evolution possibilities while maintaining backward compatibility.

## Current Format Version

**Version**: 2.0 (January 2026)

The current format is stable and production-ready. These recommendations are for future versions.

---

## Format Version 3.0 Roadmap

### 1. Explicit Format Version Field

**Recommendation**: Add `format_version` field to frontmatter.

**Current**:
```yaml
---
plan_type: implementation
status: in_progress
---
```

**Proposed**:
```yaml
---
format_version: "3.0"
plan_type: implementation
status: in_progress
---
```

**Benefits**:
- Enable parsers to handle multiple format versions
- Clear migration path for breaking changes
- Explicit compatibility requirements

**Migration**: Auto-populate on next plan update. Default to "2.0" if missing.

---

### 2. Explicit Parent/Child Relationships

**Recommendation**: Use frontmatter fields for hierarchy instead of directory inference.

**Current**:
```yaml
---
parent_path: ../../main.md
plan_root: my-epic
---
```

**Proposed**:
```yaml
---
parent_plan_id: my-epic/main
child_plans:
  - implementation/phase-1-setup
  - implementation/phase-2-core
  - verification/testing-strategy
---
```

**Benefits**:
- Explicit relationships, no path resolution needed
- Enables non-hierarchical plan references
- Simplifies plan relocation

**Migration**: Generate IDs from current paths. Update on save.

---

### 3. Structured Task Metadata

**Recommendation**: Extend checkbox syntax for task metadata.

**Current**:
```markdown
- [ ] Create authentication endpoint
- [x] Design database schema
```

**Proposed** (TOML-style inline metadata):
```markdown
- [ ] Create authentication endpoint {estimate: 2h, assignee: "@alice"}
- [x] Design database schema {completed: 2026-01-28}
```

**Alternative** (YAML task blocks):
```yaml
tasks:
  - id: task-1
    description: Create authentication endpoint
    status: pending
    estimate: 2h
    assignee: "@alice"
  - id: task-2
    description: Design database schema
    status: completed
    completed_at: 2026-01-28
```

**Benefits**:
- Track estimates vs actuals
- Assignee tracking
- Completion timestamps
- Dependency tracking

**Migration**: Parse existing checkboxes, offer conversion prompt.

---

### 4. JSON Schema for Frontmatter

**Recommendation**: Create formal JSON Schema for frontmatter validation.

**File**: `plan-frontmatter-schema.json`

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["plan_type", "status", "created"],
  "properties": {
    "format_version": {
      "type": "string",
      "pattern": "^\\d+\\.\\d+$"
    },
    "plan_type": {
      "enum": ["implementation", "sub_plan", "epic"]
    },
    "status": {
      "enum": ["draft", "in_progress", "blocked", "completed", "abandoned"]
    },
    "created": {
      "type": "string",
      "format": "date"
    }
  }
}
```

**Benefits**:
- IDE autocompletion for frontmatter
- CI/CD validation
- Clear field documentation

**Migration**: Schema validates existing plans. No changes required.

---

## Deprecation Timeline

### Format Version 2.0 (Current)

Deprecated patterns that still work but emit warnings:

| Pattern | Deprecated | Removal Target |
|---------|------------|----------------|
| `- [ ] ~~task~~` | v2.0 | v3.0 |
| `#### 1.1 Task` | v2.0 | v3.0 |
| `parent_path` inference | v2.0 | v4.0 |

### Format Version 3.0 (Planned)

Features to remove:

- **Strikethrough completion**: Must use `- [x] task (cancelled: reason)`
- **Subsection-as-task**: Must use explicit checkboxes
- **H3/H4 phase headers**: Already removed in v2.0

---

## Backward Compatibility Strategy

### Version Detection

```python
def detect_format_version(frontmatter: dict) -> str:
    """Detect format version from frontmatter."""
    # Explicit version
    if version := frontmatter.get("format_version"):
        return version

    # Heuristic: level field indicates v1.0 (removed in v2.0)
    if "level" in frontmatter:
        return "1.0"

    # Default to current version
    return "2.0"
```

### Migration Commands

```bash
# Check plan format version
validate_plan_format.py plan.md --version

# Migrate plan to latest format
migrate_plan_format.py plan.md --to 3.0

# Batch migrate all plans
find ~/.claude/plans -name "main.md" -exec migrate_plan_format.py {} --to 3.0 \;
```

---

## Implementation Priority

| Feature | Priority | Complexity | Dependencies |
|---------|----------|------------|--------------|
| Format version field | High | Low | None |
| JSON Schema | High | Medium | Format version |
| Explicit relationships | Medium | Medium | Format version |
| Structured tasks | Low | High | Format version, Schema |

---

## Contributing

To propose format changes:

1. Open GitHub Issue with `format-proposal` label
2. Include:
   - Current behavior
   - Proposed behavior
   - Migration path
   - Backward compatibility impact
3. Review period: 2 weeks
4. Implementation after consensus

---

**Last Updated**: 2026-01-28
