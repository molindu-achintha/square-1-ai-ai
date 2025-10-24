"""
Planner/Reasoner - Core logic engine for task planning and execution
Creates execution plans by reasoning over memory and skill graph
"""
import logging
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from dataclasses import dataclass
from datetime import datetime
import uuid

from .query_analyzer import QueryIntent, QueryAnalysisResult
from ..memory.long_term_memory import LongTermMemory
from ..memory.short_term_memory import ShortTermMemory
from ..skill_graph.skill_graph import SkillGraph

logger = logging.getLogger(__name__)


class TaskType(Enum):
    """Types of tasks the planner can handle"""
    ASSESSMENT_GENERATION = "assessment_generation"
    SKILL_ANALYSIS = "skill_analysis"
    LEARNING_PATH_CREATION = "learning_path_creation"
    PROGRESS_EVALUATION = "progress_evaluation"
    RECOMMENDATION_GENERATION = "recommendation_generation"


class StepStatus(Enum):
    """Status of execution steps"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class ExecutionStep:
    """Individual step in execution plan"""
    step_id: str
    step_type: str
    description: str
    tool_name: str
    parameters: Dict[str, Any]
    dependencies: List[str]
    status: StepStatus
    result: Optional[Any] = None
    error: Optional[str] = None
    execution_time_ms: Optional[int] = None


@dataclass
class ExecutionPlan:
    """Complete execution plan for a task"""
    plan_id: str
    task_type: TaskType
    description: str
    steps: List[ExecutionStep]
    estimated_duration_minutes: int
    priority: str
    created_at: datetime
    context: Dict[str, Any]


class PlannerReasoner:
    """Plans and reasons about task execution strategies"""
    
    def __init__(self):
        self.long_term_memory = LongTermMemory()
        self.short_term_memory = ShortTermMemory()
        self.skill_graph = SkillGraph()
    
    def create_execution_plan(self, query_result: QueryAnalysisResult, 
                            user_id: str, session_id: str) -> ExecutionPlan:
        """Create execution plan based on query analysis"""
        try:
            # Get user context
            user_context = self._gather_user_context(user_id, session_id)
            
            # Determine task type from intent
            task_type = self._map_intent_to_task_type(query_result.intent)
            
            # Create plan based on task type
            if task_type == TaskType.ASSESSMENT_GENERATION:
                plan = self._plan_assessment_generation(query_result, user_context)
            elif task_type == TaskType.SKILL_ANALYSIS:
                plan = self._plan_skill_analysis(query_result, user_context)
            elif task_type == TaskType.LEARNING_PATH_CREATION:
                plan = self._plan_learning_path_creation(query_result, user_context)
            elif task_type == TaskType.PROGRESS_EVALUATION:
                plan = self._plan_progress_evaluation(query_result, user_context)
            elif task_type == TaskType.RECOMMENDATION_GENERATION:
                plan = self._plan_recommendation_generation(query_result, user_context)
            else:
                plan = self._create_fallback_plan(query_result, user_context)
            
            # Store plan in short-term memory
            self.short_term_memory.set_current_task(session_id, {
                "plan_id": plan.plan_id,
                "task_type": plan.task_type.value,
                "description": plan.description
            })
            
            logger.info(f"Execution plan created: {plan.plan_id} for user {user_id}")
            return plan
            
        except Exception as e:
            logger.error(f"Error creating execution plan: {e}")
            return self._create_error_plan(str(e))
    
    def _gather_user_context(self, user_id: str, session_id: str) -> Dict[str, Any]:
        """Gather relevant user context for planning"""
        context = {
            "user_id": user_id,
            "session_id": session_id,
            "user_profile": None,
            "user_skills": [],
            "recent_assessments": [],
            "learning_patterns": {},
            "session_context": {}
        }
        
        try:
            # Get user profile and preferences
            context["user_profile"] = self.long_term_memory.get_user_profile(user_id)
            
            # Get user skills
            context["user_skills"] = self.long_term_memory.get_user_skills(user_id)
            
            # Get recent assessment history
            context["recent_assessments"] = self.long_term_memory.get_assessment_history(user_id, limit=5)
            
            # Get learning patterns
            context["learning_patterns"] = self.long_term_memory.get_learning_patterns(user_id)
            
            # Get session context
            context["session_context"] = self.short_term_memory.get_context(session_id) or {}
            
        except Exception as e:
            logger.warning(f"Error gathering user context: {e}")
        
        return context
    
    def _map_intent_to_task_type(self, intent: QueryIntent) -> TaskType:
        """Map query intent to task type"""
        mapping = {
            QueryIntent.GENERATE_ASSESSMENT: TaskType.ASSESSMENT_GENERATION,
            QueryIntent.ANALYZE_PROGRESS: TaskType.PROGRESS_EVALUATION,
            QueryIntent.GET_LEARNING_PATH: TaskType.LEARNING_PATH_CREATION,
            QueryIntent.GET_RECOMMENDATIONS: TaskType.RECOMMENDATION_GENERATION,
            QueryIntent.UPDATE_PREFERENCES: TaskType.SKILL_ANALYSIS
        }
        return mapping.get(intent, TaskType.ASSESSMENT_GENERATION)
    
    def _plan_assessment_generation(self, query_result: QueryAnalysisResult, 
                                  context: Dict[str, Any]) -> ExecutionPlan:
        """Plan assessment generation workflow"""
        plan_id = str(uuid.uuid4())
        steps = []
        
        # Merge parameters with defaults
        params = {**query_result.suggested_defaults, **query_result.parameters}
        
        # Step 1: Validate and enrich parameters
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_1",
            step_type="parameter_validation",
            description="Validate and enrich assessment parameters",
            tool_name="parameter_validator",
            parameters={"query_params": params, "user_context": context},
            dependencies=[],
            status=StepStatus.PENDING
        ))
        
        # Step 2: Analyze user skills for personalization
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_2",
            step_type="skill_analysis",
            description="Analyze user skills for personalized difficulty",
            tool_name="skill_analyzer",
            parameters={"user_id": context["user_id"], "subject": params.get("subject")},
            dependencies=[f"{plan_id}_step_1"],
            status=StepStatus.PENDING
        ))
        
        # Step 3: Generate learning objectives
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_3",
            step_type="objective_generation",
            description="Generate learning objectives based on skills",
            tool_name="objective_generator",
            parameters={"skills": params.get("skills", []), "difficulty": params.get("difficulty")},
            dependencies=[f"{plan_id}_step_2"],
            status=StepStatus.PENDING
        ))
        
        # Step 4: Retrieve domain content
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_4",
            step_type="content_retrieval",
            description="Retrieve relevant domain content",
            tool_name="domain_retriever",
            parameters={
                "subject": params.get("subject"),
                "topic": params.get("topic"),
                "skills": params.get("skills", [])
            },
            dependencies=[f"{plan_id}_step_3"],
            status=StepStatus.PENDING
        ))
        
        # Step 5: Generate questions
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_5",
            step_type="question_generation",
            description="Generate assessment questions",
            tool_name="question_generator",
            parameters={
                "num_questions": params.get("num_questions", 10),
                "question_types": params.get("question_types", ["multiple_choice"]),
                "difficulty": params.get("difficulty", "medium")
            },
            dependencies=[f"{plan_id}_step_4"],
            status=StepStatus.PENDING
        ))
        
        # Step 6: Store assessment
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_6",
            step_type="assessment_storage",
            description="Store generated assessment",
            tool_name="assessment_store",
            parameters={"user_id": context["user_id"]},
            dependencies=[f"{plan_id}_step_5"],
            status=StepStatus.PENDING
        ))
        
        # Step 7: Generate insights
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_7",
            step_type="insight_generation",
            description="Generate assessment insights",
            tool_name="insight_generator",
            parameters={"assessment_data": "from_previous_step"},
            dependencies=[f"{plan_id}_step_6"],
            status=StepStatus.PENDING
        ))
        
        # Step 8: Send notification (optional)
        if context.get("user_profile", {}).get("email"):
            steps.append(ExecutionStep(
                step_id=f"{plan_id}_step_8",
                step_type="notification",
                description="Send assessment completion notification",
                tool_name="mailer",
                parameters={
                    "recipient": context["user_profile"]["email"],
                    "type": "assessment_ready"
                },
                dependencies=[f"{plan_id}_step_7"],
                status=StepStatus.PENDING
            ))
        
        return ExecutionPlan(
            plan_id=plan_id,
            task_type=TaskType.ASSESSMENT_GENERATION,
            description=f"Generate {params.get('num_questions', 10)} {params.get('difficulty', 'medium')} questions for {params.get('subject', 'general')}",
            steps=steps,
            estimated_duration_minutes=5,
            priority="high",
            created_at=datetime.utcnow(),
            context=context
        )
    
    def _plan_skill_analysis(self, query_result: QueryAnalysisResult, 
                           context: Dict[str, Any]) -> ExecutionPlan:
        """Plan skill analysis workflow"""
        plan_id = str(uuid.uuid4())
        steps = []
        
        # Step 1: Gather user skill data
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_1",
            step_type="skill_data_gathering",
            description="Gather comprehensive user skill data",
            tool_name="skill_data_collector",
            parameters={"user_id": context["user_id"]},
            dependencies=[],
            status=StepStatus.PENDING
        ))
        
        # Step 2: Analyze skill gaps
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_2",
            step_type="gap_analysis",
            description="Identify skill gaps and weaknesses",
            tool_name="gap_analyzer",
            parameters={"threshold": 0.6},
            dependencies=[f"{plan_id}_step_1"],
            status=StepStatus.PENDING
        ))
        
        # Step 3: Generate skill insights
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_3",
            step_type="skill_insights",
            description="Generate actionable skill insights",
            tool_name="skill_insight_generator",
            parameters={"include_recommendations": True},
            dependencies=[f"{plan_id}_step_2"],
            status=StepStatus.PENDING
        ))
        
        return ExecutionPlan(
            plan_id=plan_id,
            task_type=TaskType.SKILL_ANALYSIS,
            description="Analyze user skills and identify improvement areas",
            steps=steps,
            estimated_duration_minutes=3,
            priority="medium",
            created_at=datetime.utcnow(),
            context=context
        )
    
    def _plan_learning_path_creation(self, query_result: QueryAnalysisResult, 
                                   context: Dict[str, Any]) -> ExecutionPlan:
        """Plan learning path creation workflow"""
        plan_id = str(uuid.uuid4())
        steps = []
        
        params = {**query_result.suggested_defaults, **query_result.parameters}
        target_skills = params.get("target_skills", [])
        
        # Step 1: Analyze current skills
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_1",
            step_type="current_skill_analysis",
            description="Analyze user's current skill levels",
            tool_name="skill_analyzer",
            parameters={"user_id": context["user_id"]},
            dependencies=[],
            status=StepStatus.PENDING
        ))
        
        # Step 2: Generate learning path
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_2",
            step_type="path_generation",
            description="Generate optimal learning path",
            tool_name="path_generator",
            parameters={"target_skills": target_skills},
            dependencies=[f"{plan_id}_step_1"],
            status=StepStatus.PENDING
        ))
        
        # Step 3: Estimate timeline
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_3",
            step_type="timeline_estimation",
            description="Estimate learning timeline and milestones",
            tool_name="timeline_estimator",
            parameters={"user_pace": context.get("learning_patterns", {}).get("assessment_frequency", 1)},
            dependencies=[f"{plan_id}_step_2"],
            status=StepStatus.PENDING
        ))
        
        return ExecutionPlan(
            plan_id=plan_id,
            task_type=TaskType.LEARNING_PATH_CREATION,
            description=f"Create learning path for {len(target_skills)} target skills",
            steps=steps,
            estimated_duration_minutes=4,
            priority="medium",
            created_at=datetime.utcnow(),
            context=context
        )
    
    def _plan_progress_evaluation(self, query_result: QueryAnalysisResult, 
                                context: Dict[str, Any]) -> ExecutionPlan:
        """Plan progress evaluation workflow"""
        plan_id = str(uuid.uuid4())
        steps = []
        
        # Step 1: Collect progress data
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_1",
            step_type="progress_data_collection",
            description="Collect user progress and performance data",
            tool_name="progress_collector",
            parameters={"user_id": context["user_id"], "time_period": "30_days"},
            dependencies=[],
            status=StepStatus.PENDING
        ))
        
        # Step 2: Analyze trends
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_2",
            step_type="trend_analysis",
            description="Analyze learning trends and patterns",
            tool_name="trend_analyzer",
            parameters={"include_predictions": True},
            dependencies=[f"{plan_id}_step_1"],
            status=StepStatus.PENDING
        ))
        
        # Step 3: Generate progress report
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_3",
            step_type="report_generation",
            description="Generate comprehensive progress report",
            tool_name="progress_reporter",
            parameters={"format": "detailed", "include_charts": True},
            dependencies=[f"{plan_id}_step_2"],
            status=StepStatus.PENDING
        ))
        
        return ExecutionPlan(
            plan_id=plan_id,
            task_type=TaskType.PROGRESS_EVALUATION,
            description="Evaluate user learning progress and generate report",
            steps=steps,
            estimated_duration_minutes=6,
            priority="medium",
            created_at=datetime.utcnow(),
            context=context
        )
    
    def _plan_recommendation_generation(self, query_result: QueryAnalysisResult, 
                                      context: Dict[str, Any]) -> ExecutionPlan:
        """Plan recommendation generation workflow"""
        plan_id = str(uuid.uuid4())
        steps = []
        
        # Step 1: Analyze user preferences and history
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_1",
            step_type="preference_analysis",
            description="Analyze user preferences and learning history",
            tool_name="preference_analyzer",
            parameters={"user_id": context["user_id"]},
            dependencies=[],
            status=StepStatus.PENDING
        ))
        
        # Step 2: Generate skill recommendations
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_2",
            step_type="skill_recommendations",
            description="Generate personalized skill recommendations",
            tool_name="skill_recommender",
            parameters={"max_recommendations": 10},
            dependencies=[f"{plan_id}_step_1"],
            status=StepStatus.PENDING
        ))
        
        # Step 3: Rank and prioritize recommendations
        steps.append(ExecutionStep(
            step_id=f"{plan_id}_step_3",
            step_type="recommendation_ranking",
            description="Rank recommendations by relevance and impact",
            tool_name="recommendation_ranker",
            parameters={"ranking_criteria": ["relevance", "difficulty_match", "time_investment"]},
            dependencies=[f"{plan_id}_step_2"],
            status=StepStatus.PENDING
        ))
        
        return ExecutionPlan(
            plan_id=plan_id,
            task_type=TaskType.RECOMMENDATION_GENERATION,
            description="Generate personalized learning recommendations",
            steps=steps,
            estimated_duration_minutes=3,
            priority="low",
            created_at=datetime.utcnow(),
            context=context
        )
    
    def _create_fallback_plan(self, query_result: QueryAnalysisResult, 
                            context: Dict[str, Any]) -> ExecutionPlan:
        """Create fallback plan for unknown intents"""
        plan_id = str(uuid.uuid4())
        
        steps = [
            ExecutionStep(
                step_id=f"{plan_id}_step_1",
                step_type="intent_clarification",
                description="Request clarification of user intent",
                tool_name="clarification_handler",
                parameters={"original_query": query_result.raw_query},
                dependencies=[],
                status=StepStatus.PENDING
            )
        ]
        
        return ExecutionPlan(
            plan_id=plan_id,
            task_type=TaskType.ASSESSMENT_GENERATION,
            description="Handle unclear request with clarification",
            steps=steps,
            estimated_duration_minutes=1,
            priority="low",
            created_at=datetime.utcnow(),
            context=context
        )
    
    def _create_error_plan(self, error_message: str) -> ExecutionPlan:
        """Create error handling plan"""
        plan_id = str(uuid.uuid4())
        
        steps = [
            ExecutionStep(
                step_id=f"{plan_id}_step_1",
                step_type="error_handling",
                description="Handle planning error",
                tool_name="error_handler",
                parameters={"error": error_message},
                dependencies=[],
                status=StepStatus.FAILED,
                error=error_message
            )
        ]
        
        return ExecutionPlan(
            plan_id=plan_id,
            task_type=TaskType.ASSESSMENT_GENERATION,
            description=f"Error handling: {error_message}",
            steps=steps,
            estimated_duration_minutes=0,
            priority="high",
            created_at=datetime.utcnow(),
            context={}
        )
    
    def optimize_plan(self, plan: ExecutionPlan, constraints: Dict[str, Any] = None) -> ExecutionPlan:
        """Optimize execution plan based on constraints"""
        try:
            constraints = constraints or {}
            
            # Time constraint optimization
            if "max_duration_minutes" in constraints:
                max_duration = constraints["max_duration_minutes"]
                if plan.estimated_duration_minutes > max_duration:
                    plan = self._reduce_plan_complexity(plan, max_duration)
            
            # Resource constraint optimization
            if "available_tools" in constraints:
                available_tools = constraints["available_tools"]
                plan.steps = [step for step in plan.steps if step.tool_name in available_tools]
            
            # Priority-based optimization
            if constraints.get("high_priority_only", False):
                plan.steps = [step for step in plan.steps if step.step_type in ["question_generation", "assessment_storage"]]
            
            logger.info(f"Plan {plan.plan_id} optimized with constraints")
            return plan
            
        except Exception as e:
            logger.error(f"Error optimizing plan: {e}")
            return plan
    
    def _reduce_plan_complexity(self, plan: ExecutionPlan, max_duration: int) -> ExecutionPlan:
        """Reduce plan complexity to meet time constraints"""
        # Remove optional steps
        optional_steps = ["insight_generation", "notification"]
        plan.steps = [step for step in plan.steps if step.step_type not in optional_steps]
        
        # Update estimated duration
        plan.estimated_duration_minutes = min(max_duration, plan.estimated_duration_minutes - 2)
        
        return plan
