from typing import List
from src.study_pack.api.models import RetrievalResult
from src.study_pack.processing.embedder import Embedder
from src.study_pack.vectorstore.pinecone_repository import PineconeRepository

class Retriever:
    """
    Orchestrates retrieval of relevant chunks.
    """
    
    def __init__(self):
        self.embedder = Embedder()
        self.repository = PineconeRepository()

    def retrieve(self, query: str, lecture_id: str, top_k: int = 5) -> List[RetrievalResult]:
        """
        Retrieves relevant chunks for a query within a specific lecture.
        """
        # 1. Embed query
        query_vector = self.embedder.embed_text(query)
        
        # 2. Query Vector DB
        results = self.repository.query(query_vector, top_k, lecture_id)
        
        return results
