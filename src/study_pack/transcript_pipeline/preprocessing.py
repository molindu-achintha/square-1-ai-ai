"""
Preprocessing module for the transcript pipeline.
Handles text cleaning, normalization, and noise removal.
"""

import re
from typing import List, Optional
from .models import Segment, ProcessedSegment
from .config import PipelineConfig, DEFAULT_CONFIG


def normalize_encoding(text: str) -> str:
    """
    Ensure text is properly encoded as UTF-8.
    Handles common encoding issues and replaces problematic characters.
    
    Args:
        text: Input text string
        
    Returns:
        Normalized UTF-8 text
    """
    # Handle bytes if needed
    if isinstance(text, bytes):
        text = text.decode("utf-8", errors="replace")
    
    # Replace common problematic characters
    replacements = {
        "\u2018": "'",  # Left single quote
        "\u2019": "'",  # Right single quote
        "\u201c": '"',  # Left double quote
        "\u201d": '"',  # Right double quote
        "\u2013": "-",  # En dash
        "\u2014": "-",  # Em dash
        "\u2026": "...",  # Ellipsis
        "\xa0": " ",  # Non-breaking space
        "\t": " ",  # Tab to space
        "\r\n": "\n",  # Windows newline
        "\r": "\n",  # Old Mac newline
    }
    
    for old, new in replacements.items():
        text = text.replace(old, new)
    
    return text


def normalize_whitespace(text: str) -> str:
    """
    Normalize whitespace in text.
    Collapses multiple spaces and handles line breaks.
    
    Args:
        text: Input text string
        
    Returns:
        Text with normalized whitespace
    """
    # Collapse multiple spaces into one
    text = re.sub(r"[ ]+", " ", text)
    
    # Collapse multiple newlines into two
    text = re.sub(r"\n{3,}", "\n\n", text)
    
    # Strip leading and trailing whitespace
    text = text.strip()
    
    return text


def remove_timestamps(text: str, preserve: bool = False) -> str:
    """
    Remove timestamp patterns from text.
    
    Args:
        text: Input text string
        preserve: If True, timestamps are not removed
        
    Returns:
        Text with timestamps removed
    """
    if preserve:
        return text
    
    # Pattern for inline timestamps like [00:01:23] or (00:01:23)
    text = re.sub(r"[\[\(]\d{1,2}:\d{2}(:\d{2})?(,\d{3})?[\]\)]", "", text)
    
    # Pattern for SRT style timestamps
    text = re.sub(r"\d{2}:\d{2}:\d{2}[,\.]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[,\.]\d{3}", "", text)
    
    # Pattern for simple timestamps like 00:01:23
    text = re.sub(r"\b\d{1,2}:\d{2}(:\d{2})?\b", "", text)
    
    return text


def remove_system_markers(text: str, config: Optional[PipelineConfig] = None) -> str:
    """
    Remove system markers like [applause], [music], etc.
    
    Args:
        text: Input text string
        config: Pipeline configuration with marker patterns
        
    Returns:
        Text with system markers removed
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    # Remove configured system markers
    for pattern in config.system_markers:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE)
    
    # Generic pattern for bracketed annotations
    text = re.sub(r"\[[^\]]*\]", "", text)
    
    # Generic pattern for parenthesized annotations
    text = re.sub(r"\([^)]*(?:applause|music|laughter|silence|inaudible)[^)]*\)", "", text, flags=re.IGNORECASE)
    
    return text


def remove_formatting_artifacts(text: str) -> str:
    """
    Remove HTML tags, formatting codes, and other artifacts.
    
    Args:
        text: Input text string
        
    Returns:
        Clean text without formatting artifacts
    """
    # Remove HTML tags
    text = re.sub(r"<[^>]+>", "", text)
    
    # Remove VTT voice tags
    text = re.sub(r"<v\s+[^>]+>", "", text)
    
    # Remove markdown formatting
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)  # Bold
    text = re.sub(r"\*([^*]+)\*", r"\1", text)  # Italic
    text = re.sub(r"__([^_]+)__", r"\1", text)  # Bold
    text = re.sub(r"_([^_]+)_", r"\1", text)  # Italic
    
    # Remove speaker cue formatting like >>
    text = re.sub(r">>\s*", "", text)
    
    # Remove bullet characters
    text = re.sub(r"^[\u2022\u2023\u25e6\u2043\u2219]\s*", "", text, flags=re.MULTILINE)
    
    return text


def preprocess_segment(segment: Segment, config: Optional[PipelineConfig] = None) -> ProcessedSegment:
    """
    Apply all preprocessing steps to a single segment.
    
    Args:
        segment: Raw segment to process
        config: Pipeline configuration
        
    Returns:
        Processed segment with cleaned text
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    text = segment.text
    original = text
    
    # Apply preprocessing steps in order
    text = normalize_encoding(text)
    text = remove_timestamps(text, preserve=config.preserve_timestamps)
    text = remove_system_markers(text, config)
    text = remove_formatting_artifacts(text)
    text = normalize_whitespace(text)
    
    return ProcessedSegment(
        text=text,
        speaker=segment.speaker,
        original_text=original,
        start_time=segment.start_time,
        end_time=segment.end_time
    )


def preprocess(segments: List[Segment], config: Optional[PipelineConfig] = None) -> List[ProcessedSegment]:
    """
    Apply preprocessing to all segments.
    
    Args:
        segments: List of raw segments
        config: Pipeline configuration
        
    Returns:
        List of processed segments
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    processed = []
    for segment in segments:
        result = preprocess_segment(segment, config)
        # Only keep non-empty segments
        if result.text.strip():
            processed.append(result)
    
    print(f"Preprocessed {len(processed)} segments (filtered from {len(segments)})")
    return processed
