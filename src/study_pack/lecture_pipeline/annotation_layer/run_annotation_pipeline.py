"""
Main pipeline orchestrator for the annotation layer.
Coordinates all annotation modules and produces enriched output.
"""

import json
import sys
from pathlib import Path
from typing import Optional, Union, List, Dict, Any

from .config import AnnotationConfig, DEFAULT_ANNOTATION_CONFIG
from .models import InputSegment, EnrichedSegment, AnnotationOutput
from .rhetorical_enrichment import enrich_rhetorical_roles
from .visual_annotation import enrich_visual_reference
from .external_reference_extraction import enrich_external_references
from .domain_concept_tagging import tag_domain_concepts


class AnnotationPipeline:
    """
    Main pipeline class for annotation layer processing.
    Enriches segments with annotations and metadata.
    """
    
    def __init__(self, config: Optional[AnnotationConfig] = None):
        """
        Initialize the pipeline with configuration.
        
        Args:
            config: Annotation configuration, uses default if not provided
        """
        self.config = config or DEFAULT_ANNOTATION_CONFIG
        self._last_output = None
    
    def annotate_segment(self, segment: InputSegment) -> EnrichedSegment:
        """
        Apply all annotations to a single segment.
        
        Args:
            segment: Input segment from segmentation layer
            
        Returns:
            EnrichedSegment with all annotations
        """
        text = segment.text
        
        # Stage 1: Rhetorical role enrichment
        rhetorical_roles = enrich_rhetorical_roles(
            text,
            segment.rhetorical_roles,
            self.config
        )
        
        # Stage 2: Visual reference detection
        visual_ref = enrich_visual_reference(
            text,
            segment.visual_ref,
            self.config
        )
        
        # Stage 3: External reference extraction
        external_refs = enrich_external_references(
            text,
            segment.external_references,
            self.config
        )
        
        # Stage 4: Domain concept tagging
        domain_concepts = tag_domain_concepts(
            text,
            segment.subject_tags,
            self.config
        )
        
        # Stage 5: Quality flags
        quality_flags = []
        if self.config.flag_low_confidence:
            if segment.confidence and segment.confidence < self.config.low_confidence_threshold:
                quality_flags.append("LOW_CONFIDENCE")
            
            for phrase in self.config.ambiguous_phrases:
                if phrase.lower() in text.lower():
                    quality_flags.append("AMBIGUOUS_REFERENCE")
                    break
        
        # Build enriched segment
        enriched = EnrichedSegment(
            segment_id=segment.segment_id,
            speaker=segment.speaker,
            text=text,
            chunks=segment.chunks,
            subject_tags=segment.subject_tags,
            rhetorical_roles=rhetorical_roles,
            visual_ref=visual_ref,
            external_references=external_refs,
            domain_concepts=domain_concepts,
            confidence=segment.confidence,
            boundary_tags=segment.boundary_tags,
            instructional=segment.instructional,
            quality_flags=quality_flags
        )
        
        return enriched
    
    def process_segments(self, segments: List[InputSegment]) -> List[EnrichedSegment]:
        """
        Process multiple segments through the pipeline.
        
        Args:
            segments: List of input segments
            
        Returns:
            List of enriched segments
        """
        enriched = []
        for i, segment in enumerate(segments):
            print(f"Annotating segment {i + 1}/{len(segments)}")
            enriched.append(self.annotate_segment(segment))
        return enriched
    
    def process_file(self, file_path: Union[str, Path]) -> AnnotationOutput:
        """
        Process a JSON file containing segments.
        
        Args:
            file_path: Path to input JSON file
            
        Returns:
            AnnotationOutput with enriched segments
        """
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
        
        # Parse input segments
        segments = [InputSegment.from_dict(s) for s in segment_data]
        
        print(f"Loaded {len(segments)} segments")
        
        # Process all segments
        enriched = self.process_segments(segments)
        
        # Build output
        output = AnnotationOutput(
            segments=enriched,
            source_file=str(path.name),
            total_segments=len(enriched),
            processing_metadata={
                "rhetorical_enrichment": True,
                "visual_annotation": True,
                "external_refs": True,
                "domain_concepts": True,
                "embeddings_enabled": self.config.enable_embeddings
            }
        )
        
        self._last_output = output
        print(f"Pipeline complete: {len(enriched)} segments annotated")
        
        return output
    
    def to_json(self, output: Optional[AnnotationOutput] = None) -> str:
        """Convert output to JSON string."""
        if output is None:
            output = self._last_output
        if output is None:
            raise ValueError("No output available")
        return output.to_json()
    
    def save_output(
        self,
        output_path: Union[str, Path],
        output: Optional[AnnotationOutput] = None
    ) -> Path:
        """Save output to a JSON file."""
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
    """CLI entry point for the annotation pipeline."""
    if len(sys.argv) < 2:
        print("Usage: python -m src.study_pack.lecture_pipeline.annotation_layer.run_annotation_pipeline <input_file> [output_file]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    input_path = Path(input_file)
    if not input_path.exists():
        print(f"Error: Input file not found: {input_file}")
        sys.exit(1)
    
    pipeline = AnnotationPipeline()
    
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
