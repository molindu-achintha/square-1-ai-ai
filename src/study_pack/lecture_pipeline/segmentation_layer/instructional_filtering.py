"""
Instructional filtering module for the segmentation layer.
Classifies chunks as INSTRUCTIONAL, ADMIN, SMALL_TALK, TECHNICAL_ISSUE, or Q_AND_A.
"""

import re
from typing import List, Optional, Tuple

from .models import EnrichedChunk, ClassifiedChunk, FilteredChunk
from .config import SegmentationConfig, DEFAULT_SEGMENTATION_CONFIG


def detect_keywords(text: str, keywords: set) -> bool:
    """Check if text contains any of the specified keywords."""
    text_lower = text.lower()
    for keyword in keywords:
        if keyword in text_lower:
            return True
    return False


def detect_patterns(text: str, patterns: List[str]) -> bool:
    """Check if text matches any of the specified patterns."""
    text_lower = text.lower()
    for pattern in patterns:
        if re.search(pattern, text_lower):
            return True
    return False


def classify_chunk(
    chunk: EnrichedChunk,
    config: Optional[SegmentationConfig] = None
) -> Tuple[str, bool]:
    """Classify a chunk as instructional or non-instructional."""
    if config is None:
        config = DEFAULT_SEGMENTATION_CONFIG
    
    text = chunk.text
    text_lower = text.lower()
    
    # Check for technical issues
    if detect_keywords(text_lower, config.technical_issue_keywords):
        issue_indicators = ["not working", "can you hear", "is the", "problem"]
        if any(ind in text_lower for ind in issue_indicators):
            return "TECHNICAL_ISSUE", False
    
    # Check for small talk
    if detect_keywords(text_lower, config.small_talk_keywords):
        if len(chunk.tokens) < 20 and any(
            kw in text_lower for kw in ["hello", "welcome", "goodbye", "see you"]
        ):
            return "SMALL_TALK", False
    
    # Check for admin content
    if detect_keywords(text_lower, config.admin_keywords):
        has_instructional = any(
            role in chunk.rhetorical_role 
            for role in ["DEFINITION", "THEOREM", "PROOF", "EXAMPLE"]
        )
        if not has_instructional:
            admin_count = sum(1 for kw in config.admin_keywords if kw in text_lower)
            if admin_count >= 2 or len(chunk.tokens) < 30:
                return "ADMIN", False
    
    # Check for Q&A patterns
    if chunk.speaker == "student":
        if detect_patterns(text, config.qa_patterns):
            if len(chunk.tokens) < 25 and not chunk.rhetorical_role:
                return "Q_AND_A", False
    
    if "any questions" in text_lower or "does that make sense" in text_lower:
        if len(chunk.tokens) < 15:
            return "Q_AND_A", False
    
    return "INSTRUCTIONAL", True


def filter_chunks(
    chunks: List[EnrichedChunk],
    config: Optional[SegmentationConfig] = None
) -> Tuple[List[ClassifiedChunk], List[FilteredChunk]]:
    """Classify and filter chunks into instructional and non-instructional."""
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
            if config.log_filtered_chunks:
                filtered.append(FilteredChunk(
                    chunk_id=chunk.chunk_id,
                    text=chunk.text,
                    instructional_tag=tag,
                    speaker=chunk.speaker
                ))
    
    print(f"Filtered {len(chunks)} chunks: {len(instructional)} instructional, {len(filtered)} non-instructional")
    return instructional, filtered
