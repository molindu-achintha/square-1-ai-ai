-- Populate Long-Term Memory with Sample User Data
-- This script creates realistic user profiles, skills, and assessment history

\c assessment_agent;

-- Clear existing data (optional - remove if you want to keep existing data)
-- TRUNCATE TABLE assessment_results, assessment_requests, memory_entries, query_analysis_logs, system_logs, skill_relationships, sessions, users RESTART IDENTITY CASCADE;

-- Insert sample users
INSERT INTO users (id, username, email, password_hash, full_name, created_at, is_active) VALUES 
(uuid_generate_v4(), 'alice_johnson', 'alice.johnson@email.com', crypt('password123', gen_salt('bf')), 'Alice Johnson', NOW() - INTERVAL '30 days', true),
(uuid_generate_v4(), 'bob_smith', 'bob.smith@email.com', crypt('password123', gen_salt('bf')), 'Bob Smith', NOW() - INTERVAL '45 days', true),
(uuid_generate_v4(), 'carol_davis', 'carol.davis@email.com', crypt('password123', gen_salt('bf')), 'Carol Davis', NOW() - INTERVAL '15 days', true),
(uuid_generate_v4(), 'david_wilson', 'david.wilson@email.com', crypt('password123', gen_salt('bf')), 'David Wilson', NOW() - INTERVAL '60 days', true),
(uuid_generate_v4(), 'eva_martinez', 'eva.martinez@email.com', crypt('password123', gen_salt('bf')), 'Eva Martinez', NOW() - INTERVAL '20 days', true);

-- Create sessions for users
INSERT INTO sessions (id, user_id, session_token, created_at, expires_at, is_active)
SELECT 
    uuid_generate_v4(),
    u.id,
    encode(gen_random_bytes(32), 'hex'),
    NOW() - INTERVAL '1 hour',
    NOW() + INTERVAL '7 days',
    true
FROM users u;

-- Insert sample assessment requests
WITH user_sessions AS (
    SELECT u.id as user_id, s.id as session_id, u.username
    FROM users u 
    JOIN sessions s ON u.id = s.user_id
)
INSERT INTO assessment_requests (id, user_id, session_id, subject, topic, skills, difficulty_level, question_count, status, created_at)
SELECT 
    uuid_generate_v4(),
    us.user_id,
    us.session_id,
    subjects.subject,
    topics.topic,
    skills_array.skills,
    difficulties.difficulty,
    (10 + (random() * 15)::int),
    'completed',
    NOW() - (random() * INTERVAL '30 days')
FROM user_sessions us
CROSS JOIN (VALUES 
    ('mathematics'), ('computer_science'), ('physics'), ('chemistry'), ('biology')
) AS subjects(subject)
CROSS JOIN (VALUES 
    ('algebra'), ('geometry'), ('programming'), ('data_structures'), ('mechanics'), 
    ('thermodynamics'), ('organic_chemistry'), ('cell_biology')
) AS topics(topic)
CROSS JOIN (VALUES 
    (ARRAY['problem_solving', 'analytical_thinking']),
    (ARRAY['mathematical_reasoning', 'logical_thinking']),
    (ARRAY['programming_concepts', 'algorithm_design']),
    (ARRAY['scientific_method', 'data_analysis'])
) AS skills_array(skills)
CROSS JOIN (VALUES 
    ('easy'), ('medium'), ('hard')
) AS difficulties(difficulty)
WHERE random() < 0.3  -- Only insert 30% to avoid too much data
LIMIT 50;

-- Insert sample assessment results
INSERT INTO assessment_results (id, request_id, questions, answers, score, feedback, insights, created_at, completed_at)
SELECT 
    uuid_generate_v4(),
    ar.id,
    jsonb_build_object(
        'questions', jsonb_build_array(
            jsonb_build_object('id', 1, 'question', 'What is 2+2?', 'type', 'multiple_choice', 'options', jsonb_build_array('3', '4', '5', '6')),
            jsonb_build_object('id', 2, 'question', 'Explain the concept', 'type', 'short_answer'),
            jsonb_build_object('id', 3, 'question', 'Solve this problem', 'type', 'problem_solving')
        )
    ),
    jsonb_build_object(
        'answers', jsonb_build_array(
            jsonb_build_object('question_id', 1, 'answer', '4', 'correct', true),
            jsonb_build_object('question_id', 2, 'answer', 'Sample answer', 'correct', (random() > 0.3)),
            jsonb_build_object('question_id', 3, 'answer', 'Solution steps', 'correct', (random() > 0.4))
        )
    ),
    (50 + (random() * 40))::decimal(5,2),  -- Score between 50-90
    'Good understanding of the concepts. Areas for improvement: ' || ar.topic,
    jsonb_build_object(
        'strengths', jsonb_build_array('analytical_thinking', 'problem_solving'),
        'weaknesses', jsonb_build_array('time_management'),
        'recommendations', jsonb_build_array('Practice more problems', 'Review fundamentals')
    ),
    ar.created_at,
    ar.created_at + INTERVAL '45 minutes'
