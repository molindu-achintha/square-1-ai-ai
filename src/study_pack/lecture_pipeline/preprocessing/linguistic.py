"""
Linguistic preprocessing module for the transcript pipeline.
Handles tokenization and optional lemmatization.
"""

import re
from typing import List, Optional

from .models import Sentence
from .config import PipelineConfig, DEFAULT_CONFIG

# Try to import nltk for tokenization
try:
    import nltk
    from nltk.tokenize import word_tokenize, sent_tokenize
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False

# Try to import spacy for lemmatization
try:
    import spacy
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False


def ensure_nltk_data():
    """Download required NLTK data if not present."""
    if not NLTK_AVAILABLE:
        return
    
    try:
        nltk.data.find("tokenizers/punkt")
    except LookupError:
        try:
            nltk.download("punkt", quiet=True)
        except Exception as e:
            print(f"Warning: Could not download nltk punkt: {e}")


def tokenize_words_simple(text: str) -> List[str]:
    """
    Simple word tokenization using regex.
    Used as fallback when NLTK is not available.
    
    Args:
        text: Input text to tokenize
        
    Returns:
        List of token strings
    """
    # Split on whitespace and punctuation, keeping punctuation as separate tokens
    tokens = re.findall(r"\b\w+\b|[^\w\s]", text)
    return tokens


def tokenize_words(text: str) -> List[str]:
    """
    Tokenize text into words using NLTK or fallback method.
    
    Args:
        text: Input text to tokenize
        
    Returns:
        List of token strings
    """
    if NLTK_AVAILABLE:
        ensure_nltk_data()
        try:
            return word_tokenize(text)
        except Exception as e:
            print(f"Warning: NLTK tokenization failed: {e}")
    
    return tokenize_words_simple(text)


def tokenize_sentences(text: str) -> List[str]:
    """
    Tokenize text into sentences.
    
    Args:
        text: Input text to tokenize
        
    Returns:
        List of sentence strings
    """
    if NLTK_AVAILABLE:
        ensure_nltk_data()
        try:
            return sent_tokenize(text)
        except Exception as e:
            print(f"Warning: NLTK sentence tokenization failed: {e}")
    
    # Fallback: split on sentence-ending punctuation
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in sentences if s.strip()]


_spacy_nlp = None

def get_spacy_model():
    """
    Load spacy model for lemmatization.
    Uses lazy loading to avoid slow startup.
    """
    global _spacy_nlp
    
    if not SPACY_AVAILABLE:
        return None
    
    if _spacy_nlp is None:
        try:
            _spacy_nlp = spacy.load("en_core_web_sm")
        except OSError:
            print("Warning: spacy model en_core_web_sm not found")
            print("Install with: python -m spacy download en_core_web_sm")
            return None
    
    return _spacy_nlp


def lemmatize(tokens: List[str]) -> List[str]:
    """
    Lemmatize a list of tokens using spacy.
    
    Args:
        tokens: List of word tokens
        
    Returns:
        List of lemmas
    """
    nlp = get_spacy_model()
    
    if nlp is None:
        # Fallback: return tokens as-is
        return tokens
    
    # Process tokens
    text = " ".join(tokens)
    doc = nlp(text)
    
    lemmas = [token.lemma_ for token in doc]
    return lemmas


def create_sentence(text: str, enable_lemmatization: bool = False) -> Sentence:
    """
    Create a Sentence object with tokenization and optional lemmatization.
    
    Args:
        text: Sentence text
        enable_lemmatization: Whether to compute lemmas
        
    Returns:
        Sentence object with tokens and optional lemmas
    """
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
    """
    Main entry point for linguistic preprocessing.
    Tokenizes text into sentences and words, with optional lemmatization.
    
    Args:
        text: Input text to process
        config: Pipeline configuration
        
    Returns:
        List of Sentence objects
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    # Tokenize into sentences
    sentence_texts = tokenize_sentences(text)
    
    # Create Sentence objects for each
    sentences = []
    for sent_text in sentence_texts:
        if sent_text.strip():
            sentence = create_sentence(
                sent_text.strip(),
                enable_lemmatization=config.enable_lemmatization
            )
            sentences.append(sentence)
    
    return sentences
