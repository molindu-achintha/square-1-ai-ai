"""
Query Analyzer - Interprets and classifies incoming assessment requests
Extracts intent, parameters, and context from user queries
"""
import re
import logging
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from dataclasses import dataclass
import json

logger = logging.getLogger(__name__)


class QueryIntent(Enum):
    """Possible query intents"""
    GENERATE_ASSESSMENT = "generate_assessment"
    GET_RECOMMENDATIONS = "get_recommendations"
    ANALYZE_PROGRESS = "analyze_progress"
    GET_LEARNING_PATH = "get_learning_path"
    UPDATE_PREFERENCES = "update_preferences"
    UNKNOWN = "unknown"


class DifficultyLevel(Enum):
    """Difficulty levels"""
    BEGINNER = "beginner"
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"


class QuestionType(Enum):
    """Question types"""
    MULTIPLE_CHOICE = "multiple_choice"
    TRUE_FALSE = "true_false"
    SHORT_ANSWER = "short_answer"
    ESSAY = "essay"
    CODING = "coding"
    FILL_IN_BLANK = "fill_in_blank"


@dataclass
class QueryAnalysisResult:
    """Result of query analysis"""
    intent: QueryIntent
    confidence: float
    parameters: Dict[str, Any]
    extracted_entities: Dict[str, Any]
    suggested_defaults: Dict[str, Any]
    validation_errors: List[str]
    raw_query: str


