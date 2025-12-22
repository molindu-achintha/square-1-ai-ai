"""
Annotation consistency validation module for the QC layer.
Validates alignment between text content and annotations.
"""

import re
from typing import List, Tuple, Optional

from .config import QCConfig, DEFAULT_QC_CONFIG


def validate_rhetorical_roles(
    text: str,
    roles: List[str],
    config: Optional[QCConfig] = None
) -> Tuple[List[str], List[str]]:
    """
    Validate that rhetorical roles match text content.
    
    Args:
        text: Segment text
        roles: Assigned rhetorical roles
        config: QC configuration
        
    Returns:
        Tuple of (qc_flags, audit_log entries)
    """
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    flags = []
    audit_log = []
    text_lower = text.lower()
    
    # Check DEFINITION role
    if "DEFINITION" in roles:
        has_definition_cue = any(
            cue in text_lower for cue in config.definition_cues
        )
        if not has_definition_cue:
            flags.append("ANNOTATION_MISMATCH: DEFINITION role without definitional language")
    
    # Check EXAMPLE role
    if "EXAMPLE" in roles:
        has_example_cue = any(
            cue in text_lower for cue in config.example_cues
        )
        if not has_example_cue:
            flags.append("ANNOTATION_MISMATCH: EXAMPLE role without example indicators")
    
    # Check SUMMARY role
    if "SUMMARY" in roles:
        summary_cues = ["summarize", "summary", "recap", "conclusion", "learned"]
        has_summary_cue = any(cue in text_lower for cue in summary_cues)
        if not has_summary_cue:
            flags.append("ANNOTATION_MISMATCH: SUMMARY role without summary language")
    
    if not flags and roles:
        audit_log.append(f"Rhetorical role validation: {', '.join(roles)} verified")
    
    return flags, audit_log


def validate_visual_reference(
    text: str,
    visual_ref: bool
) -> Tuple[List[str], List[str]]:
    """
    Validate visual reference annotation.
    
    Args:
        text: Segment text
        visual_ref: Visual reference flag
        
    Returns:
        Tuple of (qc_flags, audit_log entries)
    """
    flags = []
    audit_log = []
    text_lower = text.lower()
    
    visual_cues = [
        "see", "look", "board", "slide", "graph", "figure",
        "diagram", "chart", "screen", "shown"
    ]
    
    has_visual_language = any(cue in text_lower for cue in visual_cues)
    
    if visual_ref and not has_visual_language:
        flags.append("ANNOTATION_MISMATCH: visual_ref=true without visual language")
    elif not visual_ref and has_visual_language:
        # Suggest setting visual_ref
        audit_log.append("Note: visual language detected but visual_ref=false")
    
    return flags, audit_log


def validate_domain_concepts(
    text: str,
    concepts: List[str]
) -> Tuple[List[str], List[str]]:
    """
    Validate that domain concepts appear in or relate to text.
    
    Args:
        text: Segment text
        concepts: Extracted domain concepts
        
    Returns:
        Tuple of (qc_flags, audit_log entries)
    """
    flags = []
    audit_log = []
    text_lower = text.lower()
    
    missing_concepts = []
    for concept in concepts:
        # Check if concept appears in text (allowing for inflections)
        concept_lower = concept.lower()
        # Simple substring check
        if concept_lower not in text_lower:
            # Check for root word
            root = concept_lower.rstrip('s').rstrip('e').rstrip('ing')
            if root not in text_lower and len(root) > 3:
                missing_concepts.append(concept)
    
    if missing_concepts:
        flags.append(f"CONCEPT_NOT_IN_TEXT: {', '.join(missing_concepts[:3])}")
    else:
        audit_log.append(f"Domain concepts validated: {len(concepts)} concepts found")
    
    return flags, audit_log


def validate_annotations(
    text: str,
    rhetorical_roles: List[str],
    visual_ref: bool,
    domain_concepts: List[str],
    config: Optional[QCConfig] = None
) -> Tuple[List[str], List[str]]:
    """
    Perform all annotation consistency checks.
    
    Args:
        text: Segment text
        rhetorical_roles: Rhetorical roles
        visual_ref: Visual reference flag
        domain_concepts: Domain concepts
        config: QC configuration
        
    Returns:
        Tuple of (all_flags, audit_log)
    """
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    all_flags = []
    audit_log = []
    
    # Validate rhetorical roles
    flags, log = validate_rhetorical_roles(text, rhetorical_roles, config)
    all_flags.extend(flags)
    audit_log.extend(log)
    
    # Validate visual reference
    flags, log = validate_visual_reference(text, visual_ref)
    all_flags.extend(flags)
    audit_log.extend(log)
    
    # Validate domain concepts
    flags, log = validate_domain_concepts(text, domain_concepts)
    all_flags.extend(flags)
    audit_log.extend(log)
    
    return all_flags, audit_log
