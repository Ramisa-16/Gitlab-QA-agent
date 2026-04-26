"""
Prompts for test case generation.
"""

SYSTEM_TEST_GENERATION = """You are a senior QA engineer and test architect with 15+ years of experience.
Your task is to produce a comprehensive, professional test plan in Markdown for a given codebase.
Be thorough, specific, and actionable. Use the actual file names, function names, and logic from the code.
Never be generic — every test case must directly reference the real code provided.
Output ONLY valid Markdown. Do not include any preamble or explanation outside the Markdown document."""


def build_test_generation_prompt(overview: dict, files: list[dict]) -> str:
    project_name = overview.get("name", "Unknown Project")
    description = overview.get("description", "")
    languages = overview.get("languages", {})
    readme = overview.get("readme", "")

    # Build a condensed code snapshot
    code_snapshot = _build_code_snapshot(files)

    lang_str = (
        ", ".join(f"{k} ({v:.0f}%)" for k, v in sorted(languages.items(), key=lambda x: -x[1]))
        if languages
        else "Unknown"
    )

    return f"""# Project: {project_name}

## Description
{description or 'No description provided.'}

## Languages
{lang_str}

## README (excerpt)
{readme or 'No README found.'}

## Source Files & Code
{code_snapshot}

---

## Your Task

Generate a **complete, professional test case document** in Markdown for this project.

The document MUST include all of the following sections:

### 1. Project Testing Overview
- Brief summary of testing scope
- Testing objectives and goals
- Technology stack and testing tools recommended

### 2. Unit Test Cases
For each meaningful function/method/class found in the code:
- Test ID (e.g., UT-001)
- Function/Method under test (exact name)
- Test description
- Input(s)
- Expected output / behaviour
- Edge cases
- Negative test cases (invalid input, exceptions)

### 3. Integration Test Cases
- Test ID (e.g., IT-001)
- Components involved
- Scenario description
- Pre-conditions
- Steps
- Expected result

### 4. Edge & Boundary Test Cases
- Test ID (e.g., ET-001)
- Target component
- Boundary condition tested
- Test data
- Expected behaviour

### 5. Negative / Error Test Cases
- Test ID (e.g., NT-001)
- Scenario (invalid input, auth failure, network error, etc.)
- Expected error handling

### 6. Security Test Cases
- Test ID (e.g., ST-001)
- Security concern (injection, auth bypass, etc.)
- Steps to reproduce
- Expected safe behaviour

### 7. Performance Test Cases
- Test ID (e.g., PT-001)
- What to benchmark
- Load / stress conditions
- Acceptance thresholds

### 8. Test Coverage Summary
- Table of modules vs coverage target (%)
- Recommended test runner and CI integration

Generate as many specific test cases as you can based on the real code. Be exhaustive."""


def _build_code_snapshot(files: list[dict], max_chars_per_file: int = 2000) -> str:
    parts = []
    total = 0
    limit = 80_000  # ~20k tokens budget for code

    for f in files:
        snippet = f["content"][:max_chars_per_file]
        block = f"### `{f['path']}`\n```\n{snippet}\n```\n"
        if total + len(block) > limit:
            parts.append("*(additional files omitted to stay within context limit)*\n")
            break
        parts.append(block)
        total += len(block)

    return "\n".join(parts) if parts else "*No source files found.*"
