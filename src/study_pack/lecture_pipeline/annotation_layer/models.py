"""
Data models for the annotation layer pipeline.
Defines dataclasses for input segments and enriched output.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
import json


@dataclass
class InputSegment:
    """
    Input segment from the segmentation layer.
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
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InputSegment":
        """Create InputSegment from dictionary."""
        return cls(
            segment_id=data.get("segment_id", 0),
            speaker=data.get("speaker", "unknown"),
            text=data.get("text", ""),
            chunks=data.get("chunks", []),
            subject_tags=data.get("subject_tags", []),
            rhetorical_roles=data.get("rhetorical_roles", []),
            visual_ref=data.get("visual_ref", False),
            external_references=data.get("external_references", []),
            confidence=data.get("confidence"),
            boundary_tags=data.get("boundary_tags", []),
            instructional=data.get("instructional", True)
        )


@dataclass
class EnrichedSegment:
    """
    Segment enriched with annotations.
    Contains all metadata plus domain concepts and quality flags.
    """
    segment_id: int
    speaker: str
    text: str
    chunks: List[int] = field(default_factory=list)
    subject_tags: List[str] = field(default_factory=list)
    rhetorical_roles: List[str] = field(default_factory=list)
    visual_ref: bool = False
    external_references: List[str] = field(default_factory=list)
    domain_concepts: List[str] = field(default_factory=list)
    confidence: Optional[float] = None
    boundary_tags: List[str] = field(default_factory=list)
    instructional: bool = True
    embeddings: Optional[List[float]] = None
    quality_flags: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        result = {
            "segment_id": self.segment_id,
            "speaker": self.speaker,
            "text": self.text,
            "chunks": self.chunks,
            "subject_tags": self.subject_tags,
            "rhetorical_roles": self.rhetorical_roles,
            "visual_ref": self.visual_ref,
            "external_references": self.external_references,
            "domain_concepts": self.domain_concepts,
            "confidence": self.confidence,
            "boundary_tags": self.boundary_tags,
            "instructional": self.instructional
        }
        
        if self.embeddings:
            result["embeddings"] = self.embeddings
        
        if self.quality_flags:
            result["quality_flags"] = self.quality_flags
        
        return result
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=2)


@dataclass
class AnnotationOutput:
    """
    Complete output from the annotation pipeline.
    """
    segments: List[EnrichedSegment] = field(default_factory=list)
    source_file: str = ""
    total_segments: int = 0
    processing_metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "segments": [s.to_dict() for s in self.segments],
            "metadata": {
                "source_file": self.source_file,
                "total_segments": self.total_segments,
                "processing": self.processing_metadata
            }
        }
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=2)
