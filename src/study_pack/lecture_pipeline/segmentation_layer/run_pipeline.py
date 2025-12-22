"""
Main pipeline orchestrator for the segmentation layer.
Coordinates filtering, boundary detection, and segment merging.
"""

import json
import sys
from pathlib import Path
from typing import Optional, Union, List, Dict, Any

from .config import SegmentationConfig, DEFAULT_SEGMENTATION_CONFIG
from .models import EnrichedChunk, Segment, FilteredChunk, SegmentationOutput
from .instructional_filtering import filter_chunks
from .topic_segmentation import annotate_boundaries
from .chunk_merger import merge_chunks_to_segments


class SegmentationPipeline:
    """
    Main pipeline class for segmentation layer processing.
    Processes enriched chunks and produces instructional segments.
    """
    
    def __init__(self, config: Optional[SegmentationConfig] = None):
        """
        Initialize the pipeline with configuration.
        
        Args:
            config: Segmentation configuration, uses default if not provided
        """
        self.config = config or DEFAULT_SEGMENTATION_CONFIG
        self._last_output = None
    
    def process_chunks(self, chunks: List[EnrichedChunk]) -> SegmentationOutput:
        """
        Process enriched chunks through the complete segmentation pipeline.
        
        Args:
            chunks: List of enriched chunks from linguistic layer
            
        Returns:
            SegmentationOutput with segments and filtered chunks
        """
        print(f"Processing {len(chunks)} enriched chunks")
        
        # Stage 1: Instructional filtering
        print("Stage 1: Filtering instructional content")
        instructional_chunks, filtered = filter_chunks(chunks, self.config)
        
        # Stage 2: Topic boundary detection
        print("Stage 2: Detecting topic boundaries")
        annotated_chunks = annotate_boundaries(instructional_chunks, self.config)
        
        # Stage 3: Chunk merging
        print("Stage 3: Merging chunks into segments")
        segments = merge_chunks_to_segments(annotated_chunks, self.config)
        
        # Build output
        output = SegmentationOutput(
            segments=segments,
            filtered_chunks=filtered,
            total_input_chunks=len(chunks),
            total_segments=len(segments),
            total_filtered=len(filtered),
            processing_metadata={
                "instructional_chunks": len(instructional_chunks),
                "merge_short_chunks": self.config.merge_short_chunks,
                "min_sentences_per_segment": self.config.min_sentences_for_segment
            }
        )
        
        self._last_output = output
        print(f"Pipeline complete: {len(segments)} segments, {len(filtered)} filtered")
        
        return output
    
    def process_file(self, file_path: Union[str, Path]) -> SegmentationOutput:
        """
        Process a JSON file containing enriched chunks.
        
        Args:
            file_path: Path to input JSON file
            
        Returns:
            SegmentationOutput with segments and filtered chunks
        """
        path = Path(file_path)
        print(f"Processing file: {path.name}")
        
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        # Handle different input structures
        if isinstance(data, list):
            chunk_data = data
        elif isinstance(data, dict):
            if "chunks" in data:
                chunk_data = data["chunks"]
            else:
                chunk_data = [data]
        else:
            raise ValueError("Invalid input format")
        
        # Parse enriched chunks
        chunks = [EnrichedChunk.from_dict(c) for c in chunk_data]
        
        print(f"Loaded {len(chunks)} chunks from file")
        
        # Process chunks
        output = self.process_chunks(chunks)
        output.source_file = str(path.name)
        
        return output
    
    def to_json(self, output: Optional[SegmentationOutput] = None) -> str:
        """
        Convert output to JSON string.
        
        Args:
            output: SegmentationOutput to convert, uses last output if not provided
            
        Returns:
            JSON string representation
        """
        if output is None:
            output = self._last_output
        
        if output is None:
            raise ValueError("No output available. Run process_file first.")
        
        return output.to_json()
    
    def save_output(
        self,
        output_path: Union[str, Path],
        output: Optional[SegmentationOutput] = None
    ) -> Path:
        """
        Save output to a JSON file.
        
        Args:
            output_path: Path to save the output
            output: SegmentationOutput to save, uses last output if not provided
            
        Returns:
            Path to the saved file
        """
        if output is None:
            output = self._last_output
        
        if output is None:
            raise ValueError("No output available. Run process_file first.")
        
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, "w", encoding="utf-8") as f:
            f.write(output.to_json())
        
        print(f"Output saved to: {path}")
        return path


def main():
    """
    CLI entry point for the segmentation pipeline.
    Usage: python -m src.study_pack.lecture_pipeline.segmentation_layer.run_pipeline <input_file> [output_file]
    """
    if len(sys.argv) < 2:
        print("Usage: python -m src.study_pack.lecture_pipeline.segmentation_layer.run_pipeline <input_file> [output_file]")
        print("")
        print("Arguments:")
        print("  input_file   Path to enriched chunks JSON file")
        print("  output_file  Optional path for output segments JSON")
        print("")
        print("Examples:")
        print("  python -m src.study_pack.lecture_pipeline.segmentation_layer.run_pipeline enriched_chunks.json")
        print("  python -m src.study_pack.lecture_pipeline.segmentation_layer.run_pipeline enriched_chunks.json segments.json")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    # Check if input file exists
    input_path = Path(input_file)
    if not input_path.exists():
        print(f"Error: Input file not found: {input_file}")
        sys.exit(1)
    
    # Create pipeline and process
    pipeline = SegmentationPipeline()
    
    try:
        output = pipeline.process_file(input_path)
        
        if output_file:
            pipeline.save_output(output_file, output)
        else:
            # Print to stdout
            print("")
            print("Output JSON:")
            print(pipeline.to_json(output))
            
    except Exception as e:
        print(f"Error processing file: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
