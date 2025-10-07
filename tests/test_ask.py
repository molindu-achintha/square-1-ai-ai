import json
from fastapi.testclient import TestClient
import os

from app.main import app

client = TestClient(app)


def test_ask_ok(monkeypatch):
    sample_resp = {
        "candidates": [{"output": "This is the answer."}],
    }


    class DummyResp:
        def __init__(self, json_data, status_code=200):
            self._json = json_data
            self.status_code = status_code

        def raise_for_status(self):
            if self.status_code >= 400:
                raise Exception("http error")

        def json(self):
            return self._json


    def fake_post(url, params=None, json=None, headers=None, timeout=None):
        return DummyResp(sample_resp, 200)


    monkeypatch.setattr("requests.post", fake_post)

    # Ensure API key is set for the app
    os.environ["GEMINI_API_KEY"] = "test-key"

    resp = client.post("/ask", json={"question": "What is 2+2?"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["answer"] == "This is the answer."
