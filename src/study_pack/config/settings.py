import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    # API Keys
    OPENAI_API_KEY: str
    PINECONE_API_KEY: str
    
    # Pinecone Config
    PINECONE_ENV: str = "us-east-1"  # Default, can be overridden
    PINECONE_INDEX_NAME: str = "edtech-rag-index"
    PINECONE_DIMENSION: int = 3072 # text-embedding-3-large dimension
    
    # Model Config
    EMBEDDING_MODEL: str = "text-embedding-3-large"
    LLM_MODEL: str = "gpt-4-turbo"
    
    # Processing Config
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    
    class Config:
        env_file = ".env"

settings = Settings()
