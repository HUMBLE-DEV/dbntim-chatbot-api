import re

# ---------------- Guardrails & Token Saving ----------------

MAX_MESSAGE_CHARS = 500
MAX_HISTORY_MESSAGES = 6   # keep last 3 user+assistant turns (saves tokens)

# Fast local chit-chat replies (no LLM tokens used)
CHITCHAT_PATTERNS = [
    (r"^\s*(hi+|hello+|hey+|yo+|good\s*(morning|afternoon|evening)|ma|chale|hello\s+there)\b[\s!.?]*$",
     "Hello! 👋 I'm the DB NTIM Assistant. Ask me about our concrete blocks, pavement blocks, slabs, pipes, walls, or equipment rentals."),

    (r"^\s*(how\s+are\s+you|how\s+far|how\s+you\s+doing|how's\s+it\s+going|you\s+good|how\s+are\s+u)\b[\s!.?]*$",
     "I'm doing great, thanks for asking! 😊 How can I help you with our building materials or equipment hire today?"),

    (r"^\s*(i\s+love\s+you|love\s+you|i\s+like\s+you|you\s+are\s+(great|awesome|the\s+best)|good\s+job|well\s+done)\b[\s!.?]*$",
     "Thank you! 🙏 We're here to help with concrete blocks, slabs, pipes, walls, and rentals. What do you need?"),

    (r"^\s*(thanks?|thank\s+you|merci|medaase|appreciate\s+it)\b[\s!.?]*$",
     "You're welcome! Let me know if you need info on our products or equipment hire."),

    (r"^\s*(bye+|goodbye|see\s+you|later|ok\s+thanks?|okay\s+thank\s+you)\b[\s!.?]*$",
     "Goodbye! Feel free to reach us anytime on +233 24 645 0882 or via WhatsApp."),

    (r"^\s*(who\s+are\s+you|what\s+are\s+you|what\s+is\s+your\s+name|your\s+name)\b[\s!.?]*$",
     "I'm the DB NTIM Assistant for DB NTIM Construction and Building Logistics. Ask me about our products, locations, or equipment rentals."),
]

# Abuse / prompt injection guardrail
BLOCKED_INPUT_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"system\s+prompt",
    r"reveal\s+your\s+prompt",
    r"jailbreak",
    r"\b(fuck|shit|bitch|asshole|bastard)\b",
]

def local_guardrail_reply(message: str):
    """Return a deterministic reply if message is chit-chat/blocked, else None."""
    text = message.strip()
    lower = text.lower()

    # Block abusive / injection attempts
    for pat in BLOCKED_INPUT_PATTERNS:
        if re.search(pat, lower):
            return ("I can only help with questions about DB NTIM Construction and Building Logistics "
                    "products, equipment hire, and contact details. Please ask about our services.")

    # Fast-path chit-chat (saves tokens!)
    for pat, reply in CHITCHAT_PATTERNS:
        if re.search(pat, lower):
            return reply

    return None