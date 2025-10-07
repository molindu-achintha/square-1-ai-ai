# Gemini QA API (FastAPI)

Small FastAPI backend that forwards a question to Google's Generative Language (Gemini) REST API and returns the answer.

Files added:
- `app/main.py` - FastAPI application with POST /ask endpoint.
- `requirements.txt` - Python dependencies.
- `.env.example` - example environment file including the API key you provided.
- `tests/test_ask.py` - simple pytest that mocks the Gemini API.

Quick start (Windows PowerShell):

1. Create and activate a virtual environment:

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Copy the example .env and set your API key (the file already contains the key you gave; for security, keep real keys secret):

```powershell
copy .env.example .env
```

4. Run the server:

```powershell
uvicorn app.main:app --reload
```

5. Call the API from Postman (or curl):

- POST http://127.0.0.1:8000/ask
- Body (JSON): { "question": "What is 2+2?" }

The server will forward the prompt to the Gemini REST endpoint. You can override the model and max_output_tokens by including them in the JSON body.

Security note: You provided your API key in the request; keep it private. For production, prefer storing secrets in a secure vault or environment-specific secret store.
# square-1-ai-ai

AI experiments

---

## 📂 Folder Structure

- `docs/` — research papers and supporting documents  
- `src/` — proof of concept (POC) code and experiments  

---

## 🔍 Related Projects

| Repo | What it is |
|---|---|
| [Yale-LILY / QMSum](https://github.com/Yale-LILY/QMSum) | A dataset for summarizing meetings by questions; useful for research in meeting summarization. |
| [maszhongming / Effective_Extractive_Summarization](https://github.com/maszhongming/Effective_Extractive_Summarization) | Code exploring what extractive summarization methods work best for neural models. |
| [ddemszky / classroom-transcript-analysis](https://github.com/ddemszky/classroom-transcript-analysis) | Analysis of classroom transcripts with labels about teacher and student talk. |
| [SumnerLab / TalkMoves](https://github.com/SumnerLab/TalkMoves) | Dataset of math class transcripts annotated for teacher/student talk moves. |
| [jsalsman / EduChat](https://github.com/jsalsman/EduChat) | An educational chatbot that guides learners using large language models. |
| [chat-edu / v2](https://github.com/chat-edu/v2) | A learning platform with AI support for student progress and interaction. |
| [AngusGLChen / LearningQ](https://github.com/AngusGLChen/LearningQ) | A dataset for generating educational questions. |
| [google-research-datasets / MISeD](https://github.com/google-research-datasets/MISeD) | Dataset of meeting transcripts designed for information-seeking dialogue. |
| [NYCU-NLP-Lab / E-QGen](https://github.com/NYCU-NLP-Lab/E-QGen) | A system for generating questions from lecture abstracts. |
| [patil-suraj / question_generation](https://github.com/patil-suraj/question_generation) | Models for automatic question generation from text using transformers. |

---
