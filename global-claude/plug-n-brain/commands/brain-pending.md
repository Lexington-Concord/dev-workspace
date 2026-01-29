---
description: List pending pattern entries awaiting approval
user-invocable: true
---

<brain-pending>

# /brain-pending - View Pending Patterns

List all pending pattern entries that have been extracted from sessions and are awaiting approval or rejection.

## Usage

```
/brain-pending
/brain-pending --verbose
```

## Arguments

| Argument | Description |
|----------|-------------|
| `--verbose` | Show full entry details including examples |

## Implementation

When the user invokes this skill:

1. **Run the approval module** to list pending entries:

```bash
python3 /home/matthew/workspace/meta-work/global-claude/plug-n-brain/lib/approval.py
```

Or run directly with Python:

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path.home() / ".claude" / "plug-n-brain" / "lib"))
# or: sys.path.insert(0, "/home/matthew/workspace/meta-work/global-claude/plug-n-brain/lib")

from approval import format_pending_summary, load_pending_entries

# Get formatted summary
print(format_pending_summary())
```

2. **Present the results** showing:
   - Entry index (for use with /brain-approve and /brain-reject)
   - Entry ID (category/path)
   - Priority and confidence levels
   - Rule description
   - Related ruff codes if applicable
   - Available commands

## Example Output

```
📋 3 pending pattern(s) for review:

1. [python/pydantic/validation-info-import] - Priority 7, Confidence 85%
   Import ValidationInfo from pydantic, not pydantic.functional_validators
   Enforcement: recommended

2. [testing/mocking/patch-object-preferred] - Priority 6, Confidence 75% [B017]
   Use patch.object() instead of patching string paths
   Enforcement: suggestion

3. [python/error-handling/chain-exceptions] - Priority 8, Confidence 90% [B904]
   Always chain exceptions with 'from err' when re-raising
   Enforcement: strict

Commands:
  /brain-approve 1,3   - Approve specific entries
  /brain-approve all   - Approve all entries
  /brain-reject 2      - Reject specific entries
```

## Related Commands

- `/brain-approve` - Approve pending patterns
- `/brain-reject` - Reject pending patterns
- `/brain-recall` - Search the knowledge base

</brain-pending>
