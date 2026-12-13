"""Groq wrapper with retry/backoff and a clear error type (so a rate limit is never mistaken for 'no answer')."""
import os
import random
import time
from typing import Optional

from . import config


class LLMUnavailable(Exception):
    """The model could not be reached or kept failing after retries."""


_client = None


def _get_client():
    global _client
    if _client is None:
        from src.common import helper  # importing it loads your .env
        key = os.environ.get("GROQ_API_KEY")
        if not key:
            raise LLMUnavailable("GROQ_API_KEY is not set. Add it to .env in the project root.")
        from groq import Groq
        _client = Groq(api_key=key)
    return _client


_RETRYABLE = {"RateLimitError", "APIConnectionError", "APITimeoutError", "InternalServerError"}


def ask_llm(prompt: str, system: Optional[str] = None, model: Optional[str] = None, retries: int = 4) -> str:
    client = _get_client()
    messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    for attempt in range(retries + 1):
        try:
            resp = client.chat.completions.create(model=model or config.MODEL, temperature=0.0, messages=messages)
            return (resp.choices[0].message.content or "").strip()
        except Exception as e:  # noqa: BLE001
            name, status = type(e).__name__, getattr(e, "status_code", None)
            retryable = name in _RETRYABLE or status in (429, 500, 502, 503, 504) \
                or (name == "BadRequestError" and attempt == 0)  # gpt-oss sometimes emits a malformed call once
            if not retryable or attempt == retries:
                raise LLMUnavailable(f"{name}: {e}") from e
            time.sleep(min(2 ** attempt + random.random(), 20))
    raise LLMUnavailable("Unreachable")


def transcribe_audio(audio_bytes: bytes, filename: str = "question.wav", language: Optional[str] = None) -> str:
    """Transcribe a farmer's voice question using Groq Whisper, optionally hinting the ISO language code."""
    client = _get_client()
    try:
        kwargs = {
            "file": (filename, audio_bytes),
            "model": "whisper-large-v3-turbo",
            "response_format": "text",
        }
        if language:
            kwargs["language"] = language
        resp = client.audio.transcriptions.create(**kwargs)
        return (resp if isinstance(resp, str) else getattr(resp, "text", "") or "").strip()
    except Exception as e:  # noqa: BLE001
        raise LLMUnavailable(f"{type(e).__name__}: {e}") from e


def translate_to_english(text: str) -> str:
    """Translate a regional-language farmer question into plain English for grounded retrieval."""
    if not text or not text.strip():
        return text
    prompt = (
        "Translate the following farmer's question into clear, simple English. "
        "Keep all numbers and crop/symptom details accurate. Return ONLY the English translation.\n\n"
        f"{text.strip()}"
    )
    return ask_llm(prompt)


def translate_text(text: str, target_lang: str) -> str:
    """Translate ALREADY-VERIFIED English advice into simple target_lang while preserving numbers and tags."""
    if not text or not text.strip() or not target_lang or target_lang == "English":
        return text
    prompt = (
        f"Translate the following farming advice into simple, everyday {target_lang} that a farmer can easily understand.\n"
        "Strict rules:\n"
        "1. Keep EVERY number, unit (km/h, mm, cm, hours, days, °C), and citation tag like [G1], [G2], [WX] completely unchanged.\n"
        "2. Do not add new facts or advice.\n"
        "3. Return ONLY the translated text.\n\n"
        f"{text.strip()}"
    )
    return ask_llm(prompt)
