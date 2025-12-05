import pytesseract
from PIL import Image
from typing import List, Dict, Any
import os
from src.study_pack.api.models import SourceType
from src.study_pack.ingestion.metadata_manager import MetadataManager

class OCRExtractor:
    """
    Extracts text from images (slides, diagrams) using OCR.
    """
    
    def __init__(self):
        # Ensure tesseract is available in path or configured
        pass

    def extract(self, file_path: str, lecture_id: str, slide_number: int = None) -> List[Dict[str, Any]]:
        """
        Extracts text from an image file.
        Returns a list containing a single dictionary with content and metadata.
        """
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            
            # Basic cleaning of empty lines
            text = "\n".join([line for line in text.split('\n') if line.strip()])
            
            if not text:
                return []

            metadata = MetadataManager.create_metadata(
                lecture_id=lecture_id,
                source_type=SourceType.OCR,
                slide_number=slide_number,
                extra={"filename": os.path.basename(file_path)}
            )

            return [{
                "content": text,
                "metadata": metadata,
                "source": os.path.basename(file_path)
            }]

        except Exception as e:
            print(f"Error extracting text from image {file_path}: {e}")
            return []
