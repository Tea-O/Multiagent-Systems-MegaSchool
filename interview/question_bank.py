from typing import Dict, List, Tuple

QuestionBank = Dict[str, Dict[int, List[str]]]

BANK: QuestionBank = {
    "python_basics": {
        1: [
            "Какие основные типы данных есть в Python? Приведи примеры.",
            "Чем отличается list от tuple? Когда что использовать?",
        ],
        2: [
            "Что такое *mutable* и *immutable* типы? Почему это важно?",
            "Объясни, как работает `dict` и какие типичные операции у него быстрые.",
        ],
        3: [
            "Что такое GIL и как он влияет на потоки?",
            "Что такое генераторы и чем `yield` отличается от `return`?",
        ],
        4: [
            "Опиши, как работает `asyncio` на концептуальном уровне (event loop, await).",
        ],
        5: [
            "Сравни threading vs multiprocessing vs asyncio: когда что выбирать и почему?",
        ],
    },
    "sql_basics": {
        1: [
            "Что такое PRIMARY KEY и FOREIGN KEY?",
            "Чем WHERE отличается от HAVING?",
        ],
        2: [
            "Что такое JOIN? Назови основные виды и пример применения.",
        ],
        3: [
            "Что такое индексы в БД и какие есть trade-offs?",
        ],
        4: [
            "Расскажи про транзакции и уровни изоляции. Что такое dirty read / phantom read?",
        ],
        5: [
            "Как бы ты диагностировал медленный запрос? (EXPLAIN, индексы, статистика)",
        ],
    },
    "django_backend": {
        1: [
            "Что такое MVC/MVT в Django? Где там views/templates/models?",
        ],
        2: [
            "Как работает ORM? Что такое QuerySet?",
        ],
        3: [
            "Что такое middleware? Приведи пример use-case.",
        ],
        4: [
            "Как устроены миграции и какие бывают проблемы при деплое?",
        ],
        5: [
            "Как бы ты спроектировал API (DRF) с авторизацией, пагинацией и rate-limit?",
        ],
    },
    "cs_fundamentals": {
        1: [
            "Какая сложность у поиска в списке и в словаре в среднем?",
        ],
        2: [
            "Объясни разницу между стеком и очередью и где они применяются.",
        ],
        3: [
            "Что такое big-O и почему важно знать амортизированную сложность?",
        ],
        4: [
            "Как устроен хеш-табличный конфликт и что такое rehashing?",
        ],
        5: [
            "Расскажи про кэш, локальность и почему структура данных может влиять на производительность.",
        ],
    }
}


def pick_question(topic: str, difficulty: int, asked: set[str]) -> Tuple[str | None, str]:
    if topic not in BANK:
        return None, f"No topic '{topic}' in bank"

    levels = sorted(BANK[topic].keys())
    level = min(levels, key=lambda x: abs(x - difficulty))

    for q in BANK[topic][level]:
        if q not in asked:
            return q, f"picked topic={topic}, level={level}"
    return None, f"all questions exhausted for topic={topic}, level={level}"
