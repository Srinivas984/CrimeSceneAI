import json
import os

import requests


class ProviderError(RuntimeError):
    pass


def generate_with_provider(prompt: dict[str, str]) -> tuple[dict[str, object], str, str | None]:
    provider = os.getenv("AI_PROVIDER", "rules").strip().lower()
    if provider in {"", "rules", "deterministic"}:
        raise ProviderError("No external LLM provider is configured")
    if provider == "openai":
        return _openai(prompt)
    if provider == "ollama":
        return _ollama(prompt)
    if provider == "local":
        return _local(prompt)
    raise ProviderError("AI_PROVIDER must be one of: openai, ollama, local, rules")


def _openai(prompt: dict[str, str]) -> tuple[dict[str, object], str, str | None]:
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("AI_OPENAI_MODEL")
    if not api_key or not model:
        raise ProviderError("OPENAI_API_KEY and AI_OPENAI_MODEL are required for the OpenAI provider")
    base_url = os.getenv("AI_OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    response = _post(f"{base_url}/chat/completions", headers={"Authorization": f"Bearer {api_key}"}, payload={"model": model, "messages": [{"role": "system", "content": prompt["system"]}, {"role": "user", "content": prompt["user"]}], "response_format": {"type": "json_object"}, "temperature": 0}, timeout=60)
    return _decode_json(response.json()["choices"][0]["message"]["content"]), "openai", model


def _ollama(prompt: dict[str, str]) -> tuple[dict[str, object], str, str | None]:
    model = os.getenv("AI_OLLAMA_MODEL")
    if not model:
        raise ProviderError("AI_OLLAMA_MODEL is required for the Ollama provider")
    base_url = os.getenv("AI_OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    response = _post(f"{base_url}/api/chat", payload={"model": model, "messages": [{"role": "system", "content": prompt["system"]}, {"role": "user", "content": prompt["user"]}], "stream": False, "format": "json", "options": {"temperature": 0}}, timeout=120)
    return _decode_json(response.json()["message"]["content"]), "ollama", model


def _local(prompt: dict[str, str]) -> tuple[dict[str, object], str, str | None]:
    base_url = os.getenv("AI_LOCAL_BASE_URL", "").rstrip("/")
    model = os.getenv("AI_LOCAL_MODEL")
    if not base_url or not model:
        raise ProviderError("AI_LOCAL_BASE_URL and AI_LOCAL_MODEL are required for the local provider")
    headers = {"Content-Type": "application/json"}
    if api_key := os.getenv("AI_LOCAL_API_KEY"):
        headers["Authorization"] = f"Bearer {api_key}"
    response = _post(f"{base_url}/chat/completions", headers=headers, payload={"model": model, "messages": [{"role": "system", "content": prompt["system"]}, {"role": "user", "content": prompt["user"]}], "response_format": {"type": "json_object"}, "temperature": 0}, timeout=120)
    return _decode_json(response.json()["choices"][0]["message"]["content"]), "local", model


def _decode_json(content: str) -> dict[str, object]:
    try:
        decoded = json.loads(content)
    except (TypeError, json.JSONDecodeError) as error:
        raise ProviderError("The configured model did not return valid JSON") from error
    if not isinstance(decoded, dict):
        raise ProviderError("The configured model returned an invalid response shape")
    return decoded


def _post(url: str, payload: dict[str, object], timeout: int, headers: dict[str, str] | None = None):
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=timeout)
        response.raise_for_status()
        return response
    except requests.RequestException as error:
        raise ProviderError("The configured AI provider could not be reached or rejected the request") from error
