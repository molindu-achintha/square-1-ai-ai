from pydantic import BaseModel
from typing import List, Optional


class Question(BaseModel):
    id: int
    question: str
    options: Optional[List[str]] = None
    marks: Optional[int] = 0


class SubmitAnswerRequest(BaseModel):
    question_id: int
    user_answer: str


class GradingResult(BaseModel):
    question_id: int
    question: str
    user_answer: str
    marks_obtained: float
    total_marks: int
    feedback: str
    correct_points: List[str] = []
    incorrect_points: List[str] = []
    model_answer: Optional[str] = None
    status: Optional[str] = None
