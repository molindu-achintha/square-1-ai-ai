"""
Rhetorical role enrichment module for the annotation layer.
Verifies and adds rhetorical roles to segments.
"""

import re
from typing import List, Optional, Set

from .config import AnnotationConfig, DEFAULT_ANNOTATION_CONFIG


def detect_role(text: str, patterns: List[str], role_name: str) -> Optional[str]:
    """Check if text contains patterns for a specific role."""
    text_lower = text.lower()
    for pattern in patterns:
        if re.search(pattern, text_lower):
            return role_name
    return None


def enrich_rhetorical_roles(
    text: str,
    existing_roles: List[str],
    config: Optional[AnnotationConfig] = None
) -> List[str]:
    """Verify and enrich rhetorical roles for a segment."""
    if config is None:
        config = DEFAULT_ANNOTATION_CONFIG
    
    roles: Set[str] = set(existing_roles)
    text_lower = text.lower()
    
    if detect_role(text_lower, config.definition_cues, "DEFINITION"):
        roles.add("DEFINITION")
    if detect_role(text_lower, config.theorem_cues, "THEOREM"):
        roles.add("THEOREM")
    if detect_role(text_lower, config.proof_cues, "PROOF"):
        roles.add("PROOF")
    if detect_role(text_lower, config.example_cues, "EXAMPLE"):
        roles.add("EXAMPLE")
    if detect_role(text_lower, config.exercise_cues, "EXERCISE"):
        roles.add("EXERCISE")
    if detect_role(text_lower, config.explanation_cues, "EXPLANATION"):
        roles.add("EXPLANATION")
    if detect_role(text_lower, config.summary_cues, "SUMMARY"):
        roles.add("SUMMARY")
    
    return sorted(list(roles))


def get_primary_role(roles: List[str]) -> Optional[str]:
    """Get the primary rhetorical role from a list."""
    priority = [
        "DEFINITION", "THEOREM", "PROOF", "EXAMPLE",
        "EXERCISE", "EXPLANATION", "SUMMARY"
    ]
    
    for role in priority:
        if role in roles:
            return role
    
    return roles[0] if roles else None
