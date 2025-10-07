from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "text-bison-001")

app = FastAPI(title="Gemini QA API")


class AskRequest(BaseModel):
    question: str
    model: str | None = None
    max_output_tokens: int | None = 256


class AskResponse(BaseModel):
    answer: str
    raw: dict


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    """Accepts a JSON body {"question": "..."} and forwards it to the Generative Language (Gemini) REST API.

    The server reads the API key from the GEMINI_API_KEY environment variable. The model can be overridden per-request.
    """
    api_key = API_KEY or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not set in environment")

    model = req.model or DEFAULT_MODEL
    # Build the REST endpoint for Google's Generative Language API (v1beta2)
    url = f"https://generativelanguage.googleapis.com/v1beta2/models/{model}:generateText"
    payload = {
        "prompt": {"text": req.question},
        "maxOutputTokens": req.max_output_tokens or 256,
    }
    params = {"key": api_key}
    headers = {"Content-Type": "application/json"}

    try:
        resp = requests.post(url, params=params, json=payload, headers=headers, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Error calling Gemini API: {e}")

    data = resp.json()

    # Extract text from the most common response shapes
    answer = ""
    candidates = data.get("candidates") or []
    if candidates:
        # Google generative responses commonly use 'output' inside candidates
        answer = candidates[0].get("output") or candidates[0].get("content") or ""

    # fallback shapes
    if not answer:
        answer = data.get("output") or data.get("generatedText") or ""

    return {"answer": answer, "raw": data}


if __name__ == "__main__":
    # Simple local run for development: uvicorn app.main:app --reload
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
