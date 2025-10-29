"""Lightweight app package used by the FastAPI entrypoint (main.py).

This package provides small, local implementations of the models and
services expected by `main.py` so the project can run without requiring
the original external AI-backed services.
"""

__all__ = ["models", "services"]
