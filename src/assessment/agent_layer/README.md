# Agent Layer - Intelligent Assessment Generation System

A comprehensive agent-based system for generating educational assessments with memory, reasoning, and skill tracking capabilities.

## 🏗️ Architecture Overview

The Agent Layer implements an intelligent workflow system with the following components:

```
🔍 Query Analyzer → ⚙️ Planner/Reasoner → 🧩 Tool Selector → 📊 Reporting Agent → 📧 Mailer
                           ↕️                      ↕️
                    🧠 Memory System         🔗 Skill Graph
                   (Long + Short Term)        (Neo4j)
```

### Core Components

- **🧠 Memory System**: Persistent user data (PostgreSQL) + session context (Redis)
- **🔗 Skill Graph**: Neo4j-based skill relationships and learning paths
- **🔍 Query Analyzer**: Natural language intent classification and parameter extraction
- **⚙️ Planner/Reasoner**: Task planning and execution strategy
- **🧩 Tool Selector**: External API integration and function execution
- **📊 Reporting Agent**: Insight generation and progress analysis
- **📧 Mailer**: SMTP-based email notifications

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- PostgreSQL 12+
- Redis 6+
- Neo4j 4.4+

### Installation

1. **Clone and navigate to the agent layer:**
```bash
cd src/assessment/agent_layer
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Set up environment:**
```bash
cp .env.example .env
# Edit .env with your database credentials
```

4. **Start databases:**
```bash
# PostgreSQL
sudo service postgresql start

# Redis
redis-server

# Neo4j
neo4j start
```

5. **Run the API:**
```bash
python -m api.main
# or
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

## 📡 API Endpoints

### Assessment Generation
```bash
POST /api/assessment/generate
{
  "query": "Generate 10 medium Python programming questions",
  "user_id": "user123",
  "subject": "computer_science",
  "difficulty": "medium",
  "num_questions": 10
}
```

### Progress Analysis
```bash
POST /api/progress/analyze
{
  "user_id": "user123",
  "time_period_days": 30
}
```

### Skill Recommendations
```bash
POST /api/recommendations/skills
{
  "user_id": "user123",
  "interests": ["python", "data_science"]
}
```

### User Management
```bash
# Get user profile
GET /api/user/{user_id}/profile

# Update user profile
POST /api/user/profile
{
  "user_id": "user123",
  "name": "John Doe",
  "email": "john@example.com",
  "preferred_difficulty": "medium"
}

# Get user skills
GET /api/user/{user_id}/skills

# Update user skill
POST /api/user/skills
{
  "user_id": "user123",
  "skill_name": "python_programming",
  "proficiency_level": 0.75,
  "confidence_score": 0.8
}
```

## 🗄️ Database Schema

### PostgreSQL Tables

- **user_profiles**: User information and preferences
- **user_skills**: Skill proficiency tracking
- **assessment_history**: Generated assessments and results
- **assessment_insights**: AI-generated insights and recommendations
- **system_logs**: System activity and audit trail
- **email_logs**: Email delivery tracking

### Redis Keys

- **agent_layer:session:{session_id}**: Session data and context
- **agent_layer:temp:{key}**: Temporary computation results
- **agent_layer:cache:{computation_id}**: Cached results

### Neo4j Graph

- **Skill nodes**: Individual skills with metadata
- **User nodes**: User skill progress tracking
- **RELATES_TO relationships**: Skill dependencies and connections
- **HAS_SKILL relationships**: User-skill proficiency links

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `POSTGRES_HOST` | PostgreSQL host | localhost |
| `POSTGRES_PORT` | PostgreSQL port | 5432 |
| `POSTGRES_DB` | Database name | assessment_agent |
| `REDIS_HOST` | Redis host | localhost |
| `NEO4J_URI` | Neo4j connection URI | bolt://localhost:7687 |
| `SMTP_HOST` | SMTP server host | smtp.gmail.com |
| `SHORT_TERM_MEMORY_TTL` | Session TTL (seconds) | 3600 |

### Agent Settings

```python
# Memory configuration
SHORT_TERM_MEMORY_TTL = 3600  # 1 hour
MAX_CONTEXT_LENGTH = 4000

# Skill graph settings
SKILL_RELATIONSHIP_THRESHOLD = 0.7

# Assessment defaults
DEFAULT_QUESTION_COUNT = 10
MAX_QUESTION_COUNT = 50
```

## 🧠 Memory Management

### Long-term Memory (PostgreSQL)
- User preferences and profiles
- Skill proficiency tracking
- Assessment history and results
- Learning pattern analysis
- Generated insights and recommendations

