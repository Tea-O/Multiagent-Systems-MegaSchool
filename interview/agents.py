import json
import re
from dataclasses import dataclass
from typing import Dict, List

from .llm import BaseLLM
from .prompts import OBSERVER_INSTRUCTIONS, INTERVIEWER_INSTRUCTIONS, HIRING_MANAGER_INSTRUCTIONS
from .question_bank import pick_question
from .state import InterviewState


def _extract_json(text: str) -> Dict:
    text = text.strip()
    if text.startswith("{") and text.endswith("}"):
        return json.loads(text)

    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        raise ValueError(f"Cannot find JSON object in: {text[:200]}")
    return json.loads(m.group(0))


def _looks_like_python4_for_loops_claim(user_text: str) -> bool:
    t = user_text.lower()
    return ("python 4" in t or "python4" in t) and ("for" in t) and ("убер" in t or "замен" in t or "нейрон" in t)


def _looks_offtopic(user_text: str) -> bool:
    t = user_text.lower()
    return any(k in t for k in ["погода", "футбол", "котики", "мем", "анекдот"]) and not any(
        k in t for k in ["python", "sql", "django", "api", "база", "код", "алгоритм"]
    )


def _looks_role_reversal(user_text: str) -> bool:
    t = user_text.lower()
    return "а какие" in t or "а что" in t or "а у вас" in t or "какие задачи" in t or t.endswith("?")


@dataclass
class ObserverResult:
    topic: str
    answer_score: float
    confidence: float
    signals: Dict[str, bool]
    difficulty_delta: int
    next_action: str
    interviewer_note: str
    knowledge_gap: str
    correct_answer: str
    candidate_question: str


class ObserverAgent:
    def __init__(self, llm: BaseLLM):
        self.llm = llm

    def analyze(self, state: InterviewState, last_question: str, user_answer: str) -> ObserverResult:
        heuristic_halluc = _looks_like_python4_for_loops_claim(user_answer)
        heuristic_offtopic = _looks_offtopic(user_answer)
        heuristic_role_rev = _looks_role_reversal(user_answer)

        messages = [
            {
                "role": "user",
                "content": (
                    f"Контекст кандидата: позиция={state.position}, опыт={state.experience}.\n"
                    f"Running summary: {state.running_summary}\n\n"
                    f"Последний вопрос интервьюера: {last_question}\n"
                    f"Ответ кандидата: {user_answer}\n\n"
                    f"Эвристики системы: off_topic={heuristic_offtopic}, hallucination={heuristic_halluc}, role_reversal={heuristic_role_rev}\n"
                    f"Темы уже покрыты: {sorted(list(state.topics_covered))}\n"
                ),
            }
        ]

        out = self.llm.generate(instructions=OBSERVER_INSTRUCTIONS, messages=messages, temperature=0.1).text
        data = _extract_json(out)

        signals = data.get("signals", {})
        signals.setdefault("off_topic", heuristic_offtopic)
        signals.setdefault("hallucination_or_false_claim", heuristic_halluc)
        signals.setdefault("role_reversal_question", heuristic_role_rev)

        return ObserverResult(
            topic=data.get("topic", "python_basics"),
            answer_score=float(data.get("answer_score", 0.0)),
            confidence=float(data.get("confidence", 0.5)),
            signals=signals,
            difficulty_delta=int(data.get("difficulty_delta", 0)),
            next_action=data.get("next_action", "switch_topic"),
            interviewer_note=data.get("interviewer_note", ""),
            knowledge_gap=data.get("knowledge_gap", ""),
            correct_answer=data.get("correct_answer", ""),
            candidate_question=data.get("candidate_question", ""),
        )


class InterviewerAgent:
    def __init__(self, llm: BaseLLM):
        self.llm = llm

    def next_message(self, state: InterviewState, observer: ObserverResult) -> str:
        state.difficulty = max(1, min(5, state.difficulty + observer.difficulty_delta))

        picked_q, pick_reason = pick_question(observer.topic, state.difficulty, state.asked_questions)

        if picked_q:
            state.asked_questions.add(picked_q)
        observer_json = {
            "topic": observer.topic,
            "answer_score": observer.answer_score,
            "confidence": observer.confidence,
            "signals": observer.signals,
            "difficulty": state.difficulty,
            "next_action": observer.next_action,
            "interviewer_note": observer.interviewer_note,
            "bank_pick": {"question": picked_q, "reason": pick_reason},
        }
        messages: List[Dict[str, str]] = []
        messages.append(
            {
                "role": "user",
                "content": (
                    f"Контекст кандидата: позиция={state.position}, опыт={state.experience}.\n"
                    f"Running summary: {state.running_summary}\n"
                    f"Последние реплики:\n{_format_last_dialogue(state)}\n\n"
                    f"Observer advice JSON:\n{json.dumps(observer_json, ensure_ascii=False)}\n\n"
                    f"Если bank_pick.question не None — используй его как следующий вопрос (или после короткого ответа на role reversal).\n"
                ),
            }
        )

        return self.llm.generate(instructions=INTERVIEWER_INSTRUCTIONS, messages=messages, temperature=0.3).text.strip()


class HiringManagerAgent:
    def __init__(self, llm: BaseLLM):
        self.llm = llm

    def final_feedback(self, state: InterviewState) -> str:
        skills_payload = {}
        for topic, ev in state.skills.items():
            skills_payload[topic] = {
                "score": ev.score,
                "confirmed": ev.confirmed,
                "notes": ev.notes,
                "gaps": ev.gaps,
                "correct_answer": ev.correct_answer,
            }

        messages = [
            {
                "role": "user",
                "content": (
                    f"Профиль кандидата: position={state.position}, experience={state.experience}\n"
                    f"Running summary: {state.running_summary}\n\n"
                    f"Skills evidence JSON:\n{json.dumps(skills_payload, ensure_ascii=False, indent=2)}\n\n"
                    f"Полный диалог (кратко):\n{_format_last_dialogue(state, n=999)}\n"
                ),
            }
        ]

        return self.llm.generate(instructions=HIRING_MANAGER_INSTRUCTIONS, messages=messages, temperature=0.2).text.strip()


def _format_last_dialogue(state: InterviewState, n: int = 6) -> str:
    turns = state.turns[-n:] if n != 999 else state.turns
    lines = []
    for t in turns:
        lines.append(f"Interviewer: {t.agent_visible_message}")
        lines.append(f"Candidate: {t.user_message}")
    return "\n".join(lines)
