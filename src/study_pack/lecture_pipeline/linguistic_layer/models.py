"""
Data models for the linguistic layer pipeline.
Defines dataclasses for enriched chunk representation.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
import json


@dataclass
class EnrichedSentence:
    """
    Sentence with linguistic annotations.
    Contains tokens, lemmas, and POS tags.
    """
    text: str
    tokens: List[str] = field(default_factory=list)
    lemmas: List[str] = field(default_factory=list)
    pos_tags: List[str] = field(default_factory=list)
    normalized_text: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert sentence to dictionary representation."""
        result = {
            "text": self.text,
            "tokens": self.tokens,
            "lemmas": self.lemmas,
            "pos_tags": self.pos_tags
        }
        if self.normalized_text and self.normalized_text != self.text:
            result["normalized_text"] = self.normalized_text
        return result


@dataclass
class EnrichedChunk:
    """
    Chunk with full linguistic enrichment.
    Extends basic chunk with linguistic metadata and domain annotations.
    """
    chunk_id: int
    speaker: str
    text: str
    sentences: List[EnrichedSentence] = field(default_factory=list)
    tokens: List[str] = field(default_factory=list)
    lemmas: List[str] = field(default_factory=list)
    pos_tags: List[str] = field(default_factory=list)
    subject_tags: List[str] = field(default_factory=list)
    rhetorical_role: List[str] = field(default_factory=list)
    visual_ref: bool = False
    external_references: List[str] = field(default_factory=list)
    confidence: Optional[float] = None
    original_tags: List[str] = field(default_factory=list)
    normalized_text: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert chunk to dictionary representation."""
        result = {
            "chunk_id": self.chunk_id,
            "speaker": self.speaker,
            "text": self.text,
            "sentences": [s.to_dict() for s in self.sentences],
            "tokens": self.tokens,
            "lemmas": self.lemmas,
            "pos_tags": self.pos_tags,
            "subject_tags": self.subject_tags,
            "rhetorical_role": self.rhetorical_role,
            "visual_ref": self.visual_ref,
            "external_references": self.external_references,
            "confidence": self.confidence
        }
        if self.normalized_text and self.normalized_text != self.text:
            result["normalized_text"] = self.normalized_text
        return result
    
    def to_json(self) -> str:
        """Convert chunk to JSON string."""
        return json.dumps(self.to_dict(), indent=2)


@dataclass
class InputChunk:
    """
    Input chunk from first-layer pipeline.
    Used for parsing input JSON.
    """
    chunk_id: int
    speaker: str
    text: str
    sentences: List[Dict[str, Any]] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    visual_ref: bool = False
    confidence: Optional[float] = None
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InputChunk":
        """Create InputChunk from dictionary."""
        return cls(
            chunk_id=data.get("chunk_id", 0),
            speaker=data.get("speaker", "unknown"),
            text=data.get("text", ""),
            sentences=data.get("sentences", []),
            tags=data.get("tags", []),
            visual_ref=data.get("visual_ref", False),
            confidence=data.get("confidence")
        )


@dataclass
class PipelineOutput:
    """
    Complete output from the linguistic layer pipeline.
    Contains all enriched chunks and processing metadata.
    """
    chunks: List[EnrichedChunk] = field(default_factory=list)
    source_file: str = ""
    total_chunks: int = 0
    total_sentences: int = 0
    processing_metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert output to dictionary representation."""
        return {
            "chunks": [c.to_dict() for c in self.chunks],
            "metadata": {
                "source_file": self.source_file,
                "total_chunks": self.total_chunks,
                "total_sentences": self.total_sentences,
                "processing": self.processing_metadata
            }
        }
    
    def to_json(self) -> str:
        """Convert output to JSON string."""
        return json.dumps(self.to_dict(), indent=2)
