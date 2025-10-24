#!/usr/bin/env python3
"""
Script to explore the populated long-term memory data
Demonstrates how to query and analyze the stored user data
"""

import psycopg2
from psycopg2.extras import RealDictCursor
import json
from datetime import datetime

def connect_db():
    """Connect to the PostgreSQL database"""
    return psycopg2.connect(
        host='localhost',
        port='5432',
        database='assessment_agent',
        user='molinduachintha',
        password=''
    )

def explore_users():
    """Explore user data and their activities"""
    print("👥 USER PROFILES AND ACTIVITIES")
    print("=" * 50)
    
    conn = connect_db()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # Get user overview
    cursor.execute("""
        SELECT 
            u.full_name,
            u.email,
            u.created_at,
            COUNT(DISTINCT ar.id) as total_assessments,
            COUNT(DISTINCT s.id) as total_sessions,
            AVG(ares.score) as avg_score,
            MAX(ar.created_at) as last_assessment
        FROM users u
        LEFT JOIN sessions s ON u.id = s.user_id
        LEFT JOIN assessment_requests ar ON u.id = ar.user_id
        LEFT JOIN assessment_results ares ON ar.id = ares.request_id
        GROUP BY u.id, u.full_name, u.email, u.created_at
        ORDER BY u.created_at
    """)
    
    users = cursor.fetchall()
    
    for user in users:
        print(f"\n📋 {user['full_name']} ({user['email']})")
        print(f"   📅 Member since: {user['created_at'].strftime('%Y-%m-%d')}")
        print(f"   📊 Assessments: {user['total_assessments']}")
        print(f"   🎯 Average Score: {user['avg_score']:.1f}%" if user['avg_score'] else "   🎯 Average Score: N/A")
        print(f"   💬 Sessions: {user['total_sessions']}")
        if user['last_assessment']:
            print(f"   🕒 Last Assessment: {user['last_assessment'].strftime('%Y-%m-%d %H:%M')}")
    
    cursor.close()
    conn.close()

def explore_assessments():
    """Explore assessment data"""
    print("\n📝 ASSESSMENT ANALYSIS")
    print("=" * 50)
    
    conn = connect_db()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # Assessment statistics by subject
    cursor.execute("""
        SELECT 
            ar.subject,
            COUNT(*) as assessment_count,
            AVG(ares.score) as avg_score,
            MIN(ares.score) as min_score,
            MAX(ares.score) as max_score
        FROM assessment_requests ar
        JOIN assessment_results ares ON ar.id = ares.request_id
        GROUP BY ar.subject
        ORDER BY assessment_count DESC
    """)
    
    subjects = cursor.fetchall()
    
    print("📊 Performance by Subject:")
    for subject in subjects:
        print(f"   🎓 {subject['subject'].title()}: {subject['assessment_count']} assessments")
        print(f"      Average: {subject['avg_score']:.1f}% (Range: {subject['min_score']:.1f}% - {subject['max_score']:.1f}%)")
    
    # Recent assessments
    cursor.execute("""
        SELECT 
            u.full_name,
            ar.subject,
            ar.topic,
            ar.difficulty_level,
            ares.score,
            ar.created_at
        FROM assessment_requests ar
        JOIN users u ON ar.user_id = u.id
        JOIN assessment_results ares ON ar.id = ares.request_id
        ORDER BY ar.created_at DESC
        LIMIT 10
    """)
    
    recent = cursor.fetchall()
    
    print(f"\n🕒 Recent Assessments:")
    for assessment in recent:
        print(f"   • {assessment['full_name']}: {assessment['subject']} - {assessment['topic']}")
        print(f"     Difficulty: {assessment['difficulty_level']}, Score: {assessment['score']:.1f}%")
        print(f"     Date: {assessment['created_at'].strftime('%Y-%m-%d %H:%M')}")
    
    cursor.close()
    conn.close()

