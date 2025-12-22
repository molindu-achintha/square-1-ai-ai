"""
Main pipeline orchestrator for the QC layer.
Coordinates all QC modules and produces auditable output.
"""

import json
import sys
from pathlib import Path
from typing import Optional, Union, List, Dict, Any

from .config import QCConfig, DEFAULT_QC_CONFIG
from .models import InputSegment, QCSegment, QCOutput
from .spell_and_term_correction import apply_spelling_corrections
from .asr_error_cleanup import apply_asr_cleanup
from .math_validation import validate_math_content
from .annotation_consistency import validate_annotations
from .quality_scoring import apply_quality_scoring


class QCPipeline:
    """Main pipeline class for QC layer processing."""
    
    def __init__(self, config: Optional[QCConfig] = None):
        self.config = config or DEFAULT_QC_CONFIG
        self._last_output = None
        self._total_corrections = 0
    
    def process_segment(self, segment: InputSegment) -> QCSegment:
        """
        Apply all QC operations to a single segment.
        
        Args:
            segment: Input segment from annotation layer
            
        Returns:
            QCSegment with corrections and audit log
        """
        original_text = segment.text
        audit_log = []
        all_flags = []
        corrections_count = 0
        
        # Stage 1: Spelling and terminology correction
        clean_text, concepts, spell_log = apply_spelling_corrections(
            original_text, segment.domain_concepts, self.config
        )
        audit_log.extend(spell_log)
        corrections_count += len(spell_log)
        
        # Stage 2: ASR error cleanup
        clean_text, asr_log = apply_asr_cleanup(clean_text, self.config)
        audit_log.extend(asr_log)
        corrections_count += len(asr_log)
        
        # Stage 3: Math validation
        math_flags, math_log = validate_math_content(
            clean_text, segment.subject_tags, self.config
        )
        all_flags.extend(math_flags)
        audit_log.extend(math_log)
        
        # Stage 4: Annotation consistency
        anno_flags, anno_log = validate_annotations(
            clean_text,
            segment.rhetorical_roles,
            segment.visual_ref,
            concepts,
            self.config
        )
        all_flags.extend(anno_flags)
        audit_log.extend(anno_log)
        
        # Determine annotation consistency
        has_consistent = len([f for f in anno_flags if "MISMATCH" in f]) == 0
        
        # Stage 5: Quality scoring
        confidence, quality_score, requires_review, score_log = apply_quality_scoring(
            segment.confidence,
            corrections_count,
            all_flags,
            has_consistent,
            self.config
        )
        audit_log.extend(score_log)
        
        self._total_corrections += corrections_count
        
        return QCSegment(
            segment_id=segment.segment_id,
            speaker=segment.speaker,
            original_text=original_text,
            clean_text=clean_text,
            chunks=segment.chunks,
            subject_tags=segment.subject_tags,
            rhetorical_roles=segment.rhetorical_roles,
            visual_ref=segment.visual_ref,
            external_references=segment.external_references,
            domain_concepts=concepts,
            confidence=confidence,
            quality_score=quality_score,
            qc_flags=all_flags,
            requires_manual_review=requires_review,
            boundary_tags=segment.boundary_tags,
            instructional=segment.instructional,
            audit_log=audit_log
        )
    
    def process_segments(self, segments: List[InputSegment]) -> List[QCSegment]:
        """Process multiple segments."""
        self._total_corrections = 0
        results = []
        for i, segment in enumerate(segments):
            print(f"QC processing segment {i + 1}/{len(segments)}")
            results.append(self.process_segment(segment))
        return results
    
    def process_file(self, file_path: Union[str, Path]) -> QCOutput:
        """Process a JSON file containing segments."""
        path = Path(file_path)
        print(f"Processing file: {path.name}")
        
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        # Handle different input structures
        if isinstance(data, list):
            segment_data = data
        elif isinstance(data, dict):
            if "segments" in data:
                segment_data = data["segments"]
            else:
                segment_data = [data]
        else:
            raise ValueError("Invalid input format")
        
        segments = [InputSegment.from_dict(s) for s in segment_data]
        print(f"Loaded {len(segments)} segments")
        
        qc_segments = self.process_segments(segments)
        
        review_count = sum(1 for s in qc_segments if s.requires_manual_review)
        
        output = QCOutput(
            segments=qc_segments,
            source_file=str(path.name),
            total_segments=len(qc_segments),
            segments_requiring_review=review_count,
            total_corrections=self._total_corrections,
            processing_metadata={
                "spelling_correction": True,
                "asr_cleanup": True,
                "math_validation": True,
                "annotation_consistency": True,
                "quality_scoring": True
            }
        )
        
        self._last_output = output
        print(f"QC complete: {len(qc_segments)} segments, {review_count} need review, {self._total_corrections} corrections")
        
        return output
    
    def to_json(self, output: Optional[QCOutput] = None) -> str:
        if output is None:
            output = self._last_output
        if output is None:
            raise ValueError("No output available")
        return output.to_json()
    
    def save_output(self, output_path: Union[str, Path], output: Optional[QCOutput] = None) -> Path:
        if output is None:
            output = self._last_output
        if output is None:
            raise ValueError("No output available")
        
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, "w", encoding="utf-8") as f:
            f.write(output.to_json())
        
        print(f"Output saved to: {path}")
        return path


def main():
    """CLI entry point for the QC pipeline."""
    if len(sys.argv) < 2:
        print("Usage: python -m src.study_pack.lecture_pipeline.qc_layer.run_qc_pipeline <input_file> [output_file]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    input_path = Path(input_file)
    if not input_path.exists():
        print(f"Error: Input file not found: {input_file}")
        sys.exit(1)
    
    pipeline = QCPipeline()
    
    try:
        output = pipeline.process_file(input_path)
        
        if output_file:
            pipeline.save_output(output_file, output)
        else:
            print("")
            print("Output JSON:")
            print(pipeline.to_json(output))
            
    except Exception as e:
        print(f"Error processing file: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
