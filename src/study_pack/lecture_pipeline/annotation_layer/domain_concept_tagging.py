"""
Domain concept tagging module for the annotation layer.
Extracts domain-specific concepts and technical terms.
"""

import re
from typing import List, Optional, Set

from .config import AnnotationConfig, DEFAULT_ANNOTATION_CONFIG


def extract_concepts_from_dict(
    text: str,
    concept_dict: Set[str]
) -> List[str]:
    """
    Extract concepts matching a dictionary.
    
    Args:
        text: Text to analyze
        concept_dict: Set of concept terms
        
    Returns:
        List of matched concepts
    """
    words = set(re.findall(r"\b\w+\b", text.lower()))
    return sorted(list(words.intersection(concept_dict)))


def extract_domain_concepts(
    text: str,
    subject_tags: List[str],
    config: Optional[AnnotationConfig] = None
) -> List[str]:
    """
    Extract domain-specific concepts based on subject tags.
    
    Args:
        text: Text to analyze
        subject_tags: Subject tags from previous layers
        config: Annotation configuration
        
    Returns:
        List of domain concepts
    """
    if config is None:
        config = DEFAULT_ANNOTATION_CONFIG
    
    concepts: Set[str] = set()
    text_lower = text.lower()
    
    # Map subject tags to concept dictionaries
    subject_to_concepts = {
        "MATH": config.math_concepts,
        "PHYSICS": config.physics_concepts,
        "CHEMISTRY": config.chemistry_concepts,
        "BIOLOGY": config.biology_concepts,
        "LITERATURE": config.literature_concepts
    }
    
    # Extract concepts based on subject tags
    for tag in subject_tags:
        if tag in subject_to_concepts:
            found = extract_concepts_from_dict(text_lower, subject_to_concepts[tag])
            concepts.update(found)
    
    # If no subject tags, check all dictionaries
    if not subject_tags:
        for concept_dict in subject_to_concepts.values():
            found = extract_concepts_from_dict(text_lower, concept_dict)
            concepts.update(found)
    
    return sorted(list(concepts))


def extract_technical_terms(text: str) -> List[str]:
    """
    Extract likely technical terms based on patterns.
    
    Args:
        text: Text to analyze
        
    Returns:
        List of potential technical terms
    """
    terms = []
    
    # Pattern for quoted terms (likely definitions)
    quoted = re.findall(r"\"([^\"]+)\"", text)
    terms.extend(quoted)
    
    # Pattern for terms being defined
    defined = re.findall(r"([a-zA-Z\s]+)\s+is\s+defined\s+as", text.lower())
    terms.extend([t.strip() for t in defined])
    
    # Pattern for terms following "called" or "known as"
    called = re.findall(r"called\s+([a-zA-Z\s]+?)(?:\.|,|$)", text.lower())
    terms.extend([t.strip() for t in called])
    
    return list(set(terms))


def tag_domain_concepts(
    text: str,
    subject_tags: List[str],
    config: Optional[AnnotationConfig] = None
) -> List[str]:
    """
    Main function to tag all domain concepts.
    
    Args:
        text: Segment text
        subject_tags: Subject tags from previous layers
        config: Annotation configuration
        
    Returns:
        List of domain concepts and technical terms
    """
    if config is None:
        config = DEFAULT_ANNOTATION_CONFIG
    
    concepts: Set[str] = set()
    
    # Extract dictionary-based concepts
    concepts.update(extract_domain_concepts(text, subject_tags, config))
    
    # Extract technical terms from patterns
    concepts.update(extract_technical_terms(text))
    
    return sorted(list(concepts))
