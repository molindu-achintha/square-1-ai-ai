import argparse
import json
import os
import sys
from threading import Thread

try:
    from flask import Flask, jsonify, request
    FLASK_AVAILABLE = True
except Exception:
    FLASK_AVAILABLE = False

# When invoked from repo root, allow a quick per-question query or delegate to the grader in src/assesment/auto_grading_agent
script_dir = os.path.dirname(os.path.abspath(__file__))
module_path = os.path.join(script_dir, 'src', 'assesment', 'auto_grading_agent')

def find_questions_path():
    # prefer CWD/sample_questions.json, else use the one next to the module
    cwd_candidate = os.path.abspath(os.path.join(os.getcwd(), 'sample_questions.json'))
    module_candidate = os.path.abspath(os.path.join(module_path, 'sample_questions.json'))
    if os.path.exists(cwd_candidate):
        return cwd_candidate
    return module_candidate


def output_question_json(qid: int):
    qpath = find_questions_path()
    if not os.path.exists(qpath):
        print(json.dumps({'error': f"questions file not found at '{qpath}'"}, indent=2))
        return 2

    with open(qpath, 'r', encoding='utf-8') as f:
        questions = json.load(f)

    # find question by id (allow numeric or string match)
    match = None
    for q in questions:
        if q.get('id') == qid or str(q.get('id')) == str(qid):
            match = q
            break

    if not match:
        print(json.dumps({'error': f'question with id {qid} not found'}, indent=2))
        return 3

    correct = match.get('correct_answer')
    user = match.get('user_answer')
    is_correct = (correct == user)
    mark = 1 if is_correct else 0
    feedback = 'Correct.' if is_correct else f"Incorrect. The correct answer is {correct}."

    out = {
        'id': match.get('id'),
        'question': match.get('question'),
        'correct_answer': correct,
        'user_answer': user,
        'mark': mark,
        'max_mark': 1,
        'feedback': feedback
    }

    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Top-level grader wrapper')
    parser.add_argument('--question-id', '-q', type=int, help='Return JSON for a single question id (do not run full grader)')
    parser.add_argument('--serve', action='store_true', help='Start a small HTTP API server (Flask) so endpoints can be used from Postman')
    args, unknown = parser.parse_known_args()

    if args.question_id is not None:
        exit_code = output_question_json(args.question_id)
        sys.exit(exit_code)

    if args.serve:
        if not FLASK_AVAILABLE:
            print('Flask is not installed. Please install requirements.txt and try again.')
            sys.exit(4)

        app = Flask('grader-api')

        @app.route('/question/<int:qid>', methods=['GET'])
        def http_get_question(qid):
            qpath = find_questions_path()
            if not os.path.exists(qpath):
                return jsonify({'error': f"questions file not found at '{qpath}'"}), 404
            with open(qpath, 'r', encoding='utf-8') as f:
                questions = json.load(f)
            match = next((q for q in questions if q.get('id') == qid or str(q.get('id')) == str(qid)), None)
            if not match:
                return jsonify({'error': f'question with id {qid} not found'}), 404
            correct = match.get('correct_answer')
            user = match.get('user_answer')
            is_correct = (correct == user)
            mark = 1 if is_correct else 0
            feedback = 'Correct.' if is_correct else f"Incorrect. The correct answer is {correct}."
            out = {
                'id': match.get('id'),
                'question': match.get('question'),
                'correct_answer': correct,
                'user_answer': user,
                'mark': mark,
                'max_mark': 1,
                'feedback': feedback
            }
            return jsonify(out)

        @app.route('/grade', methods=['GET'])
        def http_grade_all():
            # delegate to src grader main (it will also write grading_result.json)
            try:
                if module_path not in sys.path:
                    sys.path.insert(0, module_path)
                from grader import main as src_main
                # run src_main in a separate thread so Flask can return
                def run_main():
                    try:
                        src_main()
                    except Exception as e:
                        print('Error running src grader:', e)
                thread = Thread(target=run_main)
                thread.start()
                return jsonify({'status': 'grading started'}), 202
            except Exception as e:
                return jsonify({'error': str(e)}), 500

        # Start Flask
        print('Starting grader HTTP API on http://127.0.0.1:5000 — endpoints: GET /question/<id>, GET /grade')
        app.run(host='127.0.0.1', port=5000)

    # No question id provided: delegate to src grader as before
    if module_path not in sys.path:
        sys.path.insert(0, module_path)

    try:
        from grader import main
    except Exception:
        # If direct import fails, try running as script
        grader_script = os.path.join(module_path, 'grader.py')
        if os.path.exists(grader_script):
            with open(grader_script, 'r', encoding='utf-8') as f:
                code = compile(f.read(), grader_script, 'exec')
                exec(code, {'__name__': '__main__'})
        else:
            raise
    else:
        main()
