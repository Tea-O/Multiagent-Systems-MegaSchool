import os
from dataclasses import dataclass
from typing import Dict, List

from openai import OpenAI


@dataclass
class LLMResult:
    text: str


class BaseLLM:
    def generate(self, *, instructions: str, messages: List[Dict[str, str]], temperature: float = 0.2) -> LLMResult:
        raise NotImplementedError


class OpenRouterLLM(BaseLLM):
    def __init__(self, model: str):
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY is not set")

        self.model = model
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
        )

        self.extra_headers = {
            "HTTP-Referer": os.getenv("OPENROUTER_SITE_URL", "http://localhost"),
            "X-Title": os.getenv("OPENROUTER_APP_NAME", "multi-agent-interview-coach"),
        }

    def generate(self, *, instructions: str, messages: List[Dict[str, str]], temperature: float = 0.2) -> LLMResult:
        try:
            resp = self.client.responses.create(
                model=self.model,
                instructions=instructions,
                input=messages,
                temperature=temperature,
                extra_headers=self.extra_headers,
            )
            text = (resp.output_text or "").strip()
            if not text:
                raise RuntimeError("Empty output_text from responses")
            return LLMResult(text=text)
        except Exception:
            chat_messages = [{"role": "system", "content": instructions}] + messages
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=chat_messages,
                temperature=temperature,
                extra_headers=self.extra_headers,
            )
            text = (resp.choices[0].message.content or "").strip()
            return LLMResult(text=text)


class DummyLLM(BaseLLM):
    def generate(self, *, instructions: str, messages: List[Dict[str, str]], temperature: float = 0.2) -> LLMResult:
        last_user = ""
        for m in reversed(messages):
            if m["role"] == "user":
                last_user = m["content"]
                break
        return LLMResult(
            text=f"[DUMMY] Я получил: {last_user}. Давай продолжим интервью: расскажи про dict/list и их сложность операций."
        )


def build_llm() -> BaseLLM:
    provider = os.getenv("LLM_PROVIDER", "openrouter").lower()

    if provider == "openrouter":
        model = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.1-70b-instruct")
        return OpenRouterLLM(model=model)

    return DummyLLM()
