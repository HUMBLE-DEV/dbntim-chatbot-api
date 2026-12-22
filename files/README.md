# DB NTIM Chatbot API

A minimal FastAPI backend that powers an FAQ-style chatbot for the DB NTIM
Construction and Building Logistics website.

## How it works

1. `business_info.json` holds all the business facts (services, contact info,
   FAQs, etc). Edit this file to update what the bot knows — no code changes
   needed.
2. `app/main.py` exposes one endpoint, `POST /chat`, which:
   - Builds a system prompt from `business_info.json`
   - Sends the visitor's question (+ conversation history) to Gemini 2.5 Flash
   - Returns the reply as JSON

## Local setup

```bash
pip install -r requirements.txt
export GEMINI_API_KEY="your-key-here"
uvicorn app.main:app --reload
```

Test it:
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Do you do renovations?"}'
```

## Before going live

- [ ] Fill in all `REPLACE_WITH_...` fields in `business_info.json`
- [ ] Get a Gemini API key from https://aistudio.google.com/apikey (free tier available)
- [ ] Set `GEMINI_API_KEY` as an environment variable on your deploy platform
- [ ] Set `ALLOWED_ORIGINS` to your real domain, e.g.
      `ALLOWED_ORIGINS=https://dbntim.com,https://www.dbntim.com`
      (leaving it as `*` means any website could call your API and burn your quota)

## Deploying (Render, same as your other projects)

1. Push this folder to a GitHub repo
2. New Web Service on Render → connect the repo
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add env vars: `GEMINI_API_KEY`, `ALLOWED_ORIGINS`

## API

**POST /chat**

Request:
```json
{
  "message": "What areas do you serve?",
  "history": [
    {"role": "user", "content": "Hi"},
    {"role": "assistant", "content": "Hello! How can I help?"}
  ]
}
```

Response:
```json
{ "reply": "We currently serve..." }
```

`history` is optional — pass the last few turns if you want the bot to keep
context across a conversation. Keep it short (last 4-6 messages) to control
token usage.
