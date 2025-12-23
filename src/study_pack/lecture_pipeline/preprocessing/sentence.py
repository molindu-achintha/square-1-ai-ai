"""
Sentence restoration module for the transcript pipeline.
Handles punctuation restoration, sentence splitting, and capitalization.
"""

import re
from typing import List

import nltk
from nltk.tokenize import sent_tokenize


# Download required data on import
nltk.download("punkt", quiet=True)
nltk.download("punkt_tab", quiet=True)


def restore_punctuation(text: str) -> str:
    """Add basic punctuation to unpunctuated text using heuristics."""
    question_starters = [
        "what", "how", "why", "when", "where", "who", "which", "whose",
        "is", "are", "was", "were", "do", "does", "did", "can", "could",
        "would", "should", "will", "have", "has", "had"
    ]
    
    words = text.split()
    if not words:
        return text
    
    result = []
    current_sentence = []
    
    for i, word in enumerate(words):
        current_sentence.append(word)
        is_sentence_end = False
        
        if word[-1] in ".?!":
            is_sentence_end = True
        elif len(current_sentence) >= 5 and i + 1 < len(words):
            next_word = words[i + 1]
            if next_word[0].isupper() and next_word.lower() not in ["i"]:
                is_sentence_end = True
            elif next_word.lower() in question_starters:
                is_sentence_end = True
            elif next_word.lower() in ["so", "and", "but", "or", "however", "therefore"]:
                if len(current_sentence) >= 8:
                    is_sentence_end = True
        elif len(current_sentence) >= 15 and i + 1 < len(words):
            next_word = words[i + 1]
            if next_word.lower() in ["so", "and", "but", "now", "then", "first", "next"]:
                is_sentence_end = True
        
        if is_sentence_end:
            sentence_text = " ".join(current_sentence)
            if sentence_text and sentence_text[-1] not in ".?!":
                first_word = current_sentence[0].lower()
                if first_word in question_starters:
                    sentence_text += "?"
                else:
                    sentence_text += "."
            result.append(sentence_text)
            current_sentence = []
    
    if current_sentence:
        sentence_text = " ".join(current_sentence)
        if sentence_text and sentence_text[-1] not in ".?!":
            sentence_text += "."
        result.append(sentence_text)
    
    return " ".join(result)


def split_sentences(text: str) -> List[str]:
    """Split text into sentences using NLTK."""
    sentences = sent_tokenize(text)
    return [s.strip() for s in sentences if s.strip()]


def capitalize_sentences(text: str) -> str:
    """Ensure proper capitalization at the start of sentences."""
    if not text:
        return text
    
    sentences = split_sentences(text)
    capitalized = []
    for sentence in sentences:
        sentence = sentence.strip()
        if sentence:
            sentence = sentence[0].upper() + sentence[1:]
            capitalized.append(sentence)
    
    return " ".join(capitalized)


def restore_sentences(text: str) -> str:
    """Main entry point for sentence restoration."""
    if not text:
        return text
    
    punctuation_count = sum(1 for c in text if c in ".?!")
    word_count = len(text.split())
    
    if word_count > 0 and punctuation_count / word_count < 0.1:
        text = restore_punctuation(text)
    
    text = capitalize_sentences(text)
    return text
