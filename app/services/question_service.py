import json
from pathlib import Path
from typing import Optional, List, Dict


DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "questions.json"


class QuestionService:
    def __init__(self, data_path: Optional[Path] = None):
        self.data_path = data_path or DATA_PATH
        self._load()

    def _load(self):
        try:
            with open(self.data_path, "r", encoding="utf-8") as f:
                self._data = json.load(f).get("questions", [])
        except Exception:
            self._data = []

    def get_all_questions(self) -> List[Dict]:
        # Return questions as dicts that match main.py's usage
        return [
            {"id": q.get("id"), "question": q.get("question"), "marks": q.get("marks", 10)}
            for q in self._data
        ]

    def get_question_by_id(self, question_id: int) -> Optional[Dict]:
        for q in self._data:
            if q.get("id") == question_id:
                return {"id": q.get("id"), "question": q.get("question"), "marks": q.get("marks", 10)}
        return None

    def get_model_answer(self, question_id: int) -> Optional[str]:
        # Use the 'options' or a placeholder as the model answer if not present
        for q in self._data:
            if q.get("id") == question_id:
                # If an explicit model_answer field exists, return it
                if q.get("model_answer"):
                    return q.get("model_answer")
                # else return a concatenation of options as a simple proxy
                opts = q.get("options") or []
                return " ".join(opts) if opts else q.get("question")
        return None
