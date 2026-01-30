# plug-n-brain

A personalization brain for Claude Code that auto-injects relevant coding patterns and auto-learns new patterns from your sessions using local Ollama.

## Overview

**Problem:** Claude Code doesn't automatically follow your established coding patterns (PYTHON-PATTERNS.md, tool preferences), causing wasted effort and manual correction.

**Solution:** A structured knowledge store with:
- **Context-triggered injection**: Relevant patterns injected before Edit/Write operations
- **Session-based learning**: New patterns extracted automatically using local Ollama

## Quick Start

### Installation

```bash
# From the global-claude repo
cd global-claude/plug-n-brain
./install.sh
```

This creates a symlink at `~/.claude/plug-n-brain/` and configures hooks.

### Requirements

- Python 3.11+
- Ollama (for learning features)
  - Model: `qwen2.5:32b` (configurable)
  - ~20GB RAM for model inference

### Basic Usage

```bash
# Search for patterns manually
/brain-recall "type annotations"

# View pending patterns from learning
/brain-pending

# Approve learned patterns
/brain-approve 1,3
/brain-approve all

# Reject patterns
/brain-reject 2
```

## Features

### 1. Pattern Injection (Phases 1-2)

Automatically injects relevant coding patterns before you edit files:

```
📌 Quick Reminders:
- Python: Use `object` instead of `Any` for generic types (ANN401)
- Error messages: Store in variables before raising (EM101)
```

**How it works:**
- PreToolUse hook triggers before Edit/Write on Python files
- Queries knowledge base by file type, keywords, and context
- Returns top 5 relevant patterns in compact format

### 2. Session Learning (Phase 3)

Extracts new patterns from your coding sessions using local Ollama:

```
🧠 Running learning extraction...
📚 Found 3 potential pattern(s):

1. [python/pydantic] ValidationInfo import - Priority 7, Confidence 85%
   Import from pydantic, not pydantic.functional_validators

Commands:
  /brain-approve 1,3   - Approve specific entries
  /brain-approve all   - Approve all entries
  /brain-reject 2      - Reject specific entries
```

**Triggers:**
- Automatically at session end via `/session-done`
- Collects: files edited, ruff violations, review feedback
- Uses Ollama to extract recurring patterns
- Saves candidates for your approval

### 3. Knowledge Base

Structured JSON entries in `knowledge/` directory:

```json
{
  "id": "python/error-handling/error-message-variables",
  "triggers": {
    "file_patterns": ["*.py"],
    "keywords": ["raise", "exception", "ValueError"],
    "contexts": ["error-handling"]
  },
  "content": {
    "rule": "Store error messages in variables before raising exceptions",
    "reasoning": "Ruff EM101 requires this for maintainability",
    "wrong_example": "raise ValueError(\"Invalid input\")",
    "correct_example": "msg = \"Invalid input\"\nraise ValueError(msg)"
  },
  "metadata": {
    "priority": 8,
    "enforcement": "strict",
    "confidence": 1.0,
    "source": "PYTHON-PATTERNS.md",
    "ruff_codes": ["EM101"]
  }
}
```

## Directory Structure

```
plug-n-brain/
├── knowledge/               # Structured knowledge entries
│   └── python/             # Python-specific patterns
│       ├── type-annotations/
│       ├── error-handling/
│       └── ...
├── learning/               # Learning pipeline data
│   ├── pending/           # Awaiting approval
│   └── rejected/          # Archived rejections
├── lib/                   # Python modules
│   ├── ollama_client.py   # Ollama API integration
│   ├── session_collector.py # Session context collection
│   ├── learner.py         # Learning pipeline orchestrator
│   ├── approval.py        # Approval workflow
│   ├── injector.py        # Pattern injection engine
│   ├── indexer.py         # Knowledge base indexer
│   ├── query.py           # Search interface
│   └── parser.py          # Markdown to JSON converter
├── hooks/                 # Claude Code hooks
│   ├── pre-edit-inject.sh # Injection hook
│   └── session-end-learn.sh # Learning trigger
├── commands/              # Skill definitions
│   ├── brain-recall.md
│   ├── brain-pending.md
│   ├── brain-approve.md
│   └── brain-reject.md
├── config/               # Configuration
│   ├── settings.json     # Ollama settings
│   └── extraction-prompt.txt # Learning prompt
├── tests/                # Unit and integration tests
├── schema.json           # Knowledge entry schema
└── install.sh           # Installation script
```

## Configuration

### Ollama Settings

Edit `config/settings.json`:

```json
{
  "ollama": {
    "endpoint": "http://localhost:11434",
    "model": "qwen2.5:32b",
    "timeout": 120
  },
  "learning": {
    "min_files": 1,
    "min_violations": 2
  }
}
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OLLAMA_ENDPOINT` | Ollama API URL | `http://localhost:11434` |
| `OLLAMA_MODEL` | Model for extraction | `qwen2.5:32b` |
| `SKIP_LEARNING` | Set to `1` to disable learning | (unset) |

## Skills Reference

### /brain-recall

Search the knowledge base for patterns.

```bash
/brain-recall "type annotations"
/brain-recall "error handling python"
```

### /brain-pending

List patterns awaiting approval from learning sessions.

```bash
/brain-pending
```

### /brain-approve

Approve pending patterns to add them to the knowledge base.

```bash
/brain-approve 1        # Approve entry 1
/brain-approve 1,3,5    # Approve multiple
/brain-approve 1-3      # Approve range
/brain-approve all      # Approve all
```

### /brain-reject

Reject pending patterns (archives them for reference).

```bash
/brain-reject 2
/brain-reject 2,4
```

## Integration with /session-done

The learning pipeline integrates with `/session-done`:

1. Session completes normally
2. `/session-done` updates plan metadata
3. Learning hook extracts patterns from session
4. Candidates saved to `learning/pending/`
5. User approves/rejects via skills

To skip learning for a session:
```bash
SKIP_LEARNING=1 /session-done
```

Or use the flag:
```bash
# In session_complete.py
python session_complete.py --plan my-plan.md --skip-learning
```

## Testing

```bash
cd global-claude
uv run pytest plug-n-brain/tests/ -v
```

Test coverage:
- `test_ollama_client.py` - Ollama API client tests
- `test_session_collector.py` - Session context collection tests
- `test_approval.py` - Approval workflow tests
- `test_integration.py` - End-to-end pipeline tests

## Architecture Decisions

1. **JSON over Markdown** - Machine consumption priority, not human readability
2. **Local Ollama only** - Privacy, no cloud dependencies
3. **qwen2.5:32b model** - Best reasoning quality, async processing
4. **Hook-based injection** - No user interruption, automatic context detection
5. **Suggestion-based learning** - User approves before persistence
6. **MVP on Python** - Validate approach before expanding to other languages

## Troubleshooting

### Ollama not available

```
Ollama not available at http://localhost:11434, skipping learning
```

**Fix:** Start Ollama: `ollama serve`

### Model not found

```
Model qwen2.5:32b not found
```

**Fix:** Pull the model: `ollama pull qwen2.5:32b`

### Learning times out

The extraction has a 120-second timeout. For complex sessions:
- Run manually: `python lib/learner.py`
- Or increase timeout in `config/settings.json`

### No patterns extracted

```
Skipping learning: Insufficient session activity
```

Learning requires minimum activity (configurable):
- At least 1 file edited, OR
- At least 2 ruff violations

## Contributing

1. Add knowledge entries to `knowledge/` following `schema.json`
2. Add tests for new functionality
3. Run `uv run ruff check` and `uv run mypy` before committing

## License

This is free and unencumbered software released into the public domain.
