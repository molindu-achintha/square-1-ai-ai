"""
Tagging module for the transcript pipeline.
Implements rule-based classification for content type and visual references.
"""

import re
from typing import List, Optional, Set
from .models import Chunk
from .config import PipelineConfig, DEFAULT_CONFIG


def detect_keywords(text: str, keywords: Set[str]) -> bool:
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
        # Check for whole word match
        pattern = r"\b" + re.escape(keyword) + r"\b"
        if re.search(pattern, text_lower):
            return True
    
    return False


def detect_visual_reference(text: str, config: Optional[PipelineConfig] = None) -> bool:
    """
    Check if text contains visual reference patterns.
    
    Args:
        text: Text to check
        config: Pipeline configuration with visual patterns
        
    Returns:
        True if visual reference is detected
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    text_lower = text.lower()
    
    for pattern in config.visual_patterns:
        if re.search(pattern, text_lower):
            return True
    
    return False


def classify_content_type(text: str, config: Optional[PipelineConfig] = None) -> List[str]:
    """
    Classify the content type of text using keyword matching.
    
    Args:
        text: Text to classify
        config: Pipeline configuration with keyword patterns
        
    Returns:
        List of content type tags
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    tags = []
    
    # Check for administrative content
    if detect_keywords(text, config.admin_keywords):
        tags.append("ADMIN")
    
    # Check for technical issues
    if detect_keywords(text, config.tech_keywords):
        tags.append("TECH")
    
    # Check for instructional content
    if detect_keywords(text, config.instructional_keywords):
        tags.append("INSTRUCTIONAL")
    
    # If no specific tags found, check for general content indicators
    if not tags:
        # Default to instructional if it looks like teaching content
        instructional_indicators = [
            r"let's\s+look",
            r"we\s+can\s+see",
            r"this\s+means",
            r"in\s+other\s+words",
            r"for\s+instance",
            r"remember\s+that"
        ]
        
        text_lower = text.lower()
        for pattern in instructional_indicators:
            if re.search(pattern, text_lower):
                tags.append("INSTRUCTIONAL")
                break
    
    # Mark as non-instructional if only admin or tech
    if tags and "INSTRUCTIONAL" not in tags:
        tags.append("NON_INSTRUCTIONAL")
    
    return tags


def tag_chunk(chunk: Chunk, config: Optional[PipelineConfig] = None) -> Chunk:
    """
    Apply all tagging rules to a chunk.
    Modifies the chunk in place and returns it.
    
    Args:
        chunk: Chunk to tag
        config: Pipeline configuration
        
    Returns:
        Tagged chunk
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    # Classify content type
    content_tags = classify_content_type(chunk.text, config)
    chunk.tags = content_tags
    
    # Check for visual references
    chunk.visual_ref = detect_visual_reference(chunk.text, config)
    
    # Add visual dependent tag if applicable
    if chunk.visual_ref:
        if "VISUAL_DEPENDENT" not in chunk.tags:
            chunk.tags.append("VISUAL_DEPENDENT")
    
    return chunk


def tag_chunks(chunks: List[Chunk], config: Optional[PipelineConfig] = None) -> List[Chunk]:
    """
    Apply tagging to all chunks.
    
    Args:
        chunks: List of chunks to tag
        config: Pipeline configuration
        
    Returns:
        List of tagged chunks
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    tagged_count = {"ADMIN": 0, "TECH": 0, "INSTRUCTIONAL": 0, "VISUAL_DEPENDENT": 0}
    
    for chunk in chunks:
        tag_chunk(chunk, config)
        
        # Count tags for reporting
        for tag in chunk.tags:
            if tag in tagged_count:
                tagged_count[tag] += 1
    
    print(f"Tagged {len(chunks)} chunks: {tagged_count}")
    return chunks
