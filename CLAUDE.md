# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This is a course repository for an AI Agents Crash Course, building an AI-powered nutrition assistant using OpenAI's Agents SDK (`openai-agents`). The course follows a learn-by-doing structure with starter files, complete reference implementations, and Jupyter notebooks.

## Environment Setup

Copy `.env.template` to `.env` and populate:
```
OPENAI_API_KEY=         # Required for all agents
OPENAI_DEFAULT_MODEL=gpt-5-nano
EXA_API_KEY=            # Required for multi-agent MCP web search
CHAINLIT_AUTH_SECRET=   # Required for authenticated chatbot
CHAINLIT_USERNAME=
CHAINLIT_PASSWORD=
```

Generate a Chainlit auth secret: `chainlit create-secret`

## Running the Chatbot

From the relevant chatbot directory (e.g. `chatbot/` or `multi_agent_chatbot/`):
```bash
chainlit run <filename>.py --port 10000 --host 0.0.0.0
```

Or using the provided script from `multi_agent_chatbot/`:
```bash
bash run_chatbot.sh
```

The Chainlit UI is exposed on port 10000.

## Python Linting & Syntax Checks

```bash
# Syntax check
python -m py_compile <file.py>
find ./chatbot_complete -name "*.py" -exec python -m py_compile {} \;

# Linting tools available
flake8 <file.py>
black <file.py>
isort <file.py>
autopep8 <file.py>
```

## Jupyter Notebooks

```bash
# Execute a single notebook
jupyter nbconvert --to notebook --execute --inplace <notebook.ipynb>

# Syntax check (convert to script, no execution)
jupyter nbconvert --to python --stdout <notebook.ipynb> > /dev/null

# Lint notebooks
nbqa flake8 <notebook.ipynb>
```

## RAG Setup

The ChromaDB vector database is pre-populated at `chroma/` and also at `.chroma/`. To regenerate it:
```bash
python rag_setup/create_calorie_database.py
# Then run rag_setup/rag_setup.ipynb or rag_setup/text_rag_setup.ipynb
```

## Next.js Chatkit Frontend

```bash
cd chatkit
npm install
npm run dev    # Development server (unsets OPENAI_API_KEY, sets from .env)
npm run build
npm run lint
```

Requires `NEXT_PUBLIC_CHATKIT_WORKFLOW_ID` and `OPENAI_API_KEY` in `chatkit/.env.local`. The `create-session` API route (`chatkit/app/api/create-session/route.ts`) proxies session creation to OpenAI's ChatKit API.

## CI Pipeline

CI runs on all branch pushes (`.github/workflows/ci.yml`) and:
1. Tests the Exa Search MCP endpoint via `.github/test_exa_mcp.py`
2. Syntax-checks all `.py` files in `chatbot_complete/` and `rag_setup/`
3. Enforces that `chatbot/` contains **exactly** `__init__.py` and `nutrition_agent.py`, and that these files match their counterparts in `chatbot_complete/`
4. Converts and executes all notebooks in `notebooks_complete/` and `solutions/`

**Important constraint:** `chatbot/nutrition_agent.py` and `chatbot/__init__.py` must always stay in sync with `chatbot_complete/nutrition_agent.py` and `chatbot_complete/__init__.py`.

## Architecture

### Repository Layout (Conceptual)

The repo has two parallel tracks:
- **Starter files** (`chatbot/`, `notebooks/`): Minimal scaffolding for students to fill in
- **Complete reference implementations** (`chatbot_complete/`, `notebooks_complete/`, `solutions/`): Full working code CI validates against

### Chatbot Progression (`chatbot_complete/`)

Four numbered files represent incremental complexity:
1. `1_simple_chatbot.py` — Bare Chainlit echo bot
2. `2_agentic_chatbot.py` — Integrates `Runner.run_streamed()` with a nutrition agent and streams tokens/tool-call steps to the UI
3. `3_memory.py` — Adds `SQLiteSession` for cross-turn conversation persistence
4. `4_authentication.py` — Adds `@cl.password_auth_callback` using env vars

All chatbot files import `nutrition_agent` from a sibling `nutrition_agent.py` module; they run from within their own directory so relative imports work.

### Agent Architecture (`multi_agent_chatbot/nutrition_agent.py`)

The multi-agent system uses **OpenAI Agents SDK** patterns:

- **`calorie_lookup_tool`**: A `@function_tool`-decorated RAG lookup against a ChromaDB collection (`nutrition_db`) stored at `../chroma` relative to each module
- **`exa_search_mcp`**: An `MCPServerStreamableHttp` connecting to `https://mcp.exa.ai/mcp?<EXA_API_KEY>` for live web search
- **Agent hierarchy**:
  - `calorie_agent_with_search` — Looks up ingredients via ChromaDB + Exa search
  - `healthy_breakfast_planner_agent` — Plans breakfast options
  - `breakfast_price_checker_agent` — Adds ingredient pricing via Exa
  - `breakfast_advisor` (orchestrator) — Calls the above three via `.as_tool()` and handoffs
- **`food_topic_guardrail`**: An `@input_guardrail` backed by a dedicated `guardrail_agent` with structured output (`NotAboutFood`) that blocks off-topic queries

The `nutrition_agent` alias exported from `multi_agent_chatbot/nutrition_agent.py` is `calorie_agent_with_search_guarded` — the guardrailed version.

### Data & RAG

- `data/calories.csv`: Raw calorie dataset (food item, category, kcal per 100g)
- `data/calorie_database.txt`: Text-formatted version for semantic indexing
- `chroma/`: Persistent ChromaDB store with collection `nutrition_db`. Each document is a formatted food entry; metadata stores `food_item`, `food_category`, and `calories_per_100g` for post-retrieval structured access.

### Notebook Curriculum (`notebooks_complete/`)

Ordered by concept:
1. `simplest_agent.ipynb` — Basic `Agent` + `Runner.run()`
2. `tool_calling.ipynb` — `@function_tool` decoration
3. `rag.ipynb` — ChromaDB integration + RAG tool
4. `mcp.ipynb` — `MCPServerStreamableHttp` with Exa
5. `short_term_memory.ipynb` — `SQLiteSession`
6. `multi_agent.ipynb` — Handoffs and `.as_tool()`
7. `guardrails.ipynb` — `@input_guardrail` with structured output

Corresponding starter notebooks in `notebooks/` contain the same structure with code cells left empty for students.

### Chatkit Frontend (`chatkit/`)

A Next.js 15 app using `@openai/chatkit-react`. The only backend surface is `app/api/create-session/route.ts` (Edge runtime), which creates an OpenAI ChatKit session and issues a 30-day session cookie for user identity. `WORKFLOW_ID` is read from `NEXT_PUBLIC_CHATKIT_WORKFLOW_ID`; without it the session endpoint returns 400.
