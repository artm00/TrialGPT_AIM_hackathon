"""OpenAI-compatible LLM server (vLLM) on Modal, for development runs of the pipeline.

Deploy:
    modal secret create trialgpt-llm-key VLLM_API_KEY=<random key>     # once
    modal deploy modal_llm.py

Then point the pipeline at it (the URL is printed by `modal deploy`):
    LLM_BASE_URL=https://<workspace>--trialgpt-llm-serve.modal.run/v1
    LLM_API_KEY=<the same random key>
    python run_pipeline.py sigir Qwen/Qwen2.5-14B-Instruct-AWQ --patients 3 --trials 5

The default model fits the challenge's 24 GB budget, so what you learn here transfers to the
final local system. The container scales to zero when idle (no cost without requests).
Note: the final system must run locally; this endpoint is for development only.
"""

import os
import subprocess

import modal

MODEL = os.environ.get("TRIALGPT_MODEL", "Qwen/Qwen2.5-14B-Instruct-AWQ")
GPU = os.environ.get("TRIALGPT_GPU", "A10G")  # 24 GB, same budget as the challenge
MAX_MODEL_LEN = int(os.environ.get("TRIALGPT_MAX_LEN", "16384"))
PORT = 8000

image = (
    modal.Image.debian_slim(python_version="3.12")
    # transformers pinned: newer versions break vllm 0.8.5's tokenizer cache
    .pip_install("vllm==0.8.5", "transformers==4.51.3", "huggingface_hub[hf_transfer]")
    # V0 engine: the V1 engine of vllm 0.8.5 produced garbage output with AWQ under parallel load
    .env({"HF_HUB_ENABLE_HF_TRANSFER": "1", "VLLM_USE_V1": "0"})
)

hf_cache = modal.Volume.from_name("trialgpt-hf-cache", create_if_missing=True)
vllm_cache = modal.Volume.from_name("trialgpt-vllm-cache", create_if_missing=True)

app = modal.App("trialgpt-llm")


@app.function(
    image=image,
    gpu=GPU,
    secrets=[modal.Secret.from_name("trialgpt-llm-key")],
    volumes={"/root/.cache/huggingface": hf_cache, "/root/.cache/vllm": vllm_cache},
    scaledown_window=5 * 60,  # shut down after 5 idle minutes
    timeout=60 * 60,
    # up to 3 GPUs for speed: cost per pair stays the same, idle GPUs shut down after 5 minutes
    max_containers=int(os.environ.get("TRIALGPT_MAX_GPUS", "3")),
)
@modal.concurrent(max_inputs=32, target_inputs=24)  # a new GPU starts when more than ~24 requests wait
@modal.web_server(port=PORT, startup_timeout=20 * 60)
def serve():
    cmd = [
        "vllm", "serve", MODEL,
        "--host", "0.0.0.0",
        "--port", str(PORT),
        "--api-key", os.environ["VLLM_API_KEY"],
        "--max-model-len", str(MAX_MODEL_LEN),
        "--gpu-memory-utilization", "0.92",
        # all prompts start with the same system prompt + patient note, so the shared prefix is computed once
        "--enable-prefix-caching",
    ]
    subprocess.Popen(cmd)
