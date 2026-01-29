# Plan Format Specifications

Reference documentation for all plan-related data structures used by the planning system.

## Quick Reference

| Format | Purpose | When to Use |
|--------|---------|-------------|
| [Plan File Format](plan-file-format-spec.md) | Complete plan file structure | Creating/editing plans |
| [Frontmatter Fields](frontmatter-fields-reference.md) | YAML frontmatter dictionary | Understanding metadata |
| [GitHub Issue Format](github-issue-format-spec.md) | Issue creation and parsing | GitHub sync integration |
| [Handoff Format](handoff-format-spec.md) | Session handoff documents | Session resumption |
| [Parsing Patterns](parsing-patterns-reference.md) | Regex patterns inventory | Maintaining parsers |
| [Validation Examples](format-validation-examples.md) | Valid/invalid examples | Debugging format issues |
| [Migration Recommendations](format-migration-recommendations.md) | Future format improvements | Planning format evolution |

## Templates

Copy-paste ready templates for creating new plans and handoffs:

| Template | Purpose |
|----------|---------|
| [plan-template.md](templates/plan-template.md) | Implementation plan (single deliverable) |
| [plan-template-with-subplans.md](templates/plan-template-with-subplans.md) | Epic plan with sub-plan structure |
| [handoff-template.md](templates/handoff-template.md) | Session handoff document |
| [github-issue-template.md](templates/github-issue-template.md) | Phase issue body format |

## Two Valid Plan Formats

The planning system supports **two distinct plan formats** for different use cases:

### 1. Implementation Plans

**Use for**: Specific features, bug fixes, refactoring tasks with clear deliverables.

**Characteristics**:
- Directory structure: `plan-name/main.md`
- Full YAML frontmatter with automated tracking
- Standard checkboxes (`- [ ]` / `- [x]`)
- Progress calculated from checkbox completion
- Optional GitHub sync via `/plan-to-issues`

**Example**: [delightful-knitting-eclipse/main.md](../../plans/delightful-knitting-eclipse/main.md)

### 2. Epic Plans

**Use for**: Large-scope projects with multiple independent phases.

**Characteristics**:
- Loose file structure: `plan-name.md`
- No frontmatter (inline metadata instead)
- Prose-based phase descriptions
- Progress tracked via GitHub Issues
- Each phase becomes a separate GitHub Issue

**Example**: [polished-crafting-donut.md](../../plans/polished-crafting-donut.md)

## Format Selection Guide

| Criteria | Implementation Plan | Epic Plan |
|----------|---------------------|-----------|
| **Scope** | Single deliverable | Multiple independent deliverables |
| **Duration** | Days to weeks | Weeks to months |
| **Tracking** | Automated (checkbox %) | Manual (GitHub Issues) |
| **GitHub sync** | Full automation | Manual issue creation |
| **Progress** | Calculated from checkboxes | Based on issue completion |

## Canonical Examples

See [CANONICAL-EXAMPLES.md](../../plans/CANONICAL-EXAMPLES.md) for reference implementations.

## Parsing Scripts

These scripts consume plan formats:

| Script | Purpose | Key Patterns |
|--------|---------|--------------|
| `markdown_parser.py` | Frontmatter extraction, AST parsing | Checkbox, heading patterns |
| `plan_to_issues.py` | GitHub Issue creation | Phase headers (H2 only) |
| `session_complete.py` | Progress calculation | Checkbox counting |
| `plan_lifecycle.py` | Status transitions | Completion detection |
| `decompose_plan.py` | Sub-plan creation | Phase detection |

## Validation Tooling

Use `validate_plan_format.py` to check plans against the format specification:

```bash
# Basic validation
global-claude/scripts/validate_plan_format.py ~/.claude/plans/my-plan/main.md

# JSON output (for CI/CD)
global-claude/scripts/validate_plan_format.py plan.md --json

# Strict mode (catches deprecated patterns)
global-claude/scripts/validate_plan_format.py plan.md --strict
```

See [format-validation-examples.md](format-validation-examples.md) for examples of valid and invalid formats.

## Related Documentation

- [USING_FORMAT_SPECS.md](USING_FORMAT_SPECS.md) - Practical usage guide
- [PLANNING_STANDARDS.md](../planning/PLANNING_STANDARDS.md) - Planning workflow and best practices
- [SESSION_TRACKING.md](../planning/SESSION_TRACKING.md) - Session management
- [CANONICAL-EXAMPLES.md](../../plans/CANONICAL-EXAMPLES.md) - Reference implementations

---

**Last Updated**: 2026-01-29
