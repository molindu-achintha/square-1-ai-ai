"""
Linguistic preprocessing module for the transcript pipeline.
Handles tokenization and lemmatization using spaCy.
"""

import re
from typing import List, Optional

import spacy
from nltk.tokenize import sent_tokenize

from .models import Sentence
from .config import PipelineConfig, DEFAULT_CONFIG


# Load spaCy model
nlp = spacy.load("en_core_web_sm")


def tokenize_words(text: str) -> List[str]:
    """Tokenize text into words using spaCy."""
    doc = nlp(text)
    return [token.text for token in doc]


def tokenize_sentences(text: str) -> List[str]:
    """Tokenize text into sentences."""
    return sent_tokenize(text)


def lemmatize(tokens: List[str]) -> List[str]:
    """Lemmatize tokens using spaCy."""
    text = " ".join(tokens)
    doc = nlp(text)
    return [token.lemma_ for token in doc]


def create_sentence(text: str, enable_lemmatization: bool = False) -> Sentence:
    """Create a Sentence object with tokenization and optional lemmatization."""
    tokens = tokenize_words(text)
    
    lemmas = None
    if enable_lemmatization:
        lemmas = lemmatize(tokens)
    
    return Sentence(
        text=text,
        tokens=tokens,
        lemmas=lemmas
    )


def process(text: str, config: Optional[PipelineConfig] = None) -> List[Sentence]:
    """Main entry point for linguistic preprocessing."""
    if config is None:
        config = DEFAULT_CONFIG
    
    sentence_texts = tokenize_sentences(text)
    
    sentences = []
    for sent_text in sentence_texts:
        if sent_text.strip():
            sentence = create_sentence(
                sent_text.strip(),
                enable_lemmatization=config.enable_lemmatization
            )
            sentences.append(sentence)
    
    return sentences
