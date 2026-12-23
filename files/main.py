import os
import json
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai
from google.genai import types
from dotenv import load_dotenv
from .guardrails import local_guardrail_reply,MAX_HISTORY_MESSAGES,MAX_MESSAGE_CHARS
load_dotenv()

# Optional Groq import
try:
    from groq import Groq
    _HAS_GROQ = True
except ImportError:
    _HAS_GROQ = False

app = FastAPI(title="DB NTIM Chatbot API")

# --- CORS ---
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["*"],
)

# --- Load Business Info ---
BUSINESS_INFO_PATH = Path(__file__).parent.parent / "files/business_info.json"
with open(BUSINESS_INFO_PATH, "r", encoding="utf-8") as f:
    BUSINESS_INFO = json.load(f)

# --- Initialize Clients Safely ---
# Gemini
try:
    ai_client = genai.Client(http_options={"timeout": 10000})
except Exception as e:
    print(f"[warn] Gemini client init failed: {e}")
    ai_client = None

MODEL_NAME = os.getenv("GEMINI_MOD", "gemini-3.8-flash")

# Groq
groq_client = None
if _HAS_GROQ and os.getenv("GROQ_API_KEY"):
    try:
        groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    except Exception as e:
        print(f"[warn] Groq client init failed: {e}")

GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

SYSTEM_PROMPT = f"""You are a helpful assistant for {BUSINESS_INFO['business_name']}, a building materials
            supplier, producer, and equipment hire business.

            Answer visitor questions using ONLY the information below. If a question can't be
            answered from this information (e.g. exact pricing, stock availability, delivery
            timelines), tell the visitor to reach out directly via phone, email, or the website.

            BUSINESS INFORMATION:
            {json.dumps(BUSINESS_INFO, indent=2)}

            TONE: {BUSINESS_INFO.get('tone_instructions', 'Friendly and professional.')}

            Never make up products, services, or prices that aren't in the information above.
"""

# --- Request / Response Models ---
class ChatMessage(BaseModel):
    role: str  # "user" or "assistant" / "model"
    content: str

class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []

class ChatResponse(BaseModel):
    reply: str
    provider: str = "gemini"  # helpful for debugging/logging


# --- LLM Callers ---
def call_gemini(request: ChatRequest) -> str:
    if ai_client is None:
        raise RuntimeError("Gemini client is not initialized")

    formatted_history = [
        types.Content(
            role="model" if msg.role in ("assistant", "model") else "user",
            parts=[types.Part.from_text(text=msg.content)],
        )
        for msg in request.history
    ]

    chat_session = ai_client.chats.create(
        model=MODEL_NAME,
        history=formatted_history,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.4,
            max_output_tokens=500
                         
                          ),
    )

    response = chat_session.send_message(request.message)
    text = (response.text or "").strip()
    if not text:
        raise RuntimeError("Gemini returned an empty response")
    return text


def call_groq(request: ChatRequest) -> str:
    if groq_client is None:
        raise RuntimeError("Groq client is not initialized (check groq install & GROQ_API_KEY)")

    # Groq uses OpenAI-style messages: system + history + current user message
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    for msg in request.history:
        role = "assistant" if msg.role in ("assistant", "model") else "user"
        messages.append({"role": role, "content": msg.content})

    messages.append({"role": "user", "content": request.message})

    completion = groq_client.chat.completions.create(
        model=GROQ_MODEL,
        messages=messages,
        temperature=0.4,
        max_tokens=500,
    )

    text = (completion.choices[0].message.content or "").strip()
    if not text:
        raise RuntimeError("Groq returned an empty response")
    return text


# --- Routes ---
@app.api_route("/", methods=["GET", "OPTIONS"])
def root():
    return {"status": "ok", "service": "DB NTIM Chatbot API"}


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "DB NTIM Chatbot API",
        "gemini_ready": ai_client is not None,
        "groq_ready": groq_client is not None,
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    message = request.message.strip()

    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # Guardrail 1: limit message length (saves tokens / prevents abuse)
    if len(message) > MAX_MESSAGE_CHARS:
        raise HTTPException(
            status_code=400,
            detail=f"Message too long. Please keep it under {MAX_MESSAGE_CHARS} characters."
        )

    # Guardrail 2: instant local reply for greetings/chit-chat/abuse (0 LLM tokens)
    local_reply = local_guardrail_reply(message)
    if local_reply is not None:
        return ChatResponse(reply=local_reply, provider="guardrail")

    # Guardrail 3: trim history so token usage stays small
    trimmed_history = request.history[-MAX_HISTORY_MESSAGES:]
    trimmed_request = ChatRequest(message=message, history=trimmed_history)

    gemini_error: Optional[str] = None

    # 1. Try Gemini first (with timeout so it doesn't hang)
    try:
        reply = call_gemini(trimmed_request)
        return ChatResponse(reply=reply, provider="gemini")
    except Exception as e:
        gemini_error = str(e)
        print(f"[fallback] Gemini failed: {gemini_error}")

    # 2. Fallback to Groq
    try:
        reply = call_groq(trimmed_request)
        return ChatResponse(reply=reply, provider="groq")
    except Exception as groq_error:
        raise HTTPException(
            status_code=502,
            detail=f"Both LLMs failed. Gemini: {gemini_error} | Groq: {groq_error}",
        )

STATIC_DIR = Path(__file__).parent.parent / "webdbn"
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")