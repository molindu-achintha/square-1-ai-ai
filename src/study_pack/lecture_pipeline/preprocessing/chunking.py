"""
Chunking module for the transcript pipeline.
Groups content into chunks based on sentence count, speaker continuity,
and context-enriched semantic chunking using LangChain.
"""

from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document


from .models import ProcessedSegment, Sentence, Chunk
from .config import PipelineConfig, DEFAULT_CONFIG


@dataclass
class EnrichedChunk:
    """Chunk with context summary and metadata."""
    chunk_id: int
    speaker: str
    text: str
    sentences: List[Sentence] = field(default_factory=list)
    context_before: str = ""
    context_after: str = ""
    context_summary: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


def chunk_by_sentences(
    sentences: List[Sentence],
    speaker: str,
    start_chunk_id: int = 0,
    config: Optional[PipelineConfig] = None
) -> List[Chunk]:
    """
    Group sentences into chunks of 3-5 sentences each.
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    min_size = config.min_sentences_per_chunk
    max_size = config.max_sentences_per_chunk
    
    chunks = []
    current_sentences = []
    chunk_id = start_chunk_id
    
    for sentence in sentences:
        current_sentences.append(sentence)
        
        if len(current_sentences) >= max_size:
            chunk_text = " ".join(s.text for s in current_sentences)
            chunk = Chunk(
                chunk_id=chunk_id,
                speaker=speaker,
                text=chunk_text,
                sentences=current_sentences.copy()
            )
            chunks.append(chunk)
            current_sentences = []
            chunk_id += 1
    
    if current_sentences:
        if len(current_sentences) >= min_size or not chunks:
            chunk_text = " ".join(s.text for s in current_sentences)
            chunk = Chunk(
                chunk_id=chunk_id,
                speaker=speaker,
                text=chunk_text,
                sentences=current_sentences.copy()
            )
            chunks.append(chunk)
        else:
            last_chunk = chunks[-1]
            last_chunk.sentences.extend(current_sentences)
            last_chunk.text = " ".join(s.text for s in last_chunk.sentences)
    
    return chunks


def chunk_segments_by_speaker(
    segments: List[ProcessedSegment],
    segment_sentences: List[List[Sentence]],
    config: Optional[PipelineConfig] = None
) -> List[Chunk]:
    """
    Create chunks respecting speaker boundaries.
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    if not config.respect_speaker_boundaries:
        all_sentences = []
        speaker = "unknown"
        if segments:
            speaker = segments[0].speaker
        for sent_list in segment_sentences:
            all_sentences.extend(sent_list)
        return chunk_by_sentences(all_sentences, speaker, config=config)
    
    chunks = []
    chunk_id = 0
    current_speaker = None
    current_sentences = []
    
    for segment, sentences in zip(segments, segment_sentences):
        if current_speaker is None:
            current_speaker = segment.speaker
        
        if segment.speaker != current_speaker:
            if current_sentences:
                segment_chunks = chunk_by_sentences(
                    current_sentences,
                    current_speaker,
                    start_chunk_id=chunk_id,
                    config=config
                )
                chunks.extend(segment_chunks)
                chunk_id += len(segment_chunks)
            
            current_speaker = segment.speaker
            current_sentences = []
        
        current_sentences.extend(sentences)
    
    if current_sentences:
        segment_chunks = chunk_by_sentences(
            current_sentences,
            current_speaker,
            start_chunk_id=chunk_id,
            config=config
        )
        chunks.extend(segment_chunks)
    
    return chunks


def create_chunks(
    segments: List[ProcessedSegment],
    segment_sentences: List[List[Sentence]],
    config: Optional[PipelineConfig] = None
) -> List[Chunk]:
    """
    Main entry point for basic chunking.
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    chunks = chunk_segments_by_speaker(segments, segment_sentences, config)
    
    print(f"Created {len(chunks)} chunks from {len(segments)} segments")
    return chunks


# Context-Enriched Chunking with LangChain

def create_langchain_splitter(
    chunk_size: int = 500,
    chunk_overlap: int = 100
) -> RecursiveCharacterTextSplitter:
    """
    Create a LangChain text splitter for semantic chunking.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    return splitter


