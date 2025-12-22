"""
Visual annotation module for the annotation layer.
Detects visual and board references in segments.
"""

import re
from typing import Optional, List

from .config import AnnotationConfig, DEFAULT_ANNOTATION_CONFIG


def detect_visual_reference(
    text: str,
    config: Optional[AnnotationConfig] = None
) -> bool:
    """
    Detect if text contains visual or board references.
    
    Args:
        text: Text to analyze
        config: Annotation configuration
        
    Returns:
        True if visual reference detected
    """
    if config is None:
        config = DEFAULT_ANNOTATION_CONFIG
    
    text_lower = text.lower()
    
    for pattern in config.visual_patterns:
        if re.search(pattern, text_lower):
            return True
    
    return False


def get_visual_reference_types(
    text: str,
    config: Optional[AnnotationConfig] = None
) -> List[str]:
    """
    Get specific types of visual references found.
    
    Args:
        text: Text to analyze
        config: Annotation configuration
        
    Returns:
        List of visual reference types
    """
    if config is None:
        config = DEFAULT_ANNOTATION_CONFIG
    
    text_lower = text.lower()
    ref_types = []
    
    # Check for specific visual elements
    if re.search(r"graph|plot|chart", text_lower):
        ref_types.append("GRAPH")
    
    if re.search(r"figure|diagram|image", text_lower):
        ref_types.append("FIGURE")
    
    if re.search(r"table", text_lower):
        ref_types.append("TABLE")
    
    if re.search(r"board|whiteboard|blackboard", text_lower):
        ref_types.append("BOARD")
    
    if re.search(r"slide|screen|presentation", text_lower):
        ref_types.append("SLIDE")
    
    if re.search(r"draw|sketch", text_lower):
        ref_types.append("DRAWING")
    
    return ref_types


def enrich_visual_reference(
    text: str,
    existing_visual_ref: bool,
    config: Optional[AnnotationConfig] = None
) -> bool:
    """
    Enrich visual reference annotation for a segment.
    
    Args:
        text: Segment text
        existing_visual_ref: Existing visual_ref value
        config: Annotation configuration
        
    Returns:
        Updated visual_ref value
    """
    if existing_visual_ref:
        return True
    
    return detect_visual_reference(text, config)
