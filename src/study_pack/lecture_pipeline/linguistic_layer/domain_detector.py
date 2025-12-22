"""
Domain detector module for the linguistic layer pipeline.
Classifies content by subject based on vocabulary analysis.
"""

import re
from typing import List, Optional, Set, Dict
from collections import Counter

from .config import LinguisticConfig, DEFAULT_LINGUISTIC_CONFIG


def count_domain_keywords(tokens: List[str], keywords: Set[str]) -> int:
    """
    Count how many tokens match domain keywords.
    
    Args:
        tokens: List of word tokens
        keywords: Set of domain keywords
        
    Returns:
        Count of matching keywords
    """
    tokens_lower = {t.lower() for t in tokens}
    return len(tokens_lower.intersection(keywords))


def detect_domain(
    text: str,
    tokens: Optional[List[str]] = None,
    config: Optional[LinguisticConfig] = None
) -> List[str]:
    """
    Detect the primary subject domain(s) of text.
    
    Args:
        text: Input text to analyze
        tokens: Optional pre-computed tokens
        config: Linguistic configuration
        
    Returns:
        List of detected domain tags
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    # Get tokens if not provided
    if tokens is None:
        tokens = re.findall(r"\b\w+\b", text.lower())
    
    # Count keywords for each domain
    domain_scores: Dict[str, int] = {
        "MATH": count_domain_keywords(tokens, config.math_keywords),
        "PHYSICS": count_domain_keywords(tokens, config.physics_keywords),
        "CHEMISTRY": count_domain_keywords(tokens, config.chemistry_keywords),
        "BIOLOGY": count_domain_keywords(tokens, config.biology_keywords),
        "LITERATURE": count_domain_keywords(tokens, config.literature_keywords),
        "HISTORY": count_domain_keywords(tokens, config.history_keywords)
    }
    
    # Get domains with score > 0
    detected = [domain for domain, score in domain_scores.items() if score > 0]
    
    # Sort by score (highest first)
    detected.sort(key=lambda d: domain_scores[d], reverse=True)
    
    # If no specific domain detected, return GENERAL
    if not detected:
        return ["GENERAL"]
    
    return detected


def get_primary_domain(
    text: str,
    tokens: Optional[List[str]] = None,
    config: Optional[LinguisticConfig] = None
) -> str:
    """
    Get the primary subject domain of text.
    
    Args:
        text: Input text to analyze
        tokens: Optional pre-computed tokens
        config: Linguistic configuration
        
    Returns:
        Primary domain tag
    """
    domains = detect_domain(text, tokens, config)
    return domains[0] if domains else "GENERAL"


def is_stem_content(domains: List[str]) -> bool:
    """
    Check if detected domains indicate STEM content.
    
    Args:
        domains: List of detected domain tags
        
    Returns:
        True if content is STEM-related
    """
    stem_domains = {"MATH", "PHYSICS", "CHEMISTRY", "BIOLOGY"}
    return bool(set(domains).intersection(stem_domains))


def is_humanities_content(domains: List[str]) -> bool:
    """
    Check if detected domains indicate humanities content.
    
    Args:
        domains: List of detected domain tags
        
    Returns:
        True if content is humanities-related
    """
    humanities_domains = {"LITERATURE", "HISTORY"}
    return bool(set(domains).intersection(humanities_domains))


def get_domain_analysis(
    text: str,
    tokens: Optional[List[str]] = None,
    config: Optional[LinguisticConfig] = None
) -> Dict[str, any]:
    """
    Get detailed domain analysis for text.
    
    Args:
        text: Input text to analyze
        tokens: Optional pre-computed tokens
        config: Linguistic configuration
        
    Returns:
        Dictionary with domain analysis results
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    if tokens is None:
        tokens = re.findall(r"\b\w+\b", text.lower())
    
    domains = detect_domain(text, tokens, config)
    
    return {
        "domains": domains,
        "primary_domain": domains[0] if domains else "GENERAL",
        "is_stem": is_stem_content(domains),
        "is_humanities": is_humanities_content(domains)
    }