### Short-term Memory (Redis)
- Active session context
- Conversation history
- Task progress tracking
- Temporary computation results
- Cached API responses

## 🔗 Skill Graph Features

### Skill Relationships
- **Prerequisites**: Skills required before learning others
- **Dependencies**: Skills that build upon others
- **Supports**: Skills that enhance learning of others
- **Related**: Skills in similar domains

### Learning Path Generation
```python
# Generate optimal learning path
learning_path = skill_graph.generate_learning_path(
    target_skills=["machine_learning", "deep_learning"],
    current_skills=["python_programming", "statistics"]
)
```

### Skill Recommendations
```python
# Get personalized recommendations
recommendations = skill_graph.get_skill_recommendations(
    user_skills=["python_basics", "data_structures"],
    user_interests=["data_science", "web_development"]
)
```

## 📊 Reporting & Insights

### Assessment Reports
- Quality analysis of generated assessments
- Difficulty alignment with user skills
- Skill coverage evaluation
- Performance predictions

### Progress Reports
- Learning trend analysis
- Skill development tracking
- Goal achievement metrics
- Personalized recommendations

### Skill Gap Analysis
- Identification of weak areas
- Learning priority recommendations
- Estimated time investments
- Prerequisite mapping

## 📧 Email Notifications

### Supported Templates
- **Assessment Ready**: Notification when assessment is generated
- **Progress Report**: Weekly/monthly progress summaries
- **Skill Recommendations**: Personalized learning suggestions
- **Achievement Alerts**: Milestone and goal completions

### SMTP Configuration
```python
# Gmail example
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USE_TLS = True
SMTP_USER = "your_email@gmail.com"
SMTP_PASSWORD = "your_app_password"
```

## 🔍 Query Processing

### Supported Intents
- **Generate Assessment**: Create personalized questions
- **Analyze Progress**: Review learning performance
- **Get Recommendations**: Suggest skills to learn
- **Get Learning Path**: Plan skill development sequence
- **Update Preferences**: Modify user settings

### Natural Language Examples
```
"Generate 15 intermediate Python questions"
"Create a quiz about machine learning with 10 multiple choice questions"
"Show me my progress in the last month"
"What skills should I learn next?"
"Create a learning path for data science"
```

## 🛠️ Development

### Running Tests
```bash
pytest tests/ -v
```

### Code Formatting
```bash
black src/
flake8 src/
```

### Type Checking
```bash
mypy src/
```

### Database Migrations
```bash
# Create tables
python -c "from database.connections import postgres_manager; postgres_manager.create_tables()"

# Initialize skill graph
python -c "from skill_graph import SkillGraph; SkillGraph().initialize_default_skills()"
```

## 📈 Monitoring

### Health Check
```bash
GET /health
```

### System Statistics
```bash
GET /api/system/stats
```

### Email Delivery Stats
```bash
# Get email statistics
email_stats = mailer_service.get_email_stats(days=30)
```

## 🔒 Security Considerations

- Use environment variables for sensitive configuration
- Implement proper authentication for production
- Validate all user inputs
- Use connection pooling for databases
- Enable CORS appropriately for your domain
- Implement rate limiting for API endpoints

## 🚀 Deployment

### Docker Deployment
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Production Checklist
- [ ] Set `DEBUG=false`
- [ ] Configure proper CORS origins
- [ ] Set up SSL/TLS certificates
- [ ] Configure database connection pooling
- [ ] Set up monitoring and logging
- [ ] Implement backup strategies
- [ ] Configure email delivery service
- [ ] Set up health checks and alerts

## 🤝 Integration

### External Services
The system can integrate with:
- **Domain Retrieval Service**: Content sourcing for questions
- **Question Generation Service**: AI-powered question creation
- **Learning Management Systems**: User data synchronization
- **Analytics Platforms**: Performance tracking

### API Integration Example
```python
import httpx

async def generate_assessment(user_id: str, query: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/api/assessment/generate",
            json={
                "query": query,
                "user_id": user_id,
                "subject": "mathematics",
                "difficulty": "medium"
            }
        )
        return response.json()
```

## 📝 License

This project is part of the Square One AI assessment system.

## 🆘 Support

For issues and questions:
1. Check the logs: `tail -f logs/agent_layer.log`
2. Verify database connections: `GET /health`
3. Review configuration: Check `.env` file
4. Test individual components: Use the API endpoints

---

**Built with ❤️ by Square One AI Team**
