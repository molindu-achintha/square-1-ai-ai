"""Agentic wrappers for the grading project.

This module exposes agent implementations that will attempt to use the
`langraph` package when available and fall back to the local grading
service otherwise.
"""

from .langraph_agent import LangraphAgent

__all__ = ["LangraphAgent"]