FROM assessment_requests ar
WHERE ar.status = 'completed';

-- Insert query analysis logs
INSERT INTO query_analysis_logs (id, session_id, query_text, intent, confidence, extracted_entities, context_info, created_at)
SELECT 
    uuid_generate_v4(),
    s.id,
    queries.query_text,
    queries.intent,
    (0.7 + (random() * 0.3))::decimal(3,2),  -- Confidence between 0.7-1.0
    jsonb_build_object(
        'subject', queries.subject,
        'difficulty', queries.difficulty,
        'skills', queries.skills
    ),
    jsonb_build_object(
        'user_context', 'assessment_request',
        'session_length', (random() * 60)::int
    ),
    NOW() - (random() * INTERVAL '7 days')
FROM sessions s
CROSS JOIN (VALUES 
    ('I need help with algebra problems', 'assessment_request', 'mathematics', 'medium', jsonb_build_array('algebra', 'problem_solving')),
    ('Can you create a physics quiz for me?', 'assessment_request', 'physics', 'hard', jsonb_build_array('mechanics', 'problem_solving')),
    ('I want to test my programming skills', 'assessment_request', 'computer_science', 'medium', jsonb_build_array('programming', 'algorithms')),
    ('Generate chemistry questions', 'assessment_request', 'chemistry', 'easy', jsonb_build_array('organic_chemistry', 'reactions')),
    ('What are my weak areas?', 'skill_analysis', 'general', 'medium', jsonb_build_array('analysis', 'reporting')),
    ('Show my progress in mathematics', 'progress_inquiry', 'mathematics', 'medium', jsonb_build_array('progress_tracking', 'analytics'))
) AS queries(query_text, intent, subject, difficulty, skills)
WHERE random() < 0.4  -- 40% chance for each combination
LIMIT 30;

-- Insert system logs
INSERT INTO system_logs (id, session_id, level, component, action, message, metadata, created_at)
SELECT 
    uuid_generate_v4(),
    s.id,
    logs.level,
    logs.component,
    logs.action,
    logs.message,
    jsonb_build_object(
        'execution_time_ms', (random() * 1000)::int,
        'user_id', u.id,
        'success', (random() > 0.1)  -- 90% success rate
    ),
    NOW() - (random() * INTERVAL '7 days')
FROM sessions s
JOIN users u ON s.user_id = u.id
CROSS JOIN (VALUES 
    ('INFO', 'query_analyzer', 'analyze_query', 'Successfully analyzed user query'),
    ('INFO', 'planner_reasoner', 'create_plan', 'Generated assessment plan'),
    ('INFO', 'tool_selector', 'select_tools', 'Selected appropriate tools for task'),
    ('INFO', 'reporting_agent', 'generate_report', 'Generated assessment report'),
    ('WARNING', 'query_analyzer', 'analyze_query', 'Low confidence in query analysis'),
    ('ERROR', 'tool_selector', 'execute_tool', 'Tool execution failed'),
    ('INFO', 'memory_manager', 'store_data', 'Stored data in long-term memory'),
    ('DEBUG', 'orchestrator', 'process_request', 'Processing user request')
) AS logs(level, component, action, message)
WHERE random() < 0.3  -- 30% chance for each combination
LIMIT 100;

-- Insert memory entries (short-term memory)
INSERT INTO memory_entries (id, session_id, entry_type, content, created_at, expires_at)
SELECT 
    uuid_generate_v4(),
    s.id,
    entries.entry_type,
    entries.content,
    NOW() - (random() * INTERVAL '2 hours'),
    NOW() + INTERVAL '1 hour'  -- Expires in 1 hour
