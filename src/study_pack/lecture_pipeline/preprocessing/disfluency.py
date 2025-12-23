"""
Disfluency cleanup module for the transcript pipeline.
Handles removal of filler words and speech disfluencies.
"""

import re
from typing import List, Optional, Set
from .config import PipelineConfig, DEFAULT_CONFIG


def is_protected_context(text: str, match_start: int, match_end: int, word: str) -> bool:
    """Check if a filler word match is in a protected context."""
    context_before = text[max(0, match_start - 20):match_start].lower()
    context_after = text[match_end:min(len(text), match_end + 20)].lower()
    
    if word == "like":
        if any(pattern in context_before for pattern in ["looks ", "sounds ", "seems ", "feels "]):
            return True
        if any(pattern in context_before for pattern in ["is ", "are ", "was ", "were "]):
            return True
        if "alike" in context_before + context_after:
            return True
    
    if word == "right":
        if any(pattern in context_before for pattern in ["the ", "turn ", "go ", "on the "]):
            return True
        if any(pattern in context_after for pattern in [" side", " angle", " answer", " way"]):
            return True
    
    if word == "well":
        if any(pattern in context_before for pattern in ["very ", "doing ", "works ", "performed "]):
            return True
        if any(pattern in context_after for pattern in [" done", " known", " designed"]):
            return True
    
    if word == "mean":
        if any(pattern in context_before for pattern in ["the ", "a ", "calculate ", "find "]):
            return True
        if any(pattern in context_after for pattern in [" value", " of"]):
            return True
    
    return False


def remove_fillers(text: str, config: Optional[PipelineConfig] = None) -> str:
    """Remove filler words from text while preserving domain terms."""
    if config is None:
        config = DEFAULT_CONFIG
    
    fillers = sorted(config.filler_words, key=len, reverse=True)
    
    for filler in fillers:
        pattern = r"\b" + re.escape(filler) + r"\b"
        matches = list(re.finditer(pattern, text, re.IGNORECASE))
        
        for match in reversed(matches):
            if not is_protected_context(text, match.start(), match.end(), filler):
                before = text[:match.start()]
                after = text[match.end():]
                
                if before.endswith(" ") and after.startswith(" "):
                    text = before + after[1:]
                else:
                    text = before + after
    
    return text


def remove_repetitions(text: str) -> str:
    """Remove word repetitions common in speech."""
    text = re.sub(r"\b(\w+)\s+\1\b", r"\1", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\w+\s+\w+)\s+\1\b", r"\1", text, flags=re.IGNORECASE)
    return text


def remove_false_starts(text: str) -> str:
    """Remove common false starts in speech."""
    text = re.sub(r"\b\w+-\s+", "", text)
    return text


def clean_disfluencies(text: str, config: Optional[PipelineConfig] = None) -> str:
    """Main entry point for disfluency cleanup."""
    if config is None:
        config = DEFAULT_CONFIG
    
    text = remove_fillers(text, config)
    text = remove_repetitions(text)
    text = remove_false_starts(text)
    text = re.sub(r"\s+", " ", text)
    text = text.strip()
    
    return text
