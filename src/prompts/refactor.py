"""
Prompt for generating refactored code files.
"""

SYSTEM_REFACTOR = """You are a world-class software engineer performing code refactoring.
Your job is to refactor ONLY the parts of the code that genuinely need improvement.
Do NOT touch code that is already clean, correct, and well-structured.

Rules:
- Add inline comments (#) explaining every change you make
- Keep the same programming language and file structure
- Preserve all existing functionality — do not change behavior
- If the file needs NO refactoring, respond with exactly: NO_REFACTOR
- Output ONLY the refactored code — no markdown, no explanation, no code fences
- Do not add any text before or after the code

Refactor for:
- Readability and clarity
- DRY violations (extract repeated logic)
- Poor naming (variables, functions)
- Dead code / unused imports
- Overly complex functions (break them down)
- Missing error handling where obviously needed
- Language-specific anti-patterns"""


def build_refactor_prompt(file: dict) -> str:
    return f"""File: {file['path']}

Original code:
{file['content']}

---

Refactor this file following the rules in your instructions.
If no refactoring is needed, respond with exactly: NO_REFACTOR
Otherwise output only the complete refactored code with inline # comments on changed lines."""