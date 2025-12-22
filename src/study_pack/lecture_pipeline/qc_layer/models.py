"""
Data models for the QC layer pipeline.
Defines dataclasses for input segments, QC output, and audit logs.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
import json


@dataclass
class InputSegment:
    """Input segment from annotation layer."""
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
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InputSegment":
        return cls(
            segment_id=data.get("segment_id", 0),
            speaker=data.get("speaker", "unknown"),
            text=data.get("text", ""),
            chunks=data.get("chunks", []),
            subject_tags=data.get("subject_tags", []),
            rhetorical_roles=data.get("rhetorical_roles", []),
            visual_ref=data.get("visual_ref", False),
            external_references=data.get("external_references", []),
            domain_concepts=data.get("domain_concepts", []),
            confidence=data.get("confidence"),
            boundary_tags=data.get("boundary_tags", []),
            instructional=data.get("instructional", True)
        )


@dataclass
class QCSegment:
    """Segment after QC processing with corrections and audit log."""
    segment_id: int
    speaker: str
    original_text: str
    clean_text: str
    chunks: List[int] = field(default_factory=list)
    subject_tags: List[str] = field(default_factory=list)
    rhetorical_roles: List[str] = field(default_factory=list)
    visual_ref: bool = False
    external_references: List[str] = field(default_factory=list)
    domain_concepts: List[str] = field(default_factory=list)
    confidence: Optional[float] = None
    quality_score: float = 0.0
    qc_flags: List[str] = field(default_factory=list)
    requires_manual_review: bool = False
    boundary_tags: List[str] = field(default_factory=list)
    instructional: bool = True
    audit_log: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "segment_id": self.segment_id,
            "speaker": self.speaker,
            "original_text": self.original_text,
            "clean_text": self.clean_text,
            "chunks": self.chunks,
            "subject_tags": self.subject_tags,
            "rhetorical_roles": self.rhetorical_roles,
            "visual_ref": self.visual_ref,
            "external_references": self.external_references,
            "domain_concepts": self.domain_concepts,
            "confidence": self.confidence,
            "quality_score": self.quality_score,
            "qc_flags": self.qc_flags,
            "requires_manual_review": self.requires_manual_review,
            "boundary_tags": self.boundary_tags,
            "instructional": self.instructional,
            "audit_log": self.audit_log
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


@dataclass
class QCOutput:
    """Complete output from QC pipeline."""
    segments: List[QCSegment] = field(default_factory=list)
    source_file: str = ""
    total_segments: int = 0
    segments_requiring_review: int = 0
    total_corrections: int = 0
    processing_metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "segments": [s.to_dict() for s in self.segments],
            "metadata": {
                "source_file": self.source_file,
                "total_segments": self.total_segments,
                "segments_requiring_review": self.segments_requiring_review,
                "total_corrections": self.total_corrections,
                "processing": self.processing_metadata
            }
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)
