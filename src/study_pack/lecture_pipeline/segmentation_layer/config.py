"""
Configuration settings for the segmentation layer pipeline.
Contains keyword patterns for classification, boundary cues, and merging parameters.
"""

from dataclasses import dataclass, field
from typing import List, Set


@dataclass
class SegmentationConfig:
    """Configuration for the segmentation layer pipeline."""
    
    # Instructional classification patterns
    admin_keywords: Set[str] = field(default_factory=lambda: {
        "exam", "quiz", "test", "assignment", "homework", "deadline",
        "due", "submit", "grade", "grading", "attendance", "syllabus",
        "office hours", "textbook", "reading", "next friday", "next week",
        "next class", "final exam", "midterm"
    })
    
    small_talk_keywords: Set[str] = field(default_factory=lambda: {
        "how are you", "good morning", "good afternoon", "hello everyone",
        "welcome", "see you", "have a good", "goodbye", "take care",
        "how was your weekend", "nice to see", "before we start"
    })
    
    technical_issue_keywords: Set[str] = field(default_factory=lambda: {
        "can you hear", "is the mic", "microphone", "audio",
        "can everyone see", "screen sharing", "zoom", "connection",
        "internet", "camera", "recording", "mute", "unmute",
        "technical difficulties", "slide not showing"
    })
    
    qa_patterns: List[str] = field(default_factory=lambda: [
        r"^is\s+(?:it|this|that)",
        r"^what\s+(?:is|are|was|were)",
        r"^how\s+(?:do|does|can|should)",
        r"^why\s+(?:is|are|do|does)",
        r"^can\s+you\s+(?:explain|repeat)",
        r"any\s+questions",
        r"does\s+that\s+make\s+sense"
    ])
    
    # Topic boundary cue phrases
    new_topic_cues: List[str] = field(default_factory=lambda: [
        r"now\s+(?:we|let['']?s)\s+(?:move|turn)\s+(?:on\s+)?to",
        r"next\s+(?:topic|subject|section)",
        r"moving\s+on\s+to",
        r"let['']?s\s+talk\s+about",
        r"today\s+we\s+(?:will|are\s+going\s+to)",
        r"the\s+next\s+thing",
        r"another\s+(?:topic|concept|idea)"
    ])
    
    new_lecture_cues: List[str] = field(default_factory=lambda: [
        r"welcome\s+to\s+(?:lecture|class)",
        r"today['']?s\s+lecture",
        r"in\s+this\s+lecture",
        r"lecture\s+\d+",
        r"last\s+(?:time|class)\s+we"
    ])
    
    summary_cues: List[str] = field(default_factory=lambda: [
        r"to\s+summarize",
        r"in\s+summary",
        r"in\s+conclusion",
        r"to\s+conclude",
        r"key\s+(?:points|takeaways)",
        r"to\s+recap",
        r"we\s+(?:have\s+)?learned"
    ])
    
    subsection_cues: List[str] = field(default_factory=lambda: [
        r"first(?:ly)?[,\s]",
        r"second(?:ly)?[,\s]",
        r"third(?:ly)?[,\s]",
        r"next[,\s]",
        r"then[,\s]",
        r"finally[,\s]",
        r"also[,\s]",
        r"additionally[,\s]"
    ])
    
    # Merging parameters
    min_sentences_for_segment: int = 3
    max_sentences_per_segment: int = 15
    merge_short_chunks: bool = True
    short_chunk_threshold: int = 2
    
    # Similarity threshold for topic boundary (if using embeddings)
    similarity_threshold: float = 0.5
    
    # Feature flags
    use_semantic_similarity: bool = False
    log_filtered_chunks: bool = True


# Default configuration instance
DEFAULT_SEGMENTATION_CONFIG = SegmentationConfig()
