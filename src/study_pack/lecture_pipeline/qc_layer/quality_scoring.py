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
    """Recalibrate confidence based on corrections and flags."""
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    confidence = original_confidence if original_confidence else 0.8
    
    if corrections_count > 0 and corrections_count <= 3:
        confidence += config.boost_on_correction
    elif corrections_count > 3:
        confidence -= (corrections_count - 3) * 0.02
    
    confidence -= flags_count * config.penalty_on_flag
    return max(0.0, min(1.0, confidence))


def compute_quality_score(
    confidence: float,
    spelling_corrections: int,
    flags_count: int,
    has_consistent_annotations: bool,
    config: Optional[QCConfig] = None
) -> float:
    """Compute overall quality score."""
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    spelling_score = max(0.0, 1.0 - (spelling_corrections * 0.1))
    
    consistency_score = 1.0 if has_consistent_annotations else 0.5
    if flags_count > 0:
        consistency_score -= flags_count * 0.1
    consistency_score = max(0.0, consistency_score)
    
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
    """Determine if segment requires manual review."""
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    reasons = []
    
    if confidence < config.low_confidence_threshold:
        reasons.append(f"Low confidence: {confidence:.2f}")
    
    critical_flags = [f for f in flags if "ERROR" in f or "MISMATCH" in f]
    if len(critical_flags) >= 2:
        reasons.append(f"Multiple critical flags: {len(critical_flags)}")
    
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
    """Apply all quality scoring operations."""
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    audit_log = []
    
    confidence = recalibrate_confidence(
        original_confidence, corrections_count, len(flags), config
    )
    
    if original_confidence and confidence != original_confidence:
        audit_log.append(f"Confidence recalibrated: {original_confidence:.2f} -> {confidence:.2f}")
    
    quality_score = compute_quality_score(
        confidence, corrections_count, len(flags),
        has_consistent_annotations, config
    )
    audit_log.append(f"Quality score computed: {quality_score:.2f}")
    
    requires_review, reasons = determine_manual_review(
        confidence, quality_score, flags, config
    )
    
    if requires_review:
        audit_log.append(f"Flagged for manual review: {'; '.join(reasons)}")
    
    return confidence, quality_score, requires_review, audit_log
