"""
Chunking module for the transcript pipeline.
Groups content into chunks based on sentence count and speaker continuity.
"""

from typing import List, Optional
from .models import ProcessedSegment, Sentence, Chunk
from .config import PipelineConfig, DEFAULT_CONFIG


def chunk_by_sentences(
    sentences: List[Sentence],
    speaker: str,
    start_chunk_id: int = 0,
    config: Optional[PipelineConfig] = None
) -> List[Chunk]:
    """
    Group sentences into chunks of 3-5 sentences each.
    
    Args:
        sentences: List of sentences to chunk
        speaker: Speaker label for all chunks
        start_chunk_id: Starting ID for chunk numbering
        config: Pipeline configuration
        
    Returns:
        List of Chunk objects
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    min_size = config.min_sentences_per_chunk
    max_size = config.max_sentences_per_chunk
    
    chunks = []
    current_sentences = []
    chunk_id = start_chunk_id
    
    for sentence in sentences:
        current_sentences.append(sentence)
        
        # Check if we should create a chunk
        if len(current_sentences) >= max_size:
            # Create chunk
            chunk_text = " ".join(s.text for s in current_sentences)
            chunk = Chunk(
                chunk_id=chunk_id,
                speaker=speaker,
                text=chunk_text,
                sentences=current_sentences.copy()
            )
            chunks.append(chunk)
            
            current_sentences = []
            chunk_id += 1
    
    # Handle remaining sentences
    if current_sentences:
        # If we have at least min_size, create a separate chunk
        # Otherwise, merge with the last chunk if possible
        if len(current_sentences) >= min_size or not chunks:
            chunk_text = " ".join(s.text for s in current_sentences)
            chunk = Chunk(
                chunk_id=chunk_id,
                speaker=speaker,
                text=chunk_text,
                sentences=current_sentences.copy()
            )
            chunks.append(chunk)
        else:
            # Merge with the last chunk
            last_chunk = chunks[-1]
            last_chunk.sentences.extend(current_sentences)
            last_chunk.text = " ".join(s.text for s in last_chunk.sentences)
    
    return chunks


def chunk_segments_by_speaker(
    segments: List[ProcessedSegment],
    segment_sentences: List[List[Sentence]],
    config: Optional[PipelineConfig] = None
) -> List[Chunk]:
    """
    Create chunks respecting speaker boundaries.
    Each speaker change creates a chunk boundary.
    
    Args:
        segments: List of processed segments with speaker info
        segment_sentences: Sentences for each segment
        config: Pipeline configuration
        
    Returns:
        List of Chunk objects
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    if not config.respect_speaker_boundaries:
        # Just flatten all sentences and chunk them
        all_sentences = []
        speaker = "unknown"
        if segments:
            speaker = segments[0].speaker
        for sent_list in segment_sentences:
            all_sentences.extend(sent_list)
        return chunk_by_sentences(all_sentences, speaker, config=config)
    
    chunks = []
    chunk_id = 0
    current_speaker = None
    current_sentences = []
    
    for segment, sentences in zip(segments, segment_sentences):
        if current_speaker is None:
            current_speaker = segment.speaker
        
        # Check for speaker change
        if segment.speaker != current_speaker:
            # Create chunks from accumulated sentences
            if current_sentences:
                segment_chunks = chunk_by_sentences(
                    current_sentences,
                    current_speaker,
                    start_chunk_id=chunk_id,
                    config=config
                )
                chunks.extend(segment_chunks)
                chunk_id += len(segment_chunks)
            
            # Reset for new speaker
            current_speaker = segment.speaker
            current_sentences = []
        
        # Add sentences from this segment
        current_sentences.extend(sentences)
    
    # Handle remaining sentences
    if current_sentences:
        segment_chunks = chunk_by_sentences(
            current_sentences,
            current_speaker,
            start_chunk_id=chunk_id,
            config=config
        )
        chunks.extend(segment_chunks)
    
    return chunks


def create_chunks(
    segments: List[ProcessedSegment],
    segment_sentences: List[List[Sentence]],
    config: Optional[PipelineConfig] = None
) -> List[Chunk]:
    """
    Main entry point for chunking.
    Creates chunks from processed segments and their sentences.
    
    Args:
        segments: List of processed segments
        segment_sentences: Sentences for each segment
        config: Pipeline configuration
        
    Returns:
        List of Chunk objects
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    chunks = chunk_segments_by_speaker(segments, segment_sentences, config)
    
    print(f"Created {len(chunks)} chunks from {len(segments)} segments")
    return chunks
