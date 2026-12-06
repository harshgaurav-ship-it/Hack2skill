from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any

from .config import Settings


class ModelError(RuntimeError):
    pass


def ask_text(
    settings: Settings,
    system: str,
    prompt: str,
    *,
    timeout: int = 900,
    max_tokens: int = 5500,
) -> str:
    """Request plain text for artifacts that are awkward to JSON-escape."""
    if not settings.model_ready:
        raise ModelError("Add TASKFORGE_MODEL_API_KEY and TASKFORGE_MODEL_NAME to .env before starting a generation run.")

    request_body: dict[str, Any] = {
        "model": settings.model_name,
        "temperature": 0.15,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
    }
    if settings.model_api_base.startswith(("http://127.0.0.1", "http://localhost")):
        request_body["max_tokens"] = max_tokens
        request_body["frequency_penalty"] = 0.15
    body = json.dumps(request_body).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if settings.model_api_key:
        headers["Authorization"] = "Bearer " + settings.model_api_key
    request = urllib.request.Request(
        settings.model_api_base + "/chat/completions",
        data=body,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1200]
        raise ModelError("Model provider returned HTTP " + str(exc.code) + ": " + detail) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ModelError("Could not reach the configured model endpoint: " + str(exc)) from exc
    except json.JSONDecodeError as exc:
        raise ModelError("Model provider returned invalid JSON.") from exc

    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ModelError("Model response did not contain a chat completion.") from exc
    if isinstance(content, list):
        content = "\n".join(str(part.get("text", "")) for part in content if isinstance(part, dict))
    if not isinstance(content, str):
        raise ModelError("Model response content was not text.")
    return content.strip()


def ask_json(settings: Settings, system: str, prompt: str, *, timeout: int = 900) -> dict[str, Any]:
    if not settings.model_ready:
        raise ModelError("Add TASKFORGE_MODEL_API_KEY and TASKFORGE_MODEL_NAME to .env before starting a generation run.")

    request_body: dict[str, Any] = {
        "model": settings.model_name,
        "temperature": 0.15,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
    }
    if settings.model_api_base.startswith(("http://127.0.0.1", "http://localhost")):
        request_body["response_format"] = {"type": "json_object"}
        request_body["max_tokens"] = 5500
    body = json.dumps(request_body).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if settings.model_api_key:
        headers["Authorization"] = "Bearer " + settings.model_api_key
    request = urllib.request.Request(
        settings.model_api_base + "/chat/completions",
        data=body,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1200]
        raise ModelError("Model provider returned HTTP " + str(exc.code) + ": " + detail) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ModelError("Could not reach the configured model endpoint: " + str(exc)) from exc
    except json.JSONDecodeError as exc:
        raise ModelError("Model provider returned invalid JSON.") from exc

    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ModelError("Model response did not contain a chat completion.") from exc
    if isinstance(content, list):
        content = "\n".join(str(part.get("text", "")) for part in content if isinstance(part, dict))
    if not isinstance(content, str):
        raise ModelError("Model response content was not text.")

    content = content.strip()
    content = re.sub(r"^```(?:json)?\s*", "", content, flags=re.IGNORECASE)
    content = re.sub(r"\s*```$", "", content)
    decoder = json.JSONDecoder()
    result = None
    for start, character in enumerate(content):
        if character != "{":
            continue
        try:
            candidate, _ = decoder.raw_decode(content[start:])
        except json.JSONDecodeError:
            continue
        if isinstance(candidate, dict):
            result = candidate
            break
    if result is None:
        raise ModelError("Model did not return a JSON object. Response began: " + content[:300])
    return result

