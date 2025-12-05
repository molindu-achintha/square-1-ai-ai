from typing import List, Dict, Any
import os
from src.study_pack.api.models import StudyPackResponse, SourceType
from src.study_pack.ingestion.ocr_extractor import OCRExtractor
from src.study_pack.ingestion.asr_transcriber import ASRTranscriber
from src.study_pack.ingestion.pdf_extractor import PDFExtractor
from src.study_pack.processing.text_cleaner import TextCleaner
from src.study_pack.processing.chunker import Chunker
from src.study_pack.processing.embedder import Embedder
from src.study_pack.vectorstore.pinecone_repository import PineconeRepository
from src.study_pack.retrieval.retriever import Retriever
from src.study_pack.generation.prompt_builder import PromptBuilder
from src.study_pack.generation.rag_generator import RAGGenerator
from src.study_pack.generation.hallucination_checker import HallucinationChecker
from src.study_pack.generation.postprocessor import PostProcessor

class RAGService:
    """
    Main service class for the Ed-Tech RAG pipeline.
    """
    
    def __init__(self):
        # Ingestion
        self.ocr = OCRExtractor()
        self.asr = ASRTranscriber()
        self.pdf = PDFExtractor()
        
        # Processing
        self.cleaner = TextCleaner()
        self.chunker = Chunker()
        self.embedder = Embedder()
        
        # Storage
        self.repository = PineconeRepository()
        
        # Retrieval & Generation
        self.retriever = Retriever()
        self.prompt_builder = PromptBuilder()
        self.generator = RAGGenerator()
        self.checker = HallucinationChecker()
        self.postprocessor = PostProcessor()

    def ingest_lecture(self, lecture_id: str, files: List[str]):
        """
        Ingests files for a specific lecture.
        """
        print(f"Starting ingestion for lecture {lecture_id}...")
        all_chunks = []
        
        for file_path in files:
            print(f"Processing file: {file_path}")
            ext = os.path.splitext(file_path)[1].lower()
            raw_data = []
            
            # 1. Extract
            if ext in ['.jpg', '.png', '.jpeg']:
                raw_data = self.ocr.extract(file_path, lecture_id)
            elif ext in ['.mp3', '.mp4', '.wav', '.m4a']:
                raw_data = self.asr.transcribe(file_path, lecture_id)
            elif ext == '.pdf':
                raw_data = self.pdf.extract(file_path, lecture_id)
            else:
                print(f"Unsupported file type: {ext}")
                continue
                
            # 2. Process & Chunk
            for item in raw_data:
                cleaned_content = self.cleaner.clean(item["content"])
                if not cleaned_content:
                    continue
                    
                chunks = self.chunker.chunk(cleaned_content, item["metadata"], item["source"])
                all_chunks.extend(chunks)
        
        if not all_chunks:
            print("No content extracted.")
            return

        print(f"Generated {len(all_chunks)} chunks. Embedding...")
        
        # 3. Embed
        # Batch embedding for efficiency
        texts = [chunk.content for chunk in all_chunks]
        embeddings = self.embedder.embed_batch(texts)
        
        for chunk, embedding in zip(all_chunks, embeddings):
            chunk.embedding = embedding
            
        # 4. Store
        print("Upserting to Pinecone...")
        self.repository.upsert_chunks(all_chunks)
        print("Ingestion complete.")

    def generate_study_pack(self, lecture_id: str) -> StudyPackResponse:
        """
        Generates a full study pack for a lecture.
        """
        print(f"Generating study pack for lecture {lecture_id}...")
        
        # 1. Retrieve context (broad retrieval for general summary/questions)
        # In a real app, we might do separate retrievals for questions vs mind map
        # For now, let's get a good chunk of context.
        retrieved_chunks = self.retriever.retrieve("main concepts summary key points", lecture_id, top_k=10)
        context = self.prompt_builder.build_context_string(retrieved_chunks)
        
        if not context:
            print("No context found for this lecture.")
            return StudyPackResponse(
                lecture_id=lecture_id,
                questions=[],
                mind_map=None, # type: ignore
                research_suggestions=[],
                hallucination_check_passed=False,
                warnings=["No context found"]
            )

        # 2. Generate Questions
        q_prompt = self.prompt_builder.build_questions_prompt(context)
        q_json = self.generator.generate(q_prompt)
        questions = self.postprocessor.process_questions(q_json)
        
        # 3. Generate Mind Map
        m_prompt = self.prompt_builder.build_mindmap_prompt(context)
        m_json = self.generator.generate(m_prompt)
        mind_map = self.postprocessor.process_mind_map(m_json)
        
        # 4. Generate Research Suggestions
        r_prompt = self.prompt_builder.build_research_prompt(context)
        r_json = self.generator.generate(r_prompt)
        research = self.postprocessor.process_research(r_json)
        
        # 5. Hallucination Check
        # We check the generated questions/answers against retrieved chunks
        # Concatenate generated content for checking
        generated_text = " ".join([q.question + " " + q.answer for q in questions])
        warnings = self.checker.check(generated_text, retrieved_chunks)
        
        return StudyPackResponse(
            lecture_id=lecture_id,
            questions=questions,
            mind_map=mind_map,
            research_suggestions=research,
            hallucination_check_passed=len(warnings) == 0,
            warnings=warnings
        )
