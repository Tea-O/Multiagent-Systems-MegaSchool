# Multi-Agent Interview Coach (CLI)

Мультиагентная система для проведения технического интервью:
- **Interviewer** (видимый пользователю) — задаёт вопросы, ведёт диалог
- **Observer/Critic** (скрытый) — анализирует ответы, ловит офф-топик/галлюцинации, управляет сложностью
- **HiringManager** (скрытый) — формирует финальный отчёт по команде остановки

Проект сохраняет полную сессию в `interview_log.json` (включая внутренние “мысли” агентов).

---

## 1) Требования

- Python **3.10+** (рекомендуется 3.11)
- Доступ к LLM через **OpenRouter** (или можно подключить другой провайдер через `build_llm()`)

## 3) Установка зависимостей

### Windows (PowerShell)
```powershell
cd path\to\project
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -U pip
pip install -r requirements.txt
```


## Проект читает ключ из переменной окружения OPENROUTER_API_KEY.
```
$env:LLM_PROVIDER="openrouter"
$env:OPENROUTER_API_KEY="sk-or-v1-XXX"
$env:OPENROUTER_MODEL="meta-llama/llama-3.1-70b-instruct"   # или mistralai/mistral-large
```

### macOS / Linux
```
export LLM_PROVIDER=openrouter
export OPENROUTER_API_KEY="sk-or-v1-XXX"
export OPENROUTER_MODEL="meta-llama/llama-3.1-70b-instruct"
```
# Запуск проекта
```
python main.py
```