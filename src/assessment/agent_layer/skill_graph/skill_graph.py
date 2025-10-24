"""
Skill Graph Manager - Neo4j based skill relationship modeling
Handles skill dependencies, prerequisites, and learning paths
"""
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime

from ..database.connections import neo4j_manager
from ..config.settings import settings

logger = logging.getLogger(__name__)


class SkillGraph:
    """Manages skill relationships and learning paths using Neo4j"""
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
        self.relationship_threshold = settings.agent.skill_relationship_threshold
        self._initialize_constraints()
    
    def _initialize_constraints(self):
        """Create Neo4j constraints and indexes"""
        try:
            constraints = [
                "CREATE CONSTRAINT skill_name_unique IF NOT EXISTS FOR (s:Skill) REQUIRE s.name IS UNIQUE",
                "CREATE CONSTRAINT user_id_unique IF NOT EXISTS FOR (u:User) REQUIRE u.user_id IS UNIQUE",
                "CREATE INDEX skill_category_index IF NOT EXISTS FOR (s:Skill) ON (s.category)",
                "CREATE INDEX skill_difficulty_index IF NOT EXISTS FOR (s:Skill) ON (s.difficulty_level)"
            ]
            
            for constraint in constraints:
                try:
                    self.neo4j_manager.execute_query(constraint)
                except Exception as e:
                    # Constraint might already exist
                    logger.debug(f"Constraint creation result: {e}")
            
            logger.info("Neo4j constraints and indexes initialized")
            
        except Exception as e:
            logger.error(f"Error initializing Neo4j constraints: {e}")
    
    # Skill Node Management
    def create_skill_node(self, skill_data: Dict[str, Any]) -> bool:
        """Create or update a skill node"""
        try:
            query = """
            MERGE (s:Skill {name: $name})
            SET s.category = $category,
                s.difficulty_level = $difficulty_level,
                s.description = $description,
                s.learning_objectives = $learning_objectives,
                s.estimated_hours = $estimated_hours,
                s.tags = $tags,
                s.updated_at = datetime()
            RETURN s
            """
            
            parameters = {
                "name": skill_data["name"],
                "category": skill_data.get("category", "general"),
                "difficulty_level": skill_data.get("difficulty_level", 1),
                "description": skill_data.get("description", ""),
                "learning_objectives": skill_data.get("learning_objectives", []),
                "estimated_hours": skill_data.get("estimated_hours", 1),
                "tags": skill_data.get("tags", [])
            }
            
            result = self.neo4j_manager.execute_query(query, parameters)
            logger.info(f"Skill node created/updated: {skill_data['name']}")
            return len(result) > 0
            
        except Exception as e:
            logger.error(f"Error creating skill node: {e}")
            return False
    
    def get_skill_node(self, skill_name: str) -> Optional[Dict[str, Any]]:
        """Retrieve skill node information"""
        try:
            query = """
            MATCH (s:Skill {name: $name})
            RETURN s.name as name, s.category as category, 
                   s.difficulty_level as difficulty_level, s.description as description,
                   s.learning_objectives as learning_objectives, 
                   s.estimated_hours as estimated_hours, s.tags as tags
            """
            
            result = self.neo4j_manager.execute_query(query, {"name": skill_name})
            
            if result:
                record = result[0]
                return dict(record)
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving skill node {skill_name}: {e}")
            return None
    
    def get_skills_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Get all skills in a category"""
        try:
            query = """
            MATCH (s:Skill {category: $category})
            RETURN s.name as name, s.difficulty_level as difficulty_level,
                   s.description as description, s.estimated_hours as estimated_hours
            ORDER BY s.difficulty_level, s.name
            """
            
            result = self.neo4j_manager.execute_query(query, {"category": category})
            return [dict(record) for record in result]
            
        except Exception as e:
            logger.error(f"Error retrieving skills by category {category}: {e}")
            return []
    
    # Skill Relationships
    def create_skill_relationship(self, from_skill: str, to_skill: str, 
                                relationship_type: str, strength: float = 1.0,
                                metadata: Dict[str, Any] = None) -> bool:
        """Create relationship between skills"""
        try:
            query = """
            MATCH (from:Skill {name: $from_skill})
            MATCH (to:Skill {name: $to_skill})
            MERGE (from)-[r:RELATES_TO {type: $relationship_type}]->(to)
            SET r.strength = $strength,
                r.metadata = $metadata,
                r.created_at = datetime()
            RETURN r
            """
            
            parameters = {
                "from_skill": from_skill,
                "to_skill": to_skill,
                "relationship_type": relationship_type,
                "strength": strength,
                "metadata": metadata or {}
            }
            
            result = self.neo4j_manager.execute_query(query, parameters)
            logger.info(f"Skill relationship created: {from_skill} -> {to_skill} ({relationship_type})")
            return len(result) > 0
            
        except Exception as e:
            logger.error(f"Error creating skill relationship: {e}")
            return False
    
    def get_skill_prerequisites(self, skill_name: str) -> List[Dict[str, Any]]:
        """Get prerequisites for a skill"""
        try:
            query = """
            MATCH (prerequisite:Skill)-[r:RELATES_TO {type: 'prerequisite'}]->(skill:Skill {name: $skill_name})
            RETURN prerequisite.name as name, prerequisite.category as category,
                   prerequisite.difficulty_level as difficulty_level, r.strength as strength
            ORDER BY r.strength DESC, prerequisite.difficulty_level
            """
            
            result = self.neo4j_manager.execute_query(query, {"skill_name": skill_name})
            return [dict(record) for record in result]
            
        except Exception as e:
            logger.error(f"Error getting prerequisites for {skill_name}: {e}")
            return []
    
    def get_skill_dependencies(self, skill_name: str) -> List[Dict[str, Any]]:
        """Get skills that depend on this skill"""
        try:
            query = """
            MATCH (skill:Skill {name: $skill_name})-[r:RELATES_TO {type: 'prerequisite'}]->(dependent:Skill)
            RETURN dependent.name as name, dependent.category as category,
                   dependent.difficulty_level as difficulty_level, r.strength as strength
            ORDER BY r.strength DESC, dependent.difficulty_level
            """
            
            result = self.neo4j_manager.execute_query(query, {"skill_name": skill_name})
            return [dict(record) for record in result]
            
        except Exception as e:
            logger.error(f"Error getting dependencies for {skill_name}: {e}")
            return []
    
    def get_related_skills(self, skill_name: str, relationship_types: List[str] = None) -> List[Dict[str, Any]]:
        """Get skills related to this skill"""
        try:
            if relationship_types:
                type_filter = "AND r.type IN $relationship_types"
                params = {"skill_name": skill_name, "relationship_types": relationship_types}
            else:
                type_filter = ""
                params = {"skill_name": skill_name}
            
            query = f"""
            MATCH (skill:Skill {{name: $skill_name}})-[r:RELATES_TO]->(related:Skill)
            WHERE r.strength >= {self.relationship_threshold} {type_filter}
            RETURN related.name as name, related.category as category,
                   related.difficulty_level as difficulty_level, 
                   r.type as relationship_type, r.strength as strength
            ORDER BY r.strength DESC
            LIMIT 10
            """
            
            result = self.neo4j_manager.execute_query(query, params)
            return [dict(record) for record in result]
            
        except Exception as e:
            logger.error(f"Error getting related skills for {skill_name}: {e}")
            return []
    
    # Learning Path Generation
    def generate_learning_path(self, target_skills: List[str], 
                             current_skills: List[str] = None) -> List[Dict[str, Any]]:
        """Generate optimal learning path to target skills"""
        try:
            current_skills = current_skills or []
            
            # Build query to find shortest path considering prerequisites
            query = """
            WITH $target_skills as targets, $current_skills as current
            UNWIND targets as target_skill
            MATCH (target:Skill {name: target_skill})
            
            // Find all prerequisites recursively
            OPTIONAL MATCH path = (prereq:Skill)-[:RELATES_TO*1..5 {type: 'prerequisite'}]->(target)
            WHERE NOT prereq.name IN current
            
            WITH target, collect(DISTINCT prereq) as all_prereqs
            
            // Order by difficulty and dependencies
            UNWIND all_prereqs as prereq
            OPTIONAL MATCH (prereq)-[r:RELATES_TO {type: 'prerequisite'}]->(dependent:Skill)
            
            RETURN target.name as target_skill,
                   prereq.name as skill_name,
                   prereq.category as category,
                   prereq.difficulty_level as difficulty_level,
                   prereq.estimated_hours as estimated_hours,
                   count(dependent) as dependency_count
            ORDER BY prereq.difficulty_level, dependency_count DESC
            """
            
            parameters = {
                "target_skills": target_skills,
                "current_skills": current_skills
            }
            
            result = self.neo4j_manager.execute_query(query, parameters)
            
            # Process results into learning path
            learning_path = []
            seen_skills = set(current_skills)
            
            for record in result:
                skill_name = record["skill_name"]
                if skill_name and skill_name not in seen_skills:
                    learning_path.append({
                        "skill_name": skill_name,
                        "category": record["category"],
                        "difficulty_level": record["difficulty_level"],
                        "estimated_hours": record["estimated_hours"],
                        "target_skill": record["target_skill"],
                        "order": len(learning_path) + 1
                    })
                    seen_skills.add(skill_name)
            
            # Add target skills at the end
            for target_skill in target_skills:
                if target_skill not in seen_skills:
                    skill_info = self.get_skill_node(target_skill)
                    if skill_info:
                        learning_path.append({
                            "skill_name": target_skill,
                            "category": skill_info["category"],
                            "difficulty_level": skill_info["difficulty_level"],
                            "estimated_hours": skill_info["estimated_hours"],
                            "target_skill": target_skill,
                            "order": len(learning_path) + 1
                        })
            
            return learning_path
            
        except Exception as e:
            logger.error(f"Error generating learning path: {e}")
            return []
    
    def get_skill_recommendations(self, user_skills: List[str], 
                                user_interests: List[str] = None) -> List[Dict[str, Any]]:
        """Get skill recommendations based on current skills and interests"""
        try:
            query = """
            WITH $user_skills as current_skills, $user_interests as interests
            
            // Find skills related to current skills
            MATCH (current:Skill)-[r:RELATES_TO]->(recommended:Skill)
            WHERE current.name IN current_skills 
            AND NOT recommended.name IN current_skills
            AND r.strength >= $threshold
            
            // Boost score for skills in user interests
            WITH recommended, 
                 avg(r.strength) as avg_strength,
                 CASE WHEN recommended.category IN interests THEN 1.5 ELSE 1.0 END as interest_boost
            
            // Calculate recommendation score
            WITH recommended, (avg_strength * interest_boost) as score
            
            RETURN recommended.name as skill_name,
                   recommended.category as category,
                   recommended.difficulty_level as difficulty_level,
                   recommended.description as description,
                   recommended.estimated_hours as estimated_hours,
                   score
            ORDER BY score DESC
            LIMIT 10
            """
            
            parameters = {
                "user_skills": user_skills,
                "user_interests": user_interests or [],
                "threshold": self.relationship_threshold
            }
            
            result = self.neo4j_manager.execute_query(query, parameters)
            return [dict(record) for record in result]
            
        except Exception as e:
            logger.error(f"Error getting skill recommendations: {e}")
            return []
    
    # User Skill Tracking
    def create_user_skill_progress(self, user_id: str, skill_name: str, 
                                 proficiency: float, metadata: Dict[str, Any] = None) -> bool:
        """Track user's skill progress"""
        try:
            query = """
            MERGE (u:User {user_id: $user_id})
            MERGE (s:Skill {name: $skill_name})
            MERGE (u)-[p:HAS_SKILL]->(s)
            SET p.proficiency = $proficiency,
                p.last_updated = datetime(),
                p.metadata = $metadata
            RETURN p
            """
            
            parameters = {
                "user_id": user_id,
                "skill_name": skill_name,
                "proficiency": proficiency,
                "metadata": metadata or {}
            }
            
            result = self.neo4j_manager.execute_query(query, parameters)
            return len(result) > 0
            
        except Exception as e:
            logger.error(f"Error creating user skill progress: {e}")
            return False
    
    def get_user_skill_map(self, user_id: str) -> Dict[str, Any]:
        """Get user's complete skill map with relationships"""
        try:
            query = """
            MATCH (u:User {user_id: $user_id})-[p:HAS_SKILL]->(s:Skill)
            OPTIONAL MATCH (s)-[r:RELATES_TO]->(related:Skill)
            
            RETURN s.name as skill_name,
                   s.category as category,
                   s.difficulty_level as difficulty_level,
                   p.proficiency as proficiency,
                   collect({
                       name: related.name,
                       type: r.type,
                       strength: r.strength
                   }) as relationships
            ORDER BY s.category, p.proficiency DESC
            """
            
            result = self.neo4j_manager.execute_query(query, {"user_id": user_id})
            
            skill_map = {
                "skills": [],
                "categories": {},
                "total_skills": 0,
                "avg_proficiency": 0
            }
            
            total_proficiency = 0
            category_stats = {}
            
            for record in result:
                skill_data = {
                    "skill_name": record["skill_name"],
                    "category": record["category"],
                    "difficulty_level": record["difficulty_level"],
                    "proficiency": record["proficiency"],
                    "relationships": [r for r in record["relationships"] if r["name"]]
                }
                
                skill_map["skills"].append(skill_data)
                total_proficiency += record["proficiency"]
                
                # Update category stats
                category = record["category"]
                if category not in category_stats:
                    category_stats[category] = {"count": 0, "total_proficiency": 0}
                
                category_stats[category]["count"] += 1
                category_stats[category]["total_proficiency"] += record["proficiency"]
            
            # Calculate statistics
            skill_map["total_skills"] = len(skill_map["skills"])
            if skill_map["total_skills"] > 0:
                skill_map["avg_proficiency"] = total_proficiency / skill_map["total_skills"]
            
            # Process category stats
            for category, stats in category_stats.items():
                skill_map["categories"][category] = {
                    "skill_count": stats["count"],
                    "avg_proficiency": stats["total_proficiency"] / stats["count"]
                }
            
            return skill_map
            
        except Exception as e:
            logger.error(f"Error getting user skill map for {user_id}: {e}")
            return {"skills": [], "categories": {}, "total_skills": 0, "avg_proficiency": 0}
    
    # Skill Graph Analytics
    def get_skill_analytics(self) -> Dict[str, Any]:
        """Get analytics about the skill graph"""
        try:
            query = """
            MATCH (s:Skill)
            OPTIONAL MATCH (s)-[r:RELATES_TO]->()
            
            RETURN count(DISTINCT s) as total_skills,
                   count(DISTINCT s.category) as total_categories,
                   count(r) as total_relationships,
                   collect(DISTINCT s.category) as categories
            """
            
            result = self.neo4j_manager.execute_query(query)
            
            if result:
                record = result[0]
                return {
                    "total_skills": record["total_skills"],
                    "total_categories": record["total_categories"],
                    "total_relationships": record["total_relationships"],
                    "categories": record["categories"]
                }
            
            return {"total_skills": 0, "total_categories": 0, "total_relationships": 0, "categories": []}
            
        except Exception as e:
            logger.error(f"Error getting skill analytics: {e}")
            return {"total_skills": 0, "total_categories": 0, "total_relationships": 0, "categories": []}
    
    # Initialize Default Skills
    def initialize_default_skills(self):
        """Initialize the skill graph with default educational skills"""
        try:
            default_skills = self._get_default_skill_data()
            
            # Create skill nodes
            for skill_data in default_skills:
                self.create_skill_node(skill_data)
            
            # Create relationships
            relationships = self._get_default_relationships()
            for rel in relationships:
                self.create_skill_relationship(
                    rel["from_skill"],
                    rel["to_skill"],
                    rel["type"],
                    rel["strength"]
                )
            
            logger.info("Default skills initialized in skill graph")
            
        except Exception as e:
            logger.error(f"Error initializing default skills: {e}")
    
    def _get_default_skill_data(self) -> List[Dict[str, Any]]:
        """Get default skill data for various subjects"""
        return [
            # Mathematics
            {"name": "basic_arithmetic", "category": "mathematics", "difficulty_level": 1, 
             "description": "Addition, subtraction, multiplication, division", "estimated_hours": 20},
            {"name": "algebra", "category": "mathematics", "difficulty_level": 2,
             "description": "Variables, equations, functions", "estimated_hours": 40},
            {"name": "geometry", "category": "mathematics", "difficulty_level": 2,
             "description": "Shapes, angles, area, volume", "estimated_hours": 35},
            {"name": "calculus", "category": "mathematics", "difficulty_level": 4,
             "description": "Derivatives, integrals, limits", "estimated_hours": 80},
            
            # Computer Science
            {"name": "programming_basics", "category": "computer_science", "difficulty_level": 1,
             "description": "Variables, loops, conditionals", "estimated_hours": 30},
            {"name": "data_structures", "category": "computer_science", "difficulty_level": 3,
             "description": "Arrays, lists, trees, graphs", "estimated_hours": 50},
            {"name": "algorithms", "category": "computer_science", "difficulty_level": 3,
             "description": "Sorting, searching, optimization", "estimated_hours": 60},
            {"name": "object_oriented_programming", "category": "computer_science", "difficulty_level": 2,
             "description": "Classes, objects, inheritance", "estimated_hours": 40},
            
            # Python Programming
            {"name": "python_syntax", "category": "python", "difficulty_level": 1,
             "description": "Basic Python syntax and structure", "estimated_hours": 15},
            {"name": "python_functions", "category": "python", "difficulty_level": 2,
             "description": "Function definition and usage", "estimated_hours": 20},
            {"name": "python_classes", "category": "python", "difficulty_level": 3,
             "description": "Object-oriented programming in Python", "estimated_hours": 25},
            {"name": "python_libraries", "category": "python", "difficulty_level": 3,
             "description": "Using external libraries and modules", "estimated_hours": 30},
            
            # Science
            {"name": "scientific_method", "category": "science", "difficulty_level": 1,
             "description": "Hypothesis, experimentation, analysis", "estimated_hours": 15},
            {"name": "physics_mechanics", "category": "physics", "difficulty_level": 3,
             "description": "Motion, forces, energy", "estimated_hours": 45},
            {"name": "chemistry_basics", "category": "chemistry", "difficulty_level": 2,
             "description": "Elements, compounds, reactions", "estimated_hours": 40},
            
            # Language Arts
            {"name": "reading_comprehension", "category": "language_arts", "difficulty_level": 1,
             "description": "Understanding written text", "estimated_hours": 25},
            {"name": "writing_skills", "category": "language_arts", "difficulty_level": 2,
             "description": "Grammar, composition, style", "estimated_hours": 35},
            {"name": "critical_thinking", "category": "language_arts", "difficulty_level": 3,
             "description": "Analysis, evaluation, reasoning", "estimated_hours": 40}
        ]
    
    def _get_default_relationships(self) -> List[Dict[str, Any]]:
        """Get default skill relationships"""
        return [
            # Mathematics prerequisites
            {"from_skill": "basic_arithmetic", "to_skill": "algebra", "type": "prerequisite", "strength": 0.9},
            {"from_skill": "algebra", "to_skill": "calculus", "type": "prerequisite", "strength": 0.8},
            {"from_skill": "geometry", "to_skill": "calculus", "type": "prerequisite", "strength": 0.6},
            
            # Computer Science prerequisites
            {"from_skill": "programming_basics", "to_skill": "data_structures", "type": "prerequisite", "strength": 0.9},
            {"from_skill": "programming_basics", "to_skill": "object_oriented_programming", "type": "prerequisite", "strength": 0.8},
            {"from_skill": "data_structures", "to_skill": "algorithms", "type": "prerequisite", "strength": 0.7},
            
            # Python prerequisites
            {"from_skill": "programming_basics", "to_skill": "python_syntax", "type": "prerequisite", "strength": 0.6},
            {"from_skill": "python_syntax", "to_skill": "python_functions", "type": "prerequisite", "strength": 0.9},
            {"from_skill": "python_functions", "to_skill": "python_classes", "type": "prerequisite", "strength": 0.8},
            {"from_skill": "python_classes", "to_skill": "python_libraries", "type": "prerequisite", "strength": 0.7},
            
            # Cross-domain relationships
            {"from_skill": "algebra", "to_skill": "physics_mechanics", "type": "supports", "strength": 0.7},
            {"from_skill": "basic_arithmetic", "to_skill": "chemistry_basics", "type": "supports", "strength": 0.6},
            {"from_skill": "reading_comprehension", "to_skill": "scientific_method", "type": "supports", "strength": 0.6},
            {"from_skill": "critical_thinking", "to_skill": "algorithms", "type": "supports", "strength": 0.5}
        ]
