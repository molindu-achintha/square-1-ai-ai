"""
Configuration settings for the annotation layer pipeline.
Contains patterns for rhetorical roles, visual references, and domain concepts.
"""

from dataclasses import dataclass, field
from typing import List, Set, Dict


@dataclass
class AnnotationConfig:
    """Configuration for the annotation layer pipeline."""
    
    # Rhetorical role cue patterns
    definition_cues: List[str] = field(default_factory=lambda: [
        r"is defined as",
        r"refers to",
        r"we define",
        r"means that",
        r"can be defined",
        r"the definition of",
        r"is called"
    ])
    
    theorem_cues: List[str] = field(default_factory=lambda: [
        r"theorem states",
        r"according to (?:the )?theorem",
        r"fundamental theorem",
        r"theorem shows"
    ])
    
    proof_cues: List[str] = field(default_factory=lambda: [
        r"we prove",
        r"to prove",
        r"proof shows",
        r"let us prove",
        r"it follows that",
        r"q\.?e\.?d"
    ])
    
    example_cues: List[str] = field(default_factory=lambda: [
        r"for example",
        r"for instance",
        r"let['']?s solve",
        r"let['']?s calculate",
        r"consider (?:the case|this)",
        r"an example",
        r"as an example"
    ])
    
    exercise_cues: List[str] = field(default_factory=lambda: [
        r"try (?:this|to solve)",
        r"your turn",
        r"exercise",
        r"practice problem",
        r"work on this"
    ])
    
    explanation_cues: List[str] = field(default_factory=lambda: [
        r"notice (?:how|that)",
        r"the reason is",
        r"because",
        r"this means",
        r"intuitively",
        r"in other words",
        r"think of it as"
    ])
    
    summary_cues: List[str] = field(default_factory=lambda: [
        r"to summarize",
        r"in summary",
        r"in conclusion",
        r"key (?:points|takeaways)",
        r"to recap",
        r"we(?:'ve)? learned"
    ])
    
    # Visual reference patterns
    visual_patterns: List[str] = field(default_factory=lambda: [
        r"as you can see",
        r"(?:on|look at) the (?:board|screen|slide)",
        r"this (?:graph|figure|diagram|chart|table)",
        r"shown (?:here|on)",
        r"look(?:ing)? at (?:this|the)",
        r"I['']?ll write",
        r"let me draw",
        r"the (?:plot|diagram) shows"
    ])
    
    # External reference patterns
    textbook_patterns: List[str] = field(default_factory=lambda: [
        r"chapter\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten)",
        r"page\s+(\d+)",
        r"section\s+(\d+(?:\.\d+)?)",
        r"(?:in|see) the (?:textbook|book)"
    ])
    
    assignment_patterns: List[str] = field(default_factory=lambda: [
        r"(?:exercise|problem)\s+(\d+)",
        r"homework\s+(\d+)?",
        r"problem set\s+(\d+)?",
        r"assignment"
    ])
    
    resource_patterns: List[str] = field(default_factory=lambda: [
        r"(?:uploaded|posted) (?:on|to)",
        r"online (?:resource|material)",
        r"(?:PDF|handout)",
        r"(?:website|link)"
    ])
    
    # Domain concept dictionaries
    math_concepts: Set[str] = field(default_factory=lambda: {
        "derivative", "integral", "function", "equation", "theorem",
        "proof", "limit", "variable", "coefficient", "polynomial",
        "matrix", "vector", "calculus", "algebra", "geometry",
        "trigonometry", "sine", "cosine", "tangent", "exponent",
        "logarithm", "factorial", "series", "sequence", "convergence"
    })
    
    physics_concepts: Set[str] = field(default_factory=lambda: {
        "force", "energy", "velocity", "acceleration", "momentum",
        "mass", "gravity", "friction", "newton", "wave", "frequency",
        "amplitude", "electric", "magnetic", "field", "charge",
        "current", "voltage", "resistance", "thermodynamics"
    })
    
    chemistry_concepts: Set[str] = field(default_factory=lambda: {
        "molecule", "reaction", "element", "compound", "bond",
        "atom", "ion", "electron", "proton", "neutron", "oxidation",
        "acid", "base", "solution", "catalyst", "equilibrium"
    })
    
    biology_concepts: Set[str] = field(default_factory=lambda: {
        "cell", "organism", "dna", "rna", "evolution", "protein",
        "gene", "chromosome", "mutation", "species", "ecosystem",
        "photosynthesis", "respiration", "mitosis", "enzyme"
    })
    
    literature_concepts: Set[str] = field(default_factory=lambda: {
        "author", "novel", "poem", "character", "narrative", "plot",
        "theme", "metaphor", "simile", "protagonist", "antagonist",
        "imagery", "symbolism", "irony", "satire"
    })
    
    # Confidence thresholds
    low_confidence_threshold: float = 0.7
    ambiguous_phrases: List[str] = field(default_factory=lambda: [
        "this figure", "this one", "that thing", "over here"
    ])
    
    # Feature flags
    enable_embeddings: bool = False
    flag_low_confidence: bool = True


# Default configuration instance
DEFAULT_ANNOTATION_CONFIG = AnnotationConfig()
