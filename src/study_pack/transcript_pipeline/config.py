"""
Configuration settings for the transcript preprocessing pipeline.
Centralized configuration for filler words, chunk sizes, and tagging patterns.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Set


@dataclass
class PipelineConfig:
    """Configuration for the transcript preprocessing pipeline."""
    
    # Filler words to remove during disfluency cleanup
    filler_words: Set[str] = field(default_factory=lambda: {
        "uh", "um", "er", "ah", "like", "you know", "i mean",
        "sort of", "kind of", "basically", "actually", "literally",
        "okay so", "so basically", "right", "well"
    })
    
    # Domain terms that should not be removed even if they match fillers
    protected_terms: Set[str] = field(default_factory=lambda: {
        "like", "right", "well", "mean"
    })
    
    # Chunking parameters
    min_sentences_per_chunk: int = 3
    max_sentences_per_chunk: int = 5
    respect_speaker_boundaries: bool = True
    
    # Feature flags
    enable_lemmatization: bool = False
    preserve_timestamps: bool = False
    
    # Tagging keyword patterns
    admin_keywords: Set[str] = field(default_factory=lambda: {
        "exam", "assignment", "deadline", "quiz", "test", "homework",
        "due", "grade", "grading", "submission", "submit", "office hours",
        "attendance", "syllabus", "textbook", "reading"
    })
    
    tech_keywords: Set[str] = field(default_factory=lambda: {
        "mic", "microphone", "audio", "slide", "slides", "projector",
        "screen", "video", "camera", "recording", "zoom", "mute", "unmute"
    })
    
    instructional_keywords: Set[str] = field(default_factory=lambda: {
        "define", "definition", "example", "solve", "calculate", "compute",
        "formula", "equation", "theorem", "proof", "derive", "derivation",
        "explain", "concept", "principle", "method", "approach", "step",
        "first", "second", "third", "next", "finally", "therefore", "thus"
    })
    
    # Visual reference patterns
    visual_patterns: List[str] = field(default_factory=lambda: [
        r"as you can see",
        r"this graph",
        r"this figure",
        r"this diagram",
        r"this chart",
        r"on the board",
        r"on the screen",
        r"look at this",
        r"looking at",
        r"shown here",
        r"displayed here",
        r"in this image",
        r"this table",
        r"the plot shows"
    ])
    
    # Speaker label mappings
    speaker_mappings: Dict[str, str] = field(default_factory=lambda: {
        "teacher": "teacher",
        "instructor": "teacher",
        "professor": "teacher",
        "lecturer": "teacher",
        "speaker": "teacher",
        "student": "student",
        "audience": "student",
        "participant": "student"
    })
    
    # System markers to remove
    system_markers: List[str] = field(default_factory=lambda: [
        r"\[applause\]",
        r"\[music\]",
        r"\[laughter\]",
        r"\[silence\]",
        r"\[inaudible\]",
        r"\[crosstalk\]",
        r"\[noise\]",
        r"\[coughing\]",
        r"\[pause\]"
    ])


# Default configuration instance
DEFAULT_CONFIG = PipelineConfig()
