"""
Database models for the Agent Layer system
"""
from sqlalchemy import Column, Integer, String, DateTime, JSON, Text, Float, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

Base = declarative_base()


class UserProfile(Base):
    """Long-term memory: User profiles and preferences"""
    __tablename__ = "user_profiles"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, nullable=False, unique=True)
    name = Column(String, nullable=True)
    email = Column(String, nullable=True)
    
    # User preferences
    preferred_difficulty = Column(String, default="medium")
    preferred_question_types = Column(JSON, default=list)
    learning_style = Column(String, nullable=True)
    timezone = Column(String, default="UTC")
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    skills = relationship("UserSkill", back_populates="user")
    assessments = relationship("AssessmentHistory", back_populates="user")


class UserSkill(Base):
    """Long-term memory: User skill levels and progress"""
    __tablename__ = "user_skills"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("user_profiles.user_id"), nullable=False)
    skill_name = Column(String, nullable=False)
    skill_category = Column(String, nullable=True)
    
    # Skill metrics
    proficiency_level = Column(Float, default=0.0)  # 0.0 to 1.0
    confidence_score = Column(Float, default=0.0)   # 0.0 to 1.0
    last_assessed = Column(DateTime, nullable=True)
    assessment_count = Column(Integer, default=0)
    
    # Learning progress
    improvement_rate = Column(Float, default=0.0)
    time_spent_minutes = Column(Integer, default=0)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("UserProfile", back_populates="skills")


class AssessmentHistory(Base):
    """Reporting DB: Historical assessment data"""
    __tablename__ = "assessment_history"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    assessment_id = Column(String, nullable=False)
    user_id = Column(String, ForeignKey("user_profiles.user_id"), nullable=False)
    
    # Assessment metadata
    title = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    topic = Column(String, nullable=True)
    difficulty = Column(String, nullable=False)
    question_types = Column(JSON, default=list)
    skills_assessed = Column(JSON, default=list)
    
    # Results
    total_questions = Column(Integer, nullable=False)
    correct_answers = Column(Integer, default=0)
    score_percentage = Column(Float, default=0.0)
    time_taken_minutes = Column(Integer, nullable=True)
    
    # Generated content
    questions_data = Column(JSON, nullable=True)
    retrieved_content = Column(JSON, nullable=True)
    
    # Status
    status = Column(String, default="generated")  # generated, started, completed, failed
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("UserProfile", back_populates="assessments")
    insights = relationship("AssessmentInsight", back_populates="assessment")


class AssessmentInsight(Base):
    """Reporting DB: Generated insights and recommendations"""
    __tablename__ = "assessment_insights"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    assessment_id = Column(String, ForeignKey("assessment_history.assessment_id"), nullable=False)
    
    # Insight data
    insight_type = Column(String, nullable=False)  # skill_gap, strength, recommendation, etc.
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    confidence_score = Column(Float, default=0.0)
    
    # Recommendations
    recommended_actions = Column(JSON, default=list)
    priority_level = Column(String, default="medium")  # low, medium, high
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    assessment = relationship("AssessmentHistory", back_populates="insights")


class SystemLog(Base):
    """Reporting DB: System logs and audit trail"""
    __tablename__ = "system_logs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Log details
    level = Column(String, nullable=False)  # INFO, WARNING, ERROR, DEBUG
    component = Column(String, nullable=False)  # query_analyzer, planner, etc.
    action = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    
    # Context
    user_id = Column(String, nullable=True)
    session_id = Column(String, nullable=True)
    assessment_id = Column(String, nullable=True)
    
    # Additional data
    metadata = Column(JSON, nullable=True)
    execution_time_ms = Column(Integer, nullable=True)
    
    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow)


class EmailLog(Base):
    """Reporting DB: Email delivery tracking"""
    __tablename__ = "email_logs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Email details
    recipient_email = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    email_type = Column(String, nullable=False)  # assessment_report, reminder, etc.
    
    # Status
    status = Column(String, default="pending")  # pending, sent, failed, bounced
    error_message = Column(Text, nullable=True)
    
    # Context
    user_id = Column(String, nullable=True)
    assessment_id = Column(String, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    sent_at = Column(DateTime, nullable=True)
    
    # Email content (for debugging)
    email_content = Column(Text, nullable=True)
