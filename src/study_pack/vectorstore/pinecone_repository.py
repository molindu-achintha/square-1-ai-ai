from typing import List, Dict, Any
from src.study_pack.api.models import Chunk, RetrievalResult, Metadata, SourceType
from src.study_pack.vectorstore.pinecone_client import PineconeClient

class PineconeRepository:
    """
    Repository for interacting with Pinecone Vector DB.
    """
    
    def __init__(self):
        self.index = PineconeClient().get_index()

    def upsert_chunks(self, chunks: List[Chunk]):
        """
        Upserts chunks into Pinecone.
        """
        vectors = []
        for chunk in chunks:
            if not chunk.embedding:
                continue
                
            # Flatten metadata for Pinecone (it only supports primitive types)
            # We need to be careful with nested dicts or None values
            meta = {
                "lecture_id": chunk.metadata.lecture_id,
                "source_type": chunk.metadata.source_type.value,
                "chunk_id": chunk.metadata.chunk_id,
                "content": chunk.content, # Storing content in metadata for retrieval
                "source": chunk.source
            }
            
            # Add optional fields if present
            if chunk.metadata.slide_number is not None:
                meta["slide_number"] = chunk.metadata.slide_number
            if chunk.metadata.timestamp_start is not None:
                meta["timestamp_start"] = chunk.metadata.timestamp_start
            if chunk.metadata.timestamp_end is not None:
                meta["timestamp_end"] = chunk.metadata.timestamp_end
            if chunk.metadata.page_number is not None:
                meta["page_number"] = chunk.metadata.page_number
                
            vectors.append({
                "id": chunk.chunk_id,
                "values": chunk.embedding,
                "metadata": meta
            })
            
        # Batch upsert (Pinecone recommends batches of 100 or so)
        batch_size = 100
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i:i + batch_size]
            self.index.upsert(vectors=batch)

    def query(self, query_vector: List[float], top_k: int, lecture_id: str) -> List[RetrievalResult]:
        """
        Queries the vector DB.
        """
        response = self.index.query(
            vector=query_vector,
            top_k=top_k,
            filter={"lecture_id": lecture_id},
            include_metadata=True
        )
        
        results = []
        for match in response.matches:
            meta_dict = match.metadata
            
            # Reconstruct Metadata object
            metadata = Metadata(
                lecture_id=meta_dict.get("lecture_id"),
                source_type=SourceType(meta_dict.get("source_type")),
                chunk_id=meta_dict.get("chunk_id"),
                slide_number=int(meta_dict.get("slide_number")) if meta_dict.get("slide_number") else None,
                timestamp_start=float(meta_dict.get("timestamp_start")) if meta_dict.get("timestamp_start") else None,
                timestamp_end=float(meta_dict.get("timestamp_end")) if meta_dict.get("timestamp_end") else None,
                page_number=int(meta_dict.get("page_number")) if meta_dict.get("page_number") else None,
                extra={"source": meta_dict.get("source")}
            )
            
            results.append(RetrievalResult(
                content=meta_dict.get("content", ""),
                metadata=metadata,
                score=match.score
            ))
            
        return results

    def delete_by_lecture_id(self, lecture_id: str):
        """
        Deletes all vectors for a given lecture_id.
        """
        self.index.delete(filter={"lecture_id": lecture_id})
