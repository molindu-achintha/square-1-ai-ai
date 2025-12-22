"""
Sentence restoration module for the transcript pipeline.
Handles punctuation restoration, sentence splitting, and capitalization.
"""

import re
from typing import List, Optional

# Try to import nltk for sentence tokenization
try:
    import nltk
    from nltk.tokenize import sent_tokenize
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False
    print("Warning: nltk not available, using simple sentence splitting")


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


def restore_punctuation(text: str) -> str:
    """
    Add basic punctuation to unpunctuated text using heuristics.
    
    Args:
        text: Input text that may lack punctuation
        
    Returns:
        Text with restored punctuation
    """
    # Question patterns
    question_starters = [
        "what", "how", "why", "when", "where", "who", "which", "whose",
        "is", "are", "was", "were", "do", "does", "did", "can", "could",
        "would", "should", "will", "have", "has", "had"
    ]
    
    # Split into potential sentences by common pause patterns
    # Look for sentence boundaries based on context
    words = text.split()
    
    if not words:
        return text
    
    result = []
    current_sentence = []
    
    for i, word in enumerate(words):
        current_sentence.append(word)
        
        # Check if this could be an end of sentence
        is_sentence_end = False
        
        # Already has ending punctuation
        if word[-1] in ".?!":
            is_sentence_end = True
        
        # Long enough and next word starts with capital or question word
        elif len(current_sentence) >= 5 and i + 1 < len(words):
            next_word = words[i + 1]
            
            # Next word is capitalized (likely new sentence)
            if next_word[0].isupper() and next_word.lower() not in ["i"]:
                is_sentence_end = True
            
            # Next word is a question starter
            elif next_word.lower() in question_starters:
                is_sentence_end = True
            
            # Current sentence seems complete with conjunction coming
            elif next_word.lower() in ["so", "and", "but", "or", "however", "therefore"]:
                if len(current_sentence) >= 8:
                    is_sentence_end = True
        
        # At least 15 words without punctuation, force a break
        elif len(current_sentence) >= 15 and i + 1 < len(words):
            next_word = words[i + 1]
            if next_word.lower() in ["so", "and", "but", "now", "then", "first", "next"]:
                is_sentence_end = True
        
        if is_sentence_end:
            sentence_text = " ".join(current_sentence)
            
            # Add appropriate punctuation if missing
            if sentence_text and sentence_text[-1] not in ".?!":
                # Check if it's a question
                first_word = current_sentence[0].lower()
                if first_word in question_starters:
                    sentence_text += "?"
                else:
                    sentence_text += "."
            
            result.append(sentence_text)
            current_sentence = []
    
    # Handle remaining words
    if current_sentence:
        sentence_text = " ".join(current_sentence)
        if sentence_text and sentence_text[-1] not in ".?!":
            sentence_text += "."
        result.append(sentence_text)
    
    return " ".join(result)


def split_sentences_simple(text: str) -> List[str]:
    """
    Simple sentence splitting using regex.
    Used as fallback when NLTK is not available.
    
    Args:
        text: Input text to split
        
    Returns:
        List of sentence strings
    """
    # Split on sentence-ending punctuation followed by space and capital letter
    pattern = r"(?<=[.!?])\s+(?=[A-Z])"
    sentences = re.split(pattern, text)
    
    # Clean up and filter empty
    sentences = [s.strip() for s in sentences if s.strip()]
    
    return sentences


def split_sentences(text: str) -> List[str]:
    """
    Split text into sentences using NLTK or fallback method.
    
    Args:
        text: Input text to split
        
    Returns:
        List of sentence strings
    """
    if NLTK_AVAILABLE:
        ensure_nltk_data()
        try:
            sentences = sent_tokenize(text)
            return [s.strip() for s in sentences if s.strip()]
        except Exception as e:
            print(f"Warning: NLTK tokenization failed: {e}")
    
    return split_sentences_simple(text)


def capitalize_sentences(text: str) -> str:
    """
    Ensure proper capitalization at the start of sentences.
    
    Args:
        text: Input text
        
    Returns:
        Text with properly capitalized sentences
    """
    if not text:
        return text
    
    # Split into sentences
    sentences = split_sentences(text)
    
    capitalized = []
    for sentence in sentences:
        sentence = sentence.strip()
        if sentence:
            # Capitalize first letter
            sentence = sentence[0].upper() + sentence[1:]
            capitalized.append(sentence)
    
    return " ".join(capitalized)


def restore_sentences(text: str) -> str:
    """
    Main entry point for sentence restoration.
    Combines punctuation restoration and capitalization.
    
    Args:
        text: Input text to restore
        
    Returns:
        Text with restored sentences
    """
    if not text:
        return text
    
    # Restore punctuation first if text lacks it
    punctuation_count = sum(1 for c in text if c in ".?!")
    word_count = len(text.split())
    
    # If very few punctuation marks relative to words, restore them
    if word_count > 0 and punctuation_count / word_count < 0.1:
        text = restore_punctuation(text)
    
    # Capitalize sentences
    text = capitalize_sentences(text)
    
    return text
