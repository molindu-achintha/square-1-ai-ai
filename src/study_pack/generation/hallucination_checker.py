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
        
        # 1. Keyword Overlap Check
        # Check if key terms in the generated content appear in the retrieved chunks.
        # This is a very naive check.
        
        # Combine all chunk content
        source_text = " ".join([chunk.content.lower() for chunk in retrieved_chunks])
        
        # We can't easily check every word, but we can check if the generated content 
        # seems to be completely disjoint.
        # For this exercise, let's just check if the generated content is empty or too short.
        if not generated_content or len(generated_content) < 10:
            warnings.append("Generated content is too short or empty.")
            
        # 2. Citation Check (if we enforced citations in prompt)
        # The current prompt doesn't strictly enforce [Source X] citations, 
        # but if it did, we would regex for them and verify they exist in retrieved_chunks.
        
        # 3. Out-of-domain check
        # Hard to do without a classifier, but we can check for phrases like "I don't know" 
        # or "not mentioned in the text" if the model refuses.
        if "I don't know" in generated_content or "not provided in the context" in generated_content:
             warnings.append("Model indicates it may not have enough information.")

        return warnings