def extract_surrounding_context(
    chunks: List[str],
    index: int,
    context_window: int = 1
) -> tuple:
    """
    Extract context from surrounding chunks.
    Returns context_before and context_after strings.
    """
    context_before = ""
    context_after = ""
    
    # Get preceding context
    if index > 0:
        start_idx = max(0, index - context_window)
        context_before = " ".join(chunks[start_idx:index])
    
    # Get following context
    if index < len(chunks) - 1:
        end_idx = min(len(chunks), index + context_window + 1)
        context_after = " ".join(chunks[index + 1:end_idx])
    
    return context_before, context_after


def generate_context_summary(
    chunk_text: str,
    context_before: str,
    context_after: str
) -> str:
    """
    Generate a summary of the surrounding context.
    Uses first and last sentences as a simple summary.
    """
    summary_parts = []
    
    # Add leading context summary
    if context_before:
        before_sentences = context_before.split(". ")
        if before_sentences:
            last_before = before_sentences[-1].strip()
            if last_before:
                summary_parts.append(f"Previous: {last_before[:100]}")
    
    # Add trailing context summary
    if context_after:
        after_sentences = context_after.split(". ")
        if after_sentences:
            first_after = after_sentences[0].strip()
            if first_after:
                summary_parts.append(f"Next: {first_after[:100]}")
    
    return " | ".join(summary_parts) if summary_parts else ""


def extract_metadata_from_text(text: str) -> Dict[str, Any]:
    """
    Extract metadata from transcript text.
    Looks for common patterns like topics, speakers, timestamps.
    """
    import re
    
    metadata = {}
    
    # Extract potential topic indicators
    topic_patterns = [
        r"(?:today|now)(?:'s| we)?\s+(?:topic|lesson|lecture)(?:\s+is)?[:\s]+([^.]+)",
        r"(?:we will|let's)\s+(?:learn|discuss|talk)\s+about\s+([^.]+)",
        r"(?:the topic|this lecture)\s+(?:is|covers)\s+([^.]+)"
    ]
    
    for pattern in topic_patterns:
        match = re.search(pattern, text.lower())
        if match:
            metadata["detected_topic"] = match.group(1).strip()
            break
    
    # Count key indicators
    metadata["word_count"] = len(text.split())
    metadata["sentence_count"] = text.count(".") + text.count("?") + text.count("!")
    
    # Check for instructional markers
    instructional_markers = ["example", "definition", "theorem", "proof", "exercise"]
    found_markers = [m for m in instructional_markers if m in text.lower()]
    if found_markers:
        metadata["instructional_markers"] = found_markers
    
    # Check for references
    if re.search(r"chapter\s+\d+", text.lower()):
        metadata["has_chapter_ref"] = True
    if re.search(r"page\s+\d+", text.lower()):
        metadata["has_page_ref"] = True
    
    return metadata


