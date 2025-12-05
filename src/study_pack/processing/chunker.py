from typing import List
from src.study_pack.api.models import Chunk, Metadata
from src.study_pack.config.settings import settings
import re

class Chunker:
    """
    Implements hybrid chunking: Semantic splitting followed by fixed-size windowing.
    """
    
    def __init__(self):
        self.chunk_size = settings.CHUNK_SIZE
        self.chunk_overlap = settings.CHUNK_OVERLAP

    def chunk(self, content: str, base_metadata: Metadata, source: str) -> List[Chunk]:
        """
        Splits content into chunks.
        """
        # 1. Semantic Splitting (by headings or double newlines)
        # Simple heuristic: split by double newlines which usually indicate paragraphs or sections
        semantic_sections = re.split(r'\n\n+', content)
        
        chunks = []
        
        for section in semantic_sections:
            section = section.strip()
            if not section:
                continue
                
            # 2. Fixed-size windowing on each semantic section
            if len(section) <= self.chunk_size:
                chunks.append(self._create_chunk(section, base_metadata, source))
            else:
                # Sliding window
                start = 0
                while start < len(section):
                    end = min(start + self.chunk_size, len(section))
                    
                    # Try to find a space to break at to avoid cutting words
                    if end < len(section):
                        # Look for last space in the window
                        last_space = section.rfind(' ', start, end)
                        if last_space != -1 and last_space > start:
                            end = last_space
                            
                    chunk_text = section[start:end].strip()
                    if chunk_text:
                        chunks.append(self._create_chunk(chunk_text, base_metadata, source))
                    
                    start += (self.chunk_size - self.chunk_overlap)
                    
        return chunks

    def _create_chunk(self, content: str, base_metadata: Metadata, source: str) -> Chunk:
        # Clone metadata to avoid shared reference issues if we modify it later
        # Pydantic copy
        new_metadata = base_metadata.model_copy(deep=True)
        # We need a new unique chunk_id for each chunk, but the base metadata has one.
        # Ideally, the base metadata passed here shouldn't have a chunk_id yet, or we overwrite it.
        # But our Metadata model requires chunk_id.
        # Let's generate a new suffix or just new ID.
        import uuid
        new_metadata.chunk_id = str(uuid.uuid4())
        
        return Chunk(
            chunk_id=new_metadata.chunk_id,
            lecture_id=new_metadata.lecture_id,
            content=content,
            source=source,
            metadata=new_metadata
        )
