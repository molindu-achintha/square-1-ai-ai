"""
Ingestion module for the transcript preprocessing pipeline.
Handles detection and loading of multiple transcript input formats.
Supports plain text, SRT/VTT subtitles, and ASR JSON output.
"""

import re
import json
from pathlib import Path
from typing import List, Optional, Union

from langchain_community.document_loaders import TextLoader, JSONLoader
from langchain_core.documents import Document

from .models import Segment


def detect_format(file_path: Union[str, Path]) -> str:
    """Detect the input format based on file extension and content."""
    path = Path(file_path)
    extension = path.suffix.lower()
    
    if extension == ".txt":
        return "txt"
    elif extension == ".srt":
        return "srt"
    elif extension == ".vtt":
        return "vtt"
    elif extension == ".json":
        return "json"
    
    # Detect from content
    with open(path, "r", encoding="utf-8") as f:
        content = f.read(1000)
    
    if content.strip().startswith("{") or content.strip().startswith("["):
        return "json"
    if content.startswith("WEBVTT"):
        return "vtt"
    
    srt_pattern = r"\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}"
    if re.search(srt_pattern, content):
        return "srt"
    
    return "txt"


def load_txt(file_path: Union[str, Path]) -> List[Segment]:
    """Parse a plain text transcript file."""
    path = Path(file_path)
    segments = []
    
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    
    paragraphs = re.split(r"\n\s*\n", content)
    
    if len(paragraphs) == 1:
        lines = content.split("\n")
        for line in lines:
            line = line.strip()
            if line:
                speaker_match = re.match(r"^([A-Za-z0-9\s]+):\s*(.+)$", line)
                if speaker_match:
                    speaker = speaker_match.group(1).strip().lower()
                    text = speaker_match.group(2).strip()
                else:
                    speaker = "unknown"
                    text = line
                segments.append(Segment(text=text, speaker=speaker))
    else:
        for para in paragraphs:
            para = para.strip()
            if para:
                speaker_match = re.match(r"^([A-Za-z0-9\s]+):\s*(.+)$", para, re.DOTALL)
                if speaker_match:
                    speaker = speaker_match.group(1).strip().lower()
                    text = speaker_match.group(2).strip()
                else:
                    speaker = "unknown"
                    text = para
                text = re.sub(r"\s+", " ", text)
                segments.append(Segment(text=text, speaker=speaker))
    
    print(f"Loaded {len(segments)} segments from txt file")
    return segments


def parse_srt_timestamp(timestamp: str) -> float:
    """Parse an SRT timestamp to seconds."""
    timestamp = timestamp.replace(",", ".")
    parts = timestamp.split(":")
    hours = int(parts[0])
    minutes = int(parts[1])
    seconds = float(parts[2])
    return hours * 3600 + minutes * 60 + seconds


def load_srt(file_path: Union[str, Path]) -> List[Segment]:
    """Parse an SRT subtitle file."""
    path = Path(file_path)
    segments = []
    
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    
    blocks = re.split(r"\n\n+", content.strip())
    
    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) < 2:
            continue
        
        timestamp_line = None
        text_lines = []
        
        for i, line in enumerate(lines):
            if re.match(r"\d{2}:\d{2}:\d{2}[,\.]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[,\.]\d{3}", line):
                timestamp_line = line
                text_lines = lines[i+1:]
                break
        
        if timestamp_line is None:
            continue
        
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
        
        text = " ".join(line.strip() for line in text_lines if line.strip())
        
        if text:
            speaker_match = re.match(r"^<v\s+([^>]+)>(.+)$", text)
            if speaker_match:
                speaker = speaker_match.group(1).strip().lower()
                text = speaker_match.group(2).strip()
            else:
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
    """Parse a WebVTT subtitle file."""
    path = Path(file_path)
    segments = []
    
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    
    lines = content.split("\n")
    start_index = 0
    for i, line in enumerate(lines):
        if line.strip() == "" and i > 0:
            start_index = i + 1
            break
    
    content = "\n".join(lines[start_index:])
    blocks = re.split(r"\n\n+", content.strip())
    
    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) < 2:
            continue
        
        timestamp_line = None
        text_lines = []
        
        for i, line in enumerate(lines):
            if re.match(r"\d{2}:\d{2}:\d{2}\.\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}\.\d{3}", line):
                timestamp_line = line
                text_lines = lines[i+1:]
                break
            elif re.match(r"\d{2}:\d{2}\.\d{3}\s*-->\s*\d{2}:\d{2}\.\d{3}", line):
                timestamp_line = line
                text_lines = lines[i+1:]
                break
        
        if timestamp_line is None:
            continue
        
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
        
        text = " ".join(line.strip() for line in text_lines if line.strip())
        
        if text:
            speaker_match = re.match(r"^<v\s+([^>]+)>(.+)$", text)
            if speaker_match:
                speaker = speaker_match.group(1).strip().lower()
                text = speaker_match.group(2).strip()
            else:
                speaker = "unknown"
            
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
    """Parse an ASR JSON output file."""
    path = Path(file_path)
    segments = []
    
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    if isinstance(data, list):
        segment_list = data
    elif isinstance(data, dict):
        if "segments" in data:
            segment_list = data["segments"]
        elif "results" in data:
            segment_list = data["results"]
        elif "transcription" in data:
            segments.append(Segment(text=data["transcription"]))
            print(f"Loaded 1 segment from json file")
            return segments
        elif "text" in data:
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
    
    for item in segment_list:
        if isinstance(item, dict):
            text = item.get("text", "") or item.get("transcript", "")
            speaker = item.get("speaker", "unknown") or item.get("label", "unknown")
            start_time = item.get("start") or item.get("start_time")
            end_time = item.get("end") or item.get("end_time")
            
            if text:
                segments.append(Segment(
                    text=text,
                    speaker=speaker.lower() if isinstance(speaker, str) else "unknown",
                    start_time=float(start_time) if start_time is not None else None,
                    end_time=float(end_time) if end_time is not None else None
                ))
        elif isinstance(item, str):
            segments.append(Segment(text=item))
    
    print(f"Loaded {len(segments)} segments from json file")
    return segments


def load_with_langchain(file_path: Union[str, Path]) -> List[Document]:
    """Load file using LangChain document loaders."""
    path = Path(file_path)
    
    if path.suffix.lower() == ".json":
        loader = JSONLoader(file_path=str(path), jq_schema=".", text_content=False)
    else:
        loader = TextLoader(str(path))
    
    docs = loader.load()
    print(f"Loaded {len(docs)} documents using LangChain")
    return docs


def ingest(file_path: Union[str, Path], format_hint: Optional[str] = None) -> List[Segment]:
    """Unified entry point for ingesting transcript files."""
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")
    
    if format_hint:
        format_type = format_hint.lower()
    else:
        format_type = detect_format(path)
    
    print(f"Ingesting file: {path.name} (format: {format_type})")
    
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
