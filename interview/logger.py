import json
from pathlib import Path
from typing import Any, Dict

from .state import InterviewState


class InterviewLogger:
    def __init__(self, path: str = "interview_log.json"):
        self.path = Path(path)

    def dump(self, state: InterviewState, final_feedback: str | None = None) -> None:
        payload: Dict[str, Any] = {
            "participant_name": state.candidate_name,
            "turns": [
                {
                    "turn_id": t.turn_id,
                    "agent_visible_message": t.agent_visible_message,
                    "user_message": t.user_message,
                    "internal_thoughts": t.internal_thoughts,
                }
                for t in state.turns
            ],
            "final_feedback": final_feedback or "",
        }
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
