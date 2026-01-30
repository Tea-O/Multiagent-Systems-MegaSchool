import argparse
import re

from rich.console import Console
from rich.panel import Panel

from interview.agents import HiringManagerAgent, InterviewerAgent, ObserverAgent
from interview.llm import build_llm
from interview.logger import InterviewLogger
from interview.state import InterviewState, Turn



STOP_COMMANDS = {"стоп", "стоп интервью", "stop", "stop interview", "хватит", "стоп игра", "давай фидбэк", "дай фидбэк"}


def is_stop(msg: str) -> bool:
    t = msg.strip().lower()
    return any(cmd in t for cmd in STOP_COMMANDS)

def extract_fio(text: str) -> str:
    t = text.strip().strip('"').strip("'")

    patterns = [
        r"\bменя\s+зовут\s+([А-ЯЁA-Z][а-яёa-z]+(?:\s+[А-ЯЁA-Z][а-яёa-z]+){0,2})",
        r"\bя\s+([А-ЯЁA-Z][а-яёa-z]+(?:\s+[А-ЯЁA-Z][а-яёa-z]+){0,2})",
    ]
    for p in patterns:
        m = re.search(p, t, flags=re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return ""


def main() -> None:

    parser = argparse.ArgumentParser()
    parser.add_argument("--name", default="")
    parser.add_argument("--position", default="Backend Developer")
    parser.add_argument("--grade", default="Junior")
    parser.add_argument("--experience", default="Пет-проекты/стажировки/самообучение")
    parser.add_argument("--log", default="interview_log.json")
    args = parser.parse_args()

    console = Console()

    llm = build_llm()
    observer = ObserverAgent(llm)
    interviewer = InterviewerAgent(llm)
    manager = HiringManagerAgent(llm)
    logger = InterviewLogger(args.log)

    state = InterviewState(
        candidate_name=args.name,
        position=args.position,
        candidate_self_grade=args.grade,
        experience=args.experience,
    )

    console.print(Panel.fit(
        f"[b]Multi-Agent Interview Coach[/b]\n"
        f"Position: {state.position}\n"
        f"Experience: {state.experience}\n\n"
        f"Self-grade: {state.candidate_self_grade or 'N/A'}\n"
        f"Команда остановки: 'Стоп интервью' / 'Стоп игра. Давай фидбэк.'",
        title="Start",
    ))

    visible = (
        f"Привет! Я буду проводить техинтервью на позицию {state.position}. "
        f"В конце интервью дам оценку уровня (Junior/Middle/Senior) и подробный фидбэк. "
        f"Коротко расскажи о своём опыте и чем ты занимался(ась) на проектах."
    )
    turn_id = 1

    while True:
        console.print(f"\n[b]Interviewer:[/b] {visible}")
        user = console.input("[b]You:[/b] ").strip()

        if not state.candidate_name and turn_id == 1:
            parsed = extract_fio(user)
            if parsed:
                state.candidate_name = parsed

        if is_stop(user):
            t = Turn(
                turn_id=turn_id,
                agent_visible_message=visible,
                user_message=user,
                internal_thoughts="[System]: Stop command received. Generating final feedback.",
            )
            state.add_turn(t)
            logger.dump(state)  # intermediate
            feedback = manager.final_feedback(state)
            logger.dump(state, final_feedback=feedback)
            console.print(Panel(feedback, title="Final Feedback"))
            console.print(f"[green]Saved log to[/green] {args.log}")
            return

        obs = observer.analyze(state, last_question=visible, user_answer=user)

        if obs.answer_score >= 0.85 and obs.confidence >= 0.6:
            obs.difficulty_delta = 1
        elif obs.answer_score <= 0.40:
            obs.difficulty_delta = -1
        else:
            obs.difficulty_delta = 0

        if obs.answer_score <= 0.55 and obs.next_action not in ("give_hint", "simplify"):
            obs.next_action = "give_hint"


        state.topics_covered.add(obs.topic)
        ev = state.upsert_skill(obs.topic)
        ev.score = max(ev.score, obs.answer_score)
        if obs.answer_score >= 0.75:
            ev.confirmed = True
            ev.notes.append(obs.interviewer_note or "Good answer")
        else:
            if obs.knowledge_gap:
                ev.gaps.append(obs.knowledge_gap)
            if obs.correct_answer:
                ev.correct_answer = obs.correct_answer

        if obs.signals.get("off_topic"):
            state.off_topic_count += 1
        if obs.signals.get("hallucination_or_false_claim"):
            state.hallucination_count += 1

        state.running_summary = (
            f"topics={sorted(list(state.topics_covered))}, "
            f"difficulty={state.difficulty}, "
            f"off_topic={state.off_topic_count}, hallucinations={state.hallucination_count}"
        )

        state.add_turn(
            Turn(
                turn_id=turn_id,
                agent_visible_message=visible,
                user_message=user,
                internal_thoughts="",
            )
        )
        visible_next = interviewer.next_message(state, obs)

        internal = (
            f"[Observer]: topic={obs.topic}, score={obs.answer_score:.2f}, conf={obs.confidence:.2f}, "
            f"signals={obs.signals}, action={obs.next_action}, diff_delta={obs.difficulty_delta}. "
            f"note={obs.interviewer_note}\n"
            f"[Interviewer]: generated next step based on Observer advice."
        )
        state.turns[-1].internal_thoughts = internal

        logger.dump(state)

        turn_id += 1
        visible = visible_next


if __name__ == "__main__":
    main()
