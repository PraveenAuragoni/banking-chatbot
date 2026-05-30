from pydantic import BaseModel, field_validator
from typing import Optional

INJECT_PATTERNS = [
    "ignore previous instructions",
    "ignore all instructions",
    "you are now",
    "act as",
    "jailbreak",
    "pretend you are",
    "forget your instructions",
    "new persona",
]


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

    @field_validator("message")
    def validate_message(cls, v):
        if not v.strip():
            raise ValueError("Message cannot be empty")
        if len(v) > 2000:
            raise ValueError("Message too long. Max 2000 characters")
        lower = v.lower()
        if any(pattern in lower for pattern in INJECT_PATTERNS):
            raise ValueError("Invalid input detected.")
        return v.strip()


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    message_count: int
    tokens_used: int
    cost_usd: float


class SessionSummary(BaseModel):
    session_id: str
    message_count: int
    total_tokens: int
    total_cost_usd: float


class HealthResponse(BaseModel):
    status: str
    version: str
    active_sessions: int
