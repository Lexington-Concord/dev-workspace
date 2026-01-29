---
description: Reject pending pattern entries
user-invocable: true
---

<brain-reject>

# /brain-reject - Reject Pending Patterns

Reject one or more pending pattern entries, removing them from consideration and optionally archiving them for reference.

## Usage

```
/brain-reject <indices>
/brain-reject <indices> --reason "explanation"
/brain-reject all
```

## Arguments

| Argument | Description |
|----------|-------------|
| `<indices>` | Comma-separated list of entry indices (e.g., `1,3,5`) or range (e.g., `1-3`) |
| `all` | Reject all pending entries |
| `--reason` | Optional reason for rejection (helps improve future extractions) |

## Examples

```bash
# Reject entry 2
/brain-reject 2

# Reject entries 1 and 4 with a reason
/brain-reject 1,4 --reason "Too generic, not specific to this codebase"

# Reject all pending entries
/brain-reject all
```

## Implementation

When the user invokes this skill:

1. **First show pending entries** by running `/brain-pending` to confirm what's being rejected

2. **Parse the selection** - indices or "all", and optional reason

3. **Run the rejection** using Python:

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path.home() / ".claude" / "plug-n-brain" / "lib"))
# or: sys.path.insert(0, "/home/matthew/workspace/meta-work/global-claude/plug-n-brain/lib")

from approval import (
    load_pending_entries,
    parse_entry_selection,
    reject_entries,
    format_rejection_result,
)

# Load pending entries
entries = load_pending_entries()

# Parse user selection (e.g., "2" or "1,4" or "all")
indices = parse_entry_selection("<user_input>", len(entries))

# Reject selected entries (with optional reason)
count = reject_entries(indices, reason="<reason_if_provided>")

# Show result
print(format_rejection_result(count))
```

4. **Report the result** showing:
   - Number of entries rejected
   - Confirmation that they've been archived

## Example Output

```
❌ Rejected 2 pattern(s). Archived for reference.
```

## Behavior

- Rejected entries are moved from `learning/pending/` to `learning/rejected/`
- A timestamp and optional reason are recorded
- Empty pending files are automatically cleaned up
- Rejected patterns are kept for reference (can help improve extraction prompt)
- Rejected patterns are NOT searchable or injectable

## When to Reject

Consider rejecting a pattern if:
- It's too generic (applies to all code, not specific patterns)
- It's incorrect or outdated
- It conflicts with project conventions
- The confidence is too low
- It duplicates an existing pattern
- It's not relevant to this codebase

## Related Commands

- `/brain-pending` - View pending patterns first
- `/brain-approve` - Approve patterns instead
- `/brain-recall` - Search the knowledge base

</brain-reject>
