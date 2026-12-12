"""OpenAI-compatible client for the Modal vLLM server, with retries and robust JSON parsing."""
import json
import os
import re
import time

from openai import OpenAI

from .data import ROOT


def _load_env():
    p = os.path.join(ROOT, ".env.modal")
    if os.path.exists(p):
        for line in open(p):
            k, _, v = line.strip().partition("=")
            if k:
                os.environ.setdefault(k, v)


_load_env()
BASE_URL = os.getenv("LLM_BASE_URL", "https://artem-sp28--trialgpt-vllm-serve.us-east.modal.run") + "/v1"
client = OpenAI(base_url=BASE_URL, api_key=os.environ.get("VLLM_API_KEY", "EMPTY"), timeout=900, max_retries=0)


def parse_json(text):
    """First JSON object in the answer, ignoring <think> blocks and code fences. None if not parseable."""
    if text is None:
        return None
    if "</think>" in text:
        text = text.split("</think>", 1)[1]
    text = text.strip().strip("`")
    if text.startswith("json"):
        text = text[4:]
    try:
        return json.loads(text)
    except Exception:
        pass
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", text):
        try:
            obj, _ = dec.raw_decode(text[m.start():])
            return obj
        except Exception:
            continue
    return None


def chat(messages, model, max_tokens=4096, thinking=False, temperature=0.0, net_wait=900, **extra):
    """Returns (text, finish_reason, usage). Retries network/5xx errors for up to net_wait seconds."""
    t0 = time.time()
    delay = 5
    while True:
        try:
            r = client.chat.completions.create(
                model=model, messages=messages, temperature=temperature, max_tokens=max_tokens,
                extra_body={"chat_template_kwargs": {"enable_thinking": thinking}, **extra},
            )
            c = r.choices[0]
            u = r.usage
            return c.message.content or "", c.finish_reason, (u.prompt_tokens, u.completion_tokens) if u else (0, 0)
        except Exception as e:  # noqa: BLE001
            msg = str(e)
            if "maximum context length" in msg or "400" in msg[:20]:
                raise
            if time.time() - t0 > net_wait:
                raise
            time.sleep(delay)
            delay = min(delay * 2, 60)


def chat_json(messages, model, max_tokens=4096, thinking=False, retries=1, **kw):
    """Returns (parsed_or_None, raw_text, info)."""
    info = {"attempts": 0, "tokens_in": 0, "tokens_out": 0}
    raw = None
    for attempt in range(retries + 1):
        msgs = messages if attempt == 0 else messages + [
            {"role": "assistant", "content": (raw or "")[:2000]},
            {"role": "user", "content": "Your answer was not valid JSON or was cut off. Output only the JSON dict, concisely."},
        ]
        raw, finish, (ti, to) = chat(msgs, model, max_tokens=max_tokens, thinking=thinking, **kw)
        info["attempts"] += 1
        info["tokens_in"] += ti
        info["tokens_out"] += to
        info["finish"] = finish
        obj = parse_json(raw)
        if isinstance(obj, dict) and finish != "length":
            return obj, raw, info
        if isinstance(obj, dict) and attempt == retries:
            return obj, raw, info
    return None, raw, info
