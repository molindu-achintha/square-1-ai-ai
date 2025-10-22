from flask import Flask, request, jsonify
import json
import google.generativeai as genai
import os

app = Flask(__name__)

# Configure Gemini API
# Set your API key as environment variable: export GEMINI_API_KEY='your-api-key'
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', 'your-gemini-api-key-here')
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')

# Load questions from JSON file
def load_questions():
    try:
        with open('questions.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {"questions": []}

# Save questions to JSON file
def save_questions(data):
    with open('questions.json', 'w') as f:
        json.dump(data, f, indent=2)

# Generate feedback using Gemini Flash API
def generate_feedback(question, correct_answer, user_answer, is_correct):
    prompt = f"""You are an educational assistant. A student answered a multiple-choice question.

Question: {question}
Correct Answer: {correct_answer}
Student's Answer: {user_answer}
Result: {'Correct' if is_correct else 'Incorrect'}

Provide a brief, encouraging feedback (2-3 sentences) that:
- If correct: Praise the student and add an interesting fact related to the answer
- If incorrect: Gently explain why the correct answer is right and provide a learning tip

Keep it friendly and educational."""

    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"Great attempt! {'Well done!' if is_correct else 'Keep studying and you will improve!'}"

@app.route('/')
def home():
    return jsonify({
        "message": "Auto Grading System API",
        "endpoints": {
            "GET /api/questions": "Get all questions",
            "GET /api/question/<id>": "Get a specific question by ID",
            "POST /api/submit": "Submit an answer (body: {question_id, user_answer})",
            "GET /api/random": "Get a random question"
        }
    })

@app.route('/api/questions', methods=['GET'])
def get_all_questions():
    """Get all questions without showing correct answers"""
    data = load_questions()
    questions_without_answers = []
    
    for q in data.get('questions', []):
        questions_without_answers.append({
            "id": q["id"],
            "question": q["question"],
            "options": q["options"]
        })
    
    return jsonify({
        "total": len(questions_without_answers),
        "questions": questions_without_answers
    })

@app.route('/api/question/<int:question_id>', methods=['GET'])
def get_question(question_id):
    """Get a specific question by ID"""
    data = load_questions()
    
    for q in data.get('questions', []):
        if q["id"] == question_id:
            return jsonify({
                "id": q["id"],
                "question": q["question"],
                "options": q["options"]
            })
    
    return jsonify({"error": "Question not found"}), 404

@app.route('/api/random', methods=['GET'])
def get_random_question():
    """Get a random question"""
    import random
    data = load_questions()
    
    if not data.get('questions'):
        return jsonify({"error": "No questions available"}), 404
    
    q = random.choice(data['questions'])
    return jsonify({
        "id": q["id"],
        "question": q["question"],
        "options": q["options"]
    })

@app.route('/api/submit', methods=['POST'])
def submit_answer():
    """Submit an answer and get feedback"""
    req_data = request.get_json()
    
    if not req_data or 'question_id' not in req_data or 'user_answer' not in req_data:
        return jsonify({"error": "Missing question_id or user_answer"}), 400
    
    question_id = req_data['question_id']
    user_answer = req_data['user_answer']
    
    # Load questions
    data = load_questions()
    
    # Find the question
    question_obj = None
    for q in data.get('questions', []):
        if q["id"] == question_id:
            question_obj = q
            break
    
    if not question_obj:
        return jsonify({"error": "Question not found"}), 404
    
    # Check answer
    correct_answer = question_obj['correct_answer']
    is_correct = user_answer == correct_answer
    mark = 1 if is_correct else 0
    
    # Generate feedback using Gemini
    feedback = generate_feedback(
        question_obj['question'],
        f"{correct_answer}. {question_obj['options'][correct_answer - 1]}",
        f"{user_answer}. {question_obj['options'][user_answer - 1]}",
        is_correct
    )
    
    # Return result
    return jsonify({
        "question_id": question_id,
        "question": question_obj['question'],
        "user_answer": user_answer,
        "correct_answer": correct_answer,
        "is_correct": is_correct,
        "mark": mark,
        "feedback": feedback
    })

if __name__ == '__main__':
    # Create sample questions file if it doesn't exist
    if not os.path.exists('questions.json'):
        print("Creating sample questions.json file...")
        sample_data = {
            "questions": [
                {
                    "id": 1,
                    "question": "What is the capital of France?",
                    "options": ["1. London", "2. Paris", "3. Berlin", "4. Madrid"],
                    "correct_answer": 2
                },
                {
                    "id": 2,
                    "question": "Who painted the Mona Lisa?",
                    "options": ["1. Vincent van Gogh", "2. Pablo Picasso", "3. Leonardo da Vinci", "4. Michelangelo"],
                    "correct_answer": 3
                },
                {
                    "id": 3,
                    "question": "What is the largest planet in our solar system?",
                    "options": ["1. Earth", "2. Mars", "3. Jupiter", "4. Saturn"],
                    "correct_answer": 3
                }
            ]
        }
        save_questions(sample_data)
        print("Sample questions.json created!")
    
    print("\n" + "="*60)
    print("Auto Grading System API Server")
    print("="*60)
    print("\nAPI Endpoints:")
    print("  - GET  http://localhost:5000/api/questions")
    print("  - GET  http://localhost:5000/api/question/<id>")
    print("  - GET  http://localhost:5000/api/random")
    print("  - POST http://localhost:5000/api/submit")
    print("\nStarting server on http://localhost:5000")
    print("="*60 + "\n")
    
    app.run(debug=True, port=5000)