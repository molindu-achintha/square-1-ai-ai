"""
Configuration settings for the QC layer pipeline.
Contains domain dictionaries, thresholds, and correction patterns.
"""

from dataclasses import dataclass, field
from typing import Dict, Set, List


@dataclass
class QCConfig:
    """Configuration for the QC layer pipeline."""
    
    # Common ASR misspellings and corrections
    common_corrections: Dict[str, str] = field(default_factory=lambda: {
        # Math terms
        "derivitive": "derivative",
        "derivitave": "derivative",
        "intergral": "integral",
        "integretion": "integration",
        "equasion": "equation",
        "polynominal": "polynomial",
        "coefficent": "coefficient",
        "algebric": "algebraic",
        "mathmatics": "mathematics",
        "multipication": "multiplication",
        "substract": "subtract",
        "caculate": "calculate",
        "calulate": "calculate",
        "therom": "theorem",
        "theorom": "theorem",
        "hypothenus": "hypotenuse",
        "paralell": "parallel",
        "perpindicular": "perpendicular",
        "asymtote": "asymptote",
        "parabala": "parabola",
        "logarithim": "logarithm",
        "expondent": "exponent",
        # Physics terms
        "velosity": "velocity",
        "accelaration": "acceleration",
        "accelleration": "acceleration",
        "momentem": "momentum",
        "thermodymanics": "thermodynamics",
        "electicity": "electricity",
        # Chemistry terms
        "molocule": "molecule",
        "molecue": "molecule",
        "reation": "reaction",
        "equillibrium": "equilibrium",
        "catalist": "catalyst",
        # General academic
        "defintion": "definition",
        "explaination": "explanation",
        "discusion": "discussion",
        "analysys": "analysis",
        "occured": "occurred",
        "refered": "referred",
    })
    
    # Domain-specific preserved terms (don't correct these)
    preserved_terms: Set[str] = field(default_factory=lambda: {
        "dx", "dy", "dz", "dt", "df",  # Differentials
        "sin", "cos", "tan", "log", "ln", "exp",  # Functions
        "pi", "theta", "alpha", "beta", "gamma", "delta",  # Greek
        "NaCl", "H2O", "CO2", "O2", "N2",  # Chemical formulas
    })
    
    # Known math derivative patterns for validation
    derivative_rules: Dict[str, str] = field(default_factory=lambda: {
        "x²": "2x",
        "x³": "3x²",
        "x⁴": "4x³",
        "sin(x)": "cos(x)",
        "cos(x)": "-sin(x)",
        "eˣ": "eˣ",
        "ln(x)": "1/x",
    })
    
    # ASR repeated word patterns
    repeated_word_threshold: int = 2
    
    # Confidence thresholds
    low_confidence_threshold: float = 0.65
    boost_on_correction: float = 0.05
    penalty_on_flag: float = 0.1
    
    # Quality scoring weights
    spelling_weight: float = 0.3
    consistency_weight: float = 0.3
    confidence_weight: float = 0.4
    
    # Rhetorical role cue requirements
    definition_cues: List[str] = field(default_factory=lambda: [
        "is defined", "refers to", "means", "is called"
    ])
    
    example_cues: List[str] = field(default_factory=lambda: [
        "example", "consider", "let's", "suppose"
    ])
    
    # Spoken math to symbol mappings for normalization
    spoken_math_patterns: Dict[str, str] = field(default_factory=lambda: {
        r"\bx square\b": "x²",
        r"\bx squared\b": "x²",
        r"\bx cubed\b": "x³",
        r"\bx cube\b": "x³",
        r"\btwo x\b": "2x",
        r"\bthree x\b": "3x",
        r"\bfour x\b": "4x",
        r"\bfive x\b": "5x",
        r"\bplus\b": "+",
        r"\bminus\b": "-",
        r"\btimes\b": "×",
        r"\bdivided by\b": "÷",
        r"\bequals\b": "=",
    })


DEFAULT_QC_CONFIG = QCConfig()
