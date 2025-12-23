"""
Spelling and terminology correction module for the QC layer.
Fixes domain-specific misspellings with audit logging.
Uses spaCy for NER-based term detection.
"""

import re
from typing import Tuple, List, Optional

import spacy
from spellchecker import SpellChecker

from .config import QCConfig, DEFAULT_QC_CONFIG


# Load spaCy model and spell checker
nlp = spacy.load("en_core_web_sm")
spell = SpellChecker()


def correct_spelling(text: str, config: Optional[QCConfig] = None) -> Tuple[str, List[str]]:
    """Correct spelling errors using domain dictionaries and spell checker."""
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    corrections = []
    result = text
    
    # Apply domain-specific corrections first
    for wrong, right in config.common_corrections.items():
        pattern = re.compile(re.escape(wrong), re.IGNORECASE)
        matches = pattern.findall(result)
        
        if matches:
            for match in set(matches):
                if match[0].isupper():
                    replacement = right.capitalize()
                else:
                    replacement = right
                result = result.replace(match, replacement)
                corrections.append(f"Corrected spelling: {match} -> {replacement}")
    
    return result, corrections


def normalize_math_text(text: str, config: Optional[QCConfig] = None) -> Tuple[str, List[str]]:
    """Normalize spoken math to symbols."""
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    normalizations = []
    result = text
    
    for pattern, replacement in config.spoken_math_patterns.items():
        matches = re.findall(pattern, result, re.IGNORECASE)
        if matches:
            original = matches[0] if matches else pattern.replace(r"\b", "")
            result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
            normalizations.append(f"Normalized math: {original} -> {replacement}")
    
    return result, normalizations


def extract_entities(text: str) -> List[str]:
    """Extract named entities using spaCy."""
    doc = nlp(text)
    entities = [ent.text for ent in doc.ents]
    return entities


def correct_domain_concepts(concepts: List[str], config: Optional[QCConfig] = None) -> Tuple[List[str], List[str]]:
    """Correct spelling in domain concepts list."""
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    corrections = []
    corrected = []
    
    for concept in concepts:
        lower_concept = concept.lower()
        if lower_concept in config.common_corrections:
            corrected_concept = config.common_corrections[lower_concept]
            corrected.append(corrected_concept)
            corrections.append(f"Corrected concept: {concept} -> {corrected_concept}")
        else:
            corrected.append(concept)
    
    return corrected, corrections


def apply_spelling_corrections(
    text: str,
    concepts: List[str],
    config: Optional[QCConfig] = None
) -> Tuple[str, List[str], List[str]]:
    """Apply all spelling and terminology corrections."""
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    audit_log = []
    
    # Spelling corrections
    text, spelling_fixes = correct_spelling(text, config)
    audit_log.extend(spelling_fixes)
    
    # Math normalization
    text, math_fixes = normalize_math_text(text, config)
    audit_log.extend(math_fixes)
    
    # Concept corrections
    concepts, concept_fixes = correct_domain_concepts(concepts, config)
    audit_log.extend(concept_fixes)
    
    return text, concepts, audit_log
