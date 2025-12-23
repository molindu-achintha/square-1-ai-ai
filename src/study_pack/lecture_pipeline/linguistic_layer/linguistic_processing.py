"""
Linguistic processing module for the linguistic layer pipeline.
Handles tokenization, lemmatization, and POS tagging using spaCy and LangChain.
"""

import re
from typing import List, Tuple, Optional

import spacy
from langchain_text_splitters import RecursiveCharacterTextSplitter

from .models import EnrichedSentence
from .config import LinguisticConfig, DEFAULT_LINGUISTIC_CONFIG


# Load spaCy model
nlp = spacy.load("en_core_web_sm")


def tokenize_words(text: str) -> List[str]:
    """Tokenize text into words using spaCy."""
    doc = nlp(text)
    return [token.text for token in doc]


def lemmatize_tokens(tokens: List[str]) -> List[str]:
    """Lemmatize tokens using spaCy."""
    text = " ".join(tokens)
    doc = nlp(text)
    return [token.lemma_ for token in doc]


def get_pos_tags(tokens: List[str]) -> List[str]:
    """Get POS tags for tokens using spaCy."""
    text = " ".join(tokens)
    doc = nlp(text)
    return [token.pos_ for token in doc]


def process_with_spacy(text: str) -> Tuple[List[str], List[str], List[str]]:
    """Process text with spaCy for tokens, lemmas, and POS tags."""
    doc = nlp(text)
    tokens = [token.text for token in doc]
    lemmas = [token.lemma_ for token in doc]
    pos_tags = [token.pos_ for token in doc]
    return tokens, lemmas, pos_tags


def process_sentence(
    sentence_text: str,
    config: Optional[LinguisticConfig] = None
) -> EnrichedSentence:
    """Process a single sentence with linguistic analysis."""
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    tokens, lemmas, pos_tags = process_with_spacy(sentence_text)
    
    return EnrichedSentence(
        text=sentence_text,
        tokens=tokens,
        lemmas=lemmas if config.enable_lemmatization else [],
        pos_tags=pos_tags if config.enable_pos_tagging else []
    )


def process_sentences(
    sentences: List[str],
    config: Optional[LinguisticConfig] = None
) -> List[EnrichedSentence]:
    """Process multiple sentences with linguistic analysis."""
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    return [process_sentence(s, config) for s in sentences]


def aggregate_chunk_tokens(sentences: List[EnrichedSentence]) -> Tuple[List[str], List[str], List[str]]:
    """Aggregate tokens, lemmas, and POS tags from all sentences in a chunk."""
    all_tokens = []
    all_lemmas = []
    all_pos_tags = []
    
    for sentence in sentences:
        all_tokens.extend(sentence.tokens)
        all_lemmas.extend(sentence.lemmas)
        all_pos_tags.extend(sentence.pos_tags)
    
    return all_tokens, all_lemmas, all_pos_tags


def split_text_langchain(text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> List[str]:
    """Split text using LangChain RecursiveCharacterTextSplitter."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    chunks = splitter.split_text(text)
    print(f"Split text into {len(chunks)} chunks using LangChain")
    return chunks
