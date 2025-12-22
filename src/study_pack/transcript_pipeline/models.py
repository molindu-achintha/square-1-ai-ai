"""
Data models for the transcript preprocessing pipeline.
Defines dataclasses for internal data representation throughout the pipeline stages.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
import json


@dataclass
class Segment:
    """
    Raw segment from input transcript.
    Represents the initial parsed content before any processing.
    """
    text: str
    speaker: str = "unknown"
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert segment to dictionary representation."""
        return {
            "text": self.text,
            "speaker": self.speaker,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "metadata": self.metadata
        }


@dataclass
class ProcessedSegment:
    """
    Cleaned and normalized segment.
    Contains the text after noise removal and normalization.
    """
    text: str
    speaker: str = "unknown"
    original_text: str = ""
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert processed segment to dictionary representation."""
        return {
            "text": self.text,
            "speaker": self.speaker,
            "original_text": self.original_text,
            "start_time": self.start_time,
            "end_time": self.end_time
        }


@dataclass
class Sentence:
    """
    Individual restored sentence.
    Represents a single sentence after punctuation restoration and capitalization.
    """
    text: str
    tokens: List[str] = field(default_factory=list)
    lemmas: Optional[List[str]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert sentence to dictionary representation."""
        result = {
            "text": self.text,
            "tokens": self.tokens
        }
        if self.lemmas is not None:
            result["lemmas"] = self.lemmas
        return result


@dataclass
class Chunk:
    """
    Final output unit for the pipeline.
    Contains all processed information ready for downstream NLP tasks.
    """
    chunk_id: int
    speaker: str
    text: str
    sentences: List[Sentence] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    visual_ref: bool = False
    confidence: Optional[float] = None
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert chunk to dictionary representation."""
        return {
            "chunk_id": self.chunk_id,
            "speaker": self.speaker,
            "text": self.text,
            "sentences": [s.to_dict() for s in self.sentences],
            "tags": self.tags,
            "visual_ref": self.visual_ref,
            "confidence": self.confidence
        }
    
    def to_json(self) -> str:
        """Convert chunk to JSON string."""
        return json.dumps(self.to_dict(), indent=2)


@dataclass
class TranscriptOutput:
    """
    Complete output from the transcript pipeline.
    Contains all chunks and associated metadata.
    """
    chunks: List[Chunk] = field(default_factory=list)
    source_file: str = ""
    source_format: str = ""
    total_segments: int = 0
    total_sentences: int = 0
    processing_metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert output to dictionary representation."""
        return {
            "chunks": [c.to_dict() for c in self.chunks],
            "metadata": {
                "source_file": self.source_file,
                "source_format": self.source_format,
                "total_segments": self.total_segments,
                "total_sentences": self.total_sentences,
                "processing": self.processing_metadata
            }
        }
    
    def to_json(self) -> str:
        """Convert output to JSON string."""
        return json.dumps(self.to_dict(), indent=2)
