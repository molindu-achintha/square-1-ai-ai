from typing import List, Dict, Any
import os
from pdfminer.high_level import extract_pages
from pdfminer.layout import LTTextContainer
from src.study_pack.api.models import SourceType
from src.study_pack.ingestion.metadata_manager import MetadataManager

class PDFExtractor:
    """
    Extracts structured text from PDFs using pdfminer.six.
    """
    
    def extract(self, file_path: str, lecture_id: str) -> List[Dict[str, Any]]:
        """
        Extracts text from a PDF file, page by page.
        """
        results = []
        try:
            for page_layout in extract_pages(file_path):
                page_number = page_layout.pageid
                page_text = ""
                
                for element in page_layout:
                    if isinstance(element, LTTextContainer):
                        page_text += element.get_text()
                
                # Clean up basic whitespace
                page_text = page_text.strip()
                
                if page_text:
                    metadata = MetadataManager.create_metadata(
                        lecture_id=lecture_id,
                        source_type=SourceType.PDF,
                        page_number=page_number,
                        extra={"filename": os.path.basename(file_path)}
                    )
                    
                    results.append({
                        "content": page_text,
                        "metadata": metadata,
                        "source": os.path.basename(file_path)
                    })
                    
            return results

        except Exception as e:
            print(f"Error extracting text from PDF {file_path}: {e}")
            return []
