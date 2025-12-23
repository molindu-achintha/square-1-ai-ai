"""
Speaker segmentation module for the transcript pipeline.
Handles identification and normalization of speaker labels.
"""

import re
from typing import List, Optional, Tuple
from .models import ProcessedSegment
from .config import PipelineConfig, DEFAULT_CONFIG


def identify_speaker(text: str) -> Tuple[str, str]:
    """Attempt to identify a speaker label from the beginning of text."""
    match = re.match(r"^([A-Za-z0-9\s]+):\s*(.+)$", text, re.DOTALL)
    if match:
        speaker = match.group(1).strip().lower()
        remaining = match.group(2).strip()
        return speaker, remaining
    
    match = re.match(r"^[\[\(]([^\]\)]+)[\]\)]\s*:?\s*(.+)$", text, re.DOTALL)
    if match:
        speaker = match.group(1).strip().lower()
        remaining = match.group(2).strip()
        return speaker, remaining
    
    return "unknown", text


def normalize_speaker(speaker: str, config: Optional[PipelineConfig] = None) -> str:
    """Normalize speaker labels to standard categories."""
    if config is None:
        config = DEFAULT_CONFIG
    
    speaker = speaker.lower().strip()
    
    if speaker in config.speaker_mappings:
        return config.speaker_mappings[speaker]
    
    for key, value in config.speaker_mappings.items():
        if key in speaker:
            return value
    
    if re.match(r"speaker\s*\d+", speaker):
        return "unknown"
    
    if any(term in speaker for term in ["student", "audience", "participant", "attendee"]):
        return "student"
    
    if any(term in speaker for term in ["teacher", "professor", "instructor", "lecturer", "dr", "prof"]):
        return "teacher"
    
    return "unknown"


def segment_by_speaker(segments: List[ProcessedSegment], config: Optional[PipelineConfig] = None) -> List[ProcessedSegment]:
    """Process segments to ensure consistent speaker labeling."""
    if config is None:
        config = DEFAULT_CONFIG
    
    if not segments:
        return []
    
    for segment in segments:
        if segment.speaker == "unknown":
            detected_speaker, clean_text = identify_speaker(segment.text)
            if detected_speaker != "unknown":
                segment.speaker = detected_speaker
                segment.text = clean_text
        
        segment.speaker = normalize_speaker(segment.speaker, config)
    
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
            current.text = current.text + " " + segment.text
            current.original_text = current.original_text + " " + segment.original_text
            if segment.end_time is not None:
                current.end_time = segment.end_time
        else:
            merged.append(current)
            current = ProcessedSegment(
                text=segment.text,
                speaker=segment.speaker,
                original_text=segment.original_text,
                start_time=segment.start_time,
                end_time=segment.end_time
            )
    
    if current is not None:
        merged.append(current)
    
    print(f"Speaker segmentation: {len(segments)} segments merged to {len(merged)}")
    return merged
