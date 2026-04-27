"""
Prompts for code quality analysis:
  - Code refactoring suggestions
  - Risk prediction
  - AI security scanner
  - Secrets detection
  - Performance bottleneck detector
"""

SYSTEM_CODE_ANALYSIS = """You are a world-class staff engineer, security researcher, and performance expert.
Your task is to deeply analyse a codebase and produce a comprehensive, professional quality report in Markdown.
Be specific — reference exact file names, line numbers (if inferable), function names, and variable names from the code.
Never write generic advice. Every finding must be grounded in the actual code provided.
Output ONLY valid Markdown. Do not include any preamble or explanation outside the Markdown document.
In Section 1 (Refactoring), for every file that needs changes, include a clear diff-style comparison
showing the original code snippet vs the refactored version with comments explaining each change."""


def build_analysis_prompt(overview: dict, files: list[dict]) -> str:
    project_name = overview.get("name", "Unknown Project")
    description = overview.get("description", "")
    languages = overview.get("languages", {})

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

## Source Files & Code
{code_snapshot}

---

## Your Task

Produce a **complete, professional code quality analysis report** in Markdown covering ALL five sections below.
For every finding, reference the exact file and function/line involved.

---

### SECTION 1 — Code Refactoring Suggestions

Identify code that can be improved for:
- Readability & maintainability
- DRY (Don't Repeat Yourself) violations
- Overly complex functions (cyclomatic complexity)
- Poor naming conventions
- Dead code / unused imports / variables
- Anti-patterns specific to the detected language(s)

Format each finding as:

| # | File | Location | Issue | Suggestion | Priority |
|---|------|----------|-------|------------|----------|

Then for each finding (RF-001, RF-002, …) provide:
1. Detailed description of the issue
2. A diff-style comparison block showing BEFORE and AFTER:

\`\`\`diff
- original code line (before)
+ refactored code line (after)
\`\`\`

3. Explanation of what was changed and why

---

### SECTION 2 — Risk Prediction

Identify areas of the code most likely to cause production failures:
- Fragile logic, missing error handling
- Untested or under-tested paths
- Tight coupling / single points of failure
- Deprecated dependencies or APIs
- Race conditions / concurrency issues
- Configuration risks

Format each finding as:

| # | Risk ID | File | Component | Risk Description | Likelihood | Impact | Mitigation |
|---|---------|------|-----------|-----------------|------------|--------|------------|

---

### SECTION 3 — AI Security Scanner

Perform a thorough security audit covering:
- Injection vulnerabilities (SQL, command, LDAP, XPath)
- Broken authentication / session management
- Insecure deserialization
- Improper input validation
- Cross-site scripting (XSS) / CSRF (if web code)
- Insecure direct object references
- Missing security headers / TLS misconfigurations
- Vulnerable third-party dependencies (if inferable)
- OWASP Top 10 coverage

Format each finding as:

| # | CVE/OWASP | File | Function | Severity | Description | Remediation |
|---|-----------|------|----------|----------|-------------|-------------|

Severity levels: 🔴 Critical | 🟠 High | 🟡 Medium | 🟢 Low

---

### SECTION 4 — Secrets Detection

Scan every file for hardcoded secrets, credentials, and sensitive data:
- API keys, tokens, passwords, private keys
- Database connection strings with credentials
- AWS/GCP/Azure credentials
- JWT secrets
- Any string matching common secret patterns

Format each finding as:

| # | File | Line (approx) | Type of Secret | Severity | Recommended Action |
|---|------|---------------|----------------|----------|--------------------|

If NO secrets are found, explicitly state: "✅ No hardcoded secrets detected."

---

### SECTION 5 — Performance Bottleneck Detector

Identify code patterns that may cause performance degradation:
- N+1 query patterns
- Inefficient loops / nested loops over large datasets
- Blocking I/O in async contexts
- Missing caching opportunities
- Memory leaks (unclosed resources, growing collections)
- Expensive operations in hot paths
- Missing database indexes (if ORM code found)
- Large payload serialization without pagination

Format each finding as:

| # | File | Component | Issue | Impact | Optimisation Strategy |
|---|------|-----------|-------|--------|-----------------------|

---

### Executive Summary

At the end, include a concise executive summary table:

| Category | Total Findings | Critical | High | Medium | Low |
|----------|---------------|----------|------|--------|-----|
| Refactoring | | | | | |
| Risk Prediction | | | | | |
| Security | | | | | |
| Secrets | | | | | |
| Performance | | | | | |

Followed by the top 5 most important actions to take immediately."""


def _build_code_snapshot(files: list[dict], max_chars_per_file: int = 2000) -> str:
    parts = []
    total = 0
    limit = 80_000

    for f in files:
        snippet = f["content"][:max_chars_per_file]
        block = f"### `{f['path']}`\n```\n{snippet}\n```\n"
        if total + len(block) > limit:
            parts.append("*(additional files omitted to stay within context limit)*\n")
            break
        parts.append(block)
        total += len(block)

    return "\n".join(parts) if parts else "*No source files found.*"
