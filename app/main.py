"""
Main FastAPI application.
This is the entry point — it creates the web server and the /ask endpoint.
Uses Google Gemini API (free tier — no credit card needed).
"""

import json
import logging
import os
import sys

import google.generativeai as genai
from fastapi import FastAPI, HTTPException

from app.models import AskRequest, DiagnosisResponse
from app.prompts import SYSTEM_PROMPT

# ---------------------------------------------------------------------------
# Structured JSON logging
# ---------------------------------------------------------------------------

handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(
    logging.Formatter(
        json.dumps(
            {
                "time": "%(asctime)s",
                "level": "%(levelname)s",
                "logger": "%(name)s",
                "message": "%(message)s",
            }
        )
    )
)

logger = logging.getLogger("k8s-chatbot")
logger.setLevel(logging.INFO)
logger.addHandler(handler)

# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="K8s DevOps Chatbot",
    description="Send a Kubernetes error message, get a diagnosis and fix suggestions.",
    version="1.0.0",
)

# Configure Gemini with API key from environment
genai.configure(api_key=os.environ.get("GOOGLE_API_KEY", ""))

# Create the Gemini model instance
model = genai.GenerativeModel(
    model_name="gemini-3.8-flash",
    system_instruction=SYSTEM_PROMPT,
)


@app.get("/health")
def health_check():
    """Simple health check for container orchestration."""
    return {"status": "ok"}


@app.post("/ask", response_model=DiagnosisResponse)
def ask(request: AskRequest):
    """
    Main endpoint.
    1. Takes a K8s error message + namespace
    2. Sends it to Gemini with the runbook system prompt
    3. Parses the AI response into structured JSON
    4. Returns it to the caller
    """
    logger.info(
        "Received request — namespace=%s, error_length=%d",
        request.namespace,
        len(request.error_message),
    )

    user_message = (
        f"Namespace: {request.namespace}\n\n"
        f"Error message:\n{request.error_message}"
    )

    try:
        # Call Gemini API
        response = model.generate_content(user_message)

        # The AI response text
        raw_text = response.text
        logger.info("Received AI response — length=%d", len(raw_text))

        # Gemini sometimes wraps JSON in markdown code fences — strip them
        cleaned = raw_text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            cleaned = "\n".join(lines)

        # Parse the JSON that Gemini returned
        result = json.loads(cleaned)

        # Validate severity value
        if result.get("severity") not in ("critical", "warning", "info"):
            result["severity"] = "info"

        return DiagnosisResponse(**result)

    except json.JSONDecodeError:
        logger.error("AI returned invalid JSON: %s", raw_text[:200])
        raise HTTPException(
            status_code=502,
            detail="AI returned a response that could not be parsed as JSON.",
        )
    except Exception as exc:
        logger.error("Unexpected error: %s", exc)
        raise HTTPException(status_code=500, detail=f"Error: {exc}")
