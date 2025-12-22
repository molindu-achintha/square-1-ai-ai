"""
Subject normalization module for the linguistic layer pipeline.
Handles domain-specific text normalization for math, science, and humanities.
"""

import re
from typing import Optional, List, Tuple, Dict

from .config import LinguisticConfig, DEFAULT_LINGUISTIC_CONFIG


def normalize_math_expressions(text: str, config: Optional[LinguisticConfig] = None) -> str:
    """
    Convert spoken math expressions into symbolic notation.
    
    Args:
        text: Input text with spoken math
        config: Linguistic configuration
        
    Returns:
        Text with symbolic math notation
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    result = text
    
    # Apply superscript conversions (longer patterns first)
    superscripts_sorted = sorted(
        config.math_superscripts.items(),
        key=lambda x: len(x[0]),
        reverse=True
    )
    
    for spoken, symbol in superscripts_sorted:
        # Match variable followed by superscript phrase
        pattern = r"(\w)\s+" + re.escape(spoken)
        result = re.sub(pattern, r"\1" + symbol, result, flags=re.IGNORECASE)
    
    # Apply operator conversions
    operators_sorted = sorted(
        config.math_operators.items(),
        key=lambda x: len(x[0]),
        reverse=True
    )
    
    for spoken, symbol in operators_sorted:
        pattern = r"\b" + re.escape(spoken) + r"\b"
        result = re.sub(pattern, f" {symbol} ", result, flags=re.IGNORECASE)
    
    # Apply function and symbol conversions
    functions_sorted = sorted(
        config.math_functions.items(),
        key=lambda x: len(x[0]),
        reverse=True
    )
    
    for spoken, symbol in functions_sorted:
        pattern = r"\b" + re.escape(spoken) + r"\b"
        result = re.sub(pattern, symbol, result, flags=re.IGNORECASE)
    
    # Clean up extra spaces
    result = re.sub(r"\s+", " ", result).strip()
    
    return result


def normalize_fractions(text: str) -> str:
    """
    Normalize spoken fractions to symbolic notation.
    
    Args:
        text: Input text with spoken fractions
        
    Returns:
        Text with fraction notation
    """
    # Common fraction patterns
    patterns = [
        (r"one half", "½"),
        (r"one third", "⅓"),
        (r"two thirds", "⅔"),
        (r"one fourth", "¼"),
        (r"three fourths", "¾"),
        (r"one quarter", "¼"),
        (r"three quarters", "¾"),
        (r"one fifth", "⅕"),
        (r"two fifths", "⅖"),
        (r"(\w+)\s+over\s+(\w+)", r"\1/\2"),
        (r"(\d+)\s+divided by\s+(\d+)", r"\1/\2")
    ]
    
    result = text
    for pattern, replacement in patterns:
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    
    return result


def normalize_units(text: str, config: Optional[LinguisticConfig] = None) -> str:
    """
    Convert spoken units to abbreviated notation.
    
    Args:
        text: Input text with spoken units
        config: Linguistic configuration
        
    Returns:
        Text with abbreviated units
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    result = text
    
    # Sort by length to match longer phrases first
    units_sorted = sorted(
        config.unit_mappings.items(),
        key=lambda x: len(x[0]),
        reverse=True
    )
    
    for spoken, abbrev in units_sorted:
        # Match unit name preceded by a number
        pattern = r"(\d+(?:\.\d+)?)\s*" + re.escape(spoken) + r"\b"
        result = re.sub(pattern, r"\1 " + abbrev, result, flags=re.IGNORECASE)
        
        # Also match standalone unit
        pattern = r"\b" + re.escape(spoken) + r"\b"
        result = re.sub(pattern, abbrev, result, flags=re.IGNORECASE)
    
    return result


