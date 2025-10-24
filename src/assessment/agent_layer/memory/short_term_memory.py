"""
Short-term Memory Manager - Redis based session storage
Handles transient context, current session data, and temporary computations
"""
import json
import logging
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta

from ..database.connections import redis_manager
from ..config.settings import settings

logger = logging.getLogger(__name__)


class ShortTermMemory:
    """Manages session-based temporary data and context"""
    
    def __init__(self):
        self.redis_client = redis_manager
        self.default_ttl = settings.agent.short_term_memory_ttl
    
    def _generate_key(self, namespace: str, identifier: str) -> str:
        """Generate Redis key with namespace"""
        return f"agent_layer:{namespace}:{identifier}"
    
    def _serialize_data(self, data: Any) -> str:
        """Serialize data to JSON string"""
        try:
            if isinstance(data, (dict, list)):
                return json.dumps(data, default=str)
            return str(data)
        except Exception as e:
            logger.error(f"Error serializing data: {e}")
            return str(data)
    
    def _deserialize_data(self, data: str) -> Any:
        """Deserialize JSON string to data"""
        try:
            return json.loads(data)
        except json.JSONDecodeError:
            return data
        except Exception as e:
            logger.error(f"Error deserializing data: {e}")
            return data
    
    # Session Management
    def create_session(self, session_id: str, user_id: str, initial_data: Dict[str, Any] = None) -> bool:
        """Create a new session with initial context"""
        try:
            session_data = {
                "session_id": session_id,
                "user_id": user_id,
                "created_at": datetime.utcnow().isoformat(),
                "last_activity": datetime.utcnow().isoformat(),
                "context": initial_data or {},
                "conversation_history": [],
                "current_task": None,
                "task_progress": {}
            }
            
            key = self._generate_key("session", session_id)
            serialized_data = self._serialize_data(session_data)
            
            success = self.redis_client.set_with_ttl(key, serialized_data, self.default_ttl)
            
            if success:
                logger.info(f"Session {session_id} created for user {user_id}")
            return success
            
        except Exception as e:
            logger.error(f"Error creating session {session_id}: {e}")
            return False
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve session data"""
        try:
            key = self._generate_key("session", session_id)
            data = self.redis_client.get(key)
            
            if data:
                session_data = self._deserialize_data(data)
                # Update last activity
                session_data["last_activity"] = datetime.utcnow().isoformat()
                self.update_session(session_id, session_data)
                return session_data
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving session {session_id}: {e}")
            return None
    
    def update_session(self, session_id: str, session_data: Dict[str, Any]) -> bool:
        """Update session data"""
        try:
            key = self._generate_key("session", session_id)
            session_data["last_activity"] = datetime.utcnow().isoformat()
            serialized_data = self._serialize_data(session_data)
            
            success = self.redis_client.set_with_ttl(key, serialized_data, self.default_ttl)
            return success
            
        except Exception as e:
            logger.error(f"Error updating session {session_id}: {e}")
            return False
    
    def extend_session(self, session_id: str, additional_ttl: int = None) -> bool:
        """Extend session TTL"""
        try:
            key = self._generate_key("session", session_id)
            ttl = additional_ttl or self.default_ttl
            
            # Get current data and reset TTL
            data = self.redis_client.get(key)
            if data:
                return self.redis_client.set_with_ttl(key, data, ttl)
            return False
            
        except Exception as e:
            logger.error(f"Error extending session {session_id}: {e}")
            return False
    
    def delete_session(self, session_id: str) -> bool:
        """Delete session"""
        try:
            key = self._generate_key("session", session_id)
            return self.redis_client.delete(key)
            
        except Exception as e:
            logger.error(f"Error deleting session {session_id}: {e}")
            return False
    
    # Context Management
    def set_context(self, session_id: str, context_key: str, context_data: Any, ttl: int = None) -> bool:
        """Set context data for session"""
        try:
            session = self.get_session(session_id)
            if not session:
                logger.warning(f"Session {session_id} not found for context update")
                return False
            
            session["context"][context_key] = context_data
            return self.update_session(session_id, session)
            
        except Exception as e:
            logger.error(f"Error setting context for session {session_id}: {e}")
            return False
    
    def get_context(self, session_id: str, context_key: str = None) -> Any:
        """Get context data from session"""
        try:
            session = self.get_session(session_id)
            if not session:
                return None
            
            if context_key:
                return session["context"].get(context_key)
            return session["context"]
            
        except Exception as e:
            logger.error(f"Error getting context for session {session_id}: {e}")
            return None
    
    def clear_context(self, session_id: str, context_key: str = None) -> bool:
        """Clear context data"""
        try:
            session = self.get_session(session_id)
            if not session:
                return False
            
            if context_key:
                session["context"].pop(context_key, None)
            else:
                session["context"] = {}
            
            return self.update_session(session_id, session)
            
        except Exception as e:
            logger.error(f"Error clearing context for session {session_id}: {e}")
            return False
    
    # Conversation History
    def add_conversation_turn(self, session_id: str, turn_data: Dict[str, Any]) -> bool:
        """Add conversation turn to history"""
        try:
            session = self.get_session(session_id)
            if not session:
                return False
            
            turn_data["timestamp"] = datetime.utcnow().isoformat()
            session["conversation_history"].append(turn_data)
            
            # Keep only recent history to manage memory
            max_history = 50
            if len(session["conversation_history"]) > max_history:
                session["conversation_history"] = session["conversation_history"][-max_history:]
            
            return self.update_session(session_id, session)
            
        except Exception as e:
            logger.error(f"Error adding conversation turn for session {session_id}: {e}")
            return False
    
    def get_conversation_history(self, session_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent conversation history"""
        try:
            session = self.get_session(session_id)
            if not session:
                return []
            
            history = session.get("conversation_history", [])
            return history[-limit:] if limit else history
            
        except Exception as e:
            logger.error(f"Error getting conversation history for session {session_id}: {e}")
            return []
    
    # Task Management
    def set_current_task(self, session_id: str, task_data: Dict[str, Any]) -> bool:
        """Set current task for session"""
        try:
            session = self.get_session(session_id)
            if not session:
                return False
            
            task_data["started_at"] = datetime.utcnow().isoformat()
            session["current_task"] = task_data
            session["task_progress"] = {"status": "started", "steps_completed": 0}
            
            return self.update_session(session_id, session)
            
        except Exception as e:
            logger.error(f"Error setting current task for session {session_id}: {e}")
            return False
    
    def update_task_progress(self, session_id: str, progress_data: Dict[str, Any]) -> bool:
        """Update task progress"""
        try:
            session = self.get_session(session_id)
            if not session:
                return False
            
            progress_data["updated_at"] = datetime.utcnow().isoformat()
            session["task_progress"].update(progress_data)
            
            return self.update_session(session_id, session)
            
        except Exception as e:
            logger.error(f"Error updating task progress for session {session_id}: {e}")
            return False
    
    def get_current_task(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get current task and progress"""
        try:
            session = self.get_session(session_id)
            if not session:
                return None
            
            return {
                "task": session.get("current_task"),
                "progress": session.get("task_progress", {})
            }
            
        except Exception as e:
            logger.error(f"Error getting current task for session {session_id}: {e}")
            return None
    
    def complete_task(self, session_id: str, completion_data: Dict[str, Any] = None) -> bool:
        """Mark current task as completed"""
        try:
            session = self.get_session(session_id)
            if not session:
                return False
            
            if session.get("current_task"):
                session["current_task"]["completed_at"] = datetime.utcnow().isoformat()
                if completion_data:
                    session["current_task"]["completion_data"] = completion_data
            
            session["task_progress"]["status"] = "completed"
            session["task_progress"]["completed_at"] = datetime.utcnow().isoformat()
            
            return self.update_session(session_id, session)
            
        except Exception as e:
            logger.error(f"Error completing task for session {session_id}: {e}")
            return False
    
    # Temporary Data Storage
    def store_temp_data(self, key: str, data: Any, ttl: int = None) -> bool:
        """Store temporary data with TTL"""
        try:
            redis_key = self._generate_key("temp", key)
            serialized_data = self._serialize_data(data)
            ttl = ttl or 300  # 5 minutes default for temp data
            
            return self.redis_client.set_with_ttl(redis_key, serialized_data, ttl)
            
        except Exception as e:
            logger.error(f"Error storing temp data {key}: {e}")
            return False
    
    def get_temp_data(self, key: str) -> Any:
        """Retrieve temporary data"""
        try:
            redis_key = self._generate_key("temp", key)
            data = self.redis_client.get(redis_key)
            
            if data:
                return self._deserialize_data(data)
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving temp data {key}: {e}")
            return None
    
    def delete_temp_data(self, key: str) -> bool:
        """Delete temporary data"""
        try:
            redis_key = self._generate_key("temp", key)
            return self.redis_client.delete(redis_key)
            
        except Exception as e:
            logger.error(f"Error deleting temp data {key}: {e}")
            return False
    
    # Cache Management
    def cache_computation_result(self, computation_id: str, result: Any, ttl: int = None) -> bool:
        """Cache computation result"""
        try:
            key = self._generate_key("cache", computation_id)
            cache_data = {
                "result": result,
                "cached_at": datetime.utcnow().isoformat(),
                "computation_id": computation_id
            }
            serialized_data = self._serialize_data(cache_data)
            ttl = ttl or 1800  # 30 minutes default for cache
            
            return self.redis_client.set_with_ttl(key, serialized_data, ttl)
            
        except Exception as e:
            logger.error(f"Error caching computation result {computation_id}: {e}")
            return False
    
    def get_cached_result(self, computation_id: str) -> Any:
        """Get cached computation result"""
        try:
            key = self._generate_key("cache", computation_id)
            data = self.redis_client.get(key)
            
            if data:
                cache_data = self._deserialize_data(data)
                return cache_data.get("result")
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving cached result {computation_id}: {e}")
            return None
    
    # Session Cleanup
    def cleanup_expired_sessions(self) -> int:
        """Clean up expired sessions (Redis handles TTL automatically)"""
        try:
            # Get all session keys
            pattern = self._generate_key("session", "*")
            keys = self.redis_client.get_keys_pattern(pattern)
            
            # Redis automatically handles TTL, so we just count active sessions
            active_sessions = len(keys)
            logger.info(f"Found {active_sessions} active sessions")
            return active_sessions
            
        except Exception as e:
            logger.error(f"Error during session cleanup: {e}")
            return 0
