"""
Topic segmentation module for the segmentation layer.
Detects topic boundaries and labels chunks with boundary tags.
"""

import re
from typing import List, Optional

from .models import ClassifiedChunk
from .config import SegmentationConfig, DEFAULT_SEGMENTATION_CONFIG


def detect_new_lecture(text: str, config: Optional[SegmentationConfig] = None) -> bool:
    """
    Check if text indicates the start of a new lecture.
    
    Args:
        text: Text to analyze
        config: Segmentation configuration
        
    Returns:
        True if new lecture boundary detected
    """
    if config is None:
        config = DEFAULT_SEGMENTATION_CONFIG
    
    text_lower = text.lower()
    
    for pattern in config.new_lecture_cues:
        if re.search(pattern, text_lower):
            return True
    
    return False


def detect_new_topic(text: str, config: Optional[SegmentationConfig] = None) -> bool:
    """
    Check if text indicates the start of a new topic.
    
    Args:
        text: Text to analyze
        config: Segmentation configuration
        
    Returns:
        True if new topic boundary detected
    """
    if config is None:
        config = DEFAULT_SEGMENTATION_CONFIG
    
    text_lower = text.lower()
    
    for pattern in config.new_topic_cues:
        if re.search(pattern, text_lower):
            return True
    
    return False


def detect_summary(text: str, config: Optional[SegmentationConfig] = None) -> bool:
    """
    Check if text indicates a summary section.
    
    Args:
        text: Text to analyze
        config: Segmentation configuration
        
    Returns:
        True if summary boundary detected
    """
    if config is None:
        config = DEFAULT_SEGMENTATION_CONFIG
    
    text_lower = text.lower()
    
    for pattern in config.summary_cues:
        if re.search(pattern, text_lower):
            return True
    
    return False


def detect_subsection(text: str, config: Optional[SegmentationConfig] = None) -> bool:
    """
    Check if text indicates a subsection transition.
    
    Args:
        text: Text to analyze
        config: Segmentation configuration
        
    Returns:
        True if subsection boundary detected
    """
    if config is None:
        config = DEFAULT_SEGMENTATION_CONFIG
    
    text_lower = text.lower()
    
    # Check if text starts with subsection cue
    for pattern in config.subsection_cues:
        if re.match(pattern, text_lower):
            return True
    
    return False


def detect_subject_change(
    current_chunk: ClassifiedChunk,
    previous_chunk: Optional[ClassifiedChunk]
) -> bool:
    """
    Check if there is a subject tag change between chunks.
    
    Args:
        current_chunk: Current chunk
        previous_chunk: Previous chunk (None if first)
        
    Returns:
        True if subject change detected
    """
    if previous_chunk is None:
        return False
    
    current_subjects = set(current_chunk.chunk.subject_tags)
    previous_subjects = set(previous_chunk.chunk.subject_tags)
    
    # Check if there's a significant change
    if not current_subjects or not previous_subjects:
        return False
    
    # If primary subjects are different
    if current_subjects and previous_subjects:
        current_primary = list(current_chunk.chunk.subject_tags)[0] if current_chunk.chunk.subject_tags else None
        previous_primary = list(previous_chunk.chunk.subject_tags)[0] if previous_chunk.chunk.subject_tags else None
        
        if current_primary and previous_primary and current_primary != previous_primary:
            return True
    
    return False


def detect_boundary(
    chunk: ClassifiedChunk,
    previous_chunk: Optional[ClassifiedChunk],
    config: Optional[SegmentationConfig] = None
) -> Optional[str]:
    """
    Detect what type of boundary this chunk represents.
    
    Args:
        chunk: Current chunk to analyze
        previous_chunk: Previous chunk for context
        config: Segmentation configuration
        
    Returns:
        Boundary tag or None if no boundary
    """
    if config is None:
        config = DEFAULT_SEGMENTATION_CONFIG
    
    text = chunk.chunk.text
    
    # Check for new lecture (highest priority)
    if detect_new_lecture(text, config):
        return "NEW_LECTURE"
    
    # Check for summary (often indicates topic end)
    if detect_summary(text, config):
        return "SUMMARY"
    
    # Check for new topic
    if detect_new_topic(text, config):
        return "NEW_TOPIC"
    
    # Check for subject change
    if detect_subject_change(chunk, previous_chunk):
        return "NEW_TOPIC"
    
    # Check for subsection
    if detect_subsection(text, config):
        return "SUBSECTION"
    
    return None


def annotate_boundaries(
    chunks: List[ClassifiedChunk],
    config: Optional[SegmentationConfig] = None
) -> List[ClassifiedChunk]:
    """
    Annotate chunks with boundary tags.
    
    Args:
        chunks: List of classified chunks
        config: Segmentation configuration
        
    Returns:
        List of chunks with boundary tags assigned
    """
    if config is None:
        config = DEFAULT_SEGMENTATION_CONFIG
    
    if not chunks:
        return chunks
    
    # First chunk is always a new topic if it's the start
    chunks[0].boundary_tag = "NEW_LECTURE"
    
    for i in range(1, len(chunks)):
        previous = chunks[i - 1]
        current = chunks[i]
        
        boundary = detect_boundary(current, previous, config)
        current.boundary_tag = boundary
    
    # Count boundaries for logging
    boundary_counts = {}
    for chunk in chunks:
        if chunk.boundary_tag:
            boundary_counts[chunk.boundary_tag] = boundary_counts.get(chunk.boundary_tag, 0) + 1
    
    print(f"Detected boundaries: {boundary_counts}")
    return chunks
