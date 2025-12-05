from typing import List
from openai import OpenAI
import numpy as np
from src.study_pack.config.settings import settings

class Embedder:
    """
    Generates embeddings using OpenAI's API.
    """
    
    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.EMBEDDING_MODEL

    def embed_text(self, text: str) -> List[float]:
        """
        Embeds a single string.
        """
        text = text.replace("\n", " ")
        return self.client.embeddings.create(input=[text], model=self.model).data[0].embedding

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Embeds a batch of strings.
        """
        # OpenAI has a limit on batch size, but for simplicity we assume reasonable batch sizes here.
        # In production, you'd batch this further if texts list is huge.
        clean_texts = [t.replace("\n", " ") for t in texts]
        response = self.client.embeddings.create(input=clean_texts, model=self.model)
        return [data.embedding for data in response.data]
