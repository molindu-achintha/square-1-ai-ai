from typing import List, Dict, Any
from src.study_pack.api.models import RetrievalResult

class HallucinationChecker:
    """
    Performs simple rule-based checks to detect potential hallucinations.
    """
    
    @staticmethod
    def check(generated_content: str, retrieved_chunks: List[RetrievalResult]) -> List[str]:
        """
        Checks for potential hallucinations.
        Returns a list of warnings.
        """
        warnings = []
        
        # Keyword Overlap Check
        ####
        
        # Combine all chunk content
        source_text = " ".join([chunk.content.lower() for chunk in retrieved_chunks])
        
        if not generated_content or len(generated_content) < 10:
            warnings.append("Generated content is too short or empty.")
            
        # Citation Check 
        ####
        
        # Out-of-domain check
        ####

        return warnings



## This code is not completed yet.....