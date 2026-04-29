from __future__ import annotations

import requests
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception

from .config import Settings

_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def _is_rate_limit(exc: BaseException) -> bool:
    return (
        isinstance(exc, requests.HTTPError)
        and exc.response is not None
        and exc.response.status_code == 429
    )


class LLMClient:
    def __init__(self, settings: Settings) -> None:
        self._api_key = settings.google_api_key
        self._model = settings.gemini_model

    @retry(
        retry=retry_if_exception(_is_rate_limit),
        wait=wait_exponential(multiplier=2, min=15, max=120),
        stop=stop_after_attempt(10),
        before_sleep=lambda rs: logger.warning(
            "Rate limited, retrying in {:.0f}s (attempt {}/10)...",
            rs.next_action.sleep,
            rs.attempt_number,
        ),
    )
    def generate(self, system: str, turns: list[dict]) -> str:
        url = _BASE_URL.format(model=self._model)
        payload = {
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [
                {"role": t["role"], "parts": [{"text": t["content"]}]}
                for t in turns
            ],
        }
        response = requests.post(url, params={"key": self._api_key}, json=payload)
        response.raise_for_status()
        data = response.json()
        usage = data.get("usageMetadata", {})
        logger.info(
            "tokens — prompt: {}, candidates: {}, total: {}",
            usage.get("promptTokenCount"),
            usage.get("candidatesTokenCount"),
            usage.get("totalTokenCount"),
        )
        return data["candidates"][0]["content"]["parts"][0]["text"]
