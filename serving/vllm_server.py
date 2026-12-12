"""Serve an open-weight LLM on a Modal GPU with vLLM (OpenAI-compatible API).

Defaults: Qwen/Qwen3-8B in bf16 (no quantization, ~16 GB of weights, so it
also fits the 24 GB final-submission budget) on one L40S (48 GB).
Scales to zero after SCALEDOWN_MINUTES of no traffic, so idle costs nothing.

Deploy:      modal deploy serving/vllm_server.py
Dev (temp):  modal serve serving/vllm_server.py
Override:    MODEL_NAME=Qwen/Qwen3-14B GPU=A100-80GB modal deploy serving/vllm_server.py

Requests need the bearer token stored in the Modal secret "vllm-api-key"
(key VLLM_API_KEY). Create it once with:
    modal secret create vllm-api-key VLLM_API_KEY=<random-token>
"""
import os
import subprocess

import modal

MODEL_NAME = os.environ.get("MODEL_NAME", "Qwen/Qwen3-8B")
GPU = os.environ.get("GPU", "L40S")
MAX_MODEL_LEN = int(os.environ.get("MAX_MODEL_LEN", "16384"))
SCALEDOWN_MINUTES = int(os.environ.get("SCALEDOWN_MINUTES", "5"))
MAX_CONTAINERS = int(os.environ.get("MAX_CONTAINERS", "3"))
VLLM_PORT = 8000

image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install("vllm==0.35.0", "huggingface_hub")
    .env({"VLLM_MODEL": MODEL_NAME})
)

# Cache weights and compiled kernels between cold starts.
hf_cache = modal.Volume.from_name("hf-cache", create_if_missing=True)
vllm_cache = modal.Volume.from_name("vllm-cache", create_if_missing=True)

app = modal.App(os.environ.get("APP_NAME", "trialgpt-vllm"))


@app.function(
    image=image,
    gpu=GPU,
    secrets=[modal.Secret.from_name("vllm-api-key")],
    volumes={"/root/.cache/huggingface": hf_cache, "/root/.cache/vllm": vllm_cache},
    scaledown_window=SCALEDOWN_MINUTES * 60,
    max_containers=MAX_CONTAINERS,
    timeout=60 * 60,
)
@modal.concurrent(max_inputs=64, target_inputs=48)
@modal.web_server(port=VLLM_PORT, startup_timeout=20 * 60)
def serve():
    cmd = [
        "vllm", "serve", os.environ["VLLM_MODEL"],
        "--served-model-name", os.environ["VLLM_MODEL"],
        "--host", "0.0.0.0",
        "--port", str(VLLM_PORT),
        "--dtype", "bfloat16",
        "--max-model-len", str(MAX_MODEL_LEN),
        "--gpu-memory-utilization", "0.90",
        "--max-num-seqs", "64",
        "--enable-prefix-caching",
        "--api-key", os.environ["VLLM_API_KEY"],
    ]
    print(" ".join(c if c != os.environ["VLLM_API_KEY"] else "***" for c in cmd))
    subprocess.Popen(cmd)
