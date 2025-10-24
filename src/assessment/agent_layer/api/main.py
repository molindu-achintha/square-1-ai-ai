"""
FastAPI application for the Agent Layer
Provides REST API endpoints for assessment generation and management
"""
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
import logging
import asyncio
from datetime import datetime

from ..orchestrator import AgentOrchestrator
from ..config.settings import settings

# Configure logging
logging.basicConfig(level=getattr(logging, settings.log_level))
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description=settings.api_description,
    debug=settings.debug
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize orchestrator
orchestrator = AgentOrchestrator()


# Pydantic models for API
class AssessmentRequest(BaseModel):
    """Request model for assessment generation"""
    query: str = Field(..., description="Natural language query for assessment generation")
    user_id: str = Field(..., description="Unique user identifier")
    session_id: Optional[str] = Field(None, description="Session identifier (optional)")
    subject: Optional[str] = Field(None, description="Subject area")
    topic: Optional[str] = Field(None, description="Specific topic")
    difficulty: Optional[str] = Field(None, description="Difficulty level")
    question_types: Optional[List[str]] = Field(None, description="Types of questions")
    num_questions: Optional[int] = Field(None, description="Number of questions", ge=1, le=50)
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")


class ProgressRequest(BaseModel):
    """Request model for progress analysis"""
    user_id: str = Field(..., description="Unique user identifier")
    time_period_days: Optional[int] = Field(30, description="Analysis period in days", ge=1, le=365)


class SkillRecommendationRequest(BaseModel):
    """Request model for skill recommendations"""
    user_id: str = Field(..., description="Unique user identifier")
    interests: Optional[List[str]] = Field(None, description="Areas of interest")
    target_skills: Optional[List[str]] = Field(None, description="Target skills to achieve")


class UserProfileRequest(BaseModel):
    """Request model for user profile updates"""
    user_id: str = Field(..., description="Unique user identifier")
    name: Optional[str] = Field(None, description="User name")
    email: Optional[str] = Field(None, description="User email")
    preferred_difficulty: Optional[str] = Field(None, description="Preferred difficulty level")
    preferred_question_types: Optional[List[str]] = Field(None, description="Preferred question types")
    learning_style: Optional[str] = Field(None, description="Learning style preference")
    timezone: Optional[str] = Field(None, description="User timezone")


class SkillUpdateRequest(BaseModel):
    """Request model for skill updates"""
    user_id: str = Field(..., description="Unique user identifier")
    skill_name: str = Field(..., description="Name of the skill")
    skill_category: Optional[str] = Field(None, description="Skill category")
    proficiency_level: float = Field(..., description="Proficiency level (0.0 to 1.0)", ge=0.0, le=1.0)
    confidence_score: Optional[float] = Field(None, description="Confidence score (0.0 to 1.0)", ge=0.0, le=1.0)
    time_spent_minutes: Optional[int] = Field(None, description="Time spent learning this skill", ge=0)


# Dependency functions
async def get_orchestrator() -> AgentOrchestrator:
    """Dependency to get orchestrator instance"""
    if not orchestrator.is_initialized:
        raise HTTPException(status_code=503, detail="System not initialized")
    return orchestrator


# API Endpoints
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Square One AI - Agent Layer API",
        "version": settings.api_version,
        "status": "running",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/health")
async def health_check(orchestrator: AgentOrchestrator = Depends(get_orchestrator)):
    """System health check endpoint"""
    try:
        status = orchestrator.get_system_status()
        
        if status["overall_health"] == "healthy":
            return JSONResponse(content=status, status_code=200)
        elif status["overall_health"] == "degraded":
            return JSONResponse(content=status, status_code=200)  # Still operational
        else:
            return JSONResponse(content=status, status_code=503)
            
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            content={"status": "error", "error": str(e)},
            status_code=503
        )


