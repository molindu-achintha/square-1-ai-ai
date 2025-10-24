"""
Main Orchestrator - Coordinates all agent layer components
Manages the complete workflow from query to result delivery
"""
import logging
import asyncio
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime

from .components import (
    QueryAnalyzer, PlannerReasoner, ToolSelector, ReportingAgent, MailerService,
    QueryIntent, ExecutionPlan, ExecutionStep, StepStatus, InsightReport
)
from .memory import LongTermMemory, ShortTermMemory
from .skill_graph import SkillGraph
from .database.connections import postgres_manager, redis_manager, neo4j_manager

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """Main orchestrator for the agent layer system"""
    
    def __init__(self):
        # Initialize core components
        self.long_term_memory = LongTermMemory()
        self.short_term_memory = ShortTermMemory()
        self.skill_graph = SkillGraph()
        self.mailer_service = MailerService()
        
        # Initialize agent components
        self.query_analyzer = QueryAnalyzer()
        self.planner_reasoner = PlannerReasoner()
        self.tool_selector = ToolSelector(
            self.long_term_memory, 
            self.short_term_memory, 
            self.skill_graph,
            self.mailer_service
        )
        self.reporting_agent = ReportingAgent(self.long_term_memory, self.skill_graph)
        
        # System state
        self.is_initialized = False
        self._initialize_system()
    
    def _initialize_system(self):
        """Initialize the agent system"""
        try:
            # Create database tables
            postgres_manager.create_tables()
            
            # Initialize skill graph with default skills
            self.skill_graph.initialize_default_skills()
            
            self.is_initialized = True
            logger.info("Agent orchestrator initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize agent orchestrator: {e}")
            self.is_initialized = False
    
    async def process_request(self, query: str, user_id: str, 
                            session_id: str = None, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Main entry point for processing user requests"""
        try:
            if not self.is_initialized:
                return self._create_error_response("System not initialized")
            
            # Generate session ID if not provided
            if not session_id:
                session_id = f"session_{user_id}_{int(datetime.utcnow().timestamp())}"
            
            # Create or get session
            await self._ensure_session(session_id, user_id, context)
            
            # Step 1: Analyze query
            logger.info(f"Processing request for user {user_id}, session {session_id}")
            query_result = self.query_analyzer.analyze_query(query, context)
            
            # Store query in session context
            self.short_term_memory.add_conversation_turn(session_id, {
                "type": "user_query",
                "content": query,
                "analysis_result": {
                    "intent": query_result.intent.value,
                    "confidence": query_result.confidence,
                    "parameters": query_result.parameters
                }
            })
            
            # Step 2: Create execution plan
            execution_plan = self.planner_reasoner.create_execution_plan(
                query_result, user_id, session_id
            )
            
            # Step 3: Execute plan
            execution_result = await self._execute_plan(execution_plan, session_id)
            
            # Step 4: Generate insights and reports
            final_result = await self._finalize_result(
                execution_result, query_result, user_id, session_id
            )
            
            # Step 5: Handle notifications
            await self._handle_notifications(final_result, user_id, session_id)
            
            # Store final result in session
            self.short_term_memory.add_conversation_turn(session_id, {
                "type": "system_response",
                "content": final_result,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            logger.info(f"Request processed successfully for user {user_id}")
            return final_result
            
        except Exception as e:
            logger.error(f"Error processing request: {e}")
            return self._create_error_response(str(e))
    
    async def _ensure_session(self, session_id: str, user_id: str, context: Dict[str, Any]):
        """Ensure session exists and is properly initialized"""
        try:
            existing_session = self.short_term_memory.get_session(session_id)
            
            if not existing_session:
                # Create new session
                initial_data = context or {}
                
                # Add user profile to initial data
                user_profile = self.long_term_memory.get_user_profile(user_id)
                if user_profile:
                    initial_data["user_preferences"] = {
                        "preferred_difficulty": user_profile.get("preferred_difficulty"),
                        "preferred_question_types": user_profile.get("preferred_question_types"),
                        "learning_style": user_profile.get("learning_style")
                    }
                
                self.short_term_memory.create_session(session_id, user_id, initial_data)
                logger.info(f"Created new session {session_id} for user {user_id}")
            else:
                # Extend existing session
                self.short_term_memory.extend_session(session_id)
                logger.debug(f"Extended existing session {session_id}")
                
        except Exception as e:
            logger.error(f"Error ensuring session: {e}")
    
    async def _execute_plan(self, plan: ExecutionPlan, session_id: str) -> Dict[str, Any]:
        """Execute the execution plan step by step"""
        try:
            execution_result = {
                "plan_id": plan.plan_id,
                "task_type": plan.task_type.value,
                "status": "in_progress",
                "completed_steps": [],
                "failed_steps": [],
                "results": {},
                "execution_time_ms": 0
            }
            
            start_time = datetime.utcnow()
            
            # Track step dependencies
            completed_step_ids = set()
            step_results = {}
            
            # Execute steps in dependency order
            for step in plan.steps:
                # Check if dependencies are met
                if not self._dependencies_met(step, completed_step_ids):
                    logger.warning(f"Skipping step {step.step_id} - dependencies not met")
                    step.status = StepStatus.SKIPPED
                    execution_result["failed_steps"].append(step.step_id)
                    continue
                
                # Update step parameters with previous results
                step.parameters = self._enrich_step_parameters(step, step_results)
                
                # Execute step
                logger.info(f"Executing step: {step.step_id} ({step.step_type})")
                executed_step = self.tool_selector.execute_step(step)
                
                # Store result
                step_results[step.step_id] = executed_step.result
                
                # Update execution tracking
                if executed_step.status == StepStatus.COMPLETED:
                    completed_step_ids.add(step.step_id)
                    execution_result["completed_steps"].append(step.step_id)
                    
                    # Store important results
                    if step.step_type in ["question_generation", "assessment_storage", "insight_generation"]:
                        execution_result["results"][step.step_type] = executed_step.result
                else:
                    execution_result["failed_steps"].append(step.step_id)
                    logger.error(f"Step {step.step_id} failed: {executed_step.error}")
                
                # Update task progress in session
                self.short_term_memory.update_task_progress(session_id, {
                    "current_step": step.step_id,
                    "completed_steps": len(execution_result["completed_steps"]),
                    "total_steps": len(plan.steps),
                    "status": "in_progress"
                })
            
            # Calculate execution time
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            execution_result["execution_time_ms"] = int(execution_time)
            
            # Determine overall status
            if len(execution_result["failed_steps"]) == 0:
                execution_result["status"] = "completed"
            elif len(execution_result["completed_steps"]) > 0:
                execution_result["status"] = "partially_completed"
            else:
                execution_result["status"] = "failed"
            
            # Mark task as completed in session
            self.short_term_memory.complete_task(session_id, {
                "execution_result": execution_result,
                "completion_status": execution_result["status"]
            })
            
            logger.info(f"Plan execution completed: {execution_result['status']} in {execution_time:.0f}ms")
            return execution_result
            
        except Exception as e:
            logger.error(f"Error executing plan: {e}")
            return {
                "plan_id": plan.plan_id,
                "status": "error",
                "error": str(e),
                "completed_steps": [],
                "failed_steps": [step.step_id for step in plan.steps],
                "results": {}
            }
    
    def _dependencies_met(self, step: ExecutionStep, completed_step_ids: set) -> bool:
        """Check if step dependencies are satisfied"""
        if not step.dependencies:
            return True
        
        return all(dep_id in completed_step_ids for dep_id in step.dependencies)
    
    def _enrich_step_parameters(self, step: ExecutionStep, step_results: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich step parameters with results from previous steps"""
        enriched_params = step.parameters.copy()
        
        # Add results from dependency steps
        for dep_id in step.dependencies:
            if dep_id in step_results and step_results[dep_id]:
                dep_result = step_results[dep_id]
                
                # Merge relevant data based on step type
                if step.step_type == "question_generation" and "retrieved_content" in dep_result:
                    enriched_params["retrieved_content"] = dep_result["retrieved_content"]
                elif step.step_type == "assessment_storage":
                    # Collect all assessment data
                    assessment_data = enriched_params.get("assessment_data", {})
                    if "questions" in dep_result:
                        assessment_data["questions"] = dep_result["questions"]
                    if "enriched_parameters" in dep_result:
                        assessment_data.update(dep_result["enriched_parameters"])
                    enriched_params["assessment_data"] = assessment_data
                elif step.step_type == "insight_generation":
                    # Pass assessment data to insight generation
                    if "assessment_id" in dep_result:
                        enriched_params["assessment_data"] = {
                            "assessment_id": dep_result["assessment_id"],
                            **enriched_params.get("assessment_data", {})
                        }
        
        return enriched_params
    
    async def _finalize_result(self, execution_result: Dict[str, Any], 
                             query_result, user_id: str, session_id: str) -> Dict[str, Any]:
        """Finalize and format the result"""
        try:
            final_result = {
                "status": "success",
                "request_id": str(uuid.uuid4()),
                "user_id": user_id,
                "session_id": session_id,
                "intent": query_result.intent.value,
                "confidence": query_result.confidence,
                "execution_summary": {
                    "plan_id": execution_result.get("plan_id"),
                    "execution_status": execution_result.get("status"),
                    "completed_steps": len(execution_result.get("completed_steps", [])),
                    "total_steps": len(execution_result.get("completed_steps", [])) + len(execution_result.get("failed_steps", [])),
                    "execution_time_ms": execution_result.get("execution_time_ms", 0)
                },
                "results": {},
                "recommendations": [],
                "metadata": {
                    "generated_at": datetime.utcnow().isoformat(),
                    "system_version": "1.0.0"
                }
            }
            
            # Extract specific results based on intent
            if query_result.intent == QueryIntent.GENERATE_ASSESSMENT:
                final_result["results"] = await self._format_assessment_result(
                    execution_result, user_id
                )
            elif query_result.intent == QueryIntent.ANALYZE_PROGRESS:
                final_result["results"] = await self._format_progress_result(
                    execution_result, user_id
                )
            elif query_result.intent == QueryIntent.GET_RECOMMENDATIONS:
                final_result["results"] = await self._format_recommendation_result(
                    execution_result, user_id
                )
            else:
                # Generic result formatting
                final_result["results"] = execution_result.get("results", {})
            
            # Add system recommendations
            if execution_result.get("status") == "completed":
                system_recommendations = await self._generate_system_recommendations(
                    user_id, query_result.intent
                )
                final_result["recommendations"] = system_recommendations
            
            return final_result
            
        except Exception as e:
            logger.error(f"Error finalizing result: {e}")
            return self._create_error_response(str(e))
    
    async def _format_assessment_result(self, execution_result: Dict[str, Any], 
                                      user_id: str) -> Dict[str, Any]:
        """Format assessment generation result"""
        result = {}
        
        # Get assessment data
        if "assessment_storage" in execution_result.get("results", {}):
            storage_result = execution_result["results"]["assessment_storage"]
            result["assessment_id"] = storage_result.get("assessment_id")
            result["total_questions"] = storage_result.get("stored_questions")
            result["status"] = "ready"
        
        # Get question data
        if "question_generation" in execution_result.get("results", {}):
            question_result = execution_result["results"]["question_generation"]
            result["questions"] = question_result.get("questions", [])
            result["generation_metadata"] = question_result.get("generation_metadata", {})
        
        # Get insights
        if "insight_generation" in execution_result.get("results", {}):
            insight_result = execution_result["results"]["insight_generation"]
            result["insights"] = insight_result.get("insights", [])
        
        return result
    
    async def _format_progress_result(self, execution_result: Dict[str, Any], 
                                    user_id: str) -> Dict[str, Any]:
        """Format progress analysis result"""
        # Generate progress report
        progress_report = self.reporting_agent.generate_progress_report(user_id)
        
        return {
            "report_id": progress_report.report_id,
            "summary": progress_report.summary,
            "insights": progress_report.insights,
            "recommendations": progress_report.recommendations,
            "metrics": progress_report.metrics,
            "confidence_score": progress_report.confidence_score
        }
    
    async def _format_recommendation_result(self, execution_result: Dict[str, Any], 
                                          user_id: str) -> Dict[str, Any]:
        """Format recommendation result"""
        user_skills = self.long_term_memory.get_user_skills(user_id)
        current_skill_names = [skill["skill_name"] for skill in user_skills]
        
        recommendations = self.skill_graph.get_skill_recommendations(current_skill_names)
        
        return {
            "skill_recommendations": recommendations,
            "current_skills_count": len(user_skills),
            "recommendation_count": len(recommendations)
        }
    
    async def _generate_system_recommendations(self, user_id: str, intent: QueryIntent) -> List[Dict[str, Any]]:
        """Generate system-level recommendations"""
        recommendations = []
        
        try:
            # Get user context
            user_skills = self.long_term_memory.get_user_skills(user_id)
            recent_assessments = self.long_term_memory.get_assessment_history(user_id, limit=5)
            
            # Intent-specific recommendations
            if intent == QueryIntent.GENERATE_ASSESSMENT:
                if len(recent_assessments) < 3:
                    recommendations.append({
                        "type": "engagement",
                        "title": "Take More Assessments",
                        "description": "Regular assessments help track your progress better.",
                        "priority": "medium"
                    })
                
                if len(user_skills) < 5:
                    recommendations.append({
                        "type": "skill_development",
                        "title": "Explore New Skills",
                        "description": "Consider learning skills in different categories to broaden your expertise.",
                        "priority": "low"
                    })
            
            elif intent == QueryIntent.ANALYZE_PROGRESS:
                recommendations.append({
                    "type": "goal_setting",
                    "title": "Set Learning Goals",
                    "description": "Define specific learning objectives to track progress more effectively.",
                    "priority": "medium"
                })
            
        except Exception as e:
            logger.error(f"Error generating system recommendations: {e}")
        
        return recommendations
    
    async def _handle_notifications(self, result: Dict[str, Any], user_id: str, session_id: str):
        """Handle email notifications and alerts"""
        try:
            # Get user profile for email
            user_profile = self.long_term_memory.get_user_profile(user_id)
            if not user_profile or not user_profile.get("email"):
                return
            
            user_email = user_profile["email"]
            
            # Send notifications based on result type
            if result.get("intent") == "generate_assessment" and result.get("status") == "success":
                assessment_data = result.get("results", {})
                if assessment_data.get("assessment_id"):
                    await asyncio.create_task(
                        self._send_assessment_notification(user_email, assessment_data)
                    )
            
        except Exception as e:
            logger.error(f"Error handling notifications: {e}")
    
    async def _send_assessment_notification(self, email: str, assessment_data: Dict[str, Any]):
        """Send assessment ready notification asynchronously"""
        try:
            # Run in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None, 
                self.mailer_service.send_assessment_notification,
                email, 
                assessment_data
            )
        except Exception as e:
            logger.error(f"Error sending assessment notification: {e}")
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create standardized error response"""
        return {
            "status": "error",
            "error": error_message,
            "request_id": str(uuid.uuid4()),
            "timestamp": datetime.utcnow().isoformat(),
            "results": {},
            "recommendations": []
        }
    
    # Health check and system status methods
    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system health status"""
        try:
            status = {
                "system_initialized": self.is_initialized,
                "timestamp": datetime.utcnow().isoformat(),
                "components": {}
            }
            
            # Check database connections
            try:
                with postgres_manager.get_session() as session:
                    session.execute("SELECT 1")
                status["components"]["postgresql"] = "healthy"
            except Exception as e:
                status["components"]["postgresql"] = f"error: {str(e)}"
            
            try:
                redis_manager.client.ping()
                status["components"]["redis"] = "healthy"
            except Exception as e:
                status["components"]["redis"] = f"error: {str(e)}"
            
            try:
                neo4j_manager.execute_query("RETURN 1")
                status["components"]["neo4j"] = "healthy"
            except Exception as e:
                status["components"]["neo4j"] = f"error: {str(e)}"
            
            # Check SMTP connection
            smtp_test = self.mailer_service.test_connection()
            status["components"]["smtp"] = smtp_test["status"]
            
            # Overall health
            unhealthy_components = [
                comp for comp, health in status["components"].items() 
                if not health.startswith("healthy")
            ]
            
            status["overall_health"] = "healthy" if not unhealthy_components else "degraded"
            status["unhealthy_components"] = unhealthy_components
            
            return status
            
        except Exception as e:
            return {
                "system_initialized": False,
                "overall_health": "error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
