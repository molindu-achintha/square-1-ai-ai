from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum
from datetime import datetime

class SourceType(str, Enum):
    OCR = "ocr"
    ASR = "asr"
    PDF = "pdf"
    TEXT = "text"

class Metadata(BaseModel):
    lecture_id: str
    source_type: SourceType
    chunk_id: str
    slide_number: Optional[int] = None
    timestamp_start: Optional[float] = None
    timestamp_end: Optional[float] = None
    page_number: Optional[int] = None
    extra: Dict[str, Any] = Field(default_factory=dict)

class Chunk(BaseModel):
    chunk_id: str
    lecture_id: str
    content: str
    source: str  # Original filename or source identifier
    metadata: Metadata
    embedding: Optional[List[float]] = None

class RetrievalResult(BaseModel):
    content: str
    metadata: Metadata
    score: float

class StudyPackRequest(BaseModel):
    lecture_id: str
    # Could add options here like "include_mindmap", "include_questions" etc.

class GeneratedQuestion(BaseModel):
    question: str
    answer: str
    difficulty: str

class MindMapNode(BaseModel):
    id: str
    label: str
    children: List["MindMapNode"] = []

class ResearchSuggestion(BaseModel):
    topic: str
    description: str

class StudyPackResponse(BaseModel):
    lecture_id: str
    questions: List[GeneratedQuestion]
    mind_map: MindMapNode
    research_suggestions: List[ResearchSuggestion]
    hallucination_check_passed: bool
    warnings: List[str] = []
