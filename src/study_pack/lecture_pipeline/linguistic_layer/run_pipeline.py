"""
Main pipeline orchestrator for the linguistic layer.
Coordinates all processing stages and produces enriched output.
"""

import json
import sys
from pathlib import Path
from typing import Optional, Union, List, Dict, Any

from .config import LinguisticConfig, DEFAULT_LINGUISTIC_CONFIG
from .models import InputChunk, EnrichedChunk, EnrichedSentence, PipelineOutput
from .linguistic_processing import (
    process_sentence,
    process_sentences,
    aggregate_chunk_tokens
)
from .subject_normalization import normalize_text_by_domain
from .rhetorical_tagging import tag_rhetorical_role, detect_visual_reference
from .external_reference import get_all_external_references
from .domain_detector import detect_domain, get_primary_domain


class LinguisticPipeline:
    """
    Main pipeline class for linguistic layer processing.
    Processes first-layer chunks and produces enriched output.
    """
    
    def __init__(self, config: Optional[LinguisticConfig] = None):
        """
        Initialize the pipeline with configuration.
        
        Args:
            config: Linguistic configuration, uses default if not provided
        """
        self.config = config or DEFAULT_LINGUISTIC_CONFIG
        self._last_output = None
    
    def process_chunk(self, chunk: InputChunk) -> EnrichedChunk:
        """
        Process a single chunk through all linguistic stages.
        
        Args:
            chunk: Input chunk from first-layer pipeline
            
        Returns:
            EnrichedChunk with all linguistic annotations
        """
        # Extract sentence texts from input
        if chunk.sentences:
            if isinstance(chunk.sentences[0], dict):
                sentence_texts = [s.get("text", "") for s in chunk.sentences]
            else:
                sentence_texts = chunk.sentences
        else:
            # Split text into sentences if not provided
            sentence_texts = [chunk.text]
        
        # Stage 1: Linguistic processing (tokenization, lemmatization, POS)
        enriched_sentences = process_sentences(sentence_texts, self.config)
        
        # Aggregate tokens from all sentences
        all_tokens, all_lemmas, all_pos_tags = aggregate_chunk_tokens(enriched_sentences)
        
        # Stage 2: Domain detection
        subject_tags = detect_domain(chunk.text, all_tokens, self.config)
        primary_domain = subject_tags[0] if subject_tags else "GENERAL"
        
        # Stage 3: Subject normalization
        normalized_text = normalize_text_by_domain(
            chunk.text,
            primary_domain,
            self.config
        )
        
        # Update sentences with normalized text if changed
        if normalized_text != chunk.text:
            for sentence in enriched_sentences:
                sentence.normalized_text = normalize_text_by_domain(
                    sentence.text,
                    primary_domain,
                    self.config
                )
        
        # Stage 4: Rhetorical role tagging
        rhetorical_roles = tag_rhetorical_role(chunk.text, self.config)
        
        # Stage 5: Visual reference detection
        visual_ref = detect_visual_reference(chunk.text, self.config) or chunk.visual_ref
        
        # Stage 6: External reference detection
        external_refs = get_all_external_references(chunk.text, self.config)
        
        # Build enriched chunk
        enriched = EnrichedChunk(
            chunk_id=chunk.chunk_id,
            speaker=chunk.speaker,
            text=chunk.text,
            sentences=enriched_sentences,
            tokens=all_tokens,
            lemmas=all_lemmas,
            pos_tags=all_pos_tags,
            subject_tags=subject_tags,
            rhetorical_role=rhetorical_roles,
            visual_ref=visual_ref,
            external_references=external_refs,
            confidence=chunk.confidence,
            original_tags=chunk.tags,
            normalized_text=normalized_text if normalized_text != chunk.text else None
        )
        
        return enriched
    
    def process_chunks(self, chunks: List[InputChunk]) -> List[EnrichedChunk]:
        """
        Process multiple chunks through the pipeline.
        
        Args:
            chunks: List of input chunks
            
        Returns:
            List of enriched chunks
        """
        enriched = []
        for i, chunk in enumerate(chunks):
            print(f"Processing chunk {i + 1}/{len(chunks)}")
            enriched.append(self.process_chunk(chunk))
        return enriched
    
    def process_file(self, file_path: Union[str, Path]) -> PipelineOutput:
        """
        Process a JSON file containing chunks.
        
        Args:
            file_path: Path to input JSON file
            
        Returns:
            PipelineOutput containing all enriched chunks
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
        
        # Parse input chunks
        input_chunks = [InputChunk.from_dict(c) for c in chunk_data]
        
        print(f"Loaded {len(input_chunks)} chunks")
        
        # Process all chunks
        enriched_chunks = self.process_chunks(input_chunks)
        
        # Build output
        total_sentences = sum(len(c.sentences) for c in enriched_chunks)
        
        output = PipelineOutput(
            chunks=enriched_chunks,
            source_file=str(path.name),
            total_chunks=len(enriched_chunks),
            total_sentences=total_sentences,
            processing_metadata={
                "lemmatization_enabled": self.config.enable_lemmatization,
                "pos_tagging_enabled": self.config.enable_pos_tagging,
                "math_normalization_enabled": self.config.enable_math_normalization,
                "science_normalization_enabled": self.config.enable_science_normalization
            }
        )
        
        self._last_output = output
        print(f"Pipeline complete: {len(enriched_chunks)} chunks processed")
        
        return output
    
    def process_json_data(self, data: Union[List, Dict]) -> PipelineOutput:
        """
        Process JSON data directly without file input.
        
        Args:
            data: JSON data as list or dict
            
        Returns:
            PipelineOutput containing all enriched chunks
        """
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
        
        # Parse input chunks
        input_chunks = [InputChunk.from_dict(c) for c in chunk_data]
        
        # Process all chunks
        enriched_chunks = self.process_chunks(input_chunks)
        
        # Build output
        total_sentences = sum(len(c.sentences) for c in enriched_chunks)
        
        output = PipelineOutput(
            chunks=enriched_chunks,
            source_file="json_data",
            total_chunks=len(enriched_chunks),
            total_sentences=total_sentences,
            processing_metadata={
                "lemmatization_enabled": self.config.enable_lemmatization,
                "pos_tagging_enabled": self.config.enable_pos_tagging
            }
        )
        
        self._last_output = output
        return output
    
    def to_json(self, output: Optional[PipelineOutput] = None) -> str:
        """
        Convert output to JSON string.
        
        Args:
            output: PipelineOutput to convert, uses last output if not provided
            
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
        output: Optional[PipelineOutput] = None
    ) -> Path:
        """
        Save output to a JSON file.
        
        Args:
            output_path: Path to save the output
            output: PipelineOutput to save, uses last output if not provided
            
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
    CLI entry point for the linguistic layer pipeline.
    Usage: python -m src.study_pack.lecture_pipeline.linguistic_layer.run_pipeline <input_file> [output_file]
    """
    if len(sys.argv) < 2:
        print("Usage: python -m src.study_pack.lecture_pipeline.linguistic_layer.run_pipeline <input_file> [output_file]")
        print("")
        print("Arguments:")
        print("  input_file   Path to the input JSON file with chunks")
        print("  output_file  Optional path for the output JSON file")
        print("")
        print("Examples:")
        print("  python -m src.study_pack.lecture_pipeline.linguistic_layer.run_pipeline chunks.json")
        print("  python -m src.study_pack.lecture_pipeline.linguistic_layer.run_pipeline chunks.json enriched.json")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    # Check if input file exists
    input_path = Path(input_file)
    if not input_path.exists():
        print(f"Error: Input file not found: {input_file}")
        sys.exit(1)
    
    # Create pipeline and process
    pipeline = LinguisticPipeline()
    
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
