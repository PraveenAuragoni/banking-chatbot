from dataclasses import dataclass, field

# Claude claude-opus-4-5 pricing per million tokens (USD)
INPUT_COST_PER_MILLION = 15.0
OUTPUT_COST_PER_MILLION = 75.0


@dataclass
class SessionCost:
    input_tokens: int = 0
    output_tokens: int = 0
    request_count: int = 0
    total_cost: float = 0.0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class CostTracker:
    def __init__(self):
        self._sessions: dict[str, SessionCost] = {}

    def add(self, session_id: str, input_tokens: int, output_tokens: int) -> float:
        """Record token usage. Returns cost for this request."""
        if session_id not in self._sessions:
            self._sessions[session_id] = SessionCost()

        cost = (
                (input_tokens / 1_000_000) * INPUT_COST_PER_MILLION +
                (output_tokens / 1_000_000) * OUTPUT_COST_PER_MILLION
        )

        s = self._sessions[session_id]
        s.input_tokens += input_tokens
        s.output_tokens += output_tokens
        s.request_count += 1
        s.total_cost += cost
        return cost

    def get_session(self, session_id: str) -> SessionCost:
        return self._sessions.get(session_id, SessionCost())

    def get_all(self) -> dict[str, SessionCost]:
        return dict(self._sessions)

    def summary(self):
        total_input = sum(s.input_tokens for s in self._sessions.values())
        total_output = sum(s.output_tokens for s in self._sessions.values())
        total_cost = sum(s.total_cost for s in self._sessions.values())
        total_reqs = sum(s.request_count for s in self._sessions.values())

        print("\n" + "=" * 45)
        print("  SESSION COST SUMMARY")
        print("=" * 45)
        print(f"  Active Sessions  : {len(self._sessions)}")
        print(f"  Total Requests   : {total_reqs}")
        print(f"  Input  Tokens    : {total_input:,}")
        print(f"  Output Tokens    : {total_output:,}")
        print(f"  Total Cost (USD) : ${total_cost:.6f}")
        print("=" * 45)
