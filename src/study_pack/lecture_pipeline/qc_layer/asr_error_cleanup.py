"""
ASR error cleanup module for the QC layer.
Fixes repeated words, truncations, and common transcription artifacts.
"""

import re
from typing import Tuple, List, Optional

from .config import QCConfig, DEFAULT_QC_CONFIG


def fix_repeated_words(
    text: str,
    config: Optional[QCConfig] = None
) -> Tuple[str, List[str]]:
    """
    Remove repeated consecutive words.
    
    Args:
        text: Text to clean
        config: QC configuration
        
    Returns:
        Tuple of (cleaned text, list of fixes)
    """
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    fixes = []
    
    # Pattern: word repeated 2+ times
    pattern = r'\b(\w+)(\s+\1){1,}\b'
    
    def replace_repeated(match):
        word = match.group(1)
        full_match = match.group(0)
        count = len(re.findall(r'\b' + re.escape(word) + r'\b', full_match))
        if count >= config.repeated_word_threshold:
            fixes.append(f"Removed repeated word: '{word}' (appeared {count} times)")
            return word
        return full_match
    
    result = re.sub(pattern, replace_repeated, text, flags=re.IGNORECASE)
    
    return result, fixes


def fix_truncated_phrases(text: str) -> Tuple[str, List[str]]:
    """
    Attempt to fix obviously truncated phrases.
    
    Args:
        text: Text to clean
        
    Returns:
        Tuple of (cleaned text, list of fixes)
    """
    fixes = []
    result = text
    
    # Pattern: sentence starting with lowercase after period
    pattern = r'\.\s+([a-z])'
    matches = re.findall(pattern, result)
    if matches:
        result = re.sub(pattern, lambda m: '. ' + m.group(1).upper(), result)
        fixes.append("Fixed sentence capitalization after periods")
    
    # Pattern: orphan words at start (no capital, short)
    if result and result[0].islower() and len(result.split()[0]) < 4:
        # Don't auto-fix, just flag
        pass
    
    return result, fixes


def fix_filler_words(text: str) -> Tuple[str, List[str]]:
    """
    Remove common filler words and hesitations.
    
    Args:
        text: Text to clean
        
    Returns:
        Tuple of (cleaned text, list of fixes)
    """
    fixes = []
    result = text
    
    # Common filler patterns
    fillers = [
        r'\b(um|uh|er|ah)\b',
        r'\b(you know)\b',
        r'\b(like)\s+,',  # "like," as filler
    ]
    
    for filler in fillers:
        matches = re.findall(filler, result, re.IGNORECASE)
        if matches:
            result = re.sub(filler + r'\s*', '', result, flags=re.IGNORECASE)
            fixes.append(f"Removed filler: {matches[0]}")
    
    # Clean up extra spaces
    result = re.sub(r'\s+', ' ', result).strip()
    
    return result, fixes


def fix_homophone_errors(text: str) -> Tuple[str, List[str]]:
    """
    Fix common homophone errors in math context.
    
    Args:
        text: Text to check
        
    Returns:
        Tuple of (fixed text, list of fixes)
    """
    fixes = []
    result = text
    
    # Homophones in math context
    homophone_fixes = [
        # "to x" -> "2x" in math context
        (r'\bto\s+x\b', '2x', 'Fixed homophone: to x → 2x'),
        # "for x" -> "4x" in some contexts (but be careful)
        # Only fix if surrounded by math
        (r'equals\s+to\b', 'equals 2', 'Fixed homophone: to → 2'),
    ]
    
    for pattern, replacement, message in homophone_fixes:
        if re.search(pattern, result, re.IGNORECASE):
            result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
            fixes.append(message)
    
    return result, fixes


def apply_asr_cleanup(
    text: str,
    config: Optional[QCConfig] = None
) -> Tuple[str, List[str]]:
    """
    Apply all ASR cleanup operations.
    
    Args:
        text: Text to clean
        config: QC configuration
        
    Returns:
        Tuple of (cleaned text, audit log entries)
    """
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    audit_log = []
    
    # Fix repeated words
    text, fixes = fix_repeated_words(text, config)
    audit_log.extend(fixes)
    
    # Fix truncated phrases
    text, fixes = fix_truncated_phrases(text)
    audit_log.extend(fixes)
    
    # Fix filler words (optional, can be aggressive)
    # text, fixes = fix_filler_words(text)
    # audit_log.extend(fixes)
    
    # Clean up whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text, audit_log
