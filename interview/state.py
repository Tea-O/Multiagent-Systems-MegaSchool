from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set


@dataclass
class Turn:
    turn_id: int
    agent_visible_message: str
    user_message: str
    internal_thoughts: str


@dataclass
class SkillEvidence:
    score: float = 0.0  # 0..1
    confirmed: bool = False
    notes: List[str] = field(default_factory=list)
    gaps: List[str] = field(default_factory=list)
    correct_answer: Optional[str] = None


@dataclass
class InterviewState:
    position: str = "Backend Developer"
    candidate_self_grade: str = ""
    experience: str = ""
    candidate_name: str = ""

    difficulty: int = 2
    topics_covered: Set[str] = field(default_factory=set)
    asked_questions: Set[str] = field(default_factory=set)

    skills: Dict[str, SkillEvidence] = field(default_factory=dict)

    turns: List[Turn] = field(default_factory=list)

    off_topic_count: int = 0
    hallucination_count: int = 0

    running_summary: str = ""

    def upsert_skill(self, topic: str) -> SkillEvidence:
        if topic not in self.skills:
            self.skills[topic] = SkillEvidence()
        return self.skills[topic]

    def add_turn(self, t: Turn) -> None:
        self.turns.append(t)

    def last_n_dialogue(self, n: int = 6) -> List[Dict[str, str]]:
        msgs: List[Dict[str, str]] = []
        for tr in self.turns[-n:]:
            msgs.append({"role": "assistant", "content": tr.agent_visible_message})
            msgs.append({"role": "user", "content": tr.user_message})
        return msgs
