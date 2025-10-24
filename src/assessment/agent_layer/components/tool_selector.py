"""
Tool Selector/Function Caller - Executes tools and manages external API calls
Interfaces between reasoning and actual action execution
"""
import logging
import asyncio
import json
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
import uuid
import requests
from abc import ABC, abstractmethod

from .planner_reasoner import ExecutionStep, StepStatus

logger = logging.getLogger(__name__)


class Tool(ABC):
    """Abstract base class for tools"""
    
    @abstractmethod
    def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the tool with given parameters"""
        pass
    
    @abstractmethod
    def validate_parameters(self, parameters: Dict[str, Any]) -> List[str]:
        """Validate tool parameters"""
        pass


class ParameterValidatorTool(Tool):
    """Validates and enriches assessment parameters"""
    
    def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        query_params = parameters.get("query_params", {})
        user_context = parameters.get("user_context", {})
        
        # Enrich parameters with user context
        enriched_params = query_params.copy()
        
        # Add user preferences if missing
        user_profile = user_context.get("user_profile", {})
        if not enriched_params.get("difficulty") and user_profile.get("preferred_difficulty"):
            enriched_params["difficulty"] = user_profile["preferred_difficulty"]
        
        if not enriched_params.get("question_types") and user_profile.get("preferred_question_types"):
            enriched_params["question_types"] = user_profile["preferred_question_types"]
        
        # Validate ranges
        if "num_questions" in enriched_params:
            enriched_params["num_questions"] = max(1, min(50, enriched_params["num_questions"]))
        
        return {
            "status": "success",
            "enriched_parameters": enriched_params,
            "validation_notes": ["Parameters validated and enriched with user preferences"]
        }
    
    def validate_parameters(self, parameters: Dict[str, Any]) -> List[str]:
        errors = []
        if "query_params" not in parameters:
            errors.append("query_params is required")
        return errors


class SkillAnalyzerTool(Tool):
    """Analyzes user skills for personalization"""
    
    def __init__(self, long_term_memory, skill_graph):
        self.long_term_memory = long_term_memory
        self.skill_graph = skill_graph
    
    def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        user_id = parameters.get("user_id")
        subject = parameters.get("subject")
        
        # Get user skills
        user_skills = self.long_term_memory.get_user_skills(user_id, subject)
        
        # Get skill gaps
        skill_gaps = self.long_term_memory.get_skill_gaps(user_id)
        
        # Analyze proficiency levels
        avg_proficiency = 0.0
        if user_skills:
            avg_proficiency = sum(skill["proficiency_level"] for skill in user_skills) / len(user_skills)
        
        # Recommend difficulty adjustment
        if avg_proficiency < 0.3:
            recommended_difficulty = "easy"
        elif avg_proficiency < 0.6:
            recommended_difficulty = "medium"
        elif avg_proficiency < 0.8:
            recommended_difficulty = "hard"
        else:
            recommended_difficulty = "expert"
        
        return {
            "status": "success",
            "user_skills": user_skills,
            "skill_gaps": skill_gaps,
            "average_proficiency": avg_proficiency,
            "recommended_difficulty": recommended_difficulty,
            "personalization_notes": [
                f"User has {len(user_skills)} skills in {subject or 'all areas'}",
                f"Average proficiency: {avg_proficiency:.2f}",
                f"Identified {len(skill_gaps)} skill gaps"
            ]
        }
    
    def validate_parameters(self, parameters: Dict[str, Any]) -> List[str]:
        errors = []
        if "user_id" not in parameters:
            errors.append("user_id is required")
        return errors


class ObjectiveGeneratorTool(Tool):
    """Generates learning objectives based on skills"""
    
    def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        skills = parameters.get("skills", [])
        difficulty = parameters.get("difficulty", "medium")
        
        # Generate objectives based on skills and difficulty
        objectives = []
        
        for skill in skills:
            if difficulty == "easy":
                objectives.append(f"Demonstrate basic understanding of {skill}")
            elif difficulty == "medium":
                objectives.append(f"Apply {skill} concepts to solve problems")
            elif difficulty == "hard":
                objectives.append(f"Analyze and evaluate {skill} in complex scenarios")
            else:
                objectives.append(f"Synthesize {skill} with other concepts creatively")
        
        # Add general objectives
        if not objectives:
            objectives = [
                f"Demonstrate {difficulty}-level understanding of the subject matter",
                f"Apply learned concepts to {difficulty} problems",
                f"Show proficiency appropriate for {difficulty} level"
            ]
        
        return {
            "status": "success",
            "learning_objectives": objectives,
            "objective_count": len(objectives)
        }
    
    def validate_parameters(self, parameters: Dict[str, Any]) -> List[str]:
        return []  # No required parameters


class DomainRetrieverTool(Tool):
    """Retrieves relevant domain content"""
    
    def __init__(self, domain_retrieval_url: str = None):
        self.domain_retrieval_url = domain_retrieval_url or "http://localhost:8001/retrieve"
    
    def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        subject = parameters.get("subject", "")
        topic = parameters.get("topic", "")
        skills = parameters.get("skills", [])
        
        # Prepare retrieval query
        query = f"{subject} {topic} {' '.join(skills)}".strip()
        
        try:
            # Call domain retrieval service
            response = requests.post(
                self.domain_retrieval_url,
                json={
                    "query": query,
                    "subject": subject,
                    "topic": topic,
                    "skills": skills,
                    "max_items": 5
                },
                timeout=30
            )
            
            if response.status_code == 200:
                retrieval_data = response.json()
                return {
                    "status": "success",
                    "retrieved_content": retrieval_data,
                    "content_count": len(retrieval_data.get("items", [])),
                    "retrieval_query": query
                }
            else:
                # Fallback to mock data
                return self._generate_mock_content(subject, topic, skills)
                
        except Exception as e:
            logger.warning(f"Domain retrieval failed, using mock data: {e}")
            return self._generate_mock_content(subject, topic, skills)
    
    def _generate_mock_content(self, subject: str, topic: str, skills: List[str]) -> Dict[str, Any]:
        """Generate mock content when retrieval service is unavailable"""
        mock_items = [
            {
                "id": str(uuid.uuid4()),
                "title": f"{subject.title()} - {topic.title() if topic else 'General'}",
                "content": f"Educational content about {topic or subject}. This covers fundamental concepts and practical applications.",
                "url": f"https://example.com/{subject.lower().replace(' ', '-')}",
                "category": "educational",
                "score": 0.85
            }
        ]
        
        return {
            "status": "success",
            "retrieved_content": {
                "total_items": 1,
                "items": mock_items
            },
            "content_count": 1,
            "retrieval_query": f"{subject} {topic}",
            "note": "Using mock content - domain retrieval service unavailable"
        }
    
    def validate_parameters(self, parameters: Dict[str, Any]) -> List[str]:
        return []  # Subject or topic should be provided but not strictly required


class QuestionGeneratorTool(Tool):
    """Generates assessment questions"""
    
    def __init__(self, question_generation_url: str = None):
        self.question_generation_url = question_generation_url or "http://localhost:8002/generate"
    
    def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        num_questions = parameters.get("num_questions", 10)
        question_types = parameters.get("question_types", ["multiple_choice"])
        difficulty = parameters.get("difficulty", "medium")
        content = parameters.get("retrieved_content", {})
        
        try:
            # Call question generation service
            response = requests.post(
                self.question_generation_url,
                json={
                    "num_questions": num_questions,
                    "question_types": question_types,
                    "difficulty": difficulty,
                    "content": content
                },
                timeout=60
            )
            
            if response.status_code == 200:
                questions_data = response.json()
                return {
                    "status": "success",
                    "questions": questions_data.get("questions", []),
                    "question_count": len(questions_data.get("questions", [])),
                    "generation_metadata": questions_data.get("metadata", {})
                }
            else:
                return self._generate_mock_questions(num_questions, question_types, difficulty)
                
        except Exception as e:
            logger.warning(f"Question generation failed, using mock questions: {e}")
            return self._generate_mock_questions(num_questions, question_types, difficulty)
    
    def _generate_mock_questions(self, num_questions: int, question_types: List[str], difficulty: str) -> Dict[str, Any]:
        """Generate mock questions when generation service is unavailable"""
        questions = []
        
        for i in range(num_questions):
            question_type = question_types[i % len(question_types)]
            
            if question_type == "multiple_choice":
                question = {
                    "id": str(uuid.uuid4()),
                    "type": "multiple_choice",
                    "question": f"Sample {difficulty} multiple choice question {i+1}",
                    "options": ["Option A", "Option B", "Option C", "Option D"],
                    "correct_answer": "A",
                    "explanation": "This is a sample explanation.",
                    "difficulty": difficulty,
                    "points": 1
                }
            elif question_type == "true_false":
                question = {
                    "id": str(uuid.uuid4()),
                    "type": "true_false",
                    "question": f"Sample {difficulty} true/false question {i+1}",
                    "correct_answer": True,
                    "explanation": "This is a sample explanation.",
                    "difficulty": difficulty,
                    "points": 1
                }
            else:
                question = {
                    "id": str(uuid.uuid4()),
                    "type": "short_answer",
                    "question": f"Sample {difficulty} short answer question {i+1}",
                    "sample_answer": "Sample answer for this question.",
                    "difficulty": difficulty,
                    "points": 2
                }
            
            questions.append(question)
        
        return {
            "status": "success",
            "questions": questions,
            "question_count": len(questions),
            "generation_metadata": {"note": "Mock questions generated"},
            "note": "Using mock questions - generation service unavailable"
        }
    
    def validate_parameters(self, parameters: Dict[str, Any]) -> List[str]:
        errors = []
        num_questions = parameters.get("num_questions", 10)
        if not isinstance(num_questions, int) or num_questions < 1 or num_questions > 50:
            errors.append("num_questions must be between 1 and 50")
        return errors


class AssessmentStoreTool(Tool):
    """Stores generated assessment"""
    
    def __init__(self, long_term_memory):
        self.long_term_memory = long_term_memory
    
    def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        user_id = parameters.get("user_id")
        assessment_data = parameters.get("assessment_data", {})
        
        # Generate assessment ID
        assessment_id = f"assessment_{int(datetime.utcnow().timestamp())}"
        
        # Prepare assessment record
        assessment_record = {
            "assessment_id": assessment_id,
            "user_id": user_id,
            "title": assessment_data.get("title", "Generated Assessment"),
            "subject": assessment_data.get("subject", "General"),
            "topic": assessment_data.get("topic"),
            "difficulty": assessment_data.get("difficulty", "medium"),
            "question_types": assessment_data.get("question_types", []),
            "skills_assessed": assessment_data.get("skills", []),
            "total_questions": len(assessment_data.get("questions", [])),
            "questions_data": assessment_data.get("questions", []),
            "retrieved_content": assessment_data.get("retrieved_content"),
            "status": "generated"
        }
        
        # Store in long-term memory
        success = self.long_term_memory.save_assessment_history(assessment_record)
        
        if success:
            return {
                "status": "success",
                "assessment_id": assessment_id,
                "stored_questions": assessment_record["total_questions"],
                "storage_timestamp": datetime.utcnow().isoformat()
            }
        else:
            return {
                "status": "error",
                "error": "Failed to store assessment in database"
            }
    
    def validate_parameters(self, parameters: Dict[str, Any]) -> List[str]:
        errors = []
        if "user_id" not in parameters:
            errors.append("user_id is required")
        return errors


class InsightGeneratorTool(Tool):
    """Generates assessment insights"""
    
    def __init__(self, long_term_memory):
        self.long_term_memory = long_term_memory
    
    def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        assessment_data = parameters.get("assessment_data", {})
        assessment_id = assessment_data.get("assessment_id")
        
        # Generate insights based on assessment
        insights = []
        
        difficulty = assessment_data.get("difficulty", "medium")
        total_questions = assessment_data.get("total_questions", 0)
        skills = assessment_data.get("skills_assessed", [])
        
        # Difficulty insight
        insights.append({
            "insight_type": "difficulty_analysis",
            "title": f"Assessment Difficulty: {difficulty.title()}",
            "description": f"This assessment is designed at {difficulty} level with {total_questions} questions.",
            "confidence_score": 0.9,
            "recommended_actions": [f"Suitable for learners at {difficulty} proficiency level"],
            "priority_level": "medium"
        })
        
        # Skills coverage insight
        if skills:
            insights.append({
                "insight_type": "skill_coverage",
                "title": f"Skills Assessment Coverage",
                "description": f"Assessment covers {len(skills)} key skills: {', '.join(skills[:3])}{'...' if len(skills) > 3 else ''}",
                "confidence_score": 0.8,
                "recommended_actions": ["Review skill gaps after completion", "Focus on weaker skill areas"],
                "priority_level": "high"
            })
        
        # Store insights
        for insight in insights:
            insight["assessment_id"] = assessment_id
            self.long_term_memory.save_assessment_insight(insight)
        
        return {
            "status": "success",
            "insights_generated": len(insights),
            "insights": insights
        }
    
    def validate_parameters(self, parameters: Dict[str, Any]) -> List[str]:
        return []


class MailerTool(Tool):
    """Sends email notifications"""
    
    def __init__(self, mailer_service):
        self.mailer_service = mailer_service
    
    def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        recipient = parameters.get("recipient")
        email_type = parameters.get("type", "assessment_ready")
        assessment_data = parameters.get("assessment_data", {})
        
        try:
            if email_type == "assessment_ready":
                subject = "Your Assessment is Ready"
                content = f"""
                Your assessment has been generated successfully!
                
                Assessment Details:
                - Subject: {assessment_data.get('subject', 'General')}
                - Questions: {assessment_data.get('total_questions', 0)}
                - Difficulty: {assessment_data.get('difficulty', 'medium')}
                
                You can access your assessment in the platform.
                """
            else:
                subject = "Notification from Assessment System"
                content = "You have a new notification from the assessment system."
            
            # Send email through mailer service
            success = self.mailer_service.send_email(
                to_email=recipient,
                subject=subject,
                content=content,
                email_type=email_type
            )
            
            return {
                "status": "success" if success else "failed",
                "recipient": recipient,
                "email_type": email_type,
                "sent_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "recipient": recipient
            }
    
    def validate_parameters(self, parameters: Dict[str, Any]) -> List[str]:
        errors = []
        if "recipient" not in parameters:
            errors.append("recipient email is required")
        return errors


class ToolSelector:
    """Manages and executes tools based on execution steps"""
    
    def __init__(self, long_term_memory, short_term_memory, skill_graph, mailer_service=None):
        self.long_term_memory = long_term_memory
        self.short_term_memory = short_term_memory
        self.skill_graph = skill_graph
        self.mailer_service = mailer_service
        
        # Initialize available tools
        self.tools = {
            "parameter_validator": ParameterValidatorTool(),
            "skill_analyzer": SkillAnalyzerTool(long_term_memory, skill_graph),
            "objective_generator": ObjectiveGeneratorTool(),
            "domain_retriever": DomainRetrieverTool(),
            "question_generator": QuestionGeneratorTool(),
            "assessment_store": AssessmentStoreTool(long_term_memory),
            "insight_generator": InsightGeneratorTool(long_term_memory),
            "mailer": MailerTool(mailer_service) if mailer_service else None
        }
    
    def execute_step(self, step: ExecutionStep, context: Dict[str, Any] = None) -> ExecutionStep:
        """Execute a single step"""
        context = context or {}
        start_time = datetime.utcnow()
        
        try:
            # Get the tool
            tool = self.tools.get(step.tool_name)
            if not tool:
                step.status = StepStatus.FAILED
                step.error = f"Tool '{step.tool_name}' not found"
                return step
            
            # Validate parameters
            validation_errors = tool.validate_parameters(step.parameters)
            if validation_errors:
                step.status = StepStatus.FAILED
                step.error = f"Parameter validation failed: {', '.join(validation_errors)}"
                return step
            
            # Execute tool
            step.status = StepStatus.IN_PROGRESS
            result = tool.execute(step.parameters)
            
            # Update step with result
            step.result = result
            step.status = StepStatus.COMPLETED if result.get("status") == "success" else StepStatus.FAILED
            
            if step.status == StepStatus.FAILED:
                step.error = result.get("error", "Tool execution failed")
            
            # Calculate execution time
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            step.execution_time_ms = int(execution_time)
            
            logger.info(f"Step {step.step_id} executed: {step.status.value} in {execution_time:.0f}ms")
            
        except Exception as e:
            step.status = StepStatus.FAILED
            step.error = str(e)
            logger.error(f"Error executing step {step.step_id}: {e}")
        
        return step
    
    def get_available_tools(self) -> List[str]:
        """Get list of available tool names"""
        return [name for name, tool in self.tools.items() if tool is not None]
    
    def add_tool(self, name: str, tool: Tool):
        """Add a new tool to the selector"""
        self.tools[name] = tool
        logger.info(f"Tool '{name}' added to selector")
    
    def remove_tool(self, name: str):
        """Remove a tool from the selector"""
        if name in self.tools:
            del self.tools[name]
            logger.info(f"Tool '{name}' removed from selector")
