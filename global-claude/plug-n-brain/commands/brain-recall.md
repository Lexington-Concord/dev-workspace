---
description: Search the plug-n-brain knowledge base for coding patterns
user-invocable: true
---

<brain-recall>

# /brain-recall - Search Knowledge Base

Search the plug-n-brain knowledge base for coding patterns, rules, and best practices.

## Usage

```
/brain-recall <query>
/brain-recall --keyword <keyword>
/brain-recall --file <pattern>
/brain-recall --limit <N> <query>
```

## Arguments

| Argument | Description |
|----------|-------------|
| `<query>` | General search across all fields (keywords, contexts, rules, content) |
| `--keyword <keyword>` | Search by trigger keyword only |
| `--file <pattern>` | Search by file pattern (e.g., `*.py`, `test_*.py`) |
| `--limit <N>` | Limit results to N entries |

## Examples

```bash
# Search for type annotation patterns
/brain-recall type annotations

# Find rules about using Any
/brain-recall --keyword "Any"

# Find Python-specific patterns
/brain-recall --file "*.py"

# Get top 3 error handling patterns
/brain-recall --limit 3 error handling
```

## Implementation

When the user invokes this skill:

1. **Parse the arguments** from the user's command
2. **Run the query script** to search the knowledge base:

```bash
cd /home/matthew/workspace/meta-work/global-claude/plug-n-brain && python3 lib/query.py [args]
```

3. **Format and present** the results to the user

### Argument Parsing

Parse the user's input to extract:
- General query text (any text not prefixed with --)
- `--keyword` value if present
- `--file` value if present
- `--limit` value if present

### Example Commands

For `/brain-recall type annotations`:
```bash
python3 /home/matthew/workspace/meta-work/global-claude/plug-n-brain/lib/query.py "type annotations"
```

For `/brain-recall --keyword "Any"`:
```bash
python3 /home/matthew/workspace/meta-work/global-claude/plug-n-brain/lib/query.py --keyword "Any"
```

For `/brain-recall --file "*.py"`:
```bash
python3 /home/matthew/workspace/meta-work/global-claude/plug-n-brain/lib/query.py --file "*.py"
```

For `/brain-recall --limit 5 error handling`:
```bash
python3 /home/matthew/workspace/meta-work/global-claude/plug-n-brain/lib/query.py --limit 5 "error handling"
```

### JSON Output

For programmatic use or when integrating with other tools, add `--json`:
```bash
python3 /home/matthew/workspace/meta-work/global-claude/plug-n-brain/lib/query.py --json "pydantic"
```

### Result Presentation

Present results in a clear format showing:
- Priority level (higher = more important)
- Entry path (category/subcategory/name)
- Rule description
- Related linter codes (Ruff, Mypy) if applicable
- Keywords for context

If no results found, inform the user and suggest:
- Trying broader search terms
- Using `--keyword` for specific trigger words
- Checking available knowledge categories

</brain-recall>
