"""Local LLM client (OpenAI-compatible API: Ollama, LM Studio, llama.cpp server, vLLM).

Configure with environment variables:
    LLM_BASE_URL  default http://localhost:11434/v1  (Ollama)
    LLM_API_KEY   default "local" (local servers ignore it)
    LLM_HEADERS   optional JSON with extra HTTP headers, e.g. for a Modal endpoint with proxy auth:
                  {"Modal-Key": "wk-...", "Modal-Secret": "ws-..."}
No patient data leaves the machine as long as LLM_BASE_URL points to localhost.
A remote endpoint (e.g. Modal) is fine for development, but the final system must run locally.
"""

import json
import os
import re

from openai import OpenAI

BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
API_KEY = os.getenv("LLM_API_KEY", "local")
HEADERS = json.loads(os.getenv("LLM_HEADERS") or "{}")

_client = None


def get_client():
    global _client
    if _client is None:
        _client = OpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=600, default_headers=HEADERS or None)
    return _client


def parse_json(text: str):
    """Extract the JSON object from a model answer (handles ```json fences and extra prose)."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            return json.loads(text[start : end + 1])
        raise


def chat_json(model: str, system_prompt: str, user_prompt: str, temperature: float = 0.0):
    """Send one chat request and return the parsed JSON answer.

    Raises ValueError (with the raw text) if the answer is not valid JSON.
    """
    response = get_client().chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        response_format={"type": "json_object"},
    )
    text = response.choices[0].message.content or ""
    try:
        return parse_json(text)
    except json.JSONDecodeError as e:
        raise ValueError(f"model did not return valid JSON: {text[:300]!r}") from e
