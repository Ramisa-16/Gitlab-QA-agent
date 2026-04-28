# 🤖 QA Agent

> AI-powered automated QA analysis for every GitLab repository in your organisation.

---

## Features

| Feature | Description |
|---|---|
| **Auto Test Generation** | Generates unit, integration, edge, negative, security, and performance test cases |
| **Code Refactoring Suggestions** | Identifies DRY violations, anti-patterns, dead code, and complexity issues |
| **Risk Prediction** | Flags fragile logic, missing error handling, and production failure hotspots |
| **AI Security Scanner** | Covers OWASP Top 10, injection flaws, auth issues, and insecure patterns |
| **Secrets Detection** | Finds hardcoded API keys, passwords, tokens, and credentials |
| **Performance Bottleneck Detector** | Spots N+1 queries, blocking I/O, memory leaks, and inefficient loops |

---

## Project Structure

```
qa-agent/
├── main.py                     # Entry point
├── .env                        # Configuration (GitLab + LLM keys)
├── requirements.txt
├── setup.py
├── Dockerfile
├── docker-compose.yml
└── src/
    ├── cli.py                  # Click CLI
    ├── config.py               # .env loader + LLM setup prompt
    ├── agents/
    │   └── qa_agent.py         # Core orchestrator
    ├── gitlab/
    │   └── __init__.py         # GitLab API client
    ├── llm/
    │   └── __init__.py         # Unified LLM client (Anthropic / OpenAI / Gemini)
    ├── prompts/
    │   ├── test_generation.py  # Test case prompt builder
    │   └── code_analysis.py    # Analysis prompt builder
    └── utils/
        └── helpers.py          # Misc utilities
```

---

## Quick Start

### 1. Clone & install

```bash
git clone <this-repo>
cd qa-agent
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure `.env`

Edit `.env` and fill in at minimum:

```dotenv
GITLAB_URL=http://your-gitlab-host
GITLAB_TOKEN=glpat-xxxxxxxxxxxxxxxxxxxx
```

For LLM, fill in **one** of:

```dotenv
ANTHROPIC_API_KEY=sk-ant-...
# or
OPENAI_API_KEY=sk-proj-...
# or
GEMINI_API_KEY=AIza...
```

If you leave all three blank, the agent will **prompt you interactively** on first run and save your choice.

### 3. Run

```bash
python main.py
```

#### CLI options

```
Options:
  --dry-run        Analyse and generate but do NOT push to GitLab
  --group TEXT     GitLab group ID or path to restrict scanning
  --branch TEXT    Branch name (default: qa-agent/auto-analysis)
  --reset-llm      Forget saved LLM choice and prompt again
  --help           Show this message and exit
```

Examples:

```bash
# Full run on all accessible repos
python main.py

# Dry run — preview output without committing
python main.py --dry-run

# Scan only a specific group
python main.py --group my-org/backend-team

# Custom branch name
python main.py --branch qa/ai-reports-2025

# Switch LLM provider
python main.py --reset-llm
```

---

## What gets committed

For each repository the agent creates (if it doesn't exist) a branch called **`qa-agent/auto-analysis`** and commits two files:

### `qa-reports/test_cases.md`

A structured test plan with:
- Unit test cases (per function/method)
- Integration test cases
- Edge & boundary tests
- Negative / error test cases
- Security test cases
- Performance test cases
- Coverage summary & CI recommendations
- Token usage summary showing input, output, and total tokens used to generate the file

### `qa-reports/code_analysis.md`

A five-section quality report covering:
1. **Code Refactoring Suggestions** — with priority table
2. **Risk Prediction** — likelihood × impact matrix
3. **AI Security Scanner** — OWASP Top 10 aligned, severity-rated
4. **Secrets Detection** — flags hardcoded credentials
5. **Performance Bottleneck Detector** — actionable optimisation strategies
6. **Executive Summary** — counts by severity across all categories

Each generated Markdown report starts with a metadata header and a token usage table showing the input tokens, output tokens, and total tokens used for that report.

---

## Supported LLM Providers

| Provider | Env var | Default model |
|---|---|---|
| Anthropic | `ANTHROPIC_API_KEY` | `claude-haiku-4-5` |
| OpenAI | `OPENAI_API_KEY` | `gpt-4o-mini` |
| Google Gemini | `GEMINI_API_KEY` | `gemini-2.5-flash` |

The agent detects whichever key is set in `.env`. If multiple are set, priority is: Anthropic → OpenAI → Gemini. To switch, run with `--reset-llm`.

---

## Docker

```bash
docker-compose up
```

---

## Environment Variables Reference

| Variable | Required | Description |
|---|---|---|
| `GITLAB_URL` | ✅ | GitLab base URL |
| `GITLAB_TOKEN` | ✅ | Personal access token (api + write_repository scopes) |
| `GITLAB_GROUP` | ❌ | Restrict to a group (blank = all accessible projects) |
| `DRY_RUN` | ❌ | Set to `1` to skip commits |
| `ANTHROPIC_API_KEY` | ❌* | Anthropic API key |
| `OPENAI_API_KEY` | ❌* | OpenAI API key |
| `GEMINI_API_KEY` | ❌* | Google Gemini API key |
| `LLM_PROVIDER` | auto | Persisted by agent after first run |
| `LLM_API_KEY` | auto | Persisted by agent after first run |
| `LLM_MODEL` | auto | Persisted by agent after first run |

*At least one LLM key is required. If none are found, the agent will prompt interactively.

---

## GitLab Token Scopes Required

- `api` — list projects, read repository
- `write_repository` — create branches, commit files

---

## License

MIT
