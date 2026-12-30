"""
Tests for the /ask endpoint.

We use 'patch' to fake the AI response so tests run without
an API key and without spending money.
"""

import json
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _fake_ai_response():
    """Create a fake Gemini API response object."""
    fake_text = json.dumps(
        {
            "diagnosis": "Pod is in CrashLoopBackOff because the container's entrypoint is failing.",
            "severity": "critical",
            "suggested_commands": [
                "kubectl logs my-pod -n default",
                "kubectl describe pod my-pod -n default",
            ],
            "runbook_steps": [
                "Step 1: Check pod logs for the crash reason",
                "Step 2: Verify environment variables are set correctly",
                "Step 3: Check if the container image exists and is pullable",
            ],
        }
    )
    # Build a mock that looks like Gemini's response
    response = MagicMock()
    response.text = fake_text
    return response


def test_health():
    """Health endpoint should always return ok."""
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@patch("app.main.model.generate_content", return_value=_fake_ai_response())
def test_ask_success(mock_generate):
    """A valid request should return a structured diagnosis."""
    resp = client.post(
        "/ask",
        json={
            "error_message": "CrashLoopBackOff: back-off 5m0s restarting failed container",
            "namespace": "default",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "diagnosis" in data
    assert "severity" in data
    assert data["severity"] in ("critical", "warning", "info")
    assert isinstance(data["suggested_commands"], list)
    assert isinstance(data["runbook_steps"], list)


def test_ask_empty_error():
    """An empty error_message should be rejected (422 validation error)."""
    resp = client.post("/ask", json={"error_message": ""})
    assert resp.status_code == 422