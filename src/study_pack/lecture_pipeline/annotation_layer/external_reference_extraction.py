"""
External reference extraction module for the annotation layer.
Extracts textbook, assignment, and resource references.
"""

import re
from typing import List, Optional, Set

from .config import AnnotationConfig, DEFAULT_ANNOTATION_CONFIG


def extract_textbook_refs(
    text: str,
    config: Optional[AnnotationConfig] = None
) -> List[str]:
    """
    Extract textbook references from text.
    
    Args:
        text: Text to analyze
        config: Annotation configuration
        
    Returns:
        List of textbook reference strings
    """
    if config is None:
        config = DEFAULT_ANNOTATION_CONFIG
    
    refs = []
    text_lower = text.lower()
    
    for pattern in config.textbook_patterns:
        matches = re.findall(pattern, text_lower)
        for match in matches:
            if match:
                refs.append(f"TEXTBOOK_REF: {match}")
    
    return refs


def extract_assignment_refs(
    text: str,
    config: Optional[AnnotationConfig] = None
) -> List[str]:
    """
    Extract assignment references from text.
    
    Args:
        text: Text to analyze
        config: Annotation configuration
        
    Returns:
        List of assignment reference strings
    """
    if config is None:
        config = DEFAULT_ANNOTATION_CONFIG
    
    refs = []
    text_lower = text.lower()
    
    for pattern in config.assignment_patterns:
        matches = re.findall(pattern, text_lower)
        for match in matches:
            if match:
                refs.append(f"ASSIGNMENT_REF: {match}")
            elif "homework" in text_lower or "assignment" in text_lower:
                refs.append("ASSIGNMENT_REF: mentioned")
    
    return refs


def extract_resource_refs(
    text: str,
    config: Optional[AnnotationConfig] = None
) -> List[str]:
    """
    Extract online resource references from text.
    
    Args:
        text: Text to analyze
        config: Annotation configuration
        
    Returns:
        List of resource reference strings
    """
    if config is None:
        config = DEFAULT_ANNOTATION_CONFIG
    
    refs = []
    text_lower = text.lower()
    
    for pattern in config.resource_patterns:
        if re.search(pattern, text_lower):
            refs.append("RESOURCE_REF: online material")
            break
    
    # Check for URLs
    url_pattern = r"https?://[^\s]+"
    urls = re.findall(url_pattern, text)
    for url in urls:
        refs.append(f"URL_REF: {url}")
    
    return refs


def enrich_external_references(
    text: str,
    existing_refs: List[str],
    config: Optional[AnnotationConfig] = None
) -> List[str]:
    """
    Enrich external references for a segment.
    
    Args:
        text: Segment text
        existing_refs: Existing external references
        config: Annotation configuration
        
    Returns:
        Enriched list of external references
    """
    if config is None:
        config = DEFAULT_ANNOTATION_CONFIG
    
    # Start with existing refs
    all_refs: Set[str] = set(existing_refs)
    
    # Extract new refs
    all_refs.update(extract_textbook_refs(text, config))
    all_refs.update(extract_assignment_refs(text, config))
    all_refs.update(extract_resource_refs(text, config))
    
    return sorted(list(all_refs))
