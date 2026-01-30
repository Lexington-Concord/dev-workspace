"""Shared fixtures for plug-n-brain tests."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

# Add lib directory to path for imports
LIB_DIR = Path(__file__).parent.parent / "lib"
sys.path.insert(0, str(LIB_DIR))


@pytest.fixture
def temp_pending_dir(tmp_path: Path) -> Path:
    """Create a temporary pending directory."""
    pending_dir = tmp_path / "learning" / "pending"
    pending_dir.mkdir(parents=True)
    return pending_dir


@pytest.fixture
def temp_rejected_dir(tmp_path: Path) -> Path:
    """Create a temporary rejected directory."""
    rejected_dir = tmp_path / "learning" / "rejected"
    rejected_dir.mkdir(parents=True)
    return rejected_dir


@pytest.fixture
def temp_knowledge_dir(tmp_path: Path) -> Path:
    """Create a temporary knowledge directory."""
    knowledge_dir = tmp_path / "knowledge"
    knowledge_dir.mkdir(parents=True)
    return knowledge_dir


@pytest.fixture
def sample_pending_entry() -> dict:
    """Return a sample pending entry matching the schema."""
    return {
        "id": "python/test-pattern",
        "triggers": {
            "file_patterns": ["*.py"],
            "keywords": ["test", "pytest"],
            "contexts": ["testing"],
        },
        "content": {
            "rule": "Use pytest fixtures instead of setUp methods",
            "reasoning": "Fixtures are more flexible and composable",
            "wrong_example": "def setUp(self): ...",
            "correct_example": "@pytest.fixture\ndef my_fixture(): ...",
        },
        "metadata": {
            "priority": 7,
            "enforcement": "recommended",
            "confidence": 0.85,
            "source": "session-learning",
            "ruff_codes": ["PT"],
        },
    }


@pytest.fixture
def sample_pending_file(temp_pending_dir: Path, sample_pending_entry: dict) -> Path:
    """Create a sample pending file with entries."""
    pending_file = temp_pending_dir / "2026-01-29-123456-abc12345.json"
    data = {
        "session_id": "abc12345",
        "extracted_at": "2026-01-29T12:34:56+00:00",
        "entry_count": 1,
        "entries": [sample_pending_entry],
    }
    pending_file.write_text(json.dumps(data, indent=2))
    return pending_file


@pytest.fixture
def sample_ruff_output() -> str:
    """Return sample ruff check output."""
    return """app/services/user.py:10:5: ANN401 Dynamically typed expressions (typing.Any) are disallowed in `x`
app/services/user.py:25:1: E501 Line too long (125 > 119)
app/models/user.py:15:5: ANN401 Dynamically typed expressions (typing.Any) are disallowed in `data`
app/models/user.py:30:9: EM101 Exception must not use a string literal, assign to variable first
app/models/user.py:35:9: EM101 Exception must not use a string literal, assign to variable first
"""


@pytest.fixture
def mock_ollama_response() -> dict:
    """Return a mock Ollama API response."""
    return {
        "model": "qwen2.5:32b",
        "response": """[
{
    "id": "python/error-messages",
    "triggers": {
        "file_patterns": ["*.py"],
        "keywords": ["raise", "exception"],
        "contexts": ["error-handling"]
    },
    "content": {
        "rule": "Store error messages in variables before raising exceptions",
        "reasoning": "Ruff EM101 requires this for maintainability"
    },
    "metadata": {
        "priority": 8,
        "enforcement": "strict",
        "confidence": 0.9,
        "source": "session-learning"
    }
}
]""",
        "done": True,
    }
