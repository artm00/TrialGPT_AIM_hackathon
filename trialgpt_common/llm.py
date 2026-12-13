"""Local LLM client (OpenAI-compatible API: Ollama, LM Studio, llama.cpp server, vLLM).

Configure with environment variables:
    LLM_BASE_URL  default http://localhost:11434/v1  (Ollama)
    LLM_API_KEY   default "local" (local servers ignore it)
    LLM_HEADERS   optional JSON with extra HTTP headers, e.g. for a Modal endpoint with proxy auth:
                  {"Modal-Key": "wk-...", "Modal-Secret": "ws-..."}
    LLM_JSON_MODE default 1: ask the server to force JSON (response_format). Set 0 for vLLM,
                  whose JSON mode can make a model emit endless whitespace; the prompt asks for JSON anyway.
    LLM_TIMEOUT   seconds per request, default 300
    LLM_NET_WAIT  seconds to keep retrying a request after connection errors / 5xx / timeouts,
                  default 600 (backoff 15, 30, 60, 120, 120, ... s), so a short network drop does not
                  turn every remaining pair into an error
    LLM_LOG_FILE  optional JSONL file: every unparsable answer (raw text, finish reason, attempt, prompt)
                  is appended there, also when the retry recovers it. run_pipeline.py sets it per run.
No patient data leaves the machine as long as LLM_BASE_URL points to localhost.
A remote endpoint (e.g. Modal) is fine for development, but the final system must run locally.
"""

import json
import os
import re
import threading
import time

import openai
from openai import OpenAI

BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
API_KEY = os.getenv("LLM_API_KEY", "local")
HEADERS = json.loads(os.getenv("LLM_HEADERS") or "{}")
JSON_MODE = os.getenv("LLM_JSON_MODE", "1") != "0"
TIMEOUT = float(os.getenv("LLM_TIMEOUT", "300"))
LOG_FILE = os.getenv("LLM_LOG_FILE")
NET_WAIT = float(os.getenv("LLM_NET_WAIT", "600"))

_RETRYABLE = (openai.APIConnectionError, openai.APITimeoutError, openai.InternalServerError, openai.RateLimitError)


def _create_with_retry(**kwargs):
    """chat.completions.create, waiting out network drops and server restarts (cold starts) up to NET_WAIT s."""
    waited, delay = 0.0, 15.0
    while True:
        try:
            return get_client().chat.completions.create(**kwargs)
        except _RETRYABLE as e:
            if isinstance(e, (openai.APIConnectionError, openai.APITimeoutError)):
                _reset_client()  # pooled connections can stay broken after a network drop or sleep
            if waited >= NET_WAIT:
                raise
            log_event({"event": "network_retry", "error": f"{type(e).__name__}: {str(e)[:200]}", "waited_s": waited})
            time.sleep(delay)
            waited += delay
            delay = min(delay * 2, 120.0)

_log_lock = threading.Lock()


def log_event(event: dict):
    """Append one JSON line to LLM_LOG_FILE (thread-safe). Does nothing if it is not set."""
    if not LOG_FILE:
        return
    event = {"time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **event}
    with _log_lock:
        os.makedirs(os.path.dirname(os.path.abspath(LOG_FILE)), exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

_client = None


def _reset_client():
    global _client
    with _client_lock:
        _client = None


_client_lock = threading.Lock()


def get_client():
    global _client
    with _client_lock:
        if _client is None:
            _client = OpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=TIMEOUT, max_retries=1,
                             default_headers=HEADERS or None)
        return _client


def parse_json(text: str):
    """Extract the JSON object from a model answer.

    Handles ```json fences, prose around the JSON, and answers with a broken object followed by
    a valid one: returns the first complete JSON object that parses, else the last one tried fails.
    """
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        return json.loads(text)
    except json.JSONDecodeError as first_error:
        decoder = json.JSONDecoder()
        for match in re.finditer(r"\{", text):
            try:
                obj, _ = decoder.raw_decode(text, match.start())
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict) and obj:
                return obj
        raise first_error


def chat_json(model: str, system_prompt: str, user_prompt: str, temperature: float = 0.0,
              max_tokens: int = 4096, retries: int = 1):
    """Send one chat request and return the parsed JSON answer.

    max_tokens caps the answer, so a model that never stops cannot block a worker.
    If the answer is not valid JSON, the model is asked once more (retries) for only the JSON.
    Raises ValueError (with the raw text) if it still fails.
    """
    kwargs = {"response_format": {"type": "json_object"}} if JSON_MODE else {}
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    for attempt in range(retries + 1):
        response = _create_with_retry(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
        choice = response.choices[0]
        text = choice.message.content or ""
        try:
            result = parse_json(text)
            if attempt > 0:
                log_event({"event": "recovered_after_retry", "model": model, "attempt": attempt})
            return result
        except json.JSONDecodeError:
            cut = choice.finish_reason == "length"
            log_event({
                "event": "unparsable_answer",
                "model": model,
                "attempt": attempt,
                "final": attempt == retries,
                "finish_reason": choice.finish_reason,
                "response": text,
                "system_prompt_start": system_prompt[:200],
                "user_prompt": user_prompt[:4000],
            })
            if attempt == retries:
                note = " (cut off at max_tokens)" if cut else ""
                raise ValueError(f"model did not return valid JSON{note}: {text[:300]!r}")
            # ask again: keep the question, demand only the JSON (drop a cut-off answer entirely)
            messages = messages[:2] + ([] if cut else [{"role": "assistant", "content": text}]) + [
                {"role": "user", "content": "Output only the JSON dict in the exact format requested, "
                                            "with short explanations and no other text."}
            ]


def chat_label_probs(model: str, system_prompt: str, user_prompt: str, labels=("0", "1", "2")):
    """One-token answer; returns {label: probability} renormalised over `labels` from the top logprobs.

    Needs a server that returns logprobs (vLLM, recent Ollama). No text is generated beyond one token,
    so this is much cheaper than a JSON answer. Raises ValueError if none of the labels is in the top logprobs.
    """
    import math
    response = _create_with_retry(
        model=model,
        messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        temperature=0.0,
        max_tokens=1,
        logprobs=True,
        top_logprobs=10,
    )
    top = response.choices[0].logprobs.content[0].top_logprobs
    probs = {}
    for entry in top:
        token = entry.token.strip()
        if token in labels:
            probs[token] = probs.get(token, 0.0) + math.exp(entry.logprob)
    total = sum(probs.values())
    if total <= 0:
        raise ValueError(f"no label token in top logprobs: {[e.token for e in top]!r}")
    return {label: probs.get(label, 0.0) / total for label in labels}
