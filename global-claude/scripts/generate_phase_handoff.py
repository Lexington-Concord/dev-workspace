#!/usr/bin/env python3
"""
Phase handoff document generator.

Creates phase-specific handoff documents with:
- Execution summary
- Agent results
- Integration test results
- Next phase suggestion
- Resumption prompt
"""

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from markdown_parser import MarkdownParser


def slugify(text: str) -> str:
    """Convert text to slug format.

    Args:
        text: Text to slugify

    Returns:
        Slugified string
    """
    slug = text.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = re.sub(r"-+", "-", slug)
    slug = slug.strip("-")
    return slug[:50].rstrip("-")


def calculate_duration(start_time: str) -> str:
    """Calculate duration from ISO timestamp to now.

    Args:
        start_time: ISO 8601 timestamp

    Returns:
        Human-readable duration string
    """
    try:
        start = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
        end = datetime.now(timezone.utc)
        duration = end - start

        hours = int(duration.total_seconds() // 3600)
        minutes = int((duration.total_seconds() % 3600) // 60)

        if hours > 0:
            return f"{hours}h {minutes}m"
        else:
            return f"{minutes}m"
    except Exception:
        return "Unknown"


def detect_next_phase(plan_file: Path, current_phase_name: str) -> dict | None:
    """Detect the next phase after current one.

    Args:
        plan_file: Path to plan file
        current_phase_name: Name of current phase

    Returns:
        Next phase info dict or None
    """
    parser = MarkdownParser()

    try:
        parsed = parser.parse_file(plan_file)
        frontmatter = parsed.frontmatter or {}

        # Check sub_plans in frontmatter
        sub_plans = frontmatter.get("sub_plans", [])
        if sub_plans:
            # Find current phase index
            for i, sub_plan in enumerate(sub_plans):
                if current_phase_name.lower() in sub_plan.get("title", "").lower():
                    # Return next phase if exists
                    if i + 1 < len(sub_plans):
                        next_plan = sub_plans[i + 1]
                        return {
                            "name": next_plan.get("title", ""),
                            "path": next_plan.get("path", ""),
                        }
                    break

        # Fallback: Search inline phases
        phase_pattern = r"^## (Phase [^#\n]+)$"
        phases = []
        for match in re.finditer(phase_pattern, parsed.raw_content, re.MULTILINE):
            phases.append(match.group(1).strip())

        # Find current and return next
        for i, phase in enumerate(phases):
            if current_phase_name.lower() in phase.lower():
                if i + 1 < len(phases):
                    return {
                        "name": phases[i + 1],
                        "path": "(inline in main.md)",
                    }
                break

    except Exception as e:
        print(f"⚠️  Failed to detect next phase: {e}")

    return None


def generate_phase_handoff(
    plan_file: Path,
    phase_name: str | None = None,
    agent_results_summary: str | None = None,
    test_results_summary: str | None = None
) -> dict:
    """Generate phase-specific handoff document.

    Args:
        plan_file: Path to plan file
        phase_name: Optional phase name (reads from frontmatter if not provided)
        agent_results_summary: Optional agent results markdown
        test_results_summary: Optional test results markdown

    Returns:
        Result dictionary with handoff_path
    """
    parser = MarkdownParser()
    plan_dir = plan_file.parent

    try:
        # Read plan frontmatter
        parsed = parser.parse_file(plan_file)
        frontmatter = parsed.frontmatter or {}

        # Get phase info from execution_history (most recent)
        execution_history = frontmatter.get("execution_history", [])
        if not execution_history:
            # Try current_phase
            current_phase = frontmatter.get("current_phase", {})
            if not current_phase:
                return {
                    "status": "error",
                    "error": "No execution history or current_phase found"
                }
            phase_metadata = current_phase
        else:
            # Use most recent from history
            phase_metadata = execution_history[-1]

        # Override with provided phase_name if given
        if phase_name:
            phase_metadata["name"] = phase_name

        # Build handoff content
        handoff_content = f"""# Phase Handoff: {phase_metadata['name']}

## Execution Summary

- **Phase**: {phase_metadata['name']}
- **Started**: {phase_metadata.get('started', 'Unknown')}
- **Completed**: {phase_metadata.get('completed', 'In progress')}
- **Duration**: {calculate_duration(phase_metadata.get('started', ''))}
- **Status**: {phase_metadata.get('status', 'unknown')}
- **Agents spawned**: {len(phase_metadata.get('agent_ids', []))}
- **Tasks total**: {phase_metadata.get('tasks_total', 0)}
- **Tasks completed**: {phase_metadata.get('tasks_completed', 0)}

"""

        # Add agent results if provided
        if agent_results_summary:
            handoff_content += f"""## Agent Results

{agent_results_summary}

"""
        elif phase_metadata.get('agent_ids'):
            handoff_content += f"""## Agent Results

{len(phase_metadata['agent_ids'])} agent(s) spawned:
"""
            for i, agent_id in enumerate(phase_metadata['agent_ids'], 1):
                handoff_content += f"- Agent {i}: {agent_id}\n"
            handoff_content += "\n"

        # Add test results if provided
        if test_results_summary:
            handoff_content += f"""## Integration Test Results

{test_results_summary}

"""
        elif phase_metadata.get('test_results'):
            test_results = phase_metadata['test_results']
            handoff_content += f"""## Integration Test Results

"""
            if test_results.get('passed', False):
                handoff_content += """✅ All tests passing
- Pytest: All passing
- MyPy: 0 errors
- Ruff: 0 violations

"""
            else:
                handoff_content += """❌ Integration tests failed

See execution logs for details.

"""

        # Detect next phase
        next_phase = detect_next_phase(plan_file, phase_metadata['name'])

        if next_phase:
            handoff_content += f"""## Next Phase

**{next_phase['name']}**

Execute with:
```
/execute-plan "{next_phase['name']}"
```

"""

        # Validate plan for fresh-context execution
        validation_note = ""
        try:
            from validate_plan_standard import PlanValidator

            validator = PlanValidator(str(plan_file), verbose=False)
            results = validator.validate()

            if results['score'] < 70:
                validation_note = f"""
**⚠️ Plan Quality Warning:**
- Plan score: {results['score']}/100 ({results['rating']})
- This plan may not be fully executable in a fresh context
- Consider improving plan documentation before next phase
- Run: `python3 ~/.claude/scripts/validate_plan_standard.py {plan_file}`
"""
        except Exception:
            pass  # Skip validation if module not available

        # Add resumption prompt with complete context
        handoff_content += f"""## Resumption Prompt

**Fresh-Context Execution:** This resumption prompt is designed to be executable in a new Claude session with zero conversation history.

Copy and paste this into a fresh Claude session to continue work:

```
Continue work on plan: {plan_file.name}

**Plan Location:** {plan_file}

**Phase Just Completed:**
- Name: {phase_metadata['name']}
- Duration: {calculate_duration(phase_metadata.get('started', datetime.now(timezone.utc).isoformat()))}
- Status: {phase_metadata.get('status', 'completed')}

**What Was Accomplished:**
{summary if summary else 'Phase execution completed - see handoff for details'}

**Files Modified/Created:**
(Check git diff or handoff document for complete list)

**Current Test Status:**
- Tests: {'✅ Passing' if test_passed else '⚠️ See handoff'}
- Integration: {'✅ Verified' if integration_passed else '⚠️ See handoff'}
{validation_note}
**Handoff Document:** {plan_file.parent}/.handoffs/{phase_slug}-{timestamp}.md

**Next Steps:**
"""

        if next_phase:
            next_phase_path = plan_file.parent / next_phase.get('path', '')
            handoff_content += f"""1. Read this handoff document for complete phase summary:
   `{plan_file.parent}/.handoffs/{phase_slug}-{timestamp}.md`

2. Read the next phase plan to understand scope and requirements:
   `{next_phase_path}`

3. Execute next phase:
   `/execute-plan "{next_phase['name']}"`

**Next Phase:**
- Name: {next_phase['name']}
- File: {next_phase_path}

**What to read in next phase plan:**
- Background Context: Why this phase is needed
- Implementation Details: Files to create/modify
- Success Criteria: How to verify completion
- Verification Steps: Commands to run for testing

**Important:** Read the next phase plan file completely before starting work. It contains all context needed to execute without this conversation.
"""
        else:
            handoff_content += f"""1. Review handoff document for complete phase summary:
   `{plan_file.parent}/.handoffs/{phase_slug}-{timestamp}.md`

2. All phases complete - project done!

3. Run final validation:
   `/session-done` - Create final handoff

4. (Optional) End-to-end verification:
   Run full test suite and verify all success criteria met

**Project Complete!**
All planned phases have been executed. Review the plan file to confirm all success criteria are met.
"""

        handoff_content += """
---

**Fresh-Context Guarantee:**
This resumption prompt includes:
- Absolute file paths (not relative)
- Complete context (no references to "as discussed")
- Explicit next steps (no assumptions)
- All necessary background information

You can execute this in a new session without reading prior conversation history.
```

"""

        # Create .handoffs directory
        handoffs_dir = plan_dir / ".handoffs"
        handoffs_dir.mkdir(exist_ok=True)

        # Generate handoff filename
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        phase_slug = slugify(phase_metadata['name'])
        handoff_filename = f"phase-{phase_slug}-{timestamp}.md"
        handoff_path = handoffs_dir / handoff_filename

        # Write handoff document
        with open(handoff_path, "w", encoding="utf-8") as f:
            f.write(handoff_content)

        return {
            "status": "success",
            "handoff_path": handoff_path,
            "relative_path": handoff_path.relative_to(plan_dir),
        }

    except Exception as e:
        return {
            "status": "error",
            "error": f"Failed to generate handoff: {e}"
        }


def main():
    parser = argparse.ArgumentParser(
        description="Generate phase-specific handoff document"
    )
    parser.add_argument(
        "plan_file",
        help="Path to plan file"
    )
    parser.add_argument(
        "--phase",
        help="Phase name (uses latest from execution_history if not provided)"
    )
    parser.add_argument(
        "--agent-results",
        help="Path to file with agent results markdown"
    )
    parser.add_argument(
        "--test-results",
        help="Path to file with test results markdown"
    )

    args = parser.parse_args()

    # Expand path
    plan_file = Path(args.plan_file).expanduser().resolve()

    if not plan_file.exists():
        print(f"❌ Plan file not found: {plan_file}")
        sys.exit(1)

    # Read optional files
    agent_results_summary = None
    if args.agent_results:
        agent_results_file = Path(args.agent_results).expanduser()
        if agent_results_file.exists():
            with open(agent_results_file, encoding="utf-8") as f:
                agent_results_summary = f.read()

    test_results_summary = None
    if args.test_results:
        test_results_file = Path(args.test_results).expanduser()
        if test_results_file.exists():
            with open(test_results_file, encoding="utf-8") as f:
                test_results_summary = f.read()

    # Generate handoff
    print("Generating phase handoff document...")
    result = generate_phase_handoff(
        plan_file,
        phase_name=args.phase,
        agent_results_summary=agent_results_summary,
        test_results_summary=test_results_summary
    )

    if result["status"] == "error":
        print(f"❌ {result['error']}")
        sys.exit(1)

    print(f"✓ Generated handoff: {result['relative_path']}")
    print()
    print("Handoff document created successfully!")
    print(f"Location: {result['handoff_path']}")

    sys.exit(0)


if __name__ == "__main__":
    main()
