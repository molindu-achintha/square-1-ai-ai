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

# Defer creating the agent until it's actually needed. Creating the agent
# may trigger heavy initialization (models, external libraries). Lazily
# instantiate it on first use so importing this module doesn't block.
grading_agent = None


def _get_agent():
    global grading_agent
    if grading_agent is None:
        grading_agent = create_agent()
    return grading_agent


def _find_essay_entry(question_number: int, dataset_filename: str = 'english.json'):
    """Find a question entry in a dataset file.

    dataset_filename must be a basename (no directories). We look for the file
    in a few likely locations relative to the package and CWD.
    """
    # basic validation to avoid path traversal
    dataset_name = Path(dataset_filename).name
    possible = [
        Path(__file__).resolve().parents[1] / 'data' / dataset_name,
        Path(__file__).resolve().parents[2] / 'data' / dataset_name,
        Path.cwd() / 'data' / dataset_name,
    ]

    essay_data = None
    found_path = None
    for p in possible:
        if p.exists():
            with open(p, 'r', encoding='utf-8') as f:
                essay_data = json.load(f)
            found_path = p
            break

    if not essay_data:
        return None, f"{dataset_name} not found"

    items = essay_data.get('questions', [])
    for it in items:
        try:
            if int(it.get('question_number')) == int(question_number):
                return it, None
        except Exception:
            continue

    return None, f"Question number {question_number} not found in {dataset_name}"


@app.route('/', methods=['GET'])
def index():
    return jsonify({
        "message": "Simple Essay Grading REST API",
        "endpoints": {
            "root": "/",
            "health": "/health",
            "grade_default": "/grade  (POST) - legacy endpoint, uses default dataset (english.json)",
            "grade_english": "/grade/english  (POST) - explicitly grade english dataset (english.json)",
            "grade_history": "/grade/history  (POST) - explicitly grade Sri Lanka history dataset (srilanka_history.json)"
        }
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
    # optional dataset filename (basename only, e.g. 'english.json' or 'srilanka_history.json')
    dataset = payload.get('dataset', 'english.json')
    entry, err = _find_essay_entry(qnum, dataset_filename=dataset)
    if err:
        return jsonify({"error": err}), 404

    question_text = entry.get('question', '')
    scheme = entry.get('scheme_answer', '')
    user_ans = entry.get('user_answer', '')
    max_marks = int(entry.get('marks', entry.get('marks_per_question', 10))) if entry else 10

    if not user_ans:
        return jsonify({"error": f"No user_answer available for this question in {dataset}"}), 500

    # Use internal grader via the agent wrapper
    try:
        grader = _get_agent().base_grader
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


def _do_grade_request(payload: dict, dataset_name: str = 'english.json'):
    """Core grading logic extracted so endpoints can reuse it for specific datasets.

    Returns a Flask response tuple.
    """
    if not payload:
        return jsonify({"error": "Invalid or missing JSON body"}), 400

    qnum = payload.get('question_number')
    if qnum is None:
        return jsonify({"error": "Missing 'question_number' in request body"}), 400

    try:
        qnum = int(qnum)
    except Exception:
        return jsonify({"error": "question_number must be an integer"}), 400

    entry, err = _find_essay_entry(qnum, dataset_filename=dataset_name)
    if err:
        return jsonify({"error": err}), 404

    question_text = entry.get('question', '')
    scheme = entry.get('scheme_answer', '')
    user_ans = entry.get('user_answer', '')
    max_marks = int(entry.get('marks', entry.get('marks_per_question', 10))) if entry else 10

    if not user_ans:
        return jsonify({"error": f"No user_answer available for this question in {dataset_name}"}), 500

    # Use internal grader via the agent wrapper
    try:
        grader = _get_agent().base_grader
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
            "feedback": feedback,
            "dataset": dataset_name
        }

        return jsonify(response)

    except Exception as e:
        return jsonify({"error": f"Error grading essay: {str(e)}"}), 500


@app.route('/grade/english', methods=['POST'])
def grade_english():
    """Grade using the English/essay dataset (english.json)."""
    payload = request.get_json(force=True, silent=True)
    return _do_grade_request(payload, dataset_name='english.json')


@app.route('/grade/history', methods=['POST'])
def grade_history():
    """Grade using the Sri Lanka history dataset (srilanka_history.json)."""
    payload = request.get_json(force=True, silent=True)
    return _do_grade_request(payload, dataset_name='srilanka_history.json')


if __name__ == '__main__':
    # Run Flask dev server. Use environment or an external WSGI server for production.
    app.run(host='0.0.0.0', port=8000, debug=True)
