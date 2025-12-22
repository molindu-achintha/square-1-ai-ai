"""
Ingestion module for the transcript preprocessing pipeline.
Handles detection and loading of multiple transcript input formats.
Supports plain text, SRT/VTT subtitles, and ASR JSON output.
"""

import re
import json
from pathlib import Path
from typing import List, Optional, Union

from .models import Segment


def detect_format(file_path: Union[str, Path]) -> str:
    """
    Detect the input format based on file extension and content.
    
    Args:
        file_path: Path to the input file
        
    Returns:
        Format identifier: 'txt', 'srt', 'vtt', or 'json'
        
    Raises:
        ValueError: If the format cannot be determined
    """
    path = Path(file_path)
    extension = path.suffix.lower()
    
    # Check by extension first
    if extension == ".txt":
        return "txt"
    elif extension == ".srt":
        return "srt"
    elif extension == ".vtt":
        return "vtt"
    elif extension == ".json":
        return "json"
    
    # Try to detect from content if extension is not conclusive
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read(1000)
            
        # Check for JSON structure
        if content.strip().startswith("{") or content.strip().startswith("["):
            return "json"
            
        # Check for VTT header
        if content.startswith("WEBVTT"):
            return "vtt"
            
        # Check for SRT timestamp pattern
        srt_pattern = r"\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}"
        if re.search(srt_pattern, content):
            return "srt"
            
        # Default to plain text
        return "txt"
        
    except Exception as e:
        print(f"Warning: Could not detect format from content: {e}")
        return "txt"


def load_txt(file_path: Union[str, Path]) -> List[Segment]:
    """
    Parse a plain text transcript file.
    Each line or paragraph becomes a segment.
    
    Args:
        file_path: Path to the text file
        
    Returns:
        List of Segment objects
    """
    path = Path(file_path)
    segments = []
    
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Split by blank lines to get paragraphs, or by lines if no blank lines
    paragraphs = re.split(r"\n\s*\n", content)
    
    if len(paragraphs) == 1:
        # No blank line separators, split by single newlines
        lines = content.split("\n")
        for line in lines:
            line = line.strip()
            if line:
                # Check for speaker label pattern like "Teacher:" or "Speaker 1:"
                speaker_match = re.match(r"^([A-Za-z0-9\s]+):\s*(.+)$", line)
                if speaker_match:
                    speaker = speaker_match.group(1).strip().lower()
                    text = speaker_match.group(2).strip()
                else:
                    speaker = "unknown"
                    text = line
                    
                segments.append(Segment(text=text, speaker=speaker))
    else:
        # Process paragraphs
        for para in paragraphs:
            para = para.strip()
            if para:
                # Check for speaker label at the start of paragraph
                speaker_match = re.match(r"^([A-Za-z0-9\s]+):\s*(.+)$", para, re.DOTALL)
                if speaker_match:
                    speaker = speaker_match.group(1).strip().lower()
                    text = speaker_match.group(2).strip()
                else:
                    speaker = "unknown"
                    text = para
                    
                # Replace internal newlines with spaces
                text = re.sub(r"\s+", " ", text)
                segments.append(Segment(text=text, speaker=speaker))
    
    print(f"Loaded {len(segments)} segments from txt file")
    return segments


def parse_srt_timestamp(timestamp: str) -> float:
    """
    Parse an SRT timestamp to seconds.
    
    Args:
        timestamp: Timestamp in format HH:MM:SS,mmm
        
    Returns:
        Time in seconds as float
    """
    # Handle both comma and period as decimal separator
    timestamp = timestamp.replace(",", ".")
    
    parts = timestamp.split(":")
    hours = int(parts[0])
    minutes = int(parts[1])
    seconds = float(parts[2])
    
    return hours * 3600 + minutes * 60 + seconds


def load_srt(file_path: Union[str, Path]) -> List[Segment]:
    """
    Parse an SRT subtitle file.
    
    Args:
        file_path: Path to the SRT file
        
    Returns:
        List of Segment objects with timestamps
    """
    path = Path(file_path)
    segments = []
    
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Split into subtitle blocks
    blocks = re.split(r"\n\n+", content.strip())
    
    for block in blocks:
        lines = block.strip().split("\n")
        
        if len(lines) < 2:
            continue
            
        # First line is the index number, skip it
        # Second line is the timestamp
        timestamp_line = None
        text_lines = []
        
        for i, line in enumerate(lines):
            # Check if this is a timestamp line
            if re.match(r"\d{2}:\d{2}:\d{2}[,\.]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[,\.]\d{3}", line):
                timestamp_line = line
                text_lines = lines[i+1:]
                break
        
        if timestamp_line is None:
            continue
            
        # Parse timestamps
        timestamp_match = re.match(
            r"(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})",
            timestamp_line
        )
        
        if timestamp_match:
            start_time = parse_srt_timestamp(timestamp_match.group(1))
            end_time = parse_srt_timestamp(timestamp_match.group(2))
        else:
            start_time = None
            end_time = None
        
        # Combine text lines
        text = " ".join(line.strip() for line in text_lines if line.strip())
        
        if text:
            # Check for speaker label in text
            speaker_match = re.match(r"^<v\s+([^>]+)>(.+)$", text)
            if speaker_match:
                speaker = speaker_match.group(1).strip().lower()
                text = speaker_match.group(2).strip()
            else:
                # Check for simple speaker pattern
                speaker_match = re.match(r"^([A-Za-z0-9\s]+):\s*(.+)$", text)
                if speaker_match:
                    speaker = speaker_match.group(1).strip().lower()
                    text = speaker_match.group(2).strip()
                else:
                    speaker = "unknown"
            
            segments.append(Segment(
                text=text,
                speaker=speaker,
                start_time=start_time,
                end_time=end_time
            ))
    
    print(f"Loaded {len(segments)} segments from srt file")
    return segments