FROM sessions s
CROSS JOIN (VALUES 
    ('conversation_turn', jsonb_build_object('query', 'Help me with math', 'response', 'I can help you with mathematics', 'turn_number', 1)),
    ('user_preference', jsonb_build_object('preferred_difficulty', 'medium', 'preferred_subjects', jsonb_build_array('mathematics', 'physics'))),
    ('assessment_context', jsonb_build_object('current_subject', 'mathematics', 'current_topic', 'algebra', 'questions_completed', 5)),
    ('skill_context', jsonb_build_object('strong_skills', jsonb_build_array('problem_solving'), 'weak_skills', jsonb_build_array('geometry'))),
    ('session_state', jsonb_build_object('active_assessment', true, 'current_question', 3, 'start_time', NOW()::text))
) AS entries(entry_type, content)
WHERE random() < 0.5  -- 50% chance for each combination
LIMIT 25;

-- Insert skill relationships
INSERT INTO skill_relationships (id, parent_skill, child_skill, relationship_type, strength, created_at)
VALUES 
(uuid_generate_v4(), 'mathematics', 'algebra', 'contains', 0.9, NOW()),
(uuid_generate_v4(), 'mathematics', 'geometry', 'contains', 0.9, NOW()),
(uuid_generate_v4(), 'mathematics', 'calculus', 'contains', 0.8, NOW()),
(uuid_generate_v4(), 'algebra', 'linear_equations', 'prerequisite', 0.8, NOW()),
(uuid_generate_v4(), 'algebra', 'quadratic_equations', 'prerequisite', 0.7, NOW()),
(uuid_generate_v4(), 'geometry', 'trigonometry', 'related', 0.6, NOW()),
(uuid_generate_v4(), 'calculus', 'algebra', 'depends_on', 0.9, NOW()),
(uuid_generate_v4(), 'computer_science', 'programming', 'contains', 0.9, NOW()),
(uuid_generate_v4(), 'programming', 'data_structures', 'prerequisite', 0.8, NOW()),
(uuid_generate_v4(), 'programming', 'algorithms', 'prerequisite', 0.8, NOW()),
(uuid_generate_v4(), 'data_structures', 'algorithms', 'related', 0.9, NOW()),
(uuid_generate_v4(), 'physics', 'mechanics', 'contains', 0.8, NOW()),
(uuid_generate_v4(), 'physics', 'thermodynamics', 'contains', 0.7, NOW()),
(uuid_generate_v4(), 'mechanics', 'mathematics', 'depends_on', 0.8, NOW()),
(uuid_generate_v4(), 'chemistry', 'organic_chemistry', 'contains', 0.8, NOW()),
(uuid_generate_v4(), 'biology', 'cell_biology', 'contains', 0.9, NOW()),
(uuid_generate_v4(), 'cell_biology', 'chemistry', 'related', 0.6, NOW());

-- Display summary statistics
SELECT 'SUMMARY STATISTICS' as info;

SELECT 'Users' as table_name, COUNT(*) as record_count FROM users
UNION ALL
SELECT 'Sessions', COUNT(*) FROM sessions
UNION ALL
SELECT 'Assessment Requests', COUNT(*) FROM assessment_requests
UNION ALL
SELECT 'Assessment Results', COUNT(*) FROM assessment_results
UNION ALL
SELECT 'Query Analysis Logs', COUNT(*) FROM query_analysis_logs
UNION ALL
SELECT 'System Logs', COUNT(*) FROM system_logs
UNION ALL
SELECT 'Memory Entries', COUNT(*) FROM memory_entries
UNION ALL
SELECT 'Skill Relationships', COUNT(*) FROM skill_relationships;

-- Show sample data
SELECT 'SAMPLE USER DATA' as info;

SELECT 
    u.full_name,
    u.email,
    u.created_at,
    COUNT(ar.id) as assessment_count,
    AVG(ares.score) as avg_score
FROM users u
LEFT JOIN assessment_requests ar ON u.id = ar.user_id
LEFT JOIN assessment_results ares ON ar.id = ares.request_id
GROUP BY u.id, u.full_name, u.email, u.created_at
ORDER BY u.created_at;

SELECT 'RECENT QUERY ANALYSIS' as info;

SELECT 
    u.full_name,
    qal.query_text,
    qal.intent,
    qal.confidence,
    qal.created_at
FROM query_analysis_logs qal
JOIN sessions s ON qal.session_id = s.id
JOIN users u ON s.user_id = u.id
ORDER BY qal.created_at DESC
LIMIT 10;

ECHO 'Long-term memory populated successfully!';
ECHO 'Database now contains realistic user data for testing the agent layer.';
