import time
import uuid
import os

from anthropic import Anthropic
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from chatbot import run_agent
from cost_tracker import CostTracker
from models import ChatRequest, ChatResponse, HealthResponse, SessionSummary

load_dotenv()

app = FastAPI(title="Banking AI Assistant API", version="1.0")

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
sessions: dict[str, list] = {}
cost_tracker = CostTracker()


@app.middleware("http")
async def log_request(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    print(f"{request.method} {request.url.path} → {response.status_code} ({duration:.3f}s)")
    return response


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        version="1.0",
        active_sessions=len(sessions)
    )


@app.post("/chat", response_model=ChatResponse)
@limiter.limit("5/minute")
async def chat(request: Request, body: ChatRequest):
    session_id = body.session_id or str(uuid.uuid4())

    if session_id not in sessions:
        sessions[session_id] = []

    history = sessions[session_id]
    history.append({"role": "user", "content": body.message})

    try:
        reply, input_tokens, output_tokens = run_agent(client, history)
        history.append({"role": "assistant", "content": reply})
        sessions[session_id] = history

        request_cost = cost_tracker.add(session_id, input_tokens, output_tokens)
        session_data = cost_tracker.get_session(session_id)

        return ChatResponse(
            session_id=session_id,
            reply=reply,
            message_count=len(history),
            tokens_used=input_tokens + output_tokens,
            cost_usd=round(request_cost, 6)
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/session/{session_id}", response_model=SessionSummary)
async def session_summary(session_id: str):
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    data = cost_tracker.get_session(session_id)
    return SessionSummary(
        session_id=session_id,
        message_count=len(sessions[session_id]),
        total_tokens=data.total_tokens,
        total_cost_usd=round(data.total_cost, 6)
    )


@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    del sessions[session_id]
    return {"message": f"Session {session_id} deleted"}


@app.get("/sessions")
async def list_sessions():
    return {
        "active_sessions": len(sessions),
        "session_ids": list(sessions.keys())
    }
