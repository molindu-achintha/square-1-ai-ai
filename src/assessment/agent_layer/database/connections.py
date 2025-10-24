"""
Database connection managers for PostgreSQL, Redis, and Neo4j
"""
import redis
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from neo4j import GraphDatabase
from typing import Generator, Optional
import logging
from contextlib import contextmanager

from ..config.settings import settings
from .models import Base

logger = logging.getLogger(__name__)


class PostgreSQLManager:
    """PostgreSQL connection manager"""
    
    def __init__(self):
        self.engine = None
        self.SessionLocal = None
        self._initialize()
    
    def _initialize(self):
        """Initialize PostgreSQL connection"""
        try:
            self.engine = create_engine(
                settings.database.postgres_url,
                pool_pre_ping=True,
                pool_recycle=300,
                echo=settings.debug
            )
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            logger.info("PostgreSQL connection initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize PostgreSQL connection: {e}")
            raise
    
    def create_tables(self):
        """Create all database tables"""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Failed to create database tables: {e}")
            raise
    
    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """Get database session with automatic cleanup"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def get_session_sync(self) -> Session:
        """Get database session (manual management)"""
        return self.SessionLocal()


class RedisManager:
    """Redis connection manager for short-term memory"""
    
    def __init__(self):
        self.client = None
        self._initialize()
    
    def _initialize(self):
        """Initialize Redis connection"""
        try:
            self.client = redis.Redis(
                host=settings.database.redis_host,
                port=settings.database.redis_port,
                db=settings.database.redis_db,
                password=settings.database.redis_password,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True
            )
            # Test connection
            self.client.ping()
            logger.info("Redis connection initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Redis connection: {e}")
            raise
    
    def set_with_ttl(self, key: str, value: str, ttl: int = None) -> bool:
        """Set value with TTL"""
        try:
            ttl = ttl or settings.agent.short_term_memory_ttl
            return self.client.setex(key, ttl, value)
        except Exception as e:
            logger.error(f"Redis set error: {e}")
            return False
    
    def get(self, key: str) -> Optional[str]:
        """Get value by key"""
        try:
            return self.client.get(key)
        except Exception as e:
            logger.error(f"Redis get error: {e}")
            return None
    
    def delete(self, key: str) -> bool:
        """Delete key"""
        try:
            return bool(self.client.delete(key))
        except Exception as e:
            logger.error(f"Redis delete error: {e}")
            return False
    
    def exists(self, key: str) -> bool:
        """Check if key exists"""
        try:
            return bool(self.client.exists(key))
        except Exception as e:
            logger.error(f"Redis exists error: {e}")
            return False
    
    def get_keys_pattern(self, pattern: str) -> list:
        """Get keys matching pattern"""
        try:
            return self.client.keys(pattern)
        except Exception as e:
            logger.error(f"Redis keys pattern error: {e}")
            return []


class Neo4jManager:
    """Neo4j connection manager for skill graph"""
    
    def __init__(self):
        self.driver = None
        self._initialize()
    
    def _initialize(self):
        """Initialize Neo4j connection"""
        try:
            self.driver = GraphDatabase.driver(
                settings.database.neo4j_uri,
                auth=(settings.database.neo4j_user, settings.database.neo4j_password)
            )
            # Test connection
            with self.driver.session() as session:
                session.run("RETURN 1")
            logger.info("Neo4j connection initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Neo4j connection: {e}")
            raise
    
    @contextmanager
    def get_session(self):
        """Get Neo4j session with automatic cleanup"""
        session = self.driver.session()
        try:
            yield session
        except Exception as e:
            logger.error(f"Neo4j session error: {e}")
            raise
        finally:
            session.close()
    
    def execute_query(self, query: str, parameters: dict = None):
        """Execute a Cypher query"""
        try:
            with self.get_session() as session:
                result = session.run(query, parameters or {})
                return [record for record in result]
        except Exception as e:
            logger.error(f"Neo4j query error: {e}")
            raise
    
    def close(self):
        """Close Neo4j connection"""
        if self.driver:
            self.driver.close()


# Global connection managers
postgres_manager = PostgreSQLManager()
redis_manager = RedisManager()
neo4j_manager = Neo4jManager()


def get_db_session() -> Generator[Session, None, None]:
    """Dependency for FastAPI to get database session"""
    with postgres_manager.get_session() as session:
        yield session


def get_redis_client():
    """Dependency for FastAPI to get Redis client"""
    return redis_manager


def get_neo4j_session():
    """Dependency for FastAPI to get Neo4j session"""
    return neo4j_manager
