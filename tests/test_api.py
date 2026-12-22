def test_health_check(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

def test_empty_message_rejected(client):
    res = client.post("/chat", json={"message": "   ", "history": []})
    assert res.status_code == 400



def test_chat_uses_gemini_when_available(client, mock_gemini_ok):
    res = client.post(
        "/chat",
        json={"message": "Do you sell concrete blocks?", "history": []},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["provider"] == "gemini"
    assert "concrete blocks" in data["reply"]


def test_chat_falls_back_to_groq(client, monkeypatch, mock_groq_ok):
    def gemini_fails(req):
        raise RuntimeError("Gemini quota exceeded")

    import files.main as main_module
    monkeypatch.setattr(main_module, "call_gemini", gemini_fails)

    res = client.post(
        "/chat",
        json={"message": "Do you hire mixers?", "history": []},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["provider"] == "groq"
    assert "mixers" in data["reply"]


def test_chat_returns_502_when_all_llms_fail(client, mock_llms_down):
    res = client.post(
        "/chat",
        json={"message": "Do you sell pavement blocks?", "history": []},
    )
    assert res.status_code == 502
    assert "Both LLMs failed" in res.json()["detail"]


def test_guardrail_greeting_uses_no_llm_tokens(client):
    # Assumes your guardrail returns provider="guardrail" for "hi"
    res = client.post("/chat", json={"message": "hi", "history": []})
    assert res.status_code == 200
    data = res.json()
    assert data["provider"] == "guardrail"