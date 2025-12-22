"""
External reference detection module for the linguistic layer pipeline.
Detects mentions of textbooks, assignments, and other external resources.
"""

import re
from typing import List, Optional, Tuple

from .config import LinguisticConfig, DEFAULT_LINGUISTIC_CONFIG


def detect_textbook_refs(text: str, config: Optional[LinguisticConfig] = None) -> List[str]:
    """
    Detect textbook reference mentions in text.
    
    Args:
        text: Input text to analyze
        config: Linguistic configuration
        
    Returns:
        List of textbook reference strings
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    references = []
    text_lower = text.lower()
    
    for pattern in config.textbook_patterns:
        matches = re.findall(pattern, text_lower)
        for match in matches:
            if isinstance(match, tuple):
                ref_text = " ".join(match)
            else:
                ref_text = match
            references.append(f"TEXTBOOK_REF: {ref_text.strip()}")
    
    return references


def detect_assignment_refs(text: str, config: Optional[LinguisticConfig] = None) -> List[str]:
    """
    Detect assignment and exercise mentions in text.
    
    Args:
        text: Input text to analyze
        config: Linguistic configuration
        
    Returns:
        List of assignment reference strings
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    references = []
    text_lower = text.lower()
    
    for pattern in config.assignment_patterns:
        matches = re.findall(pattern, text_lower)
        for match in matches:
            if isinstance(match, tuple):
                ref_text = " ".join(match)
            else:
                ref_text = match
            references.append(f"ASSIGNMENT_REF: {ref_text.strip()}")
    
    return references


def detect_url_mentions(text: str) -> List[str]:
    """
    Detect URL mentions in text.
    
    Args:
        text: Input text to analyze
        
    Returns:
        List of detected URLs
    """
    # Pattern for URLs
    url_pattern = r"https?://[^\s<>\"{}|\\^`\[\]]+"
    
    urls = re.findall(url_pattern, text)
    return [f"URL_REF: {url}" for url in urls]


def detect_slide_refs(text: str) -> List[str]:
    """
    Detect slide reference mentions in text.
    
    Args:
        text: Input text to analyze
        
    Returns:
        List of slide reference strings
    """
    patterns = [
        r"slide\s+(\d+)",
        r"on\s+this\s+slide",
        r"next\s+slide",
        r"previous\s+slide"
    ]
    
    references = []
    text_lower = text.lower()
    
    for pattern in patterns:
        matches = re.findall(pattern, text_lower)
        for match in matches:
            if match:
                references.append(f"SLIDE_REF: slide {match}")
            else:
                references.append("SLIDE_REF: current slide")
    
    return references


def detect_video_refs(text: str) -> List[str]:
    """
    Detect video reference mentions in text.
    
    Args:
        text: Input text to analyze
        
    Returns:
        List of video reference strings
    """
    patterns = [
        r"in\s+the\s+video",
        r"watch\s+(?:the\s+)?video",
        r"video\s+lecture",
        r"recorded\s+lecture"
    ]
    
    references = []
    text_lower = text.lower()
    
    for pattern in patterns:
        if re.search(pattern, text_lower):
            references.append("VIDEO_REF: video content")
            break
    
    return references


def get_all_external_references(text: str, config: Optional[LinguisticConfig] = None) -> List[str]:
    """
    Get all external references from text.
    
    Args:
        text: Input text to analyze
        config: Linguistic configuration
        
    Returns:
        List of all detected external references
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    references = []
    
    # Detect all types of references
    references.extend(detect_textbook_refs(text, config))
    references.extend(detect_assignment_refs(text, config))
    references.extend(detect_url_mentions(text))
    references.extend(detect_slide_refs(text))
    references.extend(detect_video_refs(text))
    
    # Remove duplicates while preserving order
    seen = set()
    unique_refs = []
    for ref in references:
        if ref not in seen:
            seen.add(ref)
            unique_refs.append(ref)
    
    return unique_refs
