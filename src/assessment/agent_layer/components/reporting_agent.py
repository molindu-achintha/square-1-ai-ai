"""
Reporting/Insights Agent - Synthesizes results and generates insights
Handles report generation, visualization, and actionable recommendations
"""
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
import statistics
import json

logger = logging.getLogger(__name__)


@dataclass
class InsightReport:
    """Structured insight report"""
    report_id: str
    report_type: str
    title: str
    summary: str
    insights: List[Dict[str, Any]]
    recommendations: List[Dict[str, Any]]
    metrics: Dict[str, Any]
    generated_at: datetime
    confidence_score: float


class ReportingAgent:
    """Generates comprehensive reports and actionable insights"""
    
    def __init__(self, long_term_memory, skill_graph):
        self.long_term_memory = long_term_memory
        self.skill_graph = skill_graph
    
    def generate_assessment_report(self, assessment_data: Dict[str, Any], 
                                 user_id: str) -> InsightReport:
        """Generate comprehensive assessment report"""
        try:
            report_id = f"report_{int(datetime.utcnow().timestamp())}"
            
            # Gather context
            user_profile = self.long_term_memory.get_user_profile(user_id)
            user_skills = self.long_term_memory.get_user_skills(user_id)
            assessment_history = self.long_term_memory.get_assessment_history(user_id, limit=10)
            
            # Generate insights
            insights = []
            recommendations = []
            metrics = {}
            
            # Assessment quality insights
            quality_insights = self._analyze_assessment_quality(assessment_data)
            insights.extend(quality_insights["insights"])
            metrics.update(quality_insights["metrics"])
            
            # User performance context
            if assessment_history:
                performance_insights = self._analyze_performance_context(
                    assessment_data, assessment_history
                )
                insights.extend(performance_insights["insights"])
                recommendations.extend(performance_insights["recommendations"])
                metrics.update(performance_insights["metrics"])
            
            # Skill alignment analysis
            if user_skills:
                skill_insights = self._analyze_skill_alignment(
                    assessment_data, user_skills
                )
                insights.extend(skill_insights["insights"])
                recommendations.extend(skill_insights["recommendations"])
                metrics.update(skill_insights["metrics"])
            
            # Learning path recommendations
            learning_recommendations = self._generate_learning_recommendations(
                assessment_data, user_skills, user_id
            )
            recommendations.extend(learning_recommendations)
            
            # Calculate overall confidence
            confidence_score = self._calculate_report_confidence(insights, metrics)
            
            # Generate summary
            summary = self._generate_assessment_summary(
                assessment_data, insights, recommendations, metrics
            )
            
            return InsightReport(
                report_id=report_id,
                report_type="assessment_analysis",
                title=f"Assessment Report: {assessment_data.get('title', 'Generated Assessment')}",
                summary=summary,
                insights=insights,
                recommendations=recommendations,
                metrics=metrics,
                generated_at=datetime.utcnow(),
                confidence_score=confidence_score
            )
            
        except Exception as e:
            logger.error(f"Error generating assessment report: {e}")
            return self._create_error_report(str(e))
    
    def generate_progress_report(self, user_id: str, time_period_days: int = 30) -> InsightReport:
        """Generate user progress report"""
        try:
            report_id = f"progress_{int(datetime.utcnow().timestamp())}"
            
            # Gather data
            user_profile = self.long_term_memory.get_user_profile(user_id)
            user_skills = self.long_term_memory.get_user_skills(user_id)
            assessment_history = self.long_term_memory.get_assessment_history(user_id, limit=20)
            learning_patterns = self.long_term_memory.get_learning_patterns(user_id)
            
            insights = []
            recommendations = []
            metrics = {}
            
            # Progress trend analysis
            if assessment_history:
                trend_analysis = self._analyze_progress_trends(assessment_history, time_period_days)
                insights.extend(trend_analysis["insights"])
                recommendations.extend(trend_analysis["recommendations"])
                metrics.update(trend_analysis["metrics"])
            
            # Skill development analysis
            if user_skills:
                skill_development = self._analyze_skill_development(user_skills, assessment_history)
                insights.extend(skill_development["insights"])
                recommendations.extend(skill_development["recommendations"])
                metrics.update(skill_development["metrics"])
            
            # Learning pattern insights
            if learning_patterns and learning_patterns != {"patterns": "insufficient_data"}:
                pattern_insights = self._analyze_learning_patterns(learning_patterns)
                insights.extend(pattern_insights["insights"])
                recommendations.extend(pattern_insights["recommendations"])
                metrics.update(pattern_insights["metrics"])
            
            # Goal achievement analysis
            goal_insights = self._analyze_goal_achievement(user_skills, assessment_history)
            insights.extend(goal_insights["insights"])
            recommendations.extend(goal_insights["recommendations"])
            
            confidence_score = self._calculate_report_confidence(insights, metrics)
            summary = self._generate_progress_summary(insights, recommendations, metrics)
            
            return InsightReport(
                report_id=report_id,
                report_type="progress_analysis",
                title=f"Learning Progress Report - {time_period_days} Days",
                summary=summary,
                insights=insights,
                recommendations=recommendations,
                metrics=metrics,
                generated_at=datetime.utcnow(),
                confidence_score=confidence_score
            )
            
        except Exception as e:
            logger.error(f"Error generating progress report: {e}")
            return self._create_error_report(str(e))
    
    def generate_skill_gap_report(self, user_id: str, target_skills: List[str] = None) -> InsightReport:
        """Generate skill gap analysis report"""
        try:
            report_id = f"skill_gap_{int(datetime.utcnow().timestamp())}"
            
            # Gather data
            user_skills = self.long_term_memory.get_user_skills(user_id)
            skill_gaps = self.long_term_memory.get_skill_gaps(user_id)
            
            insights = []
            recommendations = []
            metrics = {}
            
            # Current skill analysis
            current_analysis = self._analyze_current_skills(user_skills)
            insights.extend(current_analysis["insights"])
            metrics.update(current_analysis["metrics"])
            
            # Gap identification
            gap_analysis = self._analyze_skill_gaps(skill_gaps, user_skills)
            insights.extend(gap_analysis["insights"])
            recommendations.extend(gap_analysis["recommendations"])
            metrics.update(gap_analysis["metrics"])
            
            # Learning path for gaps
            if skill_gaps:
                gap_skills = [gap["skill_name"] for gap in skill_gaps]
                learning_path = self.skill_graph.generate_learning_path(
                    gap_skills, [skill["skill_name"] for skill in user_skills]
                )
                
                if learning_path:
                    path_recommendations = self._convert_learning_path_to_recommendations(learning_path)
                    recommendations.extend(path_recommendations)
            
            # Target skill analysis
            if target_skills:
                target_analysis = self._analyze_target_skills(target_skills, user_skills)
                insights.extend(target_analysis["insights"])
                recommendations.extend(target_analysis["recommendations"])
            
            confidence_score = self._calculate_report_confidence(insights, metrics)
            summary = self._generate_skill_gap_summary(insights, recommendations, metrics)
            
            return InsightReport(
                report_id=report_id,
                report_type="skill_gap_analysis",
                title="Skill Gap Analysis Report",
                summary=summary,
                insights=insights,
                recommendations=recommendations,
                metrics=metrics,
                generated_at=datetime.utcnow(),
                confidence_score=confidence_score
            )
            
        except Exception as e:
            logger.error(f"Error generating skill gap report: {e}")
            return self._create_error_report(str(e))
    
    def _analyze_assessment_quality(self, assessment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the quality and characteristics of an assessment"""
        insights = []
        metrics = {}
        
        total_questions = assessment_data.get("total_questions", 0)
        difficulty = assessment_data.get("difficulty", "medium")
        question_types = assessment_data.get("question_types", [])
        skills_assessed = assessment_data.get("skills_assessed", [])
        
        # Question count analysis
        metrics["total_questions"] = total_questions
        if total_questions < 5:
            insights.append({
                "type": "quality_concern",
                "title": "Limited Question Count",
                "description": f"Assessment has only {total_questions} questions, which may not provide comprehensive evaluation.",
                "severity": "medium",
                "confidence": 0.9
            })
        elif total_questions > 30:
            insights.append({
                "type": "quality_note",
                "title": "Comprehensive Assessment",
                "description": f"Assessment includes {total_questions} questions, providing thorough evaluation.",
                "severity": "low",
                "confidence": 0.8
            })
        
        # Skill coverage analysis
        metrics["skills_covered"] = len(skills_assessed)
        if len(skills_assessed) >= 3:
            insights.append({
                "type": "strength",
                "title": "Good Skill Coverage",
                "description": f"Assessment covers {len(skills_assessed)} different skills, ensuring comprehensive evaluation.",
                "severity": "low",
                "confidence": 0.85
            })
        
        # Question type diversity
        metrics["question_type_diversity"] = len(question_types)
        if len(question_types) == 1:
            insights.append({
                "type": "improvement_opportunity",
                "title": "Limited Question Type Diversity",
                "description": f"Assessment uses only {question_types[0]} questions. Consider adding variety.",
                "severity": "low",
                "confidence": 0.7
            })
        
        return {"insights": insights, "metrics": metrics}
    
    def _analyze_performance_context(self, current_assessment: Dict[str, Any], 
                                   history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze current assessment in context of user's history"""
        insights = []
        recommendations = []
        metrics = {}
        
        if not history:
            return {"insights": insights, "recommendations": recommendations, "metrics": metrics}
        
        # Calculate historical performance
        historical_scores = [a.get("score_percentage", 0) for a in history if a.get("score_percentage")]
        
        if historical_scores:
            avg_score = statistics.mean(historical_scores)
            metrics["historical_avg_score"] = avg_score
            metrics["assessment_count"] = len(history)
            
            # Performance trend
            if len(historical_scores) >= 3:
                recent_scores = historical_scores[-3:]
                earlier_scores = historical_scores[:-3] if len(historical_scores) > 3 else historical_scores[:1]
                
                recent_avg = statistics.mean(recent_scores)
                earlier_avg = statistics.mean(earlier_scores)
                
                improvement = recent_avg - earlier_avg
                metrics["recent_improvement"] = improvement
                
                if improvement > 10:
                    insights.append({
                        "type": "positive_trend",
                        "title": "Strong Improvement Trend",
                        "description": f"Performance has improved by {improvement:.1f}% in recent assessments.",
                        "severity": "low",
                        "confidence": 0.8
                    })
                    recommendations.append({
                        "type": "encouragement",
                        "title": "Continue Current Learning Strategy",
                        "description": "Your learning approach is working well. Maintain current study habits.",
                        "priority": "medium",
                        "estimated_impact": "high"
                    })
                elif improvement < -10:
                    insights.append({
                        "type": "concern",
                        "title": "Performance Decline",
                        "description": f"Performance has decreased by {abs(improvement):.1f}% recently.",
                        "severity": "medium",
                        "confidence": 0.8
                    })
                    recommendations.append({
                        "type": "intervention",
                        "title": "Review Learning Strategy",
                        "description": "Consider adjusting study methods or seeking additional support.",
                        "priority": "high",
                        "estimated_impact": "high"
                    })
        
        # Subject consistency analysis
        current_subject = current_assessment.get("subject")
        subject_history = [a for a in history if a.get("subject") == current_subject]
        
        if len(subject_history) >= 2:
            subject_scores = [a.get("score_percentage", 0) for a in subject_history]
            subject_avg = statistics.mean(subject_scores)
            metrics[f"{current_subject}_avg_score"] = subject_avg
            
            if subject_avg < 60:
                recommendations.append({
                    "type": "skill_focus",
                    "title": f"Focus on {current_subject.title()}",
                    "description": f"Average score in {current_subject} is {subject_avg:.1f}%. Consider additional practice.",
                    "priority": "high",
                    "estimated_impact": "high"
                })
        
        return {"insights": insights, "recommendations": recommendations, "metrics": metrics}
    
    def _analyze_skill_alignment(self, assessment_data: Dict[str, Any], 
                               user_skills: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze how assessment aligns with user's current skills"""
        insights = []
        recommendations = []
        metrics = {}
        
        assessed_skills = assessment_data.get("skills_assessed", [])
        assessment_difficulty = assessment_data.get("difficulty", "medium")
        
        # Map difficulty to proficiency levels
        difficulty_mapping = {
            "easy": 0.3, "beginner": 0.3,
            "medium": 0.6, "intermediate": 0.6,
            "hard": 0.8, "advanced": 0.8,
            "expert": 0.9
        }
        
        expected_proficiency = difficulty_mapping.get(assessment_difficulty, 0.6)
        
        # Find matching skills
        user_skill_dict = {skill["skill_name"]: skill for skill in user_skills}
        matching_skills = []
        
        for assessed_skill in assessed_skills:
            if assessed_skill in user_skill_dict:
                matching_skills.append(user_skill_dict[assessed_skill])
        
        if matching_skills:
            avg_proficiency = statistics.mean([s["proficiency_level"] for s in matching_skills])
            metrics["skill_alignment_score"] = avg_proficiency
            metrics["matching_skills_count"] = len(matching_skills)
            
            # Difficulty alignment analysis
            proficiency_gap = abs(avg_proficiency - expected_proficiency)
            
            if proficiency_gap > 0.3:
                if avg_proficiency < expected_proficiency:
                    insights.append({
                        "type": "difficulty_mismatch",
                        "title": "Assessment May Be Too Challenging",
                        "description": f"Your skill level ({avg_proficiency:.2f}) is below the assessment difficulty level.",
                        "severity": "medium",
                        "confidence": 0.8
                    })
                    recommendations.append({
                        "type": "difficulty_adjustment",
                        "title": "Consider Easier Assessments",
                        "description": "Start with easier assessments to build confidence and skills.",
                        "priority": "medium",
                        "estimated_impact": "medium"
                    })
                else:
                    insights.append({
                        "type": "underchallenge",
                        "title": "Assessment May Be Too Easy",
                        "description": f"Your skill level ({avg_proficiency:.2f}) exceeds the assessment difficulty.",
                        "severity": "low",
                        "confidence": 0.7
                    })
                    recommendations.append({
                        "type": "difficulty_adjustment",
                        "title": "Try More Challenging Assessments",
                        "description": "Consider harder assessments to maximize learning potential.",
                        "priority": "low",
                        "estimated_impact": "medium"
                    })
            else:
                insights.append({
                    "type": "good_alignment",
                    "title": "Well-Aligned Assessment",
                    "description": "Assessment difficulty matches your current skill level well.",
                    "severity": "low",
                    "confidence": 0.9
                })
        
        return {"insights": insights, "recommendations": recommendations, "metrics": metrics}
    
    def _generate_learning_recommendations(self, assessment_data: Dict[str, Any], 
                                         user_skills: List[Dict[str, Any]], 
                                         user_id: str) -> List[Dict[str, Any]]:
        """Generate personalized learning recommendations"""
        recommendations = []
        
        assessed_skills = assessment_data.get("skills_assessed", [])
        subject = assessment_data.get("subject")
        
        # Get skill recommendations from skill graph
        current_skill_names = [skill["skill_name"] for skill in user_skills]
        skill_recommendations = self.skill_graph.get_skill_recommendations(
            current_skill_names, [subject] if subject else []
        )
        
        # Convert to recommendation format
        for skill_rec in skill_recommendations[:3]:  # Top 3 recommendations
            recommendations.append({
                "type": "skill_development",
                "title": f"Learn {skill_rec['skill_name'].replace('_', ' ').title()}",
                "description": f"Recommended skill in {skill_rec['category']} (difficulty: {skill_rec['difficulty_level']})",
                "priority": "medium",
                "estimated_impact": "high",
                "estimated_hours": skill_rec.get("estimated_hours", 10),
                "skill_category": skill_rec["category"]
            })
        
        # Practice recommendations based on assessment
        if assessed_skills:
            recommendations.append({
                "type": "practice",
                "title": "Practice Assessment Skills",
                "description": f"Continue practicing {', '.join(assessed_skills[:3])} through additional exercises.",
                "priority": "high",
                "estimated_impact": "medium",
                "skills_to_practice": assessed_skills
            })
        
        return recommendations
    
    def _calculate_report_confidence(self, insights: List[Dict[str, Any]], 
                                   metrics: Dict[str, Any]) -> float:
        """Calculate overall confidence score for the report"""
        if not insights:
            return 0.5
        
        # Average confidence from insights
        insight_confidences = [insight.get("confidence", 0.5) for insight in insights]
        avg_confidence = statistics.mean(insight_confidences)
        
        # Boost confidence based on data availability
        data_boost = 0.0
        if len(metrics) > 5:
            data_boost = 0.1
        if len(insights) > 3:
            data_boost += 0.1
        
        return min(1.0, avg_confidence + data_boost)
    
    def _generate_assessment_summary(self, assessment_data: Dict[str, Any], 
                                   insights: List[Dict[str, Any]], 
                                   recommendations: List[Dict[str, Any]], 
                                   metrics: Dict[str, Any]) -> str:
        """Generate executive summary for assessment report"""
        total_questions = assessment_data.get("total_questions", 0)
        difficulty = assessment_data.get("difficulty", "medium")
        subject = assessment_data.get("subject", "general")
        
        summary_parts = [
            f"Assessment generated with {total_questions} {difficulty}-level questions in {subject}."
        ]
        
        # Add key insights
        high_priority_insights = [i for i in insights if i.get("severity") in ["high", "medium"]]
        if high_priority_insights:
            summary_parts.append(f"Key findings: {len(high_priority_insights)} important insights identified.")
        
        # Add recommendations count
        if recommendations:
            summary_parts.append(f"{len(recommendations)} personalized recommendations provided.")
        
        # Add confidence note
        if metrics.get("skill_alignment_score"):
            alignment = metrics["skill_alignment_score"]
            summary_parts.append(f"Skill alignment score: {alignment:.2f}/1.0.")
        
        return " ".join(summary_parts)
    
    def _create_error_report(self, error_message: str) -> InsightReport:
        """Create error report when generation fails"""
        return InsightReport(
            report_id=f"error_{int(datetime.utcnow().timestamp())}",
            report_type="error",
            title="Report Generation Error",
            summary=f"Unable to generate report: {error_message}",
            insights=[],
            recommendations=[],
            metrics={},
            generated_at=datetime.utcnow(),
            confidence_score=0.0
        )
    
    # Additional analysis methods for progress and skill gap reports...
    def _analyze_progress_trends(self, history: List[Dict[str, Any]], days: int) -> Dict[str, Any]:
        """Analyze progress trends over time"""
        insights = []
        recommendations = []
        metrics = {}
        
        # Filter recent assessments
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        recent_assessments = [
            a for a in history 
            if a.get("created_at") and datetime.fromisoformat(a["created_at"].replace("Z", "+00:00")) > cutoff_date
        ]
        
        if len(recent_assessments) >= 2:
            scores = [a.get("score_percentage", 0) for a in recent_assessments]
            metrics["recent_assessments_count"] = len(recent_assessments)
            metrics["recent_average_score"] = statistics.mean(scores)
            metrics["score_trend"] = scores[-1] - scores[0] if len(scores) >= 2 else 0
            
            # Trend analysis
            if metrics["score_trend"] > 5:
                insights.append({
                    "type": "positive_trend",
                    "title": "Improving Performance",
                    "description": f"Scores have improved by {metrics['score_trend']:.1f}% over {days} days.",
                    "confidence": 0.8
                })
        
        return {"insights": insights, "recommendations": recommendations, "metrics": metrics}
    
    def _analyze_skill_development(self, skills: List[Dict[str, Any]], 
                                 history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze skill development patterns"""
        insights = []
        recommendations = []
        metrics = {}
        
        # Calculate skill statistics
        if skills:
            proficiencies = [s["proficiency_level"] for s in skills]
            metrics["average_skill_level"] = statistics.mean(proficiencies)
            metrics["skill_count"] = len(skills)
            metrics["advanced_skills"] = len([s for s in skills if s["proficiency_level"] > 0.7])
            
            # Identify strongest and weakest skills
            strongest_skill = max(skills, key=lambda x: x["proficiency_level"])
            weakest_skill = min(skills, key=lambda x: x["proficiency_level"])
            
            insights.append({
                "type": "skill_strength",
                "title": f"Strongest Skill: {strongest_skill['skill_name'].replace('_', ' ').title()}",
                "description": f"Proficiency level: {strongest_skill['proficiency_level']:.2f}",
                "confidence": 0.9
            })
            
            if weakest_skill["proficiency_level"] < 0.5:
                recommendations.append({
                    "type": "skill_improvement",
                    "title": f"Focus on {weakest_skill['skill_name'].replace('_', ' ').title()}",
                    "description": f"This skill needs attention (current level: {weakest_skill['proficiency_level']:.2f})",
                    "priority": "high",
                    "estimated_impact": "high"
                })
        
        return {"insights": insights, "recommendations": recommendations, "metrics": metrics}
    
    def _analyze_learning_patterns(self, patterns: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze learning patterns and habits"""
        insights = []
        recommendations = []
        metrics = {}
        
        avg_score = patterns.get("average_score", 0)
        frequency = patterns.get("assessment_frequency", 0)
        
        metrics["learning_frequency"] = frequency
        metrics["overall_performance"] = avg_score
        
        # Frequency insights
        if frequency < 0.1:  # Less than once per 10 days
            insights.append({
                "type": "engagement_concern",
                "title": "Low Learning Activity",
                "description": "Consider increasing assessment frequency for better progress.",
                "confidence": 0.7
            })
            recommendations.append({
                "type": "engagement",
                "title": "Increase Learning Frequency",
                "description": "Aim for at least 2-3 assessments per week for optimal progress.",
                "priority": "medium",
                "estimated_impact": "high"
            })
        
        return {"insights": insights, "recommendations": recommendations, "metrics": metrics}
