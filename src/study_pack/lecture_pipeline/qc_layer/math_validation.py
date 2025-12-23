"""
Math validation module for the QC layer.
Performs formula sanity checks and flags potential errors.
"""

import re
from typing import List, Tuple, Optional

from .config import QCConfig, DEFAULT_QC_CONFIG


def check_derivative_formula(text: str, config: Optional[QCConfig] = None) -> List[str]:
    """Check if derivative statements are mathematically plausible."""
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    flags = []
    text_lower = text.lower()
    
    derivative_pattern = r"derivative of ([x²³⁴\w\(\)]+)\s+is\s+([x²³⁴\d\w\(\)\-\+]+)"
    matches = re.findall(derivative_pattern, text_lower)
    
    for func, result in matches:
        func_norm = func.strip()
        result_norm = result.strip()
        
        if func_norm in config.derivative_rules:
            expected = config.derivative_rules[func_norm].lower()
            if result_norm != expected and result_norm not in expected:
                flags.append(f"POSSIBLE_MATH_ERROR: derivative of {func_norm} stated as {result_norm}, expected {expected}")
    
    return flags


def check_symbol_consistency(text: str) -> List[str]:
    """Check for symbol consistency in math expressions."""
    flags = []
    
    has_word_squared = "squared" in text.lower()
    has_symbol_squared = "²" in text
    
    if has_word_squared and has_symbol_squared:
        flags.append("INCONSISTENT_NOTATION: Mixed 'squared' and '^2' in same text")
    
    open_parens = text.count("(")
    close_parens = text.count(")")
    
    if open_parens != close_parens:
        flags.append(f"UNBALANCED_PARENTHESES: {open_parens} opening, {close_parens} closing")
    
    return flags


def check_equation_structure(text: str) -> List[str]:
    """Check for basic equation structural issues."""
    flags = []
    
    equals_count = text.count("=")
    if equals_count > 2:
        if not re.search(r"=\s*\w+\s*=", text):
            flags.append("COMPLEX_EQUATION: Multiple equals signs detected")
    
    if re.search(r"[\+\-\×\÷]{2,}", text):
        flags.append("INVALID_OPERATOR_SEQUENCE: Consecutive operators detected")
    
    return flags


def validate_math_content(
    text: str,
    subject_tags: List[str],
    config: Optional[QCConfig] = None
) -> Tuple[List[str], List[str]]:
    """Perform all math validation checks."""
    if config is None:
        config = DEFAULT_QC_CONFIG
    
    qc_flags = []
    audit_log = []
    
    if "MATH" not in subject_tags:
        return qc_flags, audit_log
    
    deriv_flags = check_derivative_formula(text, config)
    qc_flags.extend(deriv_flags)
    if deriv_flags:
        audit_log.append("Math validation: derivative formula checked")
    
    symbol_flags = check_symbol_consistency(text)
    qc_flags.extend(symbol_flags)
    
    equation_flags = check_equation_structure(text)
    qc_flags.extend(equation_flags)
    
    if not qc_flags:
        audit_log.append("Math validation: all checks passed")
    
    return qc_flags, audit_log