def chunk_with_context(
    full_text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 100,
    context_window: int = 1,
    document_metadata: Optional[Dict[str, Any]] = None
) -> List[EnrichedChunk]:
    """
    Create context-enriched chunks using LangChain splitter.
    Each chunk includes surrounding context summary and metadata.
    """
    print(f"Starting context-enriched chunking with size={chunk_size}, overlap={chunk_overlap}")
    
    # Create splitter
    splitter = create_langchain_splitter(chunk_size, chunk_overlap)
    
    # Split text into raw chunks
    raw_chunks = splitter.split_text(full_text)
    print(f"Split into {len(raw_chunks)} raw chunks")
    
    enriched_chunks = []
    
    for i, chunk_text in enumerate(raw_chunks):
        # Extract surrounding context
        context_before, context_after = extract_surrounding_context(
            raw_chunks, i, context_window
        )
        
        # Generate context summary
        context_summary = generate_context_summary(
            chunk_text, context_before, context_after
        )
        
        # Extract metadata from chunk content
        chunk_metadata = extract_metadata_from_text(chunk_text)
        
        # Merge with document-level metadata
        if document_metadata:
            chunk_metadata["document"] = document_metadata
        
        chunk_metadata["chunk_position"] = i
        chunk_metadata["total_chunks"] = len(raw_chunks)
        
        # Create enriched chunk
        enriched = EnrichedChunk(
            chunk_id=i,
            speaker="unknown",
            text=chunk_text,
            context_before=context_before[:200] if context_before else "",
            context_after=context_after[:200] if context_after else "",
            context_summary=context_summary,
            metadata=chunk_metadata
        )
        enriched_chunks.append(enriched)
    
    print(f"Created {len(enriched_chunks)} context-enriched chunks")
    return enriched_chunks


def chunk_documents_with_context(
    documents: List[Document],
    chunk_size: int = 500,
    chunk_overlap: int = 100
) -> List[Document]:
    """
    Chunk LangChain documents with context preservation.
    Returns new documents with context in metadata.
    """
    splitter = create_langchain_splitter(chunk_size, chunk_overlap)
    
    # Split all documents
    split_docs = splitter.split_documents(documents)
    print(f"Split {len(documents)} documents into {len(split_docs)} chunks")
    
    # Enrich with context
    enriched_docs = []
    doc_texts = [doc.page_content for doc in split_docs]
    
    for i, doc in enumerate(split_docs):
        context_before, context_after = extract_surrounding_context(doc_texts, i)
        context_summary = generate_context_summary(
            doc.page_content, context_before, context_after
        )
        
        # Add context to metadata
        new_metadata = doc.metadata.copy()
        new_metadata["context_summary"] = context_summary
        new_metadata["context_before_preview"] = context_before[:100] if context_before else ""
        new_metadata["context_after_preview"] = context_after[:100] if context_after else ""
        new_metadata["chunk_index"] = i
        
        enriched_doc = Document(
            page_content=doc.page_content,
            metadata=new_metadata
        )
        enriched_docs.append(enriched_doc)
    
    return enriched_docs


def create_enriched_chunks_from_segments(
    segments: List[ProcessedSegment],
    segment_sentences: List[List[Sentence]],
    chunk_size: int = 500,
    chunk_overlap: int = 100,
    transcript_metadata: Optional[Dict[str, Any]] = None
) -> List[EnrichedChunk]:
    """
    Create context-enriched chunks from processed segments.
    Combines speaker-aware chunking with context enrichment.
    """
    # Combine all text
    all_text_parts = []
    speaker_map = {}
    
    for segment, sentences in zip(segments, segment_sentences):
        for sent in sentences:
            all_text_parts.append(sent.text)
            speaker_map[sent.text] = segment.speaker
    
    full_text = " ".join(all_text_parts)
    
    # Create enriched chunks
    enriched_chunks = chunk_with_context(
        full_text,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        document_metadata=transcript_metadata
    )
    
    # Try to assign speakers based on content overlap
    for chunk in enriched_chunks:
        words = chunk.text.split()[:5]
        text_start = " ".join(words)
        for sent_text, speaker in speaker_map.items():
            if text_start in sent_text:
                chunk.speaker = speaker
                break
    
    return enriched_chunks


def enriched_chunk_to_dict(chunk: EnrichedChunk) -> Dict[str, Any]:
    """
    Convert EnrichedChunk to dictionary for JSON serialization.
    """
    return {
        "chunk_id": chunk.chunk_id,
        "speaker": chunk.speaker,
        "text": chunk.text,
        "context_before": chunk.context_before,
        "context_after": chunk.context_after,
        "context_summary": chunk.context_summary,
        "metadata": chunk.metadata
    }

