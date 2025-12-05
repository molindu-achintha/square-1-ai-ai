from typing import List
from src.study_pack.api.models import RetrievalResult

class PromptBuilder:
    """
    Constructs prompts for different generation tasks.
    """
    
    @staticmethod
    def build_context_string(retrieved_chunks: List[RetrievalResult]) -> str:
        context = ""
        for i, chunk in enumerate(retrieved_chunks):
            context += f"Source {i+1} (Type: {chunk.metadata.source_type.value}):\n{chunk.content}\n\n"
        return context

    @staticmethod
    def build_questions_prompt(context: str) -> str:
        return f"""
        You are an expert educational AI. Based on the following lecture content, generate 5 high-quality study questions.
        For each question, provide the answer and a difficulty level (Easy, Medium, Hard).
        
        Lecture Content:
        {context}
        
        Output format (JSON):
        [
            {{
                "question": "...",
                "answer": "...",
                "difficulty": "..."
            }}
        ]
        """

    @staticmethod
    def build_mindmap_prompt(context: str) -> str:
        return f"""
        You are an expert educational AI. Create a hierarchical mind map structure based on the following lecture content.
        The root node should be the main topic of the lecture.
        
        Lecture Content:
        {context}
        
        Output format (JSON):
        {{
            "id": "root",
            "label": "Main Topic",
            "children": [
                {{
                    "id": "1",
                    "label": "Subtopic 1",
                    "children": [...]
                }}
            ]
        }}
        """

    @staticmethod
    def build_research_prompt(context: str) -> str:
        return f"""
        You are an expert educational AI. Based on the lecture content, suggest 3 topics for further research that are related but go beyond the immediate material.
        
        Lecture Content:
        {context}
        
        Output format (JSON):
        [
            {{
                "topic": "...",
                "description": "..."
            }}
        ]
        """