def explore_query_patterns():
    """Explore query analysis patterns"""
    print("\n🔍 QUERY ANALYSIS PATTERNS")
    print("=" * 50)
    
    conn = connect_db()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # Query intent analysis
    cursor.execute("""
        SELECT 
            intent,
            COUNT(*) as query_count,
            AVG(confidence) as avg_confidence,
            MIN(confidence) as min_confidence,
            MAX(confidence) as max_confidence
        FROM query_analysis_logs
        GROUP BY intent
        ORDER BY query_count DESC
    """)
    
    intents = cursor.fetchall()
    
    print("🎯 Query Intent Distribution:")
    for intent in intents:
        print(f"   • {intent['intent'].replace('_', ' ').title()}: {intent['query_count']} queries")
        print(f"     Confidence: {intent['avg_confidence']:.2f} avg ({intent['min_confidence']:.2f} - {intent['max_confidence']:.2f})")
    
    # Recent queries with context
    cursor.execute("""
        SELECT 
            u.full_name,
            qal.query_text,
            qal.intent,
            qal.confidence,
            qal.extracted_entities,
            qal.created_at
        FROM query_analysis_logs qal
        JOIN sessions s ON qal.session_id = s.id
        JOIN users u ON s.user_id = u.id
        ORDER BY qal.created_at DESC
        LIMIT 8
    """)
    
    queries = cursor.fetchall()
    
    print(f"\n💬 Recent User Queries:")
    for query in queries:
        print(f"   👤 {query['full_name']}: \"{query['query_text']}\"")
        print(f"      Intent: {query['intent']}, Confidence: {query['confidence']:.2f}")
        if query['extracted_entities']:
            entities = query['extracted_entities']
            if 'subject' in entities:
                print(f"      Subject: {entities['subject']}, Difficulty: {entities.get('difficulty', 'N/A')}")
        print(f"      Time: {query['created_at'].strftime('%Y-%m-%d %H:%M')}")
        print()
    
    cursor.close()
    conn.close()

def explore_memory_entries():
    """Explore short-term memory entries"""
    print("\n🧠 SHORT-TERM MEMORY ENTRIES")
    print("=" * 50)
    
    conn = connect_db()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # Memory entry types
    cursor.execute("""
        SELECT 
            entry_type,
            COUNT(*) as entry_count,
            COUNT(CASE WHEN expires_at > NOW() THEN 1 END) as active_entries
        FROM memory_entries
        GROUP BY entry_type
        ORDER BY entry_count DESC
    """)
    
    types = cursor.fetchall()
    
    print("📋 Memory Entry Types:")
    for entry_type in types:
        print(f"   • {entry_type['entry_type'].replace('_', ' ').title()}: {entry_type['entry_count']} total, {entry_type['active_entries']} active")
    
    # Recent memory entries
    cursor.execute("""
        SELECT 
            u.full_name,
            me.entry_type,
            me.content,
            me.created_at,
            me.expires_at,
            (me.expires_at > NOW()) as is_active
        FROM memory_entries me
        JOIN sessions s ON me.session_id = s.id
        JOIN users u ON s.user_id = u.id
        ORDER BY me.created_at DESC
        LIMIT 8
    """)
    
    entries = cursor.fetchall()
    
    print(f"\n🔄 Recent Memory Entries:")
    for entry in entries:
        status = "🟢 Active" if entry['is_active'] else "🔴 Expired"
        print(f"   {status} | {entry['full_name']}: {entry['entry_type'].replace('_', ' ').title()}")
        
        # Display relevant content
        content = entry['content']
        if entry['entry_type'] == 'conversation_turn':
            print(f"      Query: \"{content.get('query', 'N/A')}\"")
            print(f"      Response: \"{content.get('response', 'N/A')[:50]}...\"")
        elif entry['entry_type'] == 'user_preference':
            print(f"      Difficulty: {content.get('preferred_difficulty', 'N/A')}")
            print(f"      Subjects: {', '.join(content.get('preferred_subjects', []))}")
        elif entry['entry_type'] == 'assessment_context':
            print(f"      Subject: {content.get('current_subject', 'N/A')}")
            print(f"      Progress: {content.get('questions_completed', 0)} questions completed")
        
        print(f"      Created: {entry['created_at'].strftime('%Y-%m-%d %H:%M')}")
        print(f"      Expires: {entry['expires_at'].strftime('%Y-%m-%d %H:%M')}")
        print()
    
    cursor.close()
    conn.close()

