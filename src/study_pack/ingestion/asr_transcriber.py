import os
from typing import List, Dict, Any
from openai import OpenAI
from src.study_pack.api.models import SourceType
from src.study_pack.ingestion.metadata_manager import MetadataManager
from src.study_pack.config.settings import settings

class ASRTranscriber:
    """
    Transcribes audio/video files using OpenAI's Whisper API.
    """
    
    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)

    def transcribe(self, file_path: str, lecture_id: str) -> List[Dict[str, Any]]:
        """
        Transcribes an audio file.
        Returns a list containing a single dictionary with content and metadata.
        """
        try:
            with open(file_path, "rb") as audio_file:
                transcript = self.client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    response_format="verbose_json",
                    timestamp_granularities=["segment"]
                )
            
            # We can either return the full text or segments. 
            # For RAG, segments with timestamps are often better, but let's stick to the requested structure.
            # We will return segments as separate chunks if possible, or one big chunk.
            # The user requirement says "convert audio/video to transcript".
            # Let's return segments to allow better timestamp mapping.
            
            results = []
            
            # If verbose_json is used, we get segments
            if hasattr(transcript, 'segments'):
                for segment in transcript.segments:
                    metadata = MetadataManager.create_metadata(
                        lecture_id=lecture_id,
                        source_type=SourceType.ASR,
                        timestamp_start=segment['start'],
                        timestamp_end=segment['end'],
                        extra={"filename": os.path.basename(file_path)}
                    )
                    results.append({
                        "content": segment['text'],
                        "metadata": metadata,
                        "source": os.path.basename(file_path)
                    })
            else:
                # Fallback for simple text response
                metadata = MetadataManager.create_metadata(
                    lecture_id=lecture_id,
                    source_type=SourceType.ASR,
                    extra={"filename": os.path.basename(file_path)}
                )
                results.append({
                    "content": transcript.text,
                    "metadata": metadata,
                    "source": os.path.basename(file_path)
                })

            return results

        except Exception as e:
            print(f"Error transcribing file {file_path}: {e}")
            return []
