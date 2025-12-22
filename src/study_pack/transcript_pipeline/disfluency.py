"""
Disfluency cleanup module for the transcript pipeline.
Handles removal of filler words and speech disfluencies.
"""

import re
from typing import List, Optional, Set
from .config import PipelineConfig, DEFAULT_CONFIG


def is_protected_context(text: str, match_start: int, match_end: int, word: str) -> bool:
    """
    Check if a filler word match is in a protected context.
    This prevents removing words that are part of meaningful phrases.
    
    Args:
        text: Full text being processed
        match_start: Start position of the match
        match_end: End position of the match
        word: The matched filler word
        
    Returns:
        True if the word should be protected
    """
    # Get surrounding context
    context_before = text[max(0, match_start - 20):match_start].lower()
    context_after = text[match_end:min(len(text), match_end + 20)].lower()
    
    # "like" in mathematical or comparative context
    if word == "like":
        # Patterns where "like" is meaningful
        if any(pattern in context_before for pattern in ["looks ", "sounds ", "seems ", "feels "]):
            return True
        if any(pattern in context_before for pattern in ["is ", "are ", "was ", "were "]):
            return True
        if "alike" in context_before + context_after:
            return True
    
    # "right" in directional or correctness context
    if word == "right":
        if any(pattern in context_before for pattern in ["the ", "turn ", "go ", "on the "]):
            return True
        if any(pattern in context_after for pattern in [" side", " angle", " answer", " way"]):
            return True
    
    # "well" in quality context
    if word == "well":
        if any(pattern in context_before for pattern in ["very ", "doing ", "works ", "performed "]):
            return True
        if any(pattern in context_after for pattern in [" done", " known", " designed"]):
            return True
    
    # "mean" in mathematical context
    if word == "mean":
        if any(pattern in context_before for pattern in ["the ", "a ", "calculate ", "find "]):
            return True
        if any(pattern in context_after for pattern in [" value", " of"]):
            return True
    
    return False


def remove_fillers(text: str, config: Optional[PipelineConfig] = None) -> str:
    """
    Remove filler words from text while preserving domain terms.
    
    Args:
        text: Input text to clean
        config: Pipeline configuration with filler list
        
    Returns:
        Text with filler words removed
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    # Sort filler words by length (longest first) to match multi-word fillers first
    fillers = sorted(config.filler_words, key=len, reverse=True)
    
    for filler in fillers:
        # Create pattern that matches the filler as a whole word
        if " " in filler:
            # Multi-word filler
            pattern = r"\b" + re.escape(filler) + r"\b"
        else:
            # Single word filler
            pattern = r"\b" + re.escape(filler) + r"\b"
        
        # Find all matches and check if they should be protected
        matches = list(re.finditer(pattern, text, re.IGNORECASE))
        
        # Process matches in reverse order to maintain positions
        for match in reversed(matches):
            if not is_protected_context(text, match.start(), match.end(), filler):
                # Remove the filler and any extra space
                before = text[:match.start()]
                after = text[match.end():]
                
                # Handle spacing
                if before.endswith(" ") and after.startswith(" "):
                    text = before + after[1:]
                else:
                    text = before + after
    
    return text


def remove_repetitions(text: str) -> str:
    """
    Remove word repetitions common in speech.
    For example: "the the" becomes "the"
    
    Args:
        text: Input text to clean
        
    Returns:
        Text with repetitions removed
    """
    # Pattern for repeated words
    text = re.sub(r"\b(\w+)\s+\1\b", r"\1", text, flags=re.IGNORECASE)
    
    # Pattern for repeated short phrases
    text = re.sub(r"\b(\w+\s+\w+)\s+\1\b", r"\1", text, flags=re.IGNORECASE)
    
    return text


def remove_false_starts(text: str) -> str:
    """
    Remove common false starts in speech.
    For example: "I was go- I was going" pattern
    
    Args:
        text: Input text to clean
        
    Returns:
        Text with false starts removed
    """
    # Pattern for cut-off words (ending with hyphen)
    text = re.sub(r"\b\w+-\s+", "", text)
    
    return text


def clean_disfluencies(text: str, config: Optional[PipelineConfig] = None) -> str:
    """
    Main entry point for disfluency cleanup.
    Applies all disfluency removal steps.
    
    Args:
        text: Input text to clean
        config: Pipeline configuration
        
    Returns:
        Cleaned text
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    # Remove filler words
    text = remove_fillers(text, config)
    
    # Remove repetitions
    text = remove_repetitions(text)
    
    # Remove false starts
    text = remove_false_starts(text)
    
    # Normalize whitespace after removals
    text = re.sub(r"\s+", " ", text)
    text = text.strip()
    
    return text
