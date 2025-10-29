# square-1-ai-ai

Sample chatbot using Gemini api

Python project environment for the repository.

Setup

1. Create a virtual environment (the recommended path is `.venv`).

    python -m venv .venv

2. Activate it (Windows PowerShell):

    .\.venv\Scripts\Activate.ps1

3. Upgrade pip and friends and install requirements:

    python -m pip install --upgrade pip setuptools wheel
    pip install -r requirements.txt

Notes

- This repository didn't include any Python files when the environment was created. Add your Python source under a `src/` or similar folder.

Agentic wrapper
----------------

This project now includes a small agentic layer that will try to use the
`langraph` package when available and otherwise fall back to the existing
local grading service. Files added:

- `app/agents/langraph_agent.py` - unified agent interface (uses langraph when present)
- `agent_runner.py` - simple CLI runner to demo the agent

How to run the demo runner (after activating your virtualenv):

```powershell
python agent_runner.py  # grades question 1 with a sample answer
```

If `langraph` is installed and has a compatible API, the agent will attempt
to create a langraph-backed agent and use it. Otherwise the behavior is the
same as the pre-existing grading implementation.

