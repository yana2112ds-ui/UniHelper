"""Опциональный HTTP-поставщик формулировок для ответов из базы знаний."""

import json
import os
from http.client import HTTPException
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

TIMEOUT_SECONDS = 3
MAX_RESPONSE_BYTES = 16_384


class ProviderUnavailable(Exception):
    """Поставщик недоступен или вернул непригодный ответ."""


class HttpAnswerProvider:
    def __init__(self, url):
        self.url = url

    def __call__(self, known_answer):
        try:
            url = urlsplit(self.url)
            is_local = url.hostname in {"localhost", "127.0.0.1", "::1"}
            if not url.hostname or (url.scheme != "https" and not (url.scheme == "http" and is_local)):
                raise ValueError("Для удалённого поставщика нужен URL HTTPS.")

            payload = json.dumps({"reference_answer": known_answer}, ensure_ascii=False)
            request = Request(
                self.url,
                data=payload.encode("utf-8"),
                headers={"Content-Type": "application/json", "Accept": "application/json"},
                method="POST",
            )
            with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise ValueError("Ответ слишком большой.")
            result = json.loads(raw)
            answer = result.get("answer") if isinstance(result, dict) else None
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("Ответ поставщика пуст или имеет неверный формат.")
            return answer.strip()
        except (OSError, HTTPException, ValueError) as error:
            raise ProviderUnavailable("Внешний поставщик ответов недоступен.") from error


def configured_provider():
    url = os.environ.get("UNIHELPER_PROVIDER_URL", "").strip()
    return HttpAnswerProvider(url) if url else None
