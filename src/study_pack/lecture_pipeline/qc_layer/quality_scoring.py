"""
Quality scoring module for the QC layer.
Computes confidence recalibration and overall quality scores.
"""

from typing import List, Optional, Tuple

from .config import QCConfig, DEFAULT_QC_CONFIG


def recalibrate_confidence(
    original_confidence: Optional[float],
    corrections_count: int,
    flags_count: int,
    config: Optional[QCConfig] = None
) -> float:
    """
    Recalibrate confidence based on corrections and flags.
    
    Args:
        original_confidence: Original ASR confidence
        corrections_count: Number of corrections made
        flags_count: Number of QC flags raised
        config: QC configuration
        
    Returns:
        Recalibrated confidence score
    """
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    # Start with original or default
    confidence = original_confidence if original_confidence else 0.8
    
    # Boost for minor corrections (indicates improvement)
    if corrections_count > 0 and corrections_count <= 3:
        confidence += config.boost_on_correction
    elif corrections_count > 3:
        # Heavy corrections reduce confidence
        confidence -= (corrections_count - 3) * 0.02
    
    # Penalty for flags
    confidence -= flags_count * config.penalty_on_flag
    
    # Clamp to valid range
    return max(0.0, min(1.0, confidence))


def compute_quality_score(
    confidence: float,
    spelling_corrections: int,
    flags_count: int,
    has_consistent_annotations: bool,
    config: Optional[QCConfig] = None
) -> float:
    """
    Compute overall quality score.
    
    Args:
        confidence: Recalibrated confidence
        spelling_corrections: Number of spelling corrections
        flags_count: Number of QC flags
        has_consistent_annotations: Whether annotations are consistent
        config: QC configuration
        
    Returns:
        Quality score between 0 and 1
    """
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    # Spelling component (fewer corrections = higher score)
    spelling_score = max(0.0, 1.0 - (spelling_corrections * 0.1))
    
    # Consistency component
    consistency_score = 1.0 if has_consistent_annotations else 0.5
    if flags_count > 0:
        consistency_score -= flags_count * 0.1
    consistency_score = max(0.0, consistency_score)
    
    # Combine with weights
    quality_score = (
        config.spelling_weight * spelling_score +
        config.consistency_weight * consistency_score +
        config.confidence_weight * confidence
    )
    
    return max(0.0, min(1.0, quality_score))


def determine_manual_review(
    confidence: float,
    quality_score: float,
    flags: List[str],
    config: Optional[QCConfig] = None
) -> Tuple[bool, List[str]]:
    """
    Determine if segment requires manual review.
    
    Args:
        confidence: Recalibrated confidence
        quality_score: Overall quality score
        flags: List of QC flags
        config: QC configuration
        
    Returns:
        Tuple of (requires_review, reasons)
    """
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    reasons = []
    
    # Check confidence threshold
    if confidence < config.low_confidence_threshold:
        reasons.append(f"Low confidence: {confidence:.2f}")
    
    # Check for critical flags
    critical_flags = [f for f in flags if "ERROR" in f or "MISMATCH" in f]
    if len(critical_flags) >= 2:
        reasons.append(f"Multiple critical flags: {len(critical_flags)}")
    
    # Check quality score
    if quality_score < 0.6:
        reasons.append(f"Low quality score: {quality_score:.2f}")
    
    return len(reasons) > 0, reasons


def apply_quality_scoring(
    original_confidence: Optional[float],
    corrections_count: int,
    flags: List[str],
    has_consistent_annotations: bool,
    config: Optional[QCConfig] = None
) -> Tuple[float, float, bool, List[str]]:
    """
    Apply all quality scoring operations.
    
    Args:
        original_confidence: Original confidence
        corrections_count: Number of corrections
        flags: QC flags
        has_consistent_annotations: Annotation consistency
        config: QC configuration
        
    Returns:
        Tuple of (confidence, quality_score, requires_review, audit_log)
    """
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    audit_log = []
    
    # Recalibrate confidence
    confidence = recalibrate_confidence(
        original_confidence, corrections_count, len(flags), config
    )
    
    if original_confidence and confidence != original_confidence:
        audit_log.append(
            f"Confidence recalibrated: {original_confidence:.2f} → {confidence:.2f}"
        )
    
    # Compute quality score
    quality_score = compute_quality_score(
        confidence, corrections_count, len(flags),
        has_consistent_annotations, config
    )
    audit_log.append(f"Quality score computed: {quality_score:.2f}")
    
    # Determine manual review
    requires_review, reasons = determine_manual_review(
        confidence, quality_score, flags, config
    )
    
    if requires_review:
        audit_log.append(f"Flagged for manual review: {'; '.join(reasons)}")
    
    return confidence, quality_score, requires_review, audit_log
