"""
Domain concept tagging module for the annotation layer.
Extracts domain-specific concepts and technical terms using spaCy NER.
"""

import re
from typing import List, Optional, Set

import spacy

from .config import AnnotationConfig, DEFAULT_ANNOTATION_CONFIG


# Load spaCy model
nlp = spacy.load("en_core_web_sm")


def extract_concepts_from_dict(text: str, concept_dict: Set[str]) -> List[str]:
    """Extract concepts matching a dictionary."""
    words = set(re.findall(r"\b\w+\b", text.lower()))
    return sorted(list(words.intersection(concept_dict)))


def extract_named_entities(text: str) -> List[str]:
    """Extract named entities using spaCy."""
    doc = nlp(text)
    entities = [ent.text for ent in doc.ents]
    return entities


def extract_noun_phrases(text: str) -> List[str]:
    """Extract noun phrases using spaCy."""
    doc = nlp(text)
    noun_phrases = [chunk.text for chunk in doc.noun_chunks]
    return noun_phrases


def extract_domain_concepts(
    text: str,
    subject_tags: List[str],
    config: Optional[AnnotationConfig] = None
) -> List[str]:
    """Extract domain-specific concepts based on subject tags."""
    if config is None:
        config = DEFAULT_ANNOTATION_CONFIG
    
    concepts: Set[str] = set()
    text_lower = text.lower()
    
    subject_to_concepts = {
        "MATH": config.math_concepts,
        "PHYSICS": config.physics_concepts,
        "CHEMISTRY": config.chemistry_concepts,
        "BIOLOGY": config.biology_concepts,
        "LITERATURE": config.literature_concepts
    }
    
    for tag in subject_tags:
        if tag in subject_to_concepts:
            found = extract_concepts_from_dict(text_lower, subject_to_concepts[tag])
            concepts.update(found)
    
    if not subject_tags:
        for concept_dict in subject_to_concepts.values():
            found = extract_concepts_from_dict(text_lower, concept_dict)
            concepts.update(found)
    
    return sorted(list(concepts))


def extract_technical_terms(text: str) -> List[str]:
    """Extract technical terms using patterns and NER."""
    terms = []
    
    # Pattern for quoted terms
    quoted = re.findall(r"\"([^\"]+)\"", text)
    terms.extend(quoted)
    
    # Pattern for terms being defined
    defined = re.findall(r"([a-zA-Z\s]+)\s+is\s+defined\s+as", text.lower())
    terms.extend([t.strip() for t in defined])
    
    # Pattern for terms following called
    called = re.findall(r"called\s+([a-zA-Z\s]+?)(?:\.|,|$)", text.lower())
    terms.extend([t.strip() for t in called])
    
    # Add named entities
    entities = extract_named_entities(text)
    terms.extend(entities)
    
    return list(set(terms))


def tag_domain_concepts(
    text: str,
    subject_tags: List[str],
    config: Optional[AnnotationConfig] = None
) -> List[str]:
    """Main function to tag all domain concepts."""
    if config is None:
        config = DEFAULT_ANNOTATION_CONFIG
    
    concepts: Set[str] = set()
    
    # Dictionary-based concepts
    concepts.update(extract_domain_concepts(text, subject_tags, config))
    
    # Technical terms from patterns and NER
    concepts.update(extract_technical_terms(text))
    
    print(f"Tagged {len(concepts)} domain concepts")
    return sorted(list(concepts))
