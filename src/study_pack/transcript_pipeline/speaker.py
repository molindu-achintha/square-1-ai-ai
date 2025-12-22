"""
Speaker segmentation module for the transcript pipeline.
Handles identification and normalization of speaker labels.
"""

import re
from typing import List, Optional, Tuple
from .models import ProcessedSegment
from .config import PipelineConfig, DEFAULT_CONFIG


def identify_speaker(text: str) -> Tuple[str, str]:
    """
    Attempt to identify a speaker label from the beginning of text.
    
    Args:
        text: Input text that may contain a speaker label
        
    Returns:
        Tuple of (speaker label, remaining text)
    """
    # Pattern for "Speaker Name:" at the start
    match = re.match(r"^([A-Za-z0-9\s]+):\s*(.+)$", text, re.DOTALL)
    if match:
        speaker = match.group(1).strip().lower()
        remaining = match.group(2).strip()
        return speaker, remaining
    
    # Pattern for bracketed speaker like "[Teacher]" or "(Instructor)"
    match = re.match(r"^[\[\(]([^\]\)]+)[\]\)]\s*:?\s*(.+)$", text, re.DOTALL)
    if match:
        speaker = match.group(1).strip().lower()
        remaining = match.group(2).strip()
        return speaker, remaining
    
    # No speaker found
    return "unknown", text


def normalize_speaker(speaker: str, config: Optional[PipelineConfig] = None) -> str:
    """
    Normalize speaker labels to standard categories.
    
    Args:
        speaker: Raw speaker label
        config: Pipeline configuration with speaker mappings
        
    Returns:
        Normalized speaker label (teacher, student, or unknown)
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    speaker = speaker.lower().strip()
    
    # Check for direct mapping
    if speaker in config.speaker_mappings:
        return config.speaker_mappings[speaker]
    
    # Check for partial matches
    for key, value in config.speaker_mappings.items():
        if key in speaker:
            return value
    
    # Check for numbered speakers like "speaker 1"
    if re.match(r"speaker\s*\d+", speaker):
        return "unknown"
    
    # Check for student indicators
    if any(term in speaker for term in ["student", "audience", "participant", "attendee"]):
        return "student"
    
    # Check for teacher indicators
    if any(term in speaker for term in ["teacher", "professor", "instructor", "lecturer", "dr", "prof"]):
        return "teacher"
    
    return "unknown"


def segment_by_speaker(segments: List[ProcessedSegment], config: Optional[PipelineConfig] = None) -> List[ProcessedSegment]:
    """
    Process segments to ensure consistent speaker labeling.
    Merges adjacent segments with the same speaker.
    
    Args:
        segments: List of processed segments
        config: Pipeline configuration
        
    Returns:
        List of segments with normalized speakers
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    if not segments:
        return []
    
    # First pass: normalize all speakers
    for segment in segments:
        # Check if speaker label is embedded in text
        if segment.speaker == "unknown":
            detected_speaker, clean_text = identify_speaker(segment.text)
            if detected_speaker != "unknown":
                segment.speaker = detected_speaker
                segment.text = clean_text
        
        # Normalize the speaker label
        segment.speaker = normalize_speaker(segment.speaker, config)
    
    # Second pass: merge adjacent segments with same speaker
    merged = []
    current = None
    
    for segment in segments:
        if current is None:
            current = ProcessedSegment(
                text=segment.text,
                speaker=segment.speaker,
                original_text=segment.original_text,
                start_time=segment.start_time,
                end_time=segment.end_time
            )
        elif current.speaker == segment.speaker:
            # Merge with current segment
            current.text = current.text + " " + segment.text
            current.original_text = current.original_text + " " + segment.original_text
            if segment.end_time is not None:
                current.end_time = segment.end_time
        else:
            # Different speaker, save current and start new
            merged.append(current)
            current = ProcessedSegment(
                text=segment.text,
                speaker=segment.speaker,
                original_text=segment.original_text,
                start_time=segment.start_time,
                end_time=segment.end_time
            )
    
    # Add the last segment
    if current is not None:
        merged.append(current)
    
    print(f"Speaker segmentation: {len(segments)} segments merged to {len(merged)}")
    return merged
