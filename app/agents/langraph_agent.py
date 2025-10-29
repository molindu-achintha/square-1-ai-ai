"""Langraph-capable agent wrapper.

This wrapper tries to use `langraph` when present. If it's not
available or the runtime integration fails, it falls back to the
existing local `GradingAgent` from `app.services.grading_agent`.

The wrapper purpose is to provide a single agentic entrypoint for the
project that higher-level code (HTTP endpoints, CLI, tests) can call.
"""
from __future__ import annotations
from typing import Any, Dict, Optional

try:
    import langraph  # type: ignore
    LANGRAPH_AVAILABLE = True
except Exception:
    langraph = None  # type: ignore
    LANGRAPH_AVAILABLE = False

from app.services.question_service import QuestionService
from app.services.grading_agent import GradingAgent as BaseGrader


class LangraphAgent:
    """Unified agent interface.

    Methods
    - grade(question_id, user_answer): returns grading dict compatible with existing API
    """

    def __init__(self):
        self.qservice = QuestionService()
        self.base_grader = BaseGrader()
        self.agent = None
        self.using_langraph = False

        if LANGRAPH_AVAILABLE:
            # Attempt to create a lightweight agent. `langraph` APIs vary
            # between versions; try common patterns (`create_agent`, `Agent`).
            agent_ctor = getattr(langraph, "create_agent", None) or getattr(langraph, "Agent", None)
            if agent_ctor:
                # Expose service functions as tools. Keep the interface lightweight
                # so it works with multiple langraph-like implementations.
                try:
                    tools = {
                        "grade": self._grade_tool,
                        "get_model_answer": self.qservice.get_model_answer,
                        "get_question": self.qservice.get_question_by_id,
                    }

                    # Some langraph variants expect `tools=` keyword, others accept dict directly
                    try:
                        # try common signature
                        self.agent = agent_ctor(tools=tools)
                    except TypeError:
                        # fallback: pass tools directly
                        self.agent = agent_ctor(tools)

                    # mark available if we have an object with a runner method
                    if self.agent and any(hasattr(self.agent, m) for m in ("run", "invoke", "call", "execute")):
                        self.using_langraph = True
                except Exception:
                    # any failure to construct an agent should fall back silently
                    self.agent = None
                    self.using_langraph = False

    def _grade_tool(self, payload: Any) -> Dict[str, Any]:
        """Tool wrapper expected by langraph agents.

        The payload may be a dict or a string; we accept both.
        Expected dict keys: question, model_answer, user_answer, max_marks
        """
        try:
            if isinstance(payload, str):
                # attempt to parse simple pipe-separated or json
                if "|" in payload:
                    model_answer, user_answer = payload.split("|", 1)
                    return self.base_grader.grade_answer("", model_answer, user_answer, 0)
                import json as _json
                parsed = _json.loads(payload)
            elif isinstance(payload, dict):
                parsed = payload
            else:
                parsed = {}

            question = parsed.get("question", "")
            model_answer = parsed.get("model_answer") or self.qservice.get_model_answer(parsed.get("question_id"))
            user_answer = parsed.get("user_answer", "")
            max_marks = int(parsed.get("max_marks") or parsed.get("marks") or 10)

            return self.base_grader.grade_answer(question, model_answer or "", user_answer, max_marks)

        except Exception as e:
            return {"error": f"grade tool error: {str(e)}"}

    def grade(self, question_id: int, user_answer: str) -> Dict[str, Any]:
        """Primary entrypoint used by the HTTP layer.

        It returns a dict consistent with the current `GradingAgent.grade_answer`
        output so existing code (e.g. `main.py`) does not need to change.
        """
        question = self.qservice.get_question_by_id(question_id)
        if not question:
            raise ValueError("Question not found")

        model_answer = self.qservice.get_model_answer(question_id) or ""

        # If langraph agent is available, attempt to call it with a flexible API
        if self.using_langraph and self.agent:
            payload = {
                "question": question.get("question"),
                "question_id": question_id,
                "model_answer": model_answer,
                "user_answer": user_answer,
                "max_marks": question.get("marks", 10)
            }

            # Try common invocation methods
            for method in ("run", "invoke", "call", "execute"):
                fn = getattr(self.agent, method, None)
                if fn:
                    try:
                        result = fn(payload)
                        # If the agent returns a string, try to parse JSON; otherwise assume dict
                        if isinstance(result, str):
                            try:
                                import json as _json
                                return _json.loads(result)
                            except Exception:
                                return {"feedback": result, "marks_obtained": 0}
                        return result
                    except Exception:
                        # try next method
                        continue

        # Default fallback: use base grader
        return self.base_grader.grade_answer(
            question=question.get("question"),
            model_answer=model_answer,
            user_answer=user_answer,
            max_marks=question.get("marks", 10)
        )


def create_agent() -> LangraphAgent:
    """Factory helper to create and return a LangraphAgent instance."""
    return LangraphAgent()


if __name__ == "__main__":
    # quick manual test when run directly
    agent = LangraphAgent()
    print("Using langraph:", LANGRAPH_AVAILABLE and agent.using_langraph)
    try:
        res = agent.grade(1, "This is a short test answer to grade.")
        print(res)
    except Exception as e:
        print("Error running agent:", e)
