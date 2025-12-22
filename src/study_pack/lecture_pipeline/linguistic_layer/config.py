"""
Configuration settings for the linguistic layer pipeline.
Centralized configuration for domain normalization, rhetorical patterns, and subject keywords.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Set


@dataclass
class LinguisticConfig:
    """Configuration for the linguistic layer pipeline."""
    
    # Feature flags
    enable_lemmatization: bool = True
    enable_pos_tagging: bool = True
    enable_math_normalization: bool = True
    enable_science_normalization: bool = True
    enable_humanities_processing: bool = True
    
    # Math symbol mappings for spoken to symbolic conversion
    math_superscripts: Dict[str, str] = field(default_factory=lambda: {
        "squared": "²",
        "cubed": "³",
        "to the fourth": "⁴",
        "to the fifth": "⁵",
        "to the power of 2": "²",
        "to the power of 3": "³",
        "to the power of n": "ⁿ"
    })
    
    math_operators: Dict[str, str] = field(default_factory=lambda: {
        "plus": "+",
        "minus": "-",
        "times": "×",
        "multiplied by": "×",
        "divided by": "÷",
        "over": "/",
        "equals": "=",
        "is equal to": "=",
        "not equal to": "≠",
        "less than": "<",
        "greater than": ">",
        "less than or equal to": "≤",
        "greater than or equal to": "≥"
    })
    
    math_functions: Dict[str, str] = field(default_factory=lambda: {
        "square root of": "√",
        "cube root of": "∛",
        "sum of": "Σ",
        "integral of": "∫",
        "partial derivative": "∂",
        "infinity": "∞",
        "pi": "π",
        "theta": "θ",
        "alpha": "α",
        "beta": "β",
        "gamma": "γ",
        "delta": "δ",
        "epsilon": "ε",
        "lambda": "λ",
        "mu": "μ",
        "sigma": "σ",
        "omega": "ω"
    })
    
    # Unit abbreviation mappings
    unit_mappings: Dict[str, str] = field(default_factory=lambda: {
        "meters": "m",
        "meter": "m",
        "centimeters": "cm",
        "centimeter": "cm",
        "kilometers": "km",
        "kilometer": "km",
        "millimeters": "mm",
        "millimeter": "mm",
        "seconds": "s",
        "second": "s",
        "minutes": "min",
        "minute": "min",
        "hours": "h",
        "hour": "h",
        "kilograms": "kg",
        "kilogram": "kg",
        "grams": "g",
        "gram": "g",
        "milligrams": "mg",
        "milligram": "mg",
        "meters per second": "m/s",
        "kilometers per hour": "km/h",
        "meters per second squared": "m/s²",
        "newtons": "N",
        "newton": "N",
        "joules": "J",
        "joule": "J",
        "watts": "W",
        "watt": "W",
        "volts": "V",
        "volt": "V",
        "amperes": "A",
        "ampere": "A",
        "ohms": "Ω",
        "ohm": "Ω",
        "degrees celsius": "°C",
        "degrees fahrenheit": "°F",
        "kelvin": "K"
    })
    
    # Chemical element subscript patterns
    chemical_subscripts: Dict[str, str] = field(default_factory=lambda: {
        "0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄",
        "5": "₅", "6": "₆", "7": "₇", "8": "₈", "9": "₉"
    })
    
    # Rhetorical cue patterns
    definition_cues: List[str] = field(default_factory=lambda: [
        r"is defined as",
        r"refers to",
        r"means that",
        r"can be defined",
        r"we define",
        r"the definition of",
        r"by definition",
        r"is called",
        r"is known as"
    ])
    
    theorem_cues: List[str] = field(default_factory=lambda: [
        r"theorem states",
        r"according to the theorem",
        r"the theorem",
        r"by the theorem",
        r"this theorem",
        r"fundamental theorem"
    ])
    
    proof_cues: List[str] = field(default_factory=lambda: [
        r"we prove",
        r"proof shows",
        r"to prove",
        r"let us prove",
        r"we can show",
        r"it follows that",
        r"therefore",
        r"hence",
        r"thus we have",
        r"q\.e\.d"
    ])
    
    example_cues: List[str] = field(default_factory=lambda: [
        r"for example",
        r"for instance",
        r"let's solve",
        r"let us solve",
        r"consider",
        r"suppose",
        r"as an example",
        r"take the example",
        r"let's look at",
        r"let's consider"
    ])
    
    exercise_cues: List[str] = field(default_factory=lambda: [
        r"try to solve",
        r"your turn",
        r"exercise",
        r"practice problem",
        r"homework",
        r"work on this",
        r"solve this yourself"
    ])
    
    summary_cues: List[str] = field(default_factory=lambda: [
        r"to summarize",
        r"in summary",
        r"in conclusion",
        r"to conclude",
        r"key points",
        r"main takeaways",
        r"to recap",
        r"let's review",
        r"we have learned"
    ])
    
    # Visual reference patterns
    visual_patterns: List[str] = field(default_factory=lambda: [
        r"as you can see",
        r"this graph",
        r"this figure",
        r"this diagram",
        r"this chart",
        r"on the board",
        r"on the screen",
        r"look at this",
        r"looking at",
        r"shown here",
        r"displayed here",
        r"in this image",
        r"this table",
        r"the plot shows"
    ])
    
    # External reference patterns
    textbook_patterns: List[str] = field(default_factory=lambda: [
        r"chapter\s+\d+",
        r"page\s+\d+",
        r"section\s+\d+",
        r"in the textbook",
        r"in your book",
        r"the book says"
    ])
    
    assignment_patterns: List[str] = field(default_factory=lambda: [
        r"exercise\s+\d+",
        r"problem\s+\d+",
        r"problem set",
        r"homework\s+\d+",
        r"assignment\s+\d+",
        r"quiz\s+\d+"
    ])
    
    # Domain keyword sets for subject classification
    math_keywords: Set[str] = field(default_factory=lambda: {
        "derivative", "integral", "equation", "theorem", "function",
        "variable", "coefficient", "polynomial", "matrix", "vector",
        "calculus", "algebra", "geometry", "trigonometry", "limit",
        "sum", "product", "factor", "root", "exponent", "logarithm",
        "sine", "cosine", "tangent", "angle", "perpendicular", "parallel"
    })
    
    physics_keywords: Set[str] = field(default_factory=lambda: {
        "force", "energy", "velocity", "acceleration", "momentum",
        "mass", "gravity", "friction", "motion", "wave", "frequency",
        "amplitude", "electric", "magnetic", "field", "charge", "current",
        "voltage", "resistance", "temperature", "pressure", "thermodynamics"
    })
    
    chemistry_keywords: Set[str] = field(default_factory=lambda: {
        "molecule", "reaction", "element", "compound", "bond", "atom",
        "ion", "electron", "proton", "neutron", "oxidation", "reduction",
        "acid", "base", "solution", "concentration", "titration", "catalyst",
        "equilibrium", "organic", "inorganic", "polymer", "isotope"
    })
    
    biology_keywords: Set[str] = field(default_factory=lambda: {
        "cell", "organism", "dna", "rna", "evolution", "protein",
        "gene", "chromosome", "mutation", "species", "ecosystem",
        "photosynthesis", "respiration", "mitosis", "meiosis", "enzyme",
        "bacteria", "virus", "tissue", "organ", "membrane"
    })
    
    literature_keywords: Set[str] = field(default_factory=lambda: {
        "author", "novel", "poem", "character", "narrative", "plot",
        "theme", "metaphor", "simile", "protagonist", "antagonist",
        "setting", "imagery", "symbolism", "fiction", "prose", "verse",
        "stanza", "alliteration", "irony", "satire", "tragedy", "comedy"
    })
    
    history_keywords: Set[str] = field(default_factory=lambda: {
        "century", "era", "revolution", "civilization", "empire",
        "war", "treaty", "dynasty", "kingdom", "colony", "independence",
        "constitution", "democracy", "monarchy", "republic", "ancient",
        "medieval", "renaissance", "industrial", "modern", "colonial"
    })


# Default configuration instance
DEFAULT_LINGUISTIC_CONFIG = LinguisticConfig()
