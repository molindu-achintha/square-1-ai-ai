import uuid
from typing import Optional, Dict, Any
from src.study_pack.api.models import Metadata, SourceType

class MetadataManager:
    """
    Helper class to generate standardized metadata for chunks.
    """
    
    @staticmethod
    def create_metadata(
        lecture_id: str,
        source_type: SourceType,
        slide_number: Optional[int] = None,
        timestamp_start: Optional[float] = None,
        timestamp_end: Optional[float] = None,
        page_number: Optional[int] = None,
        extra: Optional[Dict[str, Any]] = None
    ) -> Metadata:
        """
        Creates a Metadata object with a unique chunk_id.
        """
        return Metadata(
            lecture_id=lecture_id,
            source_type=source_type,
            chunk_id=str(uuid.uuid4()),
            slide_number=slide_number,
            timestamp_start=timestamp_start,
            timestamp_end=timestamp_end,
            page_number=page_number,
            extra=extra or {}
        )