def normalize_chemical_formulas(text: str, config: Optional[LinguisticConfig] = None) -> str:
    """
    Convert chemical formulas to use subscript notation.
    
    Args:
        text: Input text with chemical formulas
        config: Linguistic configuration
        
    Returns:
        Text with subscript notation for chemicals
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    # Pattern for chemical formulas like H2O, CO2, NaCl
    def replace_subscripts(match):
        formula = match.group(0)
        result = ""
        for char in formula:
            if char.isdigit():
                result += config.chemical_subscripts.get(char, char)
            else:
                result += char
        return result
    
    # Match chemical formula patterns
    pattern = r"\b([A-Z][a-z]?(?:\d)?)+\b"
    
    # Find potential formulas and convert numbers to subscripts
    result = text
    
    # Common chemical formulas
    common_formulas = [
        "H2O", "CO2", "O2", "N2", "H2", "CH4", "NH3", "H2SO4",
        "HCl", "NaOH", "NaCl", "CaCO3", "C6H12O6"
    ]
    
    for formula in common_formulas:
        if formula in result:
            subscripted = ""
            for char in formula:
                if char.isdigit():
                    subscripted += config.chemical_subscripts.get(char, char)
                else:
                    subscripted += char
            result = result.replace(formula, subscripted)
    
    return result


def detect_stepwise_procedure(text: str) -> List[str]:
    """
    Detect stepwise procedure markers in text.
    
    Args:
        text: Input text to analyze
        
    Returns:
        List of detected step markers
    """
    step_patterns = [
        r"first(?:ly)?[\s,]",
        r"second(?:ly)?[\s,]",
        r"third(?:ly)?[\s,]",
        r"then[\s,]",
        r"next[\s,]",
        r"after that[\s,]",
        r"finally[\s,]",
        r"step\s+\d+",
        r"stage\s+\d+"
    ]
    
    text_lower = text.lower()
    markers = []
    
    for pattern in step_patterns:
        matches = re.findall(pattern, text_lower)
        markers.extend(matches)
    
    return markers


def extract_quotes(text: str) -> List[Tuple[str, int, int]]:
    """
    Extract quoted text from content.
    
    Args:
        text: Input text with potential quotes
        
    Returns:
        List of tuples (quote_text, start_pos, end_pos)
    """
    quotes = []
    
    # Pattern for double quotes
    double_quote_pattern = r'"([^"]+)"'
    for match in re.finditer(double_quote_pattern, text):
        quotes.append((match.group(1), match.start(), match.end()))
    
    # Pattern for single quotes
    single_quote_pattern = r"'([^']+)'"
    for match in re.finditer(single_quote_pattern, text):
        if len(match.group(1)) > 3:
            quotes.append((match.group(1), match.start(), match.end()))
    
    return quotes


def detect_author_references(text: str) -> List[str]:
    """
    Detect author name mentions in text.
    
    Args:
        text: Input text to analyze
        
    Returns:
        List of detected author references
    """
    # Patterns for author mentions
    author_patterns = [
        r"according to\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
        r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s+(?:wrote|said|argued|claimed)",
        r"(?:author|writer|poet)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
        r"([A-Z][a-z]+)'s\s+(?:work|novel|poem|book|essay)"
    ]
    
    authors = []
    for pattern in author_patterns:
        matches = re.findall(pattern, text)
        authors.extend(matches)
    
    return list(set(authors))


def normalize_science_text(text: str, config: Optional[LinguisticConfig] = None) -> str:
    """
    Apply all science-related normalizations.
    
    Args:
        text: Input text to normalize
        config: Linguistic configuration
        
    Returns:
        Normalized text
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    result = text
    result = normalize_units(result, config)
    result = normalize_chemical_formulas(result, config)
    
    return result


def normalize_math_text(text: str, config: Optional[LinguisticConfig] = None) -> str:
    """
    Apply all math-related normalizations.
    
    Args:
        text: Input text to normalize
        config: Linguistic configuration
        
    Returns:
        Normalized text
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    result = text
    result = normalize_math_expressions(result, config)
    result = normalize_fractions(result)
    
    return result


def normalize_text_by_domain(
    text: str,
    domain: str,
    config: Optional[LinguisticConfig] = None
) -> str:
    """
    Apply domain-specific normalization based on detected subject.
    
    Args:
        text: Input text to normalize
        domain: Detected domain (MATH, PHYSICS, CHEMISTRY, etc.)
        config: Linguistic configuration
        
    Returns:
        Normalized text
    """
    if config is None:
        config = DEFAULT_LINGUISTIC_CONFIG
    
    result = text
    
    if domain in ["MATH", "PHYSICS"]:
        if config.enable_math_normalization:
            result = normalize_math_text(result, config)
    
    if domain in ["PHYSICS", "CHEMISTRY", "BIOLOGY"]:
        if config.enable_science_normalization:
            result = normalize_science_text(result, config)
    
    return result
