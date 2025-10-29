"""
Small Flask-based REST API exposing one endpoint to grade an essay

Endpoint (POST /grade)
  Request JSON: { "question_number": <int> }
  Response JSON: {
    "question": str,
    "scheme_answer": str,
    "user_answer": str,
    "marks": float,
    "out_of": int,
    "status": "correct" | "wrong",
    "feedback": str
  }

This file intentionally keeps the API minimal and uses the existing
internal grader (app.services.grading_agent) via the LangraphAgent wrapper
so grading behavior remains consistent with the rest of the project.
"""
from pathlib import Path
import json
from flask import Flask, request, jsonify

from app.agents.langraph_agent import create_agent

app = Flask(__name__)

# create the agent once
grading_agent = create_agent()


def _find_essay_entry(question_number: int):
    # look for data/essay.json relative to this file or repository root
    possible = [
        Path(__file__).resolve().parents[1] / 'data' / 'essay.json',
        Path(__file__).resolve().parents[2] / 'data' / 'essay.json',
        Path.cwd() / 'data' / 'essay.json'
    ]

    essay_data = None
    for p in possible:
        if p.exists():
            with open(p, 'r', encoding='utf-8') as f:
                essay_data = json.load(f)
            break

    if not essay_data:
        return None, "essay.json not found"

    items = essay_data.get('questions', [])
    for it in items:
        try:
            if int(it.get('question_number')) == int(question_number):
                return it, None
        except Exception:
            continue

    return None, f"Question number {question_number} not found"


@app.route('/', methods=['GET'])
def index():
    return jsonify({
        "message": "Simple Essay Grading REST API",
        "endpoint": "/grade (POST)"
    })


@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy"})


@app.route('/grade', methods=['POST'])
def grade():
    payload = request.get_json(force=True, silent=True)
    if not payload:
        return jsonify({"error": "Invalid or missing JSON body"}), 400

    qnum = payload.get('question_number')
    if qnum is None:
        return jsonify({"error": "Missing 'question_number' in request body"}), 400

    try:
        qnum = int(qnum)
    except Exception:
        return jsonify({"error": "question_number must be an integer"}), 400

    entry, err = _find_essay_entry(qnum)
    if err:
        return jsonify({"error": err}), 404

    question_text = entry.get('question', '')
    scheme = entry.get('scheme_answer', '')
    user_ans = entry.get('user_answer', '')
    max_marks = int(entry.get('marks', entry.get('marks_per_question', 10))) if entry else 10

    if not user_ans:
        return jsonify({"error": "No user_answer available for this question in essay.json"}), 500

    # Use internal grader via the agent wrapper
    try:
        grader = grading_agent.base_grader
        result = grader.grade_answer(question_text or '', scheme or '', user_ans or '', max_marks)

        marks = float(result.get('marks_obtained', 0))
        status = result.get('status') or ("correct" if marks >= (0.5 * max_marks) else "wrong")
        feedback = result.get('feedback', '')

        response = {
            "question": question_text,
            "scheme_answer": scheme,
            "user_answer": user_ans,
            "marks": round(marks, 2),
            "out_of": int(max_marks),
            "status": status,
            "feedback": feedback
        }

        return jsonify(response)

    except Exception as e:
        return jsonify({"error": f"Error grading essay: {str(e)}"}), 500


if __name__ == '__main__':
    # Run Flask dev server. Use environment or an external WSGI server for production.
    app.run(host='0.0.0.0', port=8000, debug=True)
