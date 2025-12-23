"""
Main pipeline orchestrator for the transcript preprocessing pipeline.
Coordinates all processing stages from ingestion to final output.
"""

import json
import sys
from pathlib import Path
from typing import Optional, Union, List

from .config import PipelineConfig, DEFAULT_CONFIG
from .models import Segment, ProcessedSegment, Sentence, Chunk, TranscriptOutput
from .ingestion import ingest, detect_format
from .preprocessing import preprocess
from .speaker import segment_by_speaker
from .sentence import restore_sentences
from .disfluency import clean_disfluencies
from .linguistic import process as linguistic_process
from .chunking import create_chunks
from .tagging import tag_chunks


class TranscriptPipeline:
    """Main pipeline class for processing lecture transcripts."""
    
    def __init__(self, config: Optional[PipelineConfig] = None):
        """Initialize the pipeline with configuration."""
        self.config = config or DEFAULT_CONFIG
        self._last_output = None
    
    def process_file(self, file_path: Union[str, Path]) -> TranscriptOutput:
        """Process a transcript file through the complete pipeline."""
        path = Path(file_path)
        print(f"Processing transcript: {path.name}")
        
        source_format = detect_format(path)
        
        # Stage 1: Ingestion
        print("Stage 1: Ingesting transcript")
        segments = ingest(path)
        
        # Stage 2: Preprocessing
        print("Stage 2: Preprocessing and cleaning")
        processed_segments = preprocess(segments, self.config)
        
        # Stage 3: Speaker segmentation
        print("Stage 3: Speaker segmentation")
        processed_segments = segment_by_speaker(processed_segments, self.config)
        
        # Stage 4: Sentence restoration and disfluency cleanup
        print("Stage 4: Sentence restoration and disfluency cleanup")
        segment_sentences = []
        for segment in processed_segments:
            cleaned_text = clean_disfluencies(segment.text, self.config)
            restored_text = restore_sentences(cleaned_text)
            segment.text = restored_text
            sentences = linguistic_process(restored_text, self.config)
            segment_sentences.append(sentences)
        
        # Stage 5: Chunking
        print("Stage 5: Chunking content")
        chunks = create_chunks(processed_segments, segment_sentences, self.config)
        
        # Stage 6: Tagging
        print("Stage 6: Applying rule-based tags")
        chunks = tag_chunks(chunks, self.config)
        
        total_sentences = sum(len(chunk.sentences) for chunk in chunks)
        
        output = TranscriptOutput(
            chunks=chunks,
            source_file=str(path.name),
            source_format=source_format,
            total_segments=len(segments),
            total_sentences=total_sentences,
            processing_metadata={
                "lemmatization_enabled": self.config.enable_lemmatization,
                "timestamps_preserved": self.config.preserve_timestamps,
                "chunk_size_range": f"{self.config.min_sentences_per_chunk}-{self.config.max_sentences_per_chunk}"
            }
        )
        
        self._last_output = output
        print(f"Pipeline complete: {len(chunks)} chunks, {total_sentences} sentences")
        return output
    
    def process_text(self, text: str, speaker: str = "unknown") -> TranscriptOutput:
        """Process raw text directly without file input."""
        print("Processing raw text input")
        
        segments = [Segment(text=text, speaker=speaker)]
        
        print("Stage 1: Preprocessing and cleaning")
        processed_segments = preprocess(segments, self.config)
        
        print("Stage 2: Speaker segmentation")
        processed_segments = segment_by_speaker(processed_segments, self.config)
        
        print("Stage 3: Sentence restoration and disfluency cleanup")
        segment_sentences = []
        for segment in processed_segments:
            cleaned_text = clean_disfluencies(segment.text, self.config)
            restored_text = restore_sentences(cleaned_text)
            segment.text = restored_text
            sentences = linguistic_process(restored_text, self.config)
            segment_sentences.append(sentences)
        
        print("Stage 4: Chunking content")
        chunks = create_chunks(processed_segments, segment_sentences, self.config)
        
        print("Stage 5: Applying rule-based tags")
        chunks = tag_chunks(chunks, self.config)
        
        total_sentences = sum(len(chunk.sentences) for chunk in chunks)
        
        output = TranscriptOutput(
            chunks=chunks,
            source_file="raw_text",
            source_format="text",
            total_segments=1,
            total_sentences=total_sentences,
            processing_metadata={
                "lemmatization_enabled": self.config.enable_lemmatization,
                "timestamps_preserved": self.config.preserve_timestamps,
                "chunk_size_range": f"{self.config.min_sentences_per_chunk}-{self.config.max_sentences_per_chunk}"
            }
        )
        
        self._last_output = output
        print(f"Pipeline complete: {len(chunks)} chunks, {total_sentences} sentences")
        return output
    
    def to_json(self, output: Optional[TranscriptOutput] = None) -> str:
        """Convert output to JSON string."""
        if output is None:
            output = self._last_output
        
        if output is None:
            raise ValueError("No output available. Run process_file or process_text first.")
        
        return output.to_json()
    
    def save_output(
        self,
        output_path: Union[str, Path],
        output: Optional[TranscriptOutput] = None
    ) -> Path:
        """Save output to a JSON file."""
        if output is None:
            output = self._last_output
        
        if output is None:
            raise ValueError("No output available. Run process_file or process_text first.")
        
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, "w", encoding="utf-8") as f:
            f.write(output.to_json())
        
        print(f"Output saved to: {path}")
        return path


def main():
    """CLI entry point for the transcript pipeline."""
    if len(sys.argv) < 2:
        print("Usage: python -m src.study_pack.lecture_pipeline.preprocessing.pipeline <input_file> [output_file]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    input_path = Path(input_file)
    if not input_path.exists():
        print(f"Error: Input file not found: {input_file}")
        sys.exit(1)
    
    pipeline = TranscriptPipeline()
    output = pipeline.process_file(input_path)
    
    if output_file:
        pipeline.save_output(output_file, output)
    else:
        print("")
        print("Output JSON:")
        print(pipeline.to_json(output))


if __name__ == "__main__":
    main()
