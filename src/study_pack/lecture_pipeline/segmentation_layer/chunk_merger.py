"""
Chunk merger module for the segmentation layer.
Merges short chunks and aggregates metadata into segments.
"""

from typing import List, Optional, Set

from .models import ClassifiedChunk, Segment
from .config import SegmentationConfig, DEFAULT_SEGMENTATION_CONFIG


def should_start_new_segment(
    chunk: ClassifiedChunk,
    current_segment_sentence_count: int,
    config: Optional[SegmentationConfig] = None
) -> bool:
    """Determine if a new segment should start at this chunk."""
    if config is None:
        config = DEFAULT_SEGMENTATION_CONFIG
    
    if chunk.boundary_tag in ["NEW_LECTURE", "NEW_TOPIC"]:
        return True
    
    if current_segment_sentence_count >= config.max_sentences_per_segment:
        return True
    
    if chunk.boundary_tag == "SUBSECTION":
        if current_segment_sentence_count >= config.min_sentences_for_segment:
            return True
    
    return False


def aggregate_metadata(chunks: List[ClassifiedChunk]) -> dict:
    """Aggregate metadata from multiple chunks into segment metadata."""
    subject_tags: Set[str] = set()
    rhetorical_roles: Set[str] = set()
    external_refs: Set[str] = set()
    visual_ref = False
    confidences = []
    boundary_tags: Set[str] = set()
    
    for chunk in chunks:
        for tag in chunk.chunk.subject_tags:
            subject_tags.add(tag)
        for role in chunk.chunk.rhetorical_role:
            rhetorical_roles.add(role)
        for ref in chunk.chunk.external_references:
            external_refs.add(ref)
        if chunk.chunk.visual_ref:
            visual_ref = True
        if chunk.chunk.confidence is not None:
            confidences.append(chunk.chunk.confidence)
        if chunk.boundary_tag:
            boundary_tags.add(chunk.boundary_tag)
    
    avg_confidence = None
    if confidences:
        avg_confidence = sum(confidences) / len(confidences)
    
    return {
        "subject_tags": list(subject_tags),
        "rhetorical_roles": list(rhetorical_roles),
        "external_references": list(external_refs),
        "visual_ref": visual_ref,
        "confidence": avg_confidence,
        "boundary_tags": list(boundary_tags)
    }


def merge_chunks_to_segments(
    chunks: List[ClassifiedChunk],
    config: Optional[SegmentationConfig] = None
) -> List[Segment]:
    """Merge classified chunks into segments."""
    if config is None:
        config = DEFAULT_SEGMENTATION_CONFIG
    
    if not chunks:
        return []
    
    segments = []
    current_chunks: List[ClassifiedChunk] = []
    current_sentence_count = 0
    segment_id = 0
    
    for chunk in chunks:
        chunk_sentences = chunk.chunk.get_sentence_count()
        
        if current_chunks and should_start_new_segment(chunk, current_sentence_count, config):
            segment = create_segment(current_chunks, segment_id)
            segments.append(segment)
            segment_id += 1
            current_chunks = []
            current_sentence_count = 0
        
        current_chunks.append(chunk)
        current_sentence_count += chunk_sentences
    
    if current_chunks:
        if (len(segments) > 0 and 
            current_sentence_count < config.min_sentences_for_segment and
            config.merge_short_chunks):
            
            last_segment = segments[-1]
            merged_chunks = [c for c in chunks if c.chunk.chunk_id in last_segment.chunks]
            merged_chunks.extend(current_chunks)
            segments[-1] = create_segment(merged_chunks, last_segment.segment_id)
        else:
            segment = create_segment(current_chunks, segment_id)
            segments.append(segment)
    
    print(f"Merged {len(chunks)} chunks into {len(segments)} segments")
    return segments


def create_segment(chunks: List[ClassifiedChunk], segment_id: int) -> Segment:
    """Create a segment from a list of chunks."""
    if not chunks:
        return Segment(segment_id=segment_id, speaker="unknown", text="")
    
    texts = [chunk.chunk.text for chunk in chunks]
    combined_text = " ".join(texts)
    chunk_ids = [chunk.chunk.chunk_id for chunk in chunks]
    
    speakers = [chunk.chunk.speaker for chunk in chunks]
    primary_speaker = max(set(speakers), key=speakers.count) if speakers else "unknown"
    
    metadata = aggregate_metadata(chunks)
    total_sentences = sum(chunk.chunk.get_sentence_count() for chunk in chunks)
    
    return Segment(
        segment_id=segment_id,
        speaker=primary_speaker,
        text=combined_text,
        chunks=chunk_ids,
        subject_tags=metadata["subject_tags"],
        rhetorical_roles=metadata["rhetorical_roles"],
        visual_ref=metadata["visual_ref"],
        external_references=metadata["external_references"],
        confidence=metadata["confidence"],
        boundary_tags=metadata["boundary_tags"],
        instructional=True,
        sentence_count=total_sentences
    )
