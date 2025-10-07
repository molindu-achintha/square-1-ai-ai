from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp")

app = FastAPI(title="automatic grading")


class AskRequest(BaseModel):
    question: str
    model: str | None = None
    max_output_tokens: int | None = 256


class AskResponse(BaseModel):
    answer: str
    raw: dict


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    """Accepts a JSON body {"question": "..."} and forwards it to the Gemini API.

    The server reads the API key from the GEMINI_API_KEY environment variable. 
    The model can be overridden per-request.
    """
    api_key = API_KEY or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not set in environment")

    model = req.model or DEFAULT_MODEL
    
    # Ensure model name doesn't have 'models/' prefix already
    if not model.startswith("models/"):
        model = f"models/{model}"
    
    # Updated to use current Gemini API v1beta
    url = f"https://generativelanguage.googleapis.com/v1beta/{model}:generateContent"
    
    # Updated payload structure for current API
    payload = {
        "contents": [{
            "parts": [{
                "text": req.question
            }]
        }],
        "generationConfig": {
            "maxOutputTokens": req.max_output_tokens or 256,
        }
    }
    
    params = {"key": api_key}
    headers = {"Content-Type": "application/json"}

    try:
        resp = requests.post(url, params=params, json=payload, headers=headers, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Error calling Gemini API: {e}")

    data = resp.json()

    # Extract text from the current Gemini API response structure
    answer = ""
    try:
        candidates = data.get("candidates", [])
        if candidates and len(candidates) > 0:
            content = candidates[0].get("content", {})
            parts = content.get("parts", [])
            if parts and len(parts) > 0:
                answer = parts[0].get("text", "")
    except (KeyError, IndexError, TypeError):
        answer = ""

    # Fallback for empty answer
    if not answer:
        answer = "No response generated"

    return {"answer": answer, "raw": data}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)