"""
Data models for the segmentation layer pipeline.
Defines dataclasses for chunks, segments, and pipeline output.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
import json


@dataclass
class EnrichedChunk:
    """
    Input chunk from the linguistic layer.
    Contains all enriched metadata from previous processing stages.
    """
    chunk_id: int
    speaker: str
    text: str
    tokens: List[str] = field(default_factory=list)
    lemmas: List[str] = field(default_factory=list)
    pos_tags: List[str] = field(default_factory=list)
    subject_tags: List[str] = field(default_factory=list)
    rhetorical_role: List[str] = field(default_factory=list)
    visual_ref: bool = False
    external_references: List[str] = field(default_factory=list)
    confidence: Optional[float] = None
    sentences: List[Dict[str, Any]] = field(default_factory=list)
    normalized_text: Optional[str] = None
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EnrichedChunk":
        """Create EnrichedChunk from dictionary."""
        return cls(
            chunk_id=data.get("chunk_id", 0),
            speaker=data.get("speaker", "unknown"),
            text=data.get("text", ""),
            tokens=data.get("tokens", []),
            lemmas=data.get("lemmas", []),
            pos_tags=data.get("pos_tags", []),
            subject_tags=data.get("subject_tags", []),
            rhetorical_role=data.get("rhetorical_role", []),
            visual_ref=data.get("visual_ref", False),
            external_references=data.get("external_references", []),
            confidence=data.get("confidence"),
            sentences=data.get("sentences", []),
            normalized_text=data.get("normalized_text")
        )
    
    def get_sentence_count(self) -> int:
        """Get the number of sentences in this chunk."""
        if self.sentences:
            return len(self.sentences)
        # Fallback: count periods
        return self.text.count(".") + self.text.count("?") + self.text.count("!")


@dataclass
class ClassifiedChunk:
    """
    Chunk with instructional classification.
    Extends EnrichedChunk with classification label.
    """
    chunk: EnrichedChunk
    instructional_tag: str = "INSTRUCTIONAL"
    is_instructional: bool = True
    boundary_tag: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "chunk_id": self.chunk.chunk_id,
            "speaker": self.chunk.speaker,
            "text": self.chunk.text,
            "instructional_tag": self.instructional_tag,
            "is_instructional": self.is_instructional,
            "boundary_tag": self.boundary_tag
        }


@dataclass
class FilteredChunk:
    """
    Non-instructional chunk logged for audit.
    Contains minimal information for review.
    """
    chunk_id: int
    text: str
    instructional_tag: str
    speaker: str = "unknown"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "chunk_id": self.chunk_id,
            "text": self.text,
            "instructional_tag": self.instructional_tag,
            "speaker": self.speaker
        }


@dataclass
class Segment:
    """
    Merged instructional segment.
    Contains combined text and aggregated metadata from multiple chunks.
    """
    segment_id: int
    speaker: str
    text: str
    chunks: List[int] = field(default_factory=list)
    subject_tags: List[str] = field(default_factory=list)
    rhetorical_roles: List[str] = field(default_factory=list)
    visual_ref: bool = False
    external_references: List[str] = field(default_factory=list)
    confidence: Optional[float] = None
    boundary_tags: List[str] = field(default_factory=list)
    instructional: bool = True
    sentence_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "segment_id": self.segment_id,
            "speaker": self.speaker,
            "text": self.text,
            "chunks": self.chunks,
            "subject_tags": self.subject_tags,
            "rhetorical_roles": self.rhetorical_roles,
            "visual_ref": self.visual_ref,
            "external_references": self.external_references,
            "confidence": self.confidence,
            "boundary_tags": self.boundary_tags,
            "instructional": self.instructional
        }
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=2)


@dataclass
class SegmentationOutput:
    """
    Complete output from the segmentation pipeline.
    Contains instructional segments and filtered non-instructional chunks.
    """
    segments: List[Segment] = field(default_factory=list)
    filtered_chunks: List[FilteredChunk] = field(default_factory=list)
    source_file: str = ""
    total_input_chunks: int = 0
    total_segments: int = 0
    total_filtered: int = 0
    processing_metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "segments": [s.to_dict() for s in self.segments],
            "filtered_chunks": [f.to_dict() for f in self.filtered_chunks],
            "metadata": {
                "source_file": self.source_file,
                "total_input_chunks": self.total_input_chunks,
                "total_segments": self.total_segments,
                "total_filtered": self.total_filtered,
                "processing": self.processing_metadata
            }
        }
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=2)