def load_vtt(file_path: Union[str, Path]) -> List[Segment]:
    """
    Parse a WebVTT subtitle file.
    
    Args:
        file_path: Path to the VTT file
        
    Returns:
        List of Segment objects with timestamps
    """
    path = Path(file_path)
    segments = []
    
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Remove WEBVTT header and any metadata
    lines = content.split("\n")
    start_index = 0
    for i, line in enumerate(lines):
        if line.strip() == "" and i > 0:
            start_index = i + 1
            break
    
    content = "\n".join(lines[start_index:])
    
    # Split into cue blocks
    blocks = re.split(r"\n\n+", content.strip())
    
    for block in blocks:
        lines = block.strip().split("\n")
        
        if len(lines) < 2:
            continue
        
        # Find timestamp line
        timestamp_line = None
        text_lines = []
        
        for i, line in enumerate(lines):
            # VTT uses period as decimal separator
            if re.match(r"\d{2}:\d{2}:\d{2}\.\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}\.\d{3}", line):
                timestamp_line = line
                text_lines = lines[i+1:]
                break
            # Also handle optional hours format
            elif re.match(r"\d{2}:\d{2}\.\d{3}\s*-->\s*\d{2}:\d{2}\.\d{3}", line):
                timestamp_line = line
                text_lines = lines[i+1:]
                break
        
        if timestamp_line is None:
            continue
        
        # Parse timestamps
        timestamp_match = re.match(
            r"(\d{2}:\d{2}:\d{2}\.\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}\.\d{3})",
            timestamp_line
        )
        
        if timestamp_match:
            start_time = parse_srt_timestamp(timestamp_match.group(1))
            end_time = parse_srt_timestamp(timestamp_match.group(2))
        else:
            start_time = None
            end_time = None
        
        # Combine text lines
        text = " ".join(line.strip() for line in text_lines if line.strip())
        
        if text:
            # Check for VTT voice tag
            speaker_match = re.match(r"^<v\s+([^>]+)>(.+)$", text)
            if speaker_match:
                speaker = speaker_match.group(1).strip().lower()
                text = speaker_match.group(2).strip()
            else:
                speaker = "unknown"
            
            # Remove any remaining VTT tags
            text = re.sub(r"<[^>]+>", "", text)
            
            segments.append(Segment(
                text=text,
                speaker=speaker,
                start_time=start_time,
                end_time=end_time
            ))
    
    print(f"Loaded {len(segments)} segments from vtt file")
    return segments


def load_json(file_path: Union[str, Path]) -> List[Segment]:
    """
    Parse an ASR JSON output file.
    Expects a structure with a 'segments' array containing speaker, start, end, and text fields.
    
    Args:
        file_path: Path to the JSON file
        
    Returns:
        List of Segment objects
    """
    path = Path(file_path)
    segments = []
    
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # Handle different JSON structures
    if isinstance(data, list):
        # Direct array of segments
        segment_list = data
    elif isinstance(data, dict):
        # Look for segments key
        if "segments" in data:
            segment_list = data["segments"]
        elif "results" in data:
            segment_list = data["results"]
        elif "transcription" in data:
            # Single transcription text
            segments.append(Segment(text=data["transcription"]))
            print(f"Loaded 1 segment from json file")
            return segments
        else:
            # Try to use the dict directly as a single segment
            if "text" in data:
                segments.append(Segment(
                    text=data.get("text", ""),
                    speaker=data.get("speaker", "unknown"),
                    start_time=data.get("start"),
                    end_time=data.get("end")
                ))
                print(f"Loaded 1 segment from json file")
                return segments
            else:
                print("Warning: Could not find expected structure in JSON file")
                return segments
    else:
        print("Warning: Unexpected JSON structure")
        return segments
    
    # Process segment list
    for item in segment_list:
        if isinstance(item, dict):
            text = item.get("text", "")
            speaker = item.get("speaker", "unknown")
            start_time = item.get("start")
            end_time = item.get("end")
            
            # Handle alternative field names
            if not text:
                text = item.get("transcript", "")
            if speaker == "unknown":
                speaker = item.get("label", "unknown")
            if start_time is None:
                start_time = item.get("start_time")
            if end_time is None:
                end_time = item.get("end_time")
            
            if text:
                segments.append(Segment(
                    text=text,
                    speaker=speaker.lower() if isinstance(speaker, str) else "unknown",
                    start_time=float(start_time) if start_time is not None else None,
                    end_time=float(end_time) if end_time is not None else None
                ))
        elif isinstance(item, str):
            # Simple list of strings
            segments.append(Segment(text=item))
    
    print(f"Loaded {len(segments)} segments from json file")
    return segments


def ingest(file_path: Union[str, Path], format_hint: Optional[str] = None) -> List[Segment]:
    """
    Unified entry point for ingesting transcript files.
    Auto-detects format if not specified.
    
    Args:
        file_path: Path to the input file
        format_hint: Optional format override ('txt', 'srt', 'vtt', 'json')
        
    Returns:
        List of Segment objects
        
    Raises:
        FileNotFoundError: If the file does not exist
        ValueError: If the format is not supported
    """
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")
    
    # Determine format
    if format_hint:
        format_type = format_hint.lower()
    else:
        format_type = detect_format(path)
    
    print(f"Ingesting file: {path.name} (format: {format_type})")
    
    # Load based on format
    if format_type == "txt":
        return load_txt(path)
    elif format_type == "srt":
        return load_srt(path)
    elif format_type == "vtt":
        return load_vtt(path)
    elif format_type == "json":
        return load_json(path)
    else:
        raise ValueError(f"Unsupported format: {format_type}")
