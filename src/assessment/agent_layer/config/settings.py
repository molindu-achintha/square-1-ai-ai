"""
Configuration settings for the Agent Layer system
"""
import os
from pydantic import BaseSettings
from typing import Optional


class DatabaseSettings(BaseSettings):
    """Database connection settings"""
    
    # PostgreSQL settings
    postgres_host: str = os.getenv("POSTGRES_HOST", "localhost")
    postgres_port: int = int(os.getenv("POSTGRES_PORT", "5432"))
    postgres_db: str = os.getenv("POSTGRES_DB", "assessment_agent")
    postgres_user: str = os.getenv("POSTGRES_USER", "postgres")
    postgres_password: str = os.getenv("POSTGRES_PASSWORD", "password")
    
    # Redis settings
    redis_host: str = os.getenv("REDIS_HOST", "localhost")
    redis_port: int = int(os.getenv("REDIS_PORT", "6379"))
    redis_db: int = int(os.getenv("REDIS_DB", "0"))
    redis_password: Optional[str] = os.getenv("REDIS_PASSWORD")
    
    # Neo4j settings
    neo4j_uri: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user: str = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password: str = os.getenv("NEO4J_PASSWORD", "password")
    
    @property
    def postgres_url(self) -> str:
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"


class MailerSettings(BaseSettings):
    """Email configuration settings"""
    
    smtp_host: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
    smtp_user: str = os.getenv("SMTP_USER", "")
    smtp_password: str = os.getenv("SMTP_PASSWORD", "")
    smtp_use_tls: bool = os.getenv("SMTP_USE_TLS", "true").lower() == "true"
    
    from_email: str = os.getenv("FROM_EMAIL", "noreply@squareone.ai")
    from_name: str = os.getenv("FROM_NAME", "Square One AI Assessment")


class AgentSettings(BaseSettings):
    """Agent system configuration"""
    
    # Memory settings
    short_term_memory_ttl: int = int(os.getenv("SHORT_TERM_MEMORY_TTL", "3600"))  # 1 hour
    max_context_length: int = int(os.getenv("MAX_CONTEXT_LENGTH", "4000"))
    
    # Skill graph settings
    skill_relationship_threshold: float = float(os.getenv("SKILL_RELATIONSHIP_THRESHOLD", "0.7"))
    
    # Question generation settings
    default_question_count: int = int(os.getenv("DEFAULT_QUESTION_COUNT", "10"))
    max_question_count: int = int(os.getenv("MAX_QUESTION_COUNT", "50"))


class Settings:
    """Main settings class"""
    
    def __init__(self):
        self.database = DatabaseSettings()
        self.mailer = MailerSettings()
        self.agent = AgentSettings()
        
    # API settings
    api_title: str = "Assessment Agent Layer API"
    api_version: str = "1.0.0"
    api_description: str = "Intelligent assessment generation with memory and reasoning"
    
    # Environment
    environment: str = os.getenv("ENVIRONMENT", "development")
    debug: bool = os.getenv("DEBUG", "true").lower() == "true"
    
    # Logging
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


# Global settings instance
settings = Settings()
