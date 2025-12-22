"""
Rhetorical tagging module for the linguistic layer pipeline.
Implements rule-based classification of rhetorical roles in lecture content.
"""

import re
from typing import List, Optional, Set

from .config import LinguisticConfig, DEFAULT_LINGUISTIC_CONFIG


def detect_definition(text: str, config: Optional[LinguisticConfig] = None) -> bool:
    """
    Check if text contains definition indicators.
    
    Args:
        text: Input text to analyze
        config: Linguistic configuration
        
    Returns:
        True if definition pattern detected
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    text_lower = text.lower()
    
    for pattern in config.definition_cues:
        if re.search(pattern, text_lower):
            return True
    
    return False


def detect_theorem(text: str, config: Optional[LinguisticConfig] = None) -> bool:
    """
    Check if text contains theorem indicators.
    
    Args:
        text: Input text to analyze
        config: Linguistic configuration
        
    Returns:
        True if theorem pattern detected
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    text_lower = text.lower()
    
    for pattern in config.theorem_cues:
        if re.search(pattern, text_lower):
            return True
    
    return False


def detect_proof(text: str, config: Optional[LinguisticConfig] = None) -> bool:
    """
    Check if text contains proof indicators.
    
    Args:
        text: Input text to analyze
        config: Linguistic configuration
        
    Returns:
        True if proof pattern detected
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    text_lower = text.lower()
    
    for pattern in config.proof_cues:
        if re.search(pattern, text_lower):
            return True
    
    return False


def detect_example(text: str, config: Optional[LinguisticConfig] = None) -> bool:
    """
    Check if text contains example indicators.
    
    Args:
        text: Input text to analyze
        config: Linguistic configuration
        
    Returns:
        True if example pattern detected
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    text_lower = text.lower()
    
    for pattern in config.example_cues:
        if re.search(pattern, text_lower):
            return True
    
    return False


def detect_exercise(text: str, config: Optional[LinguisticConfig] = None) -> bool:
    """
    Check if text contains exercise indicators.
    
    Args:
        text: Input text to analyze
        config: Linguistic configuration
        
    Returns:
        True if exercise pattern detected
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    text_lower = text.lower()
    
    for pattern in config.exercise_cues:
        if re.search(pattern, text_lower):
            return True
    
    return False


def detect_summary(text: str, config: Optional[LinguisticConfig] = None) -> bool:
    """
    Check if text contains summary indicators.
    
    Args:
        text: Input text to analyze
        config: Linguistic configuration
        
    Returns:
        True if summary pattern detected
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    text_lower = text.lower()
    
    for pattern in config.summary_cues:
        if re.search(pattern, text_lower):
            return True
    
    return False


def detect_visual_reference(text: str, config: Optional[LinguisticConfig] = None) -> bool:
    """
    Check if text contains visual/board reference indicators.
    
    Args:
        text: Input text to analyze
        config: Linguistic configuration
        
    Returns:
        True if visual reference detected
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    text_lower = text.lower()
    
    for pattern in config.visual_patterns:
        if re.search(pattern, text_lower):
            return True
    
    return False


def get_rhetorical_roles(text: str, config: Optional[LinguisticConfig] = None) -> List[str]:
    """
    Get all applicable rhetorical roles for text.
    
    Args:
        text: Input text to analyze
        config: Linguistic configuration
        
    Returns:
        List of rhetorical role tags
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    roles = []
    
    if detect_definition(text, config):
        roles.append("DEFINITION")
    
    if detect_theorem(text, config):
        roles.append("THEOREM")
    
    if detect_proof(text, config):
        roles.append("PROOF")
    
    if detect_example(text, config):
        roles.append("EXAMPLE")
    
    if detect_exercise(text, config):
        roles.append("EXERCISE")
    
    if detect_summary(text, config):
        roles.append("SUMMARY")
    
    return roles


def tag_rhetorical_role(text: str, config: Optional[LinguisticConfig] = None) -> List[str]:
    """
    Main entry point for rhetorical role tagging.
    Analyzes text and returns all applicable rhetorical roles.
    
    Args:
        text: Input text to analyze
        config: Linguistic configuration
        
    Returns:
        List of rhetorical role tags
    """
    return get_rhetorical_roles(text, config)
