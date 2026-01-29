---
description: Approve pending pattern entries and add them to the knowledge base
user-invocable: true
---

<brain-approve>

# /brain-approve - Approve Pending Patterns

Approve one or more pending pattern entries, moving them from the learning/pending directory to the knowledge base where they become active and injectable.

## Usage

```
/brain-approve <indices>
/brain-approve all
```

## Arguments

| Argument | Description |
|----------|-------------|
| `<indices>` | Comma-separated list of entry indices (e.g., `1,3,5`) or range (e.g., `1-3`) |
| `all` | Approve all pending entries |

## Examples

```bash
# Approve entries 1 and 3
/brain-approve 1,3

# Approve entries 1 through 5
/brain-approve 1-5

# Approve all pending entries
/brain-approve all
```

## Implementation

When the user invokes this skill:

1. **First show pending entries** by running `/brain-pending` to confirm what's being approved

2. **Parse the selection** - indices or "all"

3. **Run the approval** using Python:

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path.home() / ".claude" / "plug-n-brain" / "lib"))
# or: sys.path.insert(0, "/home/matthew/workspace/meta-work/global-claude/plug-n-brain/lib")

from approval import (
    load_pending_entries,
    parse_entry_selection,
    approve_entries,
    format_approval_result,
)

# Load pending entries
entries = load_pending_entries()

# Parse user selection (e.g., "1,3" or "all")
indices = parse_entry_selection("<user_input>", len(entries))

# Approve selected entries
approved_paths = approve_entries(indices)

# Show result
print(format_approval_result(approved_paths))
```

4. **Report the result** showing:
   - Number of entries approved
   - Paths where entries were saved
   - Confirmation that patterns are now active

## Example Output

```
✅ Approved 2 pattern(s):

  - python/pydantic/validation-info-import.json
  - python/error-handling/chain-exceptions.json

Patterns are now active and will be injected when relevant.
```

## Behavior

- Approved entries are moved from `learning/pending/` to `knowledge/<category>/`
- Entries receive an `approved_at` timestamp in metadata
- Source is updated to `session-learning-approved`
- Empty pending files are automatically cleaned up
- Approved patterns become immediately searchable via `/brain-recall`
- Patterns are auto-injected on relevant Edit/Write operations

## Related Commands

- `/brain-pending` - View pending patterns first
- `/brain-reject` - Reject patterns instead
- `/brain-recall` - Search the knowledge base

</brain-approve>
