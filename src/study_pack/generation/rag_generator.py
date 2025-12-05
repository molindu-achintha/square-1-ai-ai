from openai import OpenAI
from src.study_pack.config.settings import settings

class RAGGenerator:
    """
    Generates content using LLM.
    """
    
    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.LLM_MODEL

    def generate(self, prompt: str) -> str:
        """
        Sends prompt to LLM and returns response.
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful educational assistant. Output valid JSON only."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"Error generating content: {e}")
            return "{}"