def explore_skill_relationships():
    """Explore skill relationship graph"""
    print("\n🕸️ SKILL RELATIONSHIP GRAPH")
    print("=" * 50)
    
    conn = connect_db()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # Relationship types
    cursor.execute("""
        SELECT 
            relationship_type,
            COUNT(*) as relationship_count,
            AVG(strength) as avg_strength
        FROM skill_relationships
        GROUP BY relationship_type
        ORDER BY relationship_count DESC
    """)
    
    types = cursor.fetchall()
    
    print("🔗 Relationship Types:")
    for rel_type in types:
        print(f"   • {rel_type['relationship_type'].replace('_', ' ').title()}: {rel_type['relationship_count']} relationships")
        print(f"     Average Strength: {rel_type['avg_strength']:.2f}")
    
    # Strong relationships
    cursor.execute("""
        SELECT 
            parent_skill,
            child_skill,
            relationship_type,
            strength
        FROM skill_relationships
        WHERE strength >= 0.8
        ORDER BY strength DESC
    """)
    
    strong_rels = cursor.fetchall()
    
    print(f"\n💪 Strong Skill Relationships (≥0.8):")
    for rel in strong_rels:
        print(f"   • {rel['parent_skill'].replace('_', ' ').title()} → {rel['child_skill'].replace('_', ' ').title()}")
        print(f"     Type: {rel['relationship_type'].replace('_', ' ').title()}, Strength: {rel['strength']:.1f}")
    
    cursor.close()
    conn.close()

def explore_system_logs():
    """Explore system activity logs"""
    print("\n📊 SYSTEM ACTIVITY LOGS")
    print("=" * 50)
    
    conn = connect_db()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # Log level distribution
    cursor.execute("""
        SELECT 
            level,
            COUNT(*) as log_count
        FROM system_logs
        GROUP BY level
        ORDER BY 
            CASE level 
                WHEN 'ERROR' THEN 1 
                WHEN 'WARNING' THEN 2 
                WHEN 'INFO' THEN 3 
                WHEN 'DEBUG' THEN 4 
            END
    """)
    
    levels = cursor.fetchall()
    
    print("📈 Log Level Distribution:")
    for level in levels:
        emoji = {"ERROR": "🔴", "WARNING": "🟡", "INFO": "🟢", "DEBUG": "🔵"}.get(level['level'], "⚪")
        print(f"   {emoji} {level['level']}: {level['log_count']} entries")
    
    # Component activity
    cursor.execute("""
        SELECT 
            component,
            COUNT(*) as activity_count,
            COUNT(CASE WHEN level = 'ERROR' THEN 1 END) as error_count
        FROM system_logs
        GROUP BY component
        ORDER BY activity_count DESC
    """)
    
    components = cursor.fetchall()
    
    print(f"\n🔧 Component Activity:")
    for comp in components:
        error_rate = (comp['error_count'] / comp['activity_count']) * 100 if comp['activity_count'] > 0 else 0
        print(f"   • {comp['component'].replace('_', ' ').title()}: {comp['activity_count']} activities")
        print(f"     Error Rate: {error_rate:.1f}% ({comp['error_count']} errors)")
    
    cursor.close()
    conn.close()

def main():
    """Main exploration function"""
    print("🔍 EXPLORING LONG-TERM MEMORY DATA")
    print("=" * 60)
    print("Database: assessment_agent")
    print("Time:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("=" * 60)
    
    try:
        explore_users()
        explore_assessments()
        explore_query_patterns()
        explore_memory_entries()
        explore_skill_relationships()
        explore_system_logs()
        
        print("\n" + "=" * 60)
        print("🎉 EXPLORATION COMPLETE!")
        print("=" * 60)
        print("\n💡 The long-term memory now contains:")
        print("   • 5 realistic user profiles with different learning styles")
        print("   • 50+ assessment requests and results with realistic scores")
        print("   • Query analysis logs showing user intent patterns")
        print("   • Short-term memory entries for active sessions")
        print("   • Skill relationship graph for educational domains")
        print("   • System activity logs for monitoring and debugging")
        print("\n🚀 Ready for Agent Layer testing and development!")
        
    except Exception as e:
        print(f"❌ Error exploring data: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
