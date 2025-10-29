"""
Test script for the Essay Grading System API
Run this after starting the server to test all endpoints
"""

import requests
import json

BASE_URL = "http://localhost:8000"

def test_get_all_questions():
    """Test getting all questions"""
    print("\n" + "="*50)
    print("TEST 1: Getting all questions")
    print("="*50)
    
    response = requests.get(f"{BASE_URL}/questions")
    
    if response.status_code == 200:
        questions = response.json()
        print(f"✓ Successfully retrieved {len(questions)} questions")
        print(f"\nFirst question preview:")
        print(f"  ID: {questions[0]['id']}")
        print(f"  Question: {questions[0]['question'][:100]}...")
        print(f"  Marks: {questions[0]['marks']}")
        return questions
    else:
        print(f"✗ Failed: {response.status_code}")
        print(response.text)
        return []

def test_get_specific_question(question_id=1):
    """Test getting a specific question"""
    print("\n" + "="*50)
    print(f"TEST 2: Getting question {question_id}")
    print("="*50)
    
    response = requests.get(f"{BASE_URL}/questions/{question_id}")
    
    if response.status_code == 200:
        question = response.json()
        print(f"✓ Successfully retrieved question {question_id}")
        print(f"\n{question['question']}")
        print(f"\nMarks: {question['marks']}")
        return question
    else:
        print(f"✗ Failed: {response.status_code}")
        print(response.text)
        return None

def test_submit_answer(question_id=1):
    """Test submitting an answer for grading"""
    print("\n" + "="*50)
    print(f"TEST 3: Submitting answer for question {question_id}")
    print("="*50)
    
    # Sample answer for question 1 (Macbeth symbolism)
    sample_answer = """
    Symbolism plays a vital role in Shakespeare's Macbeth, particularly in 
    conveying the themes of ambition and guilt. The most prominent symbol is 
    blood, which represents guilt and the consequences of evil actions. 
    Lady Macbeth's compulsive hand-washing scene, where she cries "Out, damned 
    spot!", demonstrates how blood symbolizes the permanent stain of guilt on 
    the conscience.
    
    The dagger that Macbeth hallucinates before murdering Duncan is another 
    powerful symbol representing his ambition and the mental deterioration 
    caused by guilt. This "dagger of the mind" shows how his ambition leads 
    him to see things that aren't real.
    
    Sleep is also symbolically important in the play. When Macbeth "murders 
    sleep" by killing Duncan while he sleeps, he loses his own ability to 
    sleep peacefully. Sleep represents innocence and peace, which Macbeth 
    destroys through his actions.
    
    The contrast between darkness and light symbolizes evil and good throughout 
    the play. Most of the evil deeds happen under cover of darkness, suggesting 
    that evil thrives when hidden from view. The crown itself is a symbol of 
    power and ambition, driving Macbeth to commit terrible acts.
    
    These symbols work together to deepen our understanding of how unchecked 
    ambition leads to moral corruption and inescapable guilt.
    """
    
    answer_data = {
        "question_id": question_id,
        "user_answer": sample_answer.strip()
    }
    
    print("Submitting answer (this may take 10-15 seconds)...")
    response = requests.post(f"{BASE_URL}/submit-answer", json=answer_data)
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n✓ Answer graded successfully!")
        print(f"\n{'='*50}")
        print(f"GRADING RESULTS")
        print(f"{'='*50}")
        print(f"\nQuestion: {result['question'][:100]}...")
        print(f"\n📊 Marks Obtained: {result['marks_obtained']}/{result['total_marks']}")
        print(f"\n📝 FEEDBACK:")
        print(result['feedback'])
        
        if result['correct_points']:
            print(f"\n✅ CORRECT POINTS:")
            for i, point in enumerate(result['correct_points'], 1):
                print(f"   {i}. {point}")
        
        if result['incorrect_points']:
            print(f"\n❌ POINTS TO IMPROVE:")
            for i, point in enumerate(result['incorrect_points'], 1):
                print(f"   {i}. {point}")
        
        print(f"\n📚 MODEL ANSWER (for reference):")
        print(result['model_answer'][:300] + "...")
        
        return result
    else:
        print(f"✗ Failed: {response.status_code}")
        print(response.text)
        return None

def test_invalid_question():
    """Test error handling for invalid question ID"""
    print("\n" + "="*50)
    print("TEST 4: Testing error handling (invalid question)")
    print("="*50)
    
    response = requests.get(f"{BASE_URL}/questions/999")
    
    if response.status_code == 404:
        print("✓ Correctly returned 404 for invalid question")
        print(f"   Error message: {response.json()['detail']}")
    else:
        print(f"✗ Unexpected response: {response.status_code}")

def test_short_answer():
    """Test error handling for too short answer"""
    print("\n" + "="*50)
    print("TEST 5: Testing validation (answer too short)")
    print("="*50)
    
    answer_data = {
        "question_id": 1,
        "user_answer": "This is too short"
    }
    
    response = requests.post(f"{BASE_URL}/submit-answer", json=answer_data)
    
    if response.status_code == 400:
        print("✓ Correctly rejected short answer")
        print(f"   Error message: {response.json()['detail']}")
    else:
        print(f"✗ Unexpected response: {response.status_code}")

def main():
    """Run all tests"""
    print("\n" + "#"*50)
    print("# ESSAY GRADING SYSTEM - API TESTS")
    print("#"*50)
    
    try:
        # Test 1: Get all questions
        questions = test_get_all_questions()
        
        # Test 2: Get specific question
        test_get_specific_question(1)
        
        # Test 3: Submit and grade an answer
        test_submit_answer(1)
        
        # Test 4: Error handling - invalid question
        test_invalid_question()
        
        # Test 5: Validation - short answer
        test_short_answer()
        
        print("\n" + "="*50)
        print("ALL TESTS COMPLETED!")
        print("="*50)
        
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Could not connect to the API")
        print("   Make sure the server is running on http://localhost:8000")
        print("   Start the server with: uvicorn app.main:app --reload")
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")

if __name__ == "__main__":
    main()











# import json
# import pytest

# from . import auto_grading as ag


# @pytest.fixture
# def client():
#     ag.app.config['TESTING'] = True
#     with ag.app.test_client() as client:
#         yield client


# def test_home(client):
#     resp = client.get('/')
#     assert resp.status_code == 200
#     data = resp.get_json()
#     assert 'MCQ Auto Grading API' in data.get('message', '')


# def test_get_question(client):
#     resp = client.get('/api/question/1')
#     assert resp.status_code == 200
#     data = resp.get_json()
#     assert data['question_id'] == 1
#     assert 'options' in data
