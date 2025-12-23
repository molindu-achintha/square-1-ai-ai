"""
Preprocessing module for the transcript pipeline.
Handles text cleaning, normalization, and noise removal.
"""

import re
from typing import List, Optional
from .models import Segment, ProcessedSegment
from .config import PipelineConfig, DEFAULT_CONFIG


def normalize_encoding(text: str) -> str:
    """Ensure text is properly encoded as UTF-8."""
    if isinstance(text, bytes):
        text = text.decode("utf-8", errors="replace")
    
    replacements = {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2026": "...",
        "\xa0": " ",
        "\t": " ",
        "\r\n": "\n",
        "\r": "\n",
    }
    
    for old, new in replacements.items():
        text = text.replace(old, new)
    
    return text


def normalize_whitespace(text: str) -> str:
    """Normalize whitespace in text."""
    text = re.sub(r"[ ]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()
    return text


def remove_timestamps(text: str, preserve: bool = False) -> str:
    """Remove timestamp patterns from text."""
    if preserve:
        return text
    
    text = re.sub(r"[\[\(]\d{1,2}:\d{2}(:\d{2})?(,\d{3})?[\]\)]", "", text)
    text = re.sub(r"\d{2}:\d{2}:\d{2}[,\.]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[,\.]\d{3}", "", text)
    text = re.sub(r"\b\d{1,2}:\d{2}(:\d{2})?\b", "", text)
    return text


def remove_system_markers(text: str, config: Optional[PipelineConfig] = None) -> str:
    """Remove system markers like [applause], [music], etc."""
    if config is None:
        config = DEFAULT_CONFIG
    
    for pattern in config.system_markers:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE)
    
    text = re.sub(r"\[[^\]]*\]", "", text)
    text = re.sub(r"\([^)]*(?:applause|music|laughter|silence|inaudible)[^)]*\)", "", text, flags=re.IGNORECASE)
    return text


def remove_formatting_artifacts(text: str) -> str:
    """Remove HTML tags, formatting codes, and other artifacts."""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"<v\s+[^>]+>", "", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]+)\*", r"\1", text)
    text = re.sub(r"__([^_]+)__", r"\1", text)
    text = re.sub(r"_([^_]+)_", r"\1", text)
    text = re.sub(r">>\s*", "", text)
    text = re.sub(r"^[\u2022\u2023\u25e6\u2043\u2219]\s*", "", text, flags=re.MULTILINE)
    return text


def preprocess_segment(segment: Segment, config: Optional[PipelineConfig] = None) -> ProcessedSegment:
    """Apply all preprocessing steps to a single segment."""
    if config is None:
        config = DEFAULT_CONFIG
    
    text = segment.text
    original = text
    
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
    """Apply preprocessing to all segments."""
    if config is None:
        config = DEFAULT_CONFIG
    
    processed = []
    for segment in segments:
        result = preprocess_segment(segment, config)
        if result.text.strip():
            processed.append(result)
    
    print(f"Preprocessed {len(processed)} segments (filtered from {len(segments)})")
    return processed
