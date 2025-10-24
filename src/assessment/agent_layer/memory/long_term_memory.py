"""
Long-term Memory Manager - PostgreSQL based persistent storage
Handles user preferences, skills, historical data, and learning patterns
"""
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc

from ..database.models import UserProfile, UserSkill, AssessmentHistory, AssessmentInsight
from ..database.connections import postgres_manager

logger = logging.getLogger(__name__)


class LongTermMemory:
    """Manages persistent user data and learning history"""
    
    def __init__(self):
        self.db_manager = postgres_manager
    
    # User Profile Management
    def get_user_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve user profile and preferences"""
        try:
            with self.db_manager.get_session() as session:
                profile = session.query(UserProfile).filter(
                    UserProfile.user_id == user_id
                ).first()
                
                if not profile:
                    return None
                
                return {
                    "user_id": profile.user_id,
                    "name": profile.name,
                    "email": profile.email,
                    "preferred_difficulty": profile.preferred_difficulty,
                    "preferred_question_types": profile.preferred_question_types,
                    "learning_style": profile.learning_style,
                    "timezone": profile.timezone,
                    "created_at": profile.created_at.isoformat() if profile.created_at else None,
                    "updated_at": profile.updated_at.isoformat() if profile.updated_at else None
                }
        except Exception as e:
            logger.error(f"Error retrieving user profile for {user_id}: {e}")
            return None
    
    def create_or_update_user_profile(self, user_data: Dict[str, Any]) -> bool:
        """Create or update user profile"""
        try:
            with self.db_manager.get_session() as session:
                profile = session.query(UserProfile).filter(
                    UserProfile.user_id == user_data["user_id"]
                ).first()
                
                if profile:
                    # Update existing profile
                    for key, value in user_data.items():
                        if hasattr(profile, key) and key != "user_id":
                            setattr(profile, key, value)
                    profile.updated_at = datetime.utcnow()
                else:
                    # Create new profile
                    profile = UserProfile(**user_data)
                    session.add(profile)
                
                session.commit()
                logger.info(f"User profile {'updated' if profile else 'created'} for {user_data['user_id']}")
                return True
                
        except Exception as e:
            logger.error(f"Error creating/updating user profile: {e}")
            return False
    
    # User Skills Management
    def get_user_skills(self, user_id: str, skill_category: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve user skills and proficiency levels"""
        try:
            with self.db_manager.get_session() as session:
                query = session.query(UserSkill).filter(UserSkill.user_id == user_id)
                
                if skill_category:
                    query = query.filter(UserSkill.skill_category == skill_category)
                
                skills = query.order_by(desc(UserSkill.proficiency_level)).all()
                
                return [
                    {
                        "skill_name": skill.skill_name,
                        "skill_category": skill.skill_category,
                        "proficiency_level": skill.proficiency_level,
                        "confidence_score": skill.confidence_score,
                        "last_assessed": skill.last_assessed.isoformat() if skill.last_assessed else None,
                        "assessment_count": skill.assessment_count,
                        "improvement_rate": skill.improvement_rate,
                        "time_spent_minutes": skill.time_spent_minutes
                    }
                    for skill in skills
                ]
        except Exception as e:
            logger.error(f"Error retrieving user skills for {user_id}: {e}")
            return []
    
    def update_user_skill(self, user_id: str, skill_data: Dict[str, Any]) -> bool:
        """Update or create user skill record"""
        try:
            with self.db_manager.get_session() as session:
                skill = session.query(UserSkill).filter(
                    and_(
                        UserSkill.user_id == user_id,
                        UserSkill.skill_name == skill_data["skill_name"]
                    )
                ).first()
                
                if skill:
                    # Update existing skill
                    old_proficiency = skill.proficiency_level
                    for key, value in skill_data.items():
                        if hasattr(skill, key) and key not in ["user_id", "id"]:
                            setattr(skill, key, value)
                    
                    # Calculate improvement rate
                    if "proficiency_level" in skill_data:
                        skill.improvement_rate = skill_data["proficiency_level"] - old_proficiency
                    
                    skill.assessment_count += 1
                    skill.last_assessed = datetime.utcnow()
                    skill.updated_at = datetime.utcnow()
                else:
                    # Create new skill record
                    skill_data["user_id"] = user_id
                    skill_data["assessment_count"] = 1
                    skill_data["last_assessed"] = datetime.utcnow()
                    skill = UserSkill(**skill_data)
                    session.add(skill)
                
                session.commit()
                logger.info(f"Skill {skill_data['skill_name']} updated for user {user_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error updating user skill: {e}")
            return False
    
    def get_skill_gaps(self, user_id: str, threshold: float = 0.6) -> List[Dict[str, Any]]:
        """Identify skills below proficiency threshold"""
        try:
            skills = self.get_user_skills(user_id)
            return [
                skill for skill in skills 
                if skill["proficiency_level"] < threshold
            ]
        except Exception as e:
            logger.error(f"Error identifying skill gaps for {user_id}: {e}")
            return []
    
    # Assessment History Management
    def save_assessment_history(self, assessment_data: Dict[str, Any]) -> bool:
        """Save assessment results to history"""
        try:
            with self.db_manager.get_session() as session:
                assessment = AssessmentHistory(**assessment_data)
                session.add(assessment)
                session.commit()
                logger.info(f"Assessment {assessment_data['assessment_id']} saved to history")
                return True
                
        except Exception as e:
            logger.error(f"Error saving assessment history: {e}")
            return False
    
    def get_assessment_history(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Retrieve user's assessment history"""
        try:
            with self.db_manager.get_session() as session:
                assessments = session.query(AssessmentHistory).filter(
                    AssessmentHistory.user_id == user_id
                ).order_by(desc(AssessmentHistory.created_at)).limit(limit).all()
                
                return [
                    {
                        "assessment_id": assessment.assessment_id,
                        "title": assessment.title,
                        "subject": assessment.subject,
                        "topic": assessment.topic,
                        "difficulty": assessment.difficulty,
                        "question_types": assessment.question_types,
                        "skills_assessed": assessment.skills_assessed,
                        "total_questions": assessment.total_questions,
                        "correct_answers": assessment.correct_answers,
                        "score_percentage": assessment.score_percentage,
                        "time_taken_minutes": assessment.time_taken_minutes,
                        "status": assessment.status,
                        "created_at": assessment.created_at.isoformat() if assessment.created_at else None,
                        "completed_at": assessment.completed_at.isoformat() if assessment.completed_at else None
                    }
                    for assessment in assessments
                ]
        except Exception as e:
            logger.error(f"Error retrieving assessment history for {user_id}: {e}")
            return []
    
    def get_learning_patterns(self, user_id: str) -> Dict[str, Any]:
        """Analyze user learning patterns and preferences"""
        try:
            with self.db_manager.get_session() as session:
                # Get recent assessments (last 30 days)
                thirty_days_ago = datetime.utcnow() - timedelta(days=30)
                recent_assessments = session.query(AssessmentHistory).filter(
                    and_(
                        AssessmentHistory.user_id == user_id,
                        AssessmentHistory.created_at >= thirty_days_ago
                    )
                ).all()
                
                if not recent_assessments:
                    return {"patterns": "insufficient_data"}
                
                # Analyze patterns
                total_assessments = len(recent_assessments)
                avg_score = sum(a.score_percentage for a in recent_assessments) / total_assessments
                
                # Preferred difficulty analysis
                difficulty_counts = {}
                for assessment in recent_assessments:
                    diff = assessment.difficulty
                    difficulty_counts[diff] = difficulty_counts.get(diff, 0) + 1
                
                preferred_difficulty = max(difficulty_counts, key=difficulty_counts.get)
                
                # Subject performance analysis
                subject_performance = {}
                for assessment in recent_assessments:
                    subject = assessment.subject
                    if subject not in subject_performance:
                        subject_performance[subject] = []
                    subject_performance[subject].append(assessment.score_percentage)
                
                # Calculate average performance per subject
                for subject in subject_performance:
                    scores = subject_performance[subject]
                    subject_performance[subject] = {
                        "average_score": sum(scores) / len(scores),
                        "assessment_count": len(scores),
                        "improvement_trend": self._calculate_trend(scores)
                    }
                
                return {
                    "total_assessments": total_assessments,
                    "average_score": avg_score,
                    "preferred_difficulty": preferred_difficulty,
                    "subject_performance": subject_performance,
                    "assessment_frequency": total_assessments / 30,  # per day
                    "last_assessment": recent_assessments[0].created_at.isoformat()
                }
                
        except Exception as e:
            logger.error(f"Error analyzing learning patterns for {user_id}: {e}")
            return {"patterns": "error"}
    
    def _calculate_trend(self, scores: List[float]) -> str:
        """Calculate improvement trend from scores"""
        if len(scores) < 2:
            return "insufficient_data"
        
        # Simple trend calculation
        first_half = scores[:len(scores)//2]
        second_half = scores[len(scores)//2:]
        
        avg_first = sum(first_half) / len(first_half)
        avg_second = sum(second_half) / len(second_half)
        
        if avg_second > avg_first + 5:
            return "improving"
        elif avg_second < avg_first - 5:
            return "declining"
        else:
            return "stable"
    
    # Insights Management
    def save_assessment_insight(self, insight_data: Dict[str, Any]) -> bool:
        """Save generated insights"""
        try:
            with self.db_manager.get_session() as session:
                insight = AssessmentInsight(**insight_data)
                session.add(insight)
                session.commit()
                logger.info(f"Insight saved for assessment {insight_data['assessment_id']}")
                return True
                
        except Exception as e:
            logger.error(f"Error saving assessment insight: {e}")
            return False
    
    def get_user_insights(self, user_id: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Get recent insights for user"""
        try:
            with self.db_manager.get_session() as session:
                insights = session.query(AssessmentInsight).join(
                    AssessmentHistory
                ).filter(
                    AssessmentHistory.user_id == user_id
                ).order_by(desc(AssessmentInsight.created_at)).limit(limit).all()
                
                return [
                    {
                        "insight_type": insight.insight_type,
                        "title": insight.title,
                        "description": insight.description,
                        "confidence_score": insight.confidence_score,
                        "recommended_actions": insight.recommended_actions,
                        "priority_level": insight.priority_level,
                        "created_at": insight.created_at.isoformat() if insight.created_at else None
                    }
                    for insight in insights
                ]
        except Exception as e:
            logger.error(f"Error retrieving insights for {user_id}: {e}")
            return []
