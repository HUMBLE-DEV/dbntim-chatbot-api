import os
import pytest
from fastapi.testclient import TestClient

# Set dummy keys BEFORE importing main so genai/groq init doesn't crash in CI
os.environ.setdefault("GEMINI_API_KEY", "test-dummy-key")
os.environ.setdefault("GROQ_API_KEY", "test-dummy-key")
os.environ.setdefault("ALLOWED_ORIGINS", "*")

import files.main as main_module  # change to `import main as main_module` if main.py is in root


@pytest.fixture(scope="session")
def client():
    """Shared FastAPI TestClient for the whole test session."""
    with TestClient(main_module.app) as c:
        yield c


@pytest.fixture
def mock_gemini_ok(monkeypatch):
    """Gemini succeeds and returns a fixed reply."""
    monkeypatch.setattr(
        main_module,
        "call_gemini",
        lambda req: "We supply concrete blocks and slabs.",
    )


@pytest.fixture
def mock_groq_ok(monkeypatch):
    """Groq succeeds and returns a fixed reply."""
    monkeypatch.setattr(
        main_module,
        "call_groq",
        lambda req: "Groq fallback: we also hire mixers.",
    )


@pytest.fixture
def mock_llms_down(monkeypatch):
    """Both LLMs fail (used to test 502 handling)."""
    def boom(req):
        raise RuntimeError("LLM unavailable")

    monkeypatch.setattr(main_module, "call_gemini", boom)
    monkeypatch.setattr(main_module, "call_groq", boom)