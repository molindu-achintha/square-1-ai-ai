"""
Linguistic processing module for the linguistic layer pipeline.
Handles tokenization, lemmatization, and POS tagging.
"""

import re
from typing import List, Tuple, Optional

from .models import EnrichedSentence
from .config import LinguisticConfig, DEFAULT_LINGUISTIC_CONFIG

# Try to import nltk
try:
    import nltk
    from nltk.tokenize import word_tokenize, sent_tokenize
    from nltk.stem import WordNetLemmatizer
    from nltk import pos_tag
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False
    print("Warning: nltk not available, using simple processing")

# Try to import spacy
try:
    import spacy
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False


_nltk_initialized = False
_spacy_nlp = None


def ensure_nltk_data():
    """Download required NLTK data if not present."""
    global _nltk_initialized
    
    if not NLTK_AVAILABLE or _nltk_initialized:
        return
    
    resources = [
        ("tokenizers/punkt", "punkt"),
        ("taggers/averaged_perceptron_tagger", "averaged_perceptron_tagger"),
        ("corpora/wordnet", "wordnet"),
        ("corpora/omw-1.4", "omw-1.4")
    ]
    
    for path, name in resources:
        try:
            nltk.data.find(path)
        except LookupError:
            try:
                nltk.download(name, quiet=True)
            except Exception as e:
                print(f"Warning: Could not download nltk {name}: {e}")
    
    _nltk_initialized = True


def get_spacy_model():
    """Load spacy model for advanced NLP."""
    global _spacy_nlp
    
    if not SPACY_AVAILABLE:
        return None
    
    if _spacy_nlp is None:
        try:
            _spacy_nlp = spacy.load("en_core_web_sm")
        except OSError:
            print("Warning: spacy model en_core_web_sm not found")
            return None
    
    return _spacy_nlp


def tokenize_words_simple(text: str) -> List[str]:
    """
    Simple word tokenization using regex.
    Used as fallback when NLTK is not available.
    
    Args:
        text: Input text to tokenize
        
    Returns:
        List of token strings
    """
    tokens = re.findall(r"\b\w+\b|[^\w\s]", text)
    return tokens


def tokenize_words(text: str) -> List[str]:
    """
    Tokenize text into words.
    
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


def lemmatize_tokens(tokens: List[str]) -> List[str]:
    """
    Lemmatize a list of tokens using NLTK WordNetLemmatizer.
    
    Args:
        tokens: List of word tokens
        
    Returns:
        List of lemmas
    """
    if not NLTK_AVAILABLE:
        return tokens
    
    ensure_nltk_data()
    
    try:
        lemmatizer = WordNetLemmatizer()
        lemmas = [lemmatizer.lemmatize(token.lower()) for token in tokens]
        return lemmas
    except Exception as e:
        print(f"Warning: Lemmatization failed: {e}")
        return tokens


def get_pos_tags(tokens: List[str]) -> List[str]:
    """
    Get POS tags for tokens using NLTK.
    
    Args:
        tokens: List of word tokens
        
    Returns:
        List of POS tag strings
    """
    if not NLTK_AVAILABLE:
        return ["UNK"] * len(tokens)
    
    ensure_nltk_data()
    
    try:
        tagged = pos_tag(tokens)
        return [tag for _, tag in tagged]
    except Exception as e:
        print(f"Warning: POS tagging failed: {e}")
        return ["UNK"] * len(tokens)


def process_with_spacy(text: str) -> Tuple[List[str], List[str], List[str]]:
    """
    Process text with spacy for tokens, lemmas, and POS tags.
    
    Args:
        text: Input text to process
        
    Returns:
        Tuple of (tokens, lemmas, pos_tags)
    """
    nlp = get_spacy_model()
    
    if nlp is None:
        tokens = tokenize_words(text)
        lemmas = lemmatize_tokens(tokens)
        pos_tags = get_pos_tags(tokens)
        return tokens, lemmas, pos_tags
    
    doc = nlp(text)
    tokens = [token.text for token in doc]
    lemmas = [token.lemma_ for token in doc]
    pos_tags = [token.pos_ for token in doc]
    
    return tokens, lemmas, pos_tags


def process_sentence(
    sentence_text: str,
    config: Optional[LinguisticConfig] = None
) -> EnrichedSentence:
    """
    Process a single sentence with full linguistic analysis.
    
    Args:
        sentence_text: Sentence text to process
        config: Linguistic configuration
        
    Returns:
        EnrichedSentence with tokens, lemmas, and POS tags
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    # Get tokens using preferred method
    if SPACY_AVAILABLE and get_spacy_model() is not None:
        tokens, lemmas, pos_tags = process_with_spacy(sentence_text)
    else:
        tokens = tokenize_words(sentence_text)
        
        if config.enable_lemmatization:
            lemmas = lemmatize_tokens(tokens)
        else:
            lemmas = []
        
        if config.enable_pos_tagging:
            pos_tags = get_pos_tags(tokens)
        else:
            pos_tags = []
    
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
    """
    Process multiple sentences with linguistic analysis.
    
    Args:
        sentences: List of sentence texts
        config: Linguistic configuration
        
    Returns:
        List of EnrichedSentence objects
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    return [process_sentence(s, config) for s in sentences]


def aggregate_chunk_tokens(sentences: List[EnrichedSentence]) -> Tuple[List[str], List[str], List[str]]:
    """
    Aggregate tokens, lemmas, and POS tags from all sentences in a chunk.
    
    Args:
        sentences: List of EnrichedSentence objects
        
    Returns:
        Tuple of (all_tokens, all_lemmas, all_pos_tags)
    """
    all_tokens = []
    all_lemmas = []
    all_pos_tags = []
    
    for sentence in sentences:
        all_tokens.extend(sentence.tokens)
        all_lemmas.extend(sentence.lemmas)
        all_pos_tags.extend(sentence.pos_tags)
    
    return all_tokens, all_lemmas, all_pos_tags
