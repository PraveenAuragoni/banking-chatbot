import json
from anthropic import Anthropic

SYSTEM_PROMPT = """You are a professional banking assistant for Singapore National Bank.
Only answer banking and finance related questions.
Be concise, professional, and accurate.
If a question is unrelated to banking or finance, politely decline."""

TOOLS = [
    {
        "name": "get_account_balance",
        "description": "Get the current balance of a customer's bank account.",
        "input_schema": {
            "type": "object",
            "properties": {
                "account_number": {
                    "type": "string",
                    "description": "The customer's account number e.g. ACC001"
                },
                "account_type": {
                    "type": "string",
                    "enum": ["savings", "current", "fd"],
                    "description": "Type of account"
                }
            },
            "required": ["account_number", "account_type"]
        }
    },
    {
        "name": "get_fd_rates",
        "description": "Get current Fixed Deposit interest rates for different tenures.",
        "input_schema": {
            "type": "object",
            "properties": {
                "tenure_months": {
                    "type": "integer",
                    "description": "FD tenure in months e.g. 3, 6, 12, 24, 36"
                }
            },
            "required": ["tenure_months"]
        }
    },
    {
        "name": "check_loan_eligibility",
        "description": "Check if a customer is eligible for a loan.",
        "input_schema": {
            "type": "object",
            "properties": {
                "monthly_salary": {
                    "type": "number",
                    "description": "Customer monthly salary in SGD"
                },
                "credit_score": {
                    "type": "integer",
                    "description": "Customer credit score between 300 and 900"
                },
                "loan_amount": {
                    "type": "number",
                    "description": "Requested loan amount in SGD"
                }
            },
            "required": ["monthly_salary", "credit_score", "loan_amount"]
        }
    },
    {
        "name": "get_branch_info",
        "description": "Get branch list based on city.",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "City name to find branches"
                }
            },
            "required": ["city"]
        }
    }
]


# ── Mock data functions ────────────────────────────────────────────────────────

def get_account_balance(account_number: str, account_type: str) -> dict:
    mock_data = {
        "ACC001": {"savings": 85000, "current": 120000},
        "ACC002": {"savings": 45000, "fd": 500000},
        "ACC003": {"savings": 12000, "current": 30000},
    }
    balance = mock_data.get(account_number, {}).get(account_type, 0)
    return {
        "account_number": account_number,
        "account_type": account_type,
        "balance": balance,
        "currency": "SGD",
        "last_updated": "2026-05-30"
    }


def get_fd_rates(tenure_months: int) -> dict:
    rates = {3: 5.5, 6: 6.0, 12: 6.75, 24: 7.0, 36: 7.25}
    rate = rates.get(tenure_months, 6.5)
    return {
        "tenure_months": tenure_months,
        "interest_rate": rate,
        "compounding": "quarterly",
        "bank": "Singapore National Bank"
    }


def check_loan_eligibility(monthly_salary: float, credit_score: int, loan_amount: float) -> dict:
    max_loan = monthly_salary * 60
    eligible = credit_score >= 650 and loan_amount <= max_loan
    return {
        "eligible": eligible,
        "max_loan_amount": max_loan,
        "credit_score_status": (
            "Good" if credit_score >= 700
            else "Fair" if credit_score >= 650
            else "Poor"
        ),
        "reason": "Approved" if eligible else f"Max eligible: SGD {max_loan:,.0f}"
    }


def get_branch_info(city: str) -> dict:
    branches = {
        "singapore": [
            {"name": "Orchard Branch", "address": "123 Orchard Rd", "hours": "9am-6pm"},
            {"name": "Marina Bay Branch", "address": "1 Marina Blvd", "hours": "9am-8pm"},
            {"name": "Jurong Branch", "address": "45 Jurong East St", "hours": "9am-5pm"},
        ],
        "jakarta": [
            {"name": "Jakarta Central", "address": "Jl. Sudirman 1", "hours": "9am-5pm"},
        ]
    }
    found = branches.get(city.lower(), [])
    return {
        "city": city,
        "branches": found,
        "count": len(found)
    }


def call_function(tool_name: str, tool_input: dict) -> dict:
    handlers = {
        "get_account_balance": get_account_balance,
        "get_fd_rates": get_fd_rates,
        "check_loan_eligibility": check_loan_eligibility,
        "get_branch_info": get_branch_info,
    }
    handler = handlers.get(tool_name)
    if handler:
        return handler(**tool_input)
    return {"error": f"Unknown tool: {tool_name}"}


# ── Agent loop ─────────────────────────────────────────────────────────────────

def run_agent(client: Anthropic, history: list[dict]) -> tuple[str, int, int]:
    """
    Run the agentic loop with tool support.
    Returns (reply_text, input_tokens, output_tokens).
    """
    messages = list(history)
    total_input = 0
    total_output = 0

    while True:
        response = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=1024,
            temperature=0,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages
        )

        total_input += response.usage.input_tokens
        total_output += response.usage.output_tokens

        if response.stop_reason == "end_turn":
            for block in response.content:
                if hasattr(block, "text"):
                    return block.text, total_input, total_output

        elif response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    print(f"Tool: {block.name} | Input: {block.input}")
                    result = call_function(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result)
                    })

            messages.append({"role": "user", "content": tool_results})

        else:
            # Fallback — grab whatever text exists
            for block in response.content:
                if hasattr(block, "text"):
                    return block.text, total_input, total_output
            return "I'm unable to process that request.", total_input, total_output