@app.post("/api/assessment/generate")
async def generate_assessment(
    request: AssessmentRequest,
    background_tasks: BackgroundTasks,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """Generate personalized assessment"""
    try:
        # Build context from request
        context = request.context or {}
        
        # Add explicit parameters to context
        if request.subject:
            context["subject"] = request.subject
        if request.topic:
            context["topic"] = request.topic
        if request.difficulty:
            context["difficulty"] = request.difficulty
        if request.question_types:
            context["question_types"] = request.question_types
        if request.num_questions:
            context["num_questions"] = request.num_questions
        
        # Process the request
        result = await orchestrator.process_request(
            query=request.query,
            user_id=request.user_id,
            session_id=request.session_id,
            context=context
        )
        
        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("error"))
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating assessment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/progress/analyze")
async def analyze_progress(
    request: ProgressRequest,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """Analyze user learning progress"""
    try:
        query = f"analyze my progress over the last {request.time_period_days} days"
        
        result = await orchestrator.process_request(
            query=query,
            user_id=request.user_id,
            context={"time_period_days": request.time_period_days}
        )
        
        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("error"))
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error analyzing progress: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/recommendations/skills")
async def get_skill_recommendations(
    request: SkillRecommendationRequest,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """Get personalized skill recommendations"""
    try:
        query = "recommend skills for me to learn"
        context = {}
        
        if request.interests:
            context["interests"] = request.interests
        if request.target_skills:
            context["target_skills"] = request.target_skills
        
        result = await orchestrator.process_request(
            query=query,
            user_id=request.user_id,
            context=context
        )
        
        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("error"))
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/user/{user_id}/profile")
async def get_user_profile(
    user_id: str,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """Get user profile information"""
    try:
        profile = orchestrator.long_term_memory.get_user_profile(user_id)
        
        if not profile:
            raise HTTPException(status_code=404, detail="User profile not found")
        
        return {
            "status": "success",
            "profile": profile
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user profile: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/user/profile")
async def update_user_profile(
    request: UserProfileRequest,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """Update user profile"""
    try:
        # Convert request to dict, excluding None values
        profile_data = {k: v for k, v in request.dict().items() if v is not None}
        
        success = orchestrator.long_term_memory.create_or_update_user_profile(profile_data)
        
        if not success:
            raise HTTPException(status_code=400, detail="Failed to update user profile")
        
        return {
            "status": "success",
            "message": "User profile updated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user profile: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/user/{user_id}/skills")
async def get_user_skills(
    user_id: str,
    category: Optional[str] = None,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """Get user skills"""
    try:
        skills = orchestrator.long_term_memory.get_user_skills(user_id, category)
        
        return {
            "status": "success",
            "skills": skills,
            "total_skills": len(skills)
        }
        
    except Exception as e:
        logger.error(f"Error getting user skills: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/user/skills")
async def update_user_skill(
    request: SkillUpdateRequest,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """Update user skill"""
    try:
        skill_data = request.dict()
        success = orchestrator.long_term_memory.update_user_skill(
            request.user_id, 
            skill_data
        )
        
        if not success:
            raise HTTPException(status_code=400, detail="Failed to update user skill")
        
        return {
            "status": "success",
            "message": f"Skill '{request.skill_name}' updated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user skill: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/user/{user_id}/assessments")
async def get_assessment_history(
    user_id: str,
    limit: int = 10,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """Get user assessment history"""
    try:
        history = orchestrator.long_term_memory.get_assessment_history(user_id, limit)
        
        return {
            "status": "success",
            "assessments": history,
            "total_assessments": len(history)
        }
        
    except Exception as e:
        logger.error(f"Error getting assessment history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/user/{user_id}/insights")
async def get_user_insights(
    user_id: str,
    limit: int = 5,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """Get user insights"""
    try:
        insights = orchestrator.long_term_memory.get_user_insights(user_id, limit)
        
        return {
            "status": "success",
            "insights": insights,
            "total_insights": len(insights)
        }
        
    except Exception as e:
        logger.error(f"Error getting user insights: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/skills/graph/analytics")
async def get_skill_graph_analytics(
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """Get skill graph analytics"""
    try:
        analytics = orchestrator.skill_graph.get_skill_analytics()
        
        return {
            "status": "success",
            "analytics": analytics
        }
        
    except Exception as e:
        logger.error(f"Error getting skill graph analytics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/skills/categories/{category}")
async def get_skills_by_category(
    category: str,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """Get skills by category"""
    try:
        skills = orchestrator.skill_graph.get_skills_by_category(category)
        
        return {
            "status": "success",
            "category": category,
            "skills": skills,
            "total_skills": len(skills)
        }
        
    except Exception as e:
        logger.error(f"Error getting skills by category: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/user/{user_id}/learning-path")
async def get_learning_path(
    user_id: str,
    target_skills: str,  # Comma-separated list
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """Generate learning path for user"""
    try:
        target_skill_list = [skill.strip() for skill in target_skills.split(",")]
        user_skills = orchestrator.long_term_memory.get_user_skills(user_id)
        current_skill_names = [skill["skill_name"] for skill in user_skills]
        
        learning_path = orchestrator.skill_graph.generate_learning_path(
            target_skill_list, current_skill_names
        )
        
        return {
            "status": "success",
            "target_skills": target_skill_list,
            "current_skills": current_skill_names,
            "learning_path": learning_path,
            "path_length": len(learning_path)
        }
        
    except Exception as e:
        logger.error(f"Error generating learning path: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/system/stats")
async def get_system_stats(
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """Get system statistics"""
    try:
        # Get email stats
        email_stats = orchestrator.mailer_service.get_email_stats()
        
        # Get skill graph analytics
        skill_analytics = orchestrator.skill_graph.get_skill_analytics()
        
        return {
            "status": "success",
            "timestamp": datetime.utcnow().isoformat(),
            "email_stats": email_stats,
            "skill_graph": skill_analytics,
            "system_info": {
                "version": settings.api_version,
                "environment": settings.environment
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting system stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": "error",
            "error": exc.detail,
            "timestamp": datetime.utcnow().isoformat()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "error": "Internal server error",
            "timestamp": datetime.utcnow().isoformat()
        }
    )


# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize system on startup"""
    logger.info("Starting Agent Layer API...")
    
    if not orchestrator.is_initialized:
        logger.error("Failed to initialize orchestrator")
    else:
        logger.info("Agent Layer API started successfully")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down Agent Layer API...")
    
    # Close database connections
    try:
        orchestrator.skill_graph.neo4j_manager.close()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error(f"Error closing connections: {e}")


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
