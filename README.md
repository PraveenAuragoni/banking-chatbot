# Banking AI Assistant API

A production-ready FastAPI banking chatbot powered by Claude claude-opus-4-5 with tool use, session management, rate limiting, and cost tracking.

---

## Project Structure

```
banking-chatbot/
├── main.py           # FastAPI app — all endpoints
├── chatbot.py        # LLM logic — system prompt, history, tools, agent loop
├── cost_tracker.py   # Token and cost tracking per session
├── models.py         # Pydantic request/response models
├── .env              # API keys — NEVER commit this
├── .env.example      # Template for .env
├── requirements.txt
└── README.md
```

---

## Setup

```bash
# 1. Clone and enter the project
cd banking-chatbot

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

# 5. Start the server
uvicorn main:app --reload
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Server health + active sessions |
| POST | `/chat` | Send a message |
| GET | `/session/{id}` | Get session cost summary |
| DELETE | `/session/{id}` | Delete a session |
| GET | `/sessions` | List all active sessions |

---

## Example Requests (Postman)

### Start a new chat
```json
POST http://localhost:8000/chat
{
    "message": "What is the FD rate for 12 months?"
}
```

### Continue a session
```json
POST http://localhost:8000/chat
{
    "message": "What about 24 months?",
    "session_id": "your-session-id-here"
}
```

### Check account balance
```json
POST http://localhost:8000/chat
{
    "message": "What is the balance for account ACC001 savings?",
    "session_id": "your-session-id-here"
}
```

### Check session cost
```
GET http://localhost:8000/session/your-session-id-here
```

---

## Available Tools

| Tool | Description |
|------|-------------|
| `get_account_balance` | Fetch balance by account number and type |
| `get_fd_rates` | Get Fixed Deposit rates by tenure |
| `check_loan_eligibility` | Check loan eligibility by salary, credit score, amount |
| `get_branch_info` | Find branches by city |

---

## Rate Limiting

- 5 requests per minute per IP on `/chat`
- Returns `429 Too Many Requests` when exceeded

---

## Security Features

- Prompt injection detection
- Message length validation (max 2000 chars)
- Empty message rejection
- CORS restricted to localhost:3000
