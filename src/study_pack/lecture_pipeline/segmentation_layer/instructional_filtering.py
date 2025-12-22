"""
Instructional filtering module for the segmentation layer.
Classifies chunks as INSTRUCTIONAL, ADMIN, SMALL_TALK, TECHNICAL_ISSUE, or Q_AND_A.
"""

import re
from typing import List, Optional, Tuple

from .models import EnrichedChunk, ClassifiedChunk, FilteredChunk
from .config import SegmentationConfig, DEFAULT_SEGMENTATION_CONFIG


def detect_keywords(text: str, keywords: set) -> bool:
    """
    Check if text contains any of the specified keywords.
    
    Args:
        text: Text to search
        keywords: Set of keywords to look for
        
    Returns:
        True if any keyword is found
    """
    text_lower = text.lower()
    
    for keyword in keywords:
        if keyword in text_lower:
            return True
    
    return False


def detect_patterns(text: str, patterns: List[str]) -> bool:
    """
    Check if text matches any of the specified patterns.
    
    Args:
        text: Text to search
        patterns: List of regex patterns
        
    Returns:
        True if any pattern matches
    """
    text_lower = text.lower()
    
    for pattern in patterns:
        if re.search(pattern, text_lower):
            return True
    
    return False


def classify_chunk(
    chunk: EnrichedChunk,
    config: Optional[SegmentationConfig] = None
) -> Tuple[str, bool]:
    """
    Classify a chunk as instructional or non-instructional.
    
    Args:
        chunk: Enriched chunk to classify
        config: Segmentation configuration
        
    Returns:
        Tuple of (classification_tag, is_instructional)
    """
    if config is None:
        config = DEFAULT_SEGMENTATION_CONFIG
    
    text = chunk.text
    text_lower = text.lower()
    
    # Check for technical issues first (highest priority for non-instructional)
    if detect_keywords(text_lower, config.technical_issue_keywords):
        # Only classify as technical if it seems to be about issues
        issue_indicators = ["not working", "can you hear", "is the", "problem"]
        if any(ind in text_lower for ind in issue_indicators):
            return "TECHNICAL_ISSUE", False
    
    # Check for small talk (usually at beginning or end)
    if detect_keywords(text_lower, config.small_talk_keywords):
        # Check if primarily small talk (short and contains greetings)
        if len(chunk.tokens) < 20 and any(
            kw in text_lower for kw in ["hello", "welcome", "goodbye", "see you"]
        ):
            return "SMALL_TALK", False
    
    # Check for admin content
    if detect_keywords(text_lower, config.admin_keywords):
        # Check if there is instructional content mixed in
        has_instructional = any(
            role in chunk.rhetorical_role 
            for role in ["DEFINITION", "THEOREM", "PROOF", "EXAMPLE"]
        )
        
        # If primarily admin and no instructional content
        if not has_instructional:
            # Check if it's mostly about deadlines/exams
            admin_count = sum(1 for kw in config.admin_keywords if kw in text_lower)
            if admin_count >= 2 or len(chunk.tokens) < 30:
                return "ADMIN", False
    
    # Check for Q&A patterns
    if chunk.speaker == "student":
        # Student speech is often Q&A
        if detect_patterns(text, config.qa_patterns):
            # Short student questions without instructional content
            if len(chunk.tokens) < 25 and not chunk.rhetorical_role:
                return "Q_AND_A", False
    
    # Check for pure question chunks from teacher
    if "any questions" in text_lower or "does that make sense" in text_lower:
        if len(chunk.tokens) < 15:
            return "Q_AND_A", False
    
    # Default: instructional
    return "INSTRUCTIONAL", True


def filter_chunks(
    chunks: List[EnrichedChunk],
    config: Optional[SegmentationConfig] = None
) -> Tuple[List[ClassifiedChunk], List[FilteredChunk]]:
    """
    Classify and filter chunks into instructional and non-instructional.
    
    Args:
        chunks: List of enriched chunks to classify
        config: Segmentation configuration
        
    Returns:
        Tuple of (instructional chunks, filtered non-instructional chunks)
    """
    if config is None:
        config = DEFAULT_SEGMENTATION_CONFIG
    
    instructional = []
    filtered = []
    
    for chunk in chunks:
        tag, is_instr = classify_chunk(chunk, config)
        
        classified = ClassifiedChunk(
            chunk=chunk,
            instructional_tag=tag,
            is_instructional=is_instr
        )
        
        if is_instr:
            instructional.append(classified)
        else:
            # Log for audit
            if config.log_filtered_chunks:
                filtered.append(FilteredChunk(
                    chunk_id=chunk.chunk_id,
                    text=chunk.text,
                    instructional_tag=tag,
                    speaker=chunk.speaker
                ))
    
    print(f"Filtered {len(chunks)} chunks: {len(instructional)} instructional, {len(filtered)} non-instructional")
    return instructional, filtered
