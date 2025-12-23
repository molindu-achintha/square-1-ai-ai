"""
Main pipeline orchestrator for the linguistic layer.
Coordinates all processing stages and produces enriched output.
"""

import json
import sys
from pathlib import Path
from typing import Optional, Union, List, Dict, Any

from langchain_text_splitters import RecursiveCharacterTextSplitter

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
    """Main pipeline class for linguistic layer processing."""
    
    def __init__(self, config: Optional[LinguisticConfig] = None):
        """Initialize the pipeline with configuration."""
        self.config = config or DEFAULT_LINGUISTIC_CONFIG
        self._last_output = None
    
    def process_chunk(self, chunk: InputChunk) -> EnrichedChunk:
        """Process a single chunk through all linguistic stages."""
        # Extract sentence texts from input
        if chunk.sentences:
            if isinstance(chunk.sentences[0], dict):
                sentence_texts = [s.get("text", "") for s in chunk.sentences]
            else:
                sentence_texts = chunk.sentences
        else:
            sentence_texts = [chunk.text]
        
        # Stage 1: Linguistic processing
        enriched_sentences = process_sentences(sentence_texts, self.config)
        
        # Aggregate tokens
        all_tokens, all_lemmas, all_pos_tags = aggregate_chunk_tokens(enriched_sentences)
        
        # Stage 2: Domain detection
        subject_tags = detect_domain(chunk.text, all_tokens, self.config)
        primary_domain = subject_tags[0] if subject_tags else "GENERAL"
        
        # Stage 3: Subject normalization
        normalized_text = normalize_text_by_domain(chunk.text, primary_domain, self.config)
        
        if normalized_text != chunk.text:
            for sentence in enriched_sentences:
                sentence.normalized_text = normalize_text_by_domain(
                    sentence.text, primary_domain, self.config
                )
        
        # Stage 4: Rhetorical role tagging
        rhetorical_roles = tag_rhetorical_role(chunk.text, self.config)
        
        # Stage 5: Visual reference detection
        visual_ref = detect_visual_reference(chunk.text, self.config) or chunk.visual_ref
        
        # Stage 6: External reference detection
        external_refs = get_all_external_references(chunk.text, self.config)
        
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
        """Process multiple chunks through the pipeline."""
        enriched = []
        for i, chunk in enumerate(chunks):
            print(f"Processing chunk {i + 1}/{len(chunks)}")
            enriched.append(self.process_chunk(chunk))
        return enriched
    
    def process_file(self, file_path: Union[str, Path]) -> PipelineOutput:
        """Process a JSON file containing chunks."""
        path = Path(file_path)
        print(f"Processing file: {path.name}")
        
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        if isinstance(data, list):
            chunk_data = data
        elif isinstance(data, dict):
            if "chunks" in data:
                chunk_data = data["chunks"]
            else:
                chunk_data = [data]
        else:
            raise ValueError("Invalid input format")
        
        input_chunks = [InputChunk.from_dict(c) for c in chunk_data]
        print(f"Loaded {len(input_chunks)} chunks")
        
        enriched_chunks = self.process_chunks(input_chunks)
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
        """Process JSON data directly without file input."""
        if isinstance(data, list):
            chunk_data = data
        elif isinstance(data, dict):
            if "chunks" in data:
                chunk_data = data["chunks"]
            else:
                chunk_data = [data]
        else:
            raise ValueError("Invalid input format")
        
        input_chunks = [InputChunk.from_dict(c) for c in chunk_data]
        enriched_chunks = self.process_chunks(input_chunks)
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
        """Convert output to JSON string."""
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
        """Save output to a JSON file."""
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
    """CLI entry point for the linguistic layer pipeline."""
    if len(sys.argv) < 2:
        print("Usage: python -m src.study_pack.lecture_pipeline.linguistic_layer.run_pipeline <input_file> [output_file]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    input_path = Path(input_file)
    if not input_path.exists():
        print(f"Error: Input file not found: {input_file}")
        sys.exit(1)
    
    pipeline = LinguisticPipeline()
    output = pipeline.process_file(input_path)
    
    if output_file:
        pipeline.save_output(output_file, output)
    else:
        print("")
        print("Output JSON:")
        print(pipeline.to_json(output))


if __name__ == "__main__":
    main()
