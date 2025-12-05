import json
from typing import Dict, Any, List
from src.study_pack.api.models import GeneratedQuestion, MindMapNode, ResearchSuggestion

class PostProcessor:
    """
    Parses and validates the raw JSON output from the LLM.
    """
    
    @staticmethod
    def process_questions(raw_json: str) -> List[GeneratedQuestion]:
        try:
            data = json.loads(raw_json)
            # Handle case where LLM wraps list in a key like "questions"
            if isinstance(data, dict) and "questions" in data:
                data = data["questions"]
                
            questions = []
            for item in data:
                questions.append(GeneratedQuestion(**item))
            return questions
        except Exception as e:
            print(f"Error processing questions: {e}")
            return []

    @staticmethod
    def process_mind_map(raw_json: str) -> MindMapNode:
        try:
            data = json.loads(raw_json)
            # Handle wrapper
            if "root" in data: # sometimes LLM returns {"root": {...}}
                data = data["root"]
                
            return MindMapNode(**data)
        except Exception as e:
            print(f"Error processing mind map: {e}")
            # Return a dummy root to avoid crashing
            return MindMapNode(id="error", label="Error generating mind map")

    @staticmethod
    def process_research(raw_json: str) -> List[ResearchSuggestion]:
        try:
            data = json.loads(raw_json)
            if isinstance(data, dict) and "suggestions" in data:
                data = data["suggestions"]
                
            suggestions = []
            for item in data:
                suggestions.append(ResearchSuggestion(**item))
            return suggestions
        except Exception as e:
            print(f"Error processing research suggestions: {e}")
            return []
