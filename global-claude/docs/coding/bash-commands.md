

# Common Bash Command Patterns

Useful bash commands for code analysis, codebase exploration, and development workflows.

## File Operations

```bash
# Find files by name pattern
find /path/to/project -name "*.py" -type f

# Find files modified in last 7 days
find /path/to/project -type f -mtime -7

# Find large files
find /path/to/project -type f -size +10M

# Count lines of code
find /path/to/project -name "*.py" -type f -exec wc -l {} + | tail -1
```

## Content Search

```bash
# Search for pattern in files
grep -rn "pattern" /path/to/project --include="*.py"

# Case-insensitive search
grep -rni "pattern" /path/to/project

# Show context (3 lines before/after)
grep -C 3 "pattern" file.py

# Find files containing pattern
grep -rl "pattern" /path/to/project
```

## Git Operations

```bash
# Show recent commits
git log --oneline -20

# Show commits affecting specific file
git log --follow -- path/to/file.py

# Show changes in commit
git show <commit-hash>

# Diff between branches
git diff branch1 branch2

# Find who changed a line
git blame path/to/file.py
```

## Code Analysis

```bash
# Find function/class definitions (Python)
grep -n "^def \\|^class " file.py

# Find imports
grep -n "^import \\|^from " file.py

# Find TODO comments
grep -rn "TODO\\|FIXME\\|HACK" /path/to/project

# Find magic numbers (2+ digit numbers)
grep -rE "[0-9]{2,}" /path/to/project
```

## Performance

```bash
# Run tests with coverage
pytest --cov=/path/to/module --cov-report=html

# Run specific test
pytest /path/to/test_file.py::TestClass::test_method

# Profile Python code
python -m cProfile -o output.prof script.py
```

---

**Note:** Prefer Claude Code's dedicated tools (Grep, Glob, Read) over bash equivalents when available.
