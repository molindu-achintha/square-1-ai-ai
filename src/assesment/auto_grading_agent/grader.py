import json
import os
from dotenv import load_dotenv
from typing import List, Dict, Any

# Attempt to import llangraph components if available; provide graceful fallback
try:
    from llangraph import LLangGraph, TextNode
    LLANG_AVAILABLE = True
except Exception:
    LLANG_AVAILABLE = False

load_dotenv()

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')


def load_questions(path: str) -> List[Dict[str, Any]]:
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def grade_questions(questions: List[Dict[str, Any]]) -> Dict[str, Any]:
    total = len(questions)
    correct = 0
    per_question = []

    for q in questions:
        correct_answer = q.get('correct_answer')
        user_answer = q.get('user_answer')
        is_correct = (correct_answer == user_answer)
        if is_correct:
            correct += 1
        per_question.append({
            'id': q.get('id'),
            'question': q.get('question'),
            'correct_answer': correct_answer,
            'user_answer': user_answer,
            'is_correct': is_correct
        })

    score = correct
    percentage = (correct / total * 100) if total else 0

    result = {
        'total_questions': total,
        'correct_answers': correct,
        'score': score,
        'percentage': round(percentage, 2),
        'details': per_question,
    }

    return result


def generate_feedback_with_llm(result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Use LLangGraph + Gemini (if available) to generate feedback text for the student.
    If LLangGraph/Gemini isn't available, return a simple deterministic feedback.
    """
    if not LLANG_AVAILABLE or not GEMINI_API_KEY:
        # Fallback simple feedback
        details = result['details']
        feedback = []
        for d in details:
            feedback_text = 'Correct.' if d['is_correct'] else f"Incorrect. The correct answer is {d['correct_answer']}."
            feedback.append({'id': d['id'], 'feedback': feedback_text})
        summary = f"You scored {result['correct_answers']} out of {result['total_questions']} ({result['percentage']}%)."
        return {'summary': summary, 'per_question_feedback': feedback}

    # If available, construct a minimal LLangGraph flow to ask Gemini for feedback
    try:
        graph = LLangGraph(api_key=GEMINI_API_KEY)
        prompt_parts = [f"Question {d['id']}: {d['question']}\nYour answer: {d['user_answer']}\nCorrect answer: {d['correct_answer']}\nIs correct: {d['is_correct']}\n" for d in result['details']]
        prompt = 'Give concise feedback for each question. For incorrect answers, explain briefly why it is incorrect and provide the correct option.' + '\n\n' + '\n'.join(prompt_parts)

        text_node = TextNode(prompt)
        resp = graph.run(text_node)
        # Assume resp contains text attribute with feedback
        feedback_text = getattr(resp, 'text', str(resp))
        return {'summary': f"You scored {result['correct_answers']} out of {result['total_questions']} ({result['percentage']}%).",
                'llm_feedback': feedback_text}
    except Exception as e:
        # If LLangGraph or Gemini call fails, fallback
        details = result['details']
        feedback = []
        for d in details:
            feedback_text = 'Correct.' if d['is_correct'] else f"Incorrect. The correct answer is {d['correct_answer']}."
            feedback.append({'id': d['id'], 'feedback': feedback_text})
        summary = f"You scored {result['correct_answers']} out of {result['total_questions']} ({result['percentage']}%)."
        return {'summary': summary, 'per_question_feedback': feedback, 'error': str(e)}


def main():
    base = os.path.dirname(__file__)
    questions_path = os.path.join(base, 'sample_questions.json')
    out_path = os.path.join(base, 'grading_result.json')

    questions = load_questions(questions_path)
    result = grade_questions(questions)
    feedback = generate_feedback_with_llm(result)

    output = {'result': result, 'feedback': feedback}

    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"Grading complete. Results written to: {out_path}")


if __name__ == '__main__':
    main()
