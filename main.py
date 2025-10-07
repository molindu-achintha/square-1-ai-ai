import os
import json
from flask import Flask, request, jsonify
from google import genai
from google.genai import types

# --- Configuration ---
# Only initialize the client when a real API key is present. This avoids
# creating a partially-initialized Client object which can raise in its
# destructor if initialization fails.
API_KEY = os.environ.get("GEMINI_API_KEY")

if not API_KEY:
    print("GEMINI_API_KEY environment variable is not set. Gemini client will not be initialized.")
    client = None
else:
    try:
        client = genai.Client(api_key=API_KEY)
    except Exception as e:
        # If client initialization fails, set client to None and continue so
        # the rest of the script can handle the missing client gracefully.
        print(f"Error initializing Gemini Client: {e}")
        print("Please ensure the GEMINI_API_KEY environment variable is correct.")
        client = None

# Define the structured output schema (a dictionary representing a JSON schema)
# This forces the model to respond with a JSON object containing
# 'question', 'answer', and 'confidence_score' fields.
QA_SCHEMA = {
    "type": "object",
    "properties": {
        # "question": {
        #     "type": "string",
        #     "description": "The original question posed by the user.",
        # },
        "answer": {
            "type": "string",
            "description": "The clear and concise answer to the question.",
        },
        "confidence_score": {
            "type": "number",
            "description": "A score from 0.0 to 1.0 indicating certainty of the answer.",
        }
    },
    "required": [ "answer", "confidence_score"],
}

# --- Core Function ---
def get_json_answer(question: str) -> dict:
    """
    Sends a question to the Gemini API and requests a JSON-formatted response.

    Args:
        question: The user's question as a string.

    Returns:
        A dictionary (parsed JSON object) containing the answer, or an error dict.
    """
    print(f"-> Sending question to Gemini: '{question}'")

    if client is None:
        return {
            "error": "Gemini client not initialized",
            "details": "GEMINI_API_KEY is not set or the client failed to initialize."
        }

    try:
        # Create the generation configuration
        config = types.GenerateContentConfig(
            # Request output to be in JSON format
            response_mime_type="application/json",
            # Enforce the defined structure
            response_schema=QA_SCHEMA,
            # Lower temperature for more factual/less creative answers
            temperature=0.2,
        )

        # Generate content with the structured configuration
        response = client.models.generate_content(
            model="gemini-2.5-flash",  # A fast model suitable for this task
            contents=question,
            config=config,
        )

        # The response text will be a JSON string conforming to the schema
        # We can use the response.text property and parse it
        json_output_str = response.text
        json_output = json.loads(json_output_str)

        return json_output

    except Exception as e:
        return {
            "error": "API Request Failed",
            "details": str(e)
        }

# --- Main Execution ---
if __name__ == "__main__":
    # If run directly, start the Flask server which exposes /ask
    app = Flask(__name__)

    @app.route('/ask', methods=['POST'])
    def ask_endpoint():
        # Expect a JSON payload: {"question": "..."}
        try:
            payload = request.get_json()
        except Exception:
            return jsonify({"error": "Invalid JSON payload"}), 400

        if not payload or 'question' not in payload:
            return jsonify({"error": "Missing 'question' in JSON payload"}), 400

        question = payload['question']
        result = get_json_answer(question)

        # If result contains an error, return with 500
        if isinstance(result, dict) and result.get('error'):
            return jsonify(result), 500

        return jsonify(result)

    # Start the Flask development server
    app.run(host='127.0.0.1', port=5000, debug=True)