class QueryAnalyzer:
    """Analyzes and interprets assessment generation queries"""
    
    def __init__(self):
        self.subject_patterns = self._load_subject_patterns()
        self.difficulty_patterns = self._load_difficulty_patterns()
        self.question_type_patterns = self._load_question_type_patterns()
        self.intent_patterns = self._load_intent_patterns()
    
    def analyze_query(self, query: str, context: Dict[str, Any] = None) -> QueryAnalysisResult:
        """Main method to analyze incoming query"""
        try:
            context = context or {}
            
            # Clean and normalize query
            normalized_query = self._normalize_query(query)
            
            # Extract intent
            intent, intent_confidence = self._extract_intent(normalized_query)
            
            # Extract entities and parameters
            entities = self._extract_entities(normalized_query)
            parameters = self._extract_parameters(normalized_query, entities, context)
            
            # Validate parameters
            validation_errors = self._validate_parameters(parameters, intent)
            
            # Generate suggested defaults
            suggested_defaults = self._generate_defaults(parameters, context)
            
            # Calculate overall confidence
            overall_confidence = self._calculate_confidence(
                intent_confidence, entities, parameters, validation_errors
            )
            
            return QueryAnalysisResult(
                intent=intent,
                confidence=overall_confidence,
                parameters=parameters,
                extracted_entities=entities,
                suggested_defaults=suggested_defaults,
                validation_errors=validation_errors,
                raw_query=query
            )
            
        except Exception as e:
            logger.error(f"Error analyzing query: {e}")
            return QueryAnalysisResult(
                intent=QueryIntent.UNKNOWN,
                confidence=0.0,
                parameters={},
                extracted_entities={},
                suggested_defaults={},
                validation_errors=[f"Analysis error: {str(e)}"],
                raw_query=query
            )
    
    def _normalize_query(self, query: str) -> str:
        """Normalize query text"""
        # Convert to lowercase
        normalized = query.lower().strip()
        
        # Remove extra whitespace
        normalized = re.sub(r'\s+', ' ', normalized)
        
        # Handle common abbreviations
        abbreviations = {
            'q': 'question',
            'qs': 'questions',
            'mcq': 'multiple choice',
            'tf': 'true false',
            'cs': 'computer science',
            'math': 'mathematics',
            'eng': 'english'
        }
        
        for abbr, full in abbreviations.items():
            normalized = re.sub(rf'\b{abbr}\b', full, normalized)
        
        return normalized
    
    def _extract_intent(self, query: str) -> Tuple[QueryIntent, float]:
        """Extract query intent with confidence score"""
        max_confidence = 0.0
        detected_intent = QueryIntent.UNKNOWN
        
        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                if re.search(pattern, query):
                    confidence = self._calculate_pattern_confidence(pattern, query)
                    if confidence > max_confidence:
                        max_confidence = confidence
                        detected_intent = intent
        
        return detected_intent, max_confidence
    
    def _extract_entities(self, query: str) -> Dict[str, Any]:
        """Extract named entities from query"""
        entities = {
            "subjects": [],
            "topics": [],
            "difficulties": [],
            "question_types": [],
            "numbers": [],
            "time_expressions": []
        }
        
        # Extract subjects
        for subject, patterns in self.subject_patterns.items():
            for pattern in patterns:
                if re.search(pattern, query):
                    entities["subjects"].append(subject)
        
        # Extract difficulties
        for difficulty, patterns in self.difficulty_patterns.items():
            for pattern in patterns:
                if re.search(pattern, query):
                    entities["difficulties"].append(difficulty)
        
        # Extract question types
        for qtype, patterns in self.question_type_patterns.items():
            for pattern in patterns:
                if re.search(pattern, query):
                    entities["question_types"].append(qtype)
        
        # Extract numbers
        number_matches = re.findall(r'\b(\d+)\b', query)
        entities["numbers"] = [int(num) for num in number_matches]
        
        # Extract time expressions
        time_patterns = [
            r'\b(\d+)\s*(minute|hour|day|week)s?\b',
            r'\b(quick|fast|short|long|extended)\b'
        ]
        
        for pattern in time_patterns:
            matches = re.findall(pattern, query)
            entities["time_expressions"].extend(matches)
        
        # Remove duplicates
        for key in entities:
            if isinstance(entities[key], list):
                entities[key] = list(set(entities[key]))
        
        return entities
    
    def _extract_parameters(self, query: str, entities: Dict[str, Any], 
                          context: Dict[str, Any]) -> Dict[str, Any]:
        """Extract structured parameters from query and entities"""
        parameters = {}
        
        # Subject extraction
        if entities["subjects"]:
            parameters["subject"] = entities["subjects"][0]  # Take first match
        
        # Topic extraction (more specific than subject)
        topic_patterns = [
            r'(?:on|about|regarding|for)\s+([a-zA-Z\s]+?)(?:\s+(?:questions?|assessment|test))',
            r'(?:topic|subject):\s*([a-zA-Z\s]+)',
            r'([a-zA-Z\s]+?)\s+(?:questions?|quiz|test|assessment)'
        ]
        
        for pattern in topic_patterns:
            match = re.search(pattern, query)
            if match:
                topic = match.group(1).strip()
                if len(topic) > 2:  # Avoid single words
                    parameters["topic"] = topic
                    break
        
        # Difficulty extraction
        if entities["difficulties"]:
            parameters["difficulty"] = entities["difficulties"][0]
        
        # Question type extraction
        if entities["question_types"]:
            parameters["question_types"] = entities["question_types"]
        
        # Number of questions
        if entities["numbers"]:
            # Look for context clues about what the number refers to
            for num in entities["numbers"]:
                if 1 <= num <= 100:  # Reasonable range for question count
                    # Check if it's likely referring to questions
                    num_context = self._get_number_context(query, str(num))
                    if any(word in num_context for word in ['question', 'problem', 'item']):
                        parameters["num_questions"] = num
                        break
            
            # If no context found, use first reasonable number
            if "num_questions" not in parameters:
                reasonable_nums = [n for n in entities["numbers"] if 1 <= n <= 50]
                if reasonable_nums:
                    parameters["num_questions"] = reasonable_nums[0]
        
        # Time constraints
        if entities["time_expressions"]:
            time_expr = entities["time_expressions"][0]
            if isinstance(time_expr, tuple):
                time_expr = time_expr[0]
            
            time_mapping = {
                "quick": 15, "fast": 15, "short": 20,
                "long": 60, "extended": 90
            }
            
            if time_expr in time_mapping:
                parameters["time_limit_minutes"] = time_mapping[time_expr]
        
        # Use context to fill missing parameters
        if context:
            user_prefs = context.get("user_preferences", {})
            
            if "difficulty" not in parameters and "preferred_difficulty" in user_prefs:
                parameters["difficulty"] = user_prefs["preferred_difficulty"]
            
            if "question_types" not in parameters and "preferred_question_types" in user_prefs:
                parameters["question_types"] = user_prefs["preferred_question_types"]
        
        return parameters
    
    def _get_number_context(self, query: str, number: str) -> str:
        """Get context around a number in the query"""
        # Find the number and get surrounding words
        pattern = rf'\b\w*\s*{re.escape(number)}\s*\w*\b'
        match = re.search(pattern, query)
        
        if match:
            start = max(0, match.start() - 20)
            end = min(len(query), match.end() + 20)
            return query[start:end]
        
        return ""
    
    def _validate_parameters(self, parameters: Dict[str, Any], intent: QueryIntent) -> List[str]:
        """Validate extracted parameters"""
        errors = []
        
        if intent == QueryIntent.GENERATE_ASSESSMENT:
            # Check required parameters for assessment generation
            if "subject" not in parameters and "topic" not in parameters:
                errors.append("Subject or topic is required for assessment generation")
            
            if "num_questions" in parameters:
                num_q = parameters["num_questions"]
                if not isinstance(num_q, int) or num_q < 1 or num_q > 100:
                    errors.append("Number of questions must be between 1 and 100")
            
            if "difficulty" in parameters:
                valid_difficulties = [d.value for d in DifficultyLevel]
                if parameters["difficulty"] not in valid_difficulties:
                    errors.append(f"Invalid difficulty level. Must be one of: {valid_difficulties}")
            
            if "question_types" in parameters:
                valid_types = [t.value for t in QuestionType]
                invalid_types = [t for t in parameters["question_types"] if t not in valid_types]
                if invalid_types:
                    errors.append(f"Invalid question types: {invalid_types}")
        
        return errors
    
    def _generate_defaults(self, parameters: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate suggested default values for missing parameters"""
        defaults = {}
        
        # Default number of questions
        if "num_questions" not in parameters:
            defaults["num_questions"] = 10
        
        # Default difficulty
        if "difficulty" not in parameters:
            user_prefs = context.get("user_preferences", {})
            defaults["difficulty"] = user_prefs.get("preferred_difficulty", "medium")
        
        # Default question types
        if "question_types" not in parameters:
            user_prefs = context.get("user_preferences", {})
            defaults["question_types"] = user_prefs.get("preferred_question_types", ["multiple_choice"])
        
        # Default subject if topic is provided but subject isn't
        if "topic" in parameters and "subject" not in parameters:
            topic = parameters["topic"].lower()
            subject_mapping = {
                "python": "computer_science",
                "programming": "computer_science",
                "algebra": "mathematics",
                "calculus": "mathematics",
                "geometry": "mathematics",
                "physics": "science",
                "chemistry": "science",
                "biology": "science"
            }
            
            for keyword, subject in subject_mapping.items():
                if keyword in topic:
                    defaults["subject"] = subject
                    break
        
        return defaults
    
    def _calculate_confidence(self, intent_confidence: float, entities: Dict[str, Any],
                            parameters: Dict[str, Any], validation_errors: List[str]) -> float:
        """Calculate overall confidence score"""
        # Start with intent confidence
        confidence = intent_confidence
        
        # Boost confidence based on extracted entities
        entity_boost = 0.0
        if entities["subjects"]:
            entity_boost += 0.2
        if entities["difficulties"]:
            entity_boost += 0.1
        if entities["question_types"]:
            entity_boost += 0.1
        if entities["numbers"]:
            entity_boost += 0.1
        
        confidence = min(1.0, confidence + entity_boost)
        
        # Reduce confidence for validation errors
        if validation_errors:
            confidence *= (1.0 - 0.1 * len(validation_errors))
        
        # Boost confidence for complete parameters
        param_completeness = len(parameters) / 5.0  # Assume 5 key parameters
        confidence = min(1.0, confidence + 0.1 * param_completeness)
        
        return max(0.0, confidence)
    
    def _calculate_pattern_confidence(self, pattern: str, query: str) -> float:
        """Calculate confidence for a pattern match"""
        matches = re.findall(pattern, query)
        if not matches:
            return 0.0
        
        # Base confidence
        confidence = 0.6
        
        # Boost for multiple matches
        if len(matches) > 1:
            confidence += 0.1
        
        # Boost for exact matches vs partial
        if re.search(rf'\b{pattern}\b', query):
            confidence += 0.2
        
        return min(1.0, confidence)
    
    # Pattern definitions
    def _load_intent_patterns(self) -> Dict[QueryIntent, List[str]]:
        """Load intent recognition patterns"""
        return {
            QueryIntent.GENERATE_ASSESSMENT: [
                r'generate|create|make|build.*(?:assessment|test|quiz|questions?)',
                r'(?:assessment|test|quiz|questions?).*(?:generate|create|make|build)',
                r'i (?:want|need|would like).*(?:assessment|test|quiz|questions?)',
                r'can you (?:generate|create|make).*(?:assessment|test|quiz)'
            ],
            QueryIntent.GET_RECOMMENDATIONS: [
                r'recommend|suggest|advise.*(?:skills?|topics?|subjects?)',
                r'what should i (?:learn|study)',
                r'(?:skills?|topics?) (?:recommend|suggest)',
                r'learning (?:recommend|suggest)'
            ],
            QueryIntent.ANALYZE_PROGRESS: [
                r'(?:analyze|check|review).*progress',
                r'how am i doing',
                r'my (?:performance|progress|results)',
                r'progress (?:report|analysis)'
            ],
            QueryIntent.GET_LEARNING_PATH: [
                r'learning path|study plan|curriculum',
                r'how to learn|study (?:plan|path)',
                r'(?:path|plan) to learn',
                r'learning (?:sequence|order)'
            ],
            QueryIntent.UPDATE_PREFERENCES: [
                r'(?:update|change|set).*(?:preferences|settings)',
                r'i prefer|i like|i want.*(?:difficulty|type)',
                r'(?:preferences|settings).*(?:update|change)'
            ]
        }
    
    def _load_subject_patterns(self) -> Dict[str, List[str]]:
        """Load subject recognition patterns"""
        return {
            "mathematics": [
                r'\b(?:math|mathematics|algebra|calculus|geometry|statistics|trigonometry)\b',
                r'\b(?:arithmetic|numbers|equations|formulas)\b'
            ],
            "computer_science": [
                r'\b(?:computer science|programming|coding|software|algorithms)\b',
                r'\b(?:data structures|databases|networks|security)\b'
            ],
            "python": [
                r'\bpython\b',
                r'\bpy\b(?:\s|$)',
                r'python programming'
            ],
            "science": [
                r'\b(?:science|physics|chemistry|biology)\b',
                r'\b(?:scientific method|experiments|lab)\b'
            ],
            "language_arts": [
                r'\b(?:english|language arts|literature|writing|grammar)\b',
                r'\b(?:reading|comprehension|essay)\b'
            ],
            "history": [
                r'\b(?:history|historical|past events)\b'
            ]
        }
    
    def _load_difficulty_patterns(self) -> Dict[str, List[str]]:
        """Load difficulty level patterns"""
        return {
            "beginner": [r'\b(?:beginner|basic|elementary|intro|introduction)\b'],
            "easy": [r'\b(?:easy|simple|basic|fundamental)\b'],
            "medium": [r'\b(?:medium|intermediate|moderate|average)\b'],
            "hard": [r'\b(?:hard|difficult|challenging|advanced)\b'],
            "expert": [r'\b(?:expert|master|professional|complex)\b']
        }
    
    def _load_question_type_patterns(self) -> Dict[str, List[str]]:
        """Load question type patterns"""
        return {
            "multiple_choice": [
                r'\b(?:multiple choice|mcq|choice questions?)\b',
                r'\b(?:a b c d|options|choices)\b'
            ],
            "true_false": [
                r'\b(?:true false|tf|yes no)\b',
                r'\b(?:true or false|yes or no)\b'
            ],
            "short_answer": [
                r'\b(?:short answer|brief|concise)\b',
                r'\b(?:fill in|complete)\b'
            ],
            "essay": [
                r'\b(?:essay|long answer|detailed|explain)\b',
                r'\b(?:write about|describe|discuss)\b'
            ],
            "coding": [
                r'\b(?:coding|programming|code|algorithm)\b',
                r'\b(?:write code|implement|solve)\b'
            ]
        }
