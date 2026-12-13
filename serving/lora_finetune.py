"""LoRA fine-tuning of Qwen3-8B on patient-trial labels, and scoring with vLLM, on Modal.

Data comes from `python -m fullpipe.lora_data` (patient-level 80/20 split of SIGIR + TREC 2021).
Upload it once:   modal volume put lora-runs results/lora/data /data
Train:            modal run --detach serving/lora_finetune.py::train --run-name r16-e1
Score test sets:  modal run serving/lora_finetune.py::score --run-name r16-e1
                  (scores both the untuned base model and base + adapter, same prompt)
Fetch results:    modal volume get lora-runs /runs/r16-e1 results/lora/
"""
import json
import math
import os
import random
import time

import modal

BASE = os.environ.get("BASE_MODEL", "Qwen/Qwen3-8B")

hf_cache = modal.Volume.from_name("hf-cache", create_if_missing=True)
vllm_cache = modal.Volume.from_name("vllm-cache", create_if_missing=True)
runs = modal.Volume.from_name("lora-runs", create_if_missing=True)
VOLS = {"/root/.cache/huggingface": hf_cache, "/lora": runs}

train_image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install("torch==2.9.1", "transformers==4.57.3", "peft==0.18.0", "accelerate==1.12.0", "huggingface_hub")
)
score_image = modal.Image.debian_slim(python_version="3.12").uv_pip_install("vllm==0.35.0", "huggingface_hub")

app = modal.App("trialgpt-lora")


def _read(path, limit=None):
    with open(path) as f:
        rows = [json.loads(l) for l in f]
    return rows[:limit] if limit else rows


@app.function(image=train_image, gpu="H100", volumes=VOLS, timeout=4 * 60 * 60)
def train(run_name: str, epochs: float = 1.0, lr: float = 1e-4, rank: int = 16, alpha: int = 32,
          batch_tokens: int = 12000, accum_examples: int = 16, max_len: int = 4096, limit: int = 0, seed: int = 0,
          data_dir: str = "data"):
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer

    out = f"/lora/runs/{run_name}"
    os.makedirs(out, exist_ok=True)
    random.seed(seed)
    torch.manual_seed(seed)
    tok = AutoTokenizer.from_pretrained(BASE)
    rows = _read(f"/lora/{data_dir}/train.jsonl", limit or None)
    digit = {d: tok.convert_tokens_to_ids(str(d)) for d in (0, 1, 2)}

    # tokenize: loss only on the label digit
    data = []
    for r in rows:
        p = tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True, enable_thinking=False)
        ids = tok(p, add_special_tokens=False).input_ids[: max_len - 1]
        data.append((ids + [digit[r["label"]]], len(ids)))
    print(f"{len(data)} examples, mean len {sum(len(d[0]) for d in data) / len(data):.0f} tokens", flush=True)

    model = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.bfloat16, attn_implementation="sdpa").cuda()
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()
    cfg = LoraConfig(r=rank, lora_alpha=alpha, lora_dropout=0.05, task_type="CAUSAL_LM",
                     target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])
    model = get_peft_model(model, cfg)
    model.print_trainable_parameters()

    def batches(order):
        # group similar lengths, cap tokens per micro-batch
        for i in range(0, len(order), 256):
            chunk = sorted(order[i:i + 256], key=lambda j: len(data[j][0]))
            cur = []
            for j in chunk:
                if cur and (len(cur) + 1) * len(data[j][0]) > batch_tokens:
                    yield cur
                    cur = []
                cur.append(j)
            if cur:
                yield cur

    n_ep = math.ceil(epochs)
    plan = []
    for e in range(n_ep):
        order = list(range(len(data)))
        random.shuffle(order)
        if e == n_ep - 1 and epochs < n_ep:
            order = order[: int(len(order) * (epochs - e))]
        mbs = list(batches(order))
        random.shuffle(mbs)
        plan += mbs
    total_ex = sum(len(b) for b in plan)
    total_steps = max(1, total_ex // accum_examples)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr, weight_decay=0.0)
    warm = max(1, int(0.05 * total_steps))
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / warm) * max(0.0, 0.5 * (1 + math.cos(math.pi * min(1.0, s / total_steps)))))

    model.train()
    log = open(f"{out}/train_log.jsonl", "w")
    seen, step, run_loss, run_n, t0 = 0, 0, 0.0, 0, time.time()
    for mb in plan:
        L = max(len(data[j][0]) for j in mb)
        ids = torch.full((len(mb), L), tok.pad_token_id, dtype=torch.long)
        att = torch.zeros((len(mb), L), dtype=torch.long)
        lab = torch.full((len(mb), L), -100, dtype=torch.long)
        for k, j in enumerate(mb):
            seq, plen = data[j]
            ids[k, : len(seq)] = torch.tensor(seq)
            att[k, : len(seq)] = 1
            lab[k, plen] = seq[plen]
        o = model(input_ids=ids.cuda(), attention_mask=att.cuda(), labels=lab.cuda())
        # HF averages over label tokens in the micro-batch (one per example); scale to per-example sum
        (o.loss * len(mb) / accum_examples).backward()
        run_loss += o.loss.item() * len(mb)
        run_n += len(mb)
        seen += len(mb)
        if seen >= (step + 1) * accum_examples:
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad(set_to_none=True)
            step += 1
            if step % 10 == 0 or step == total_steps:
                rec = {"step": step, "of": total_steps, "examples": seen, "loss": run_loss / run_n,
                       "lr": sched.get_last_lr()[0], "min": (time.time() - t0) / 60}
                print(json.dumps(rec), flush=True)
                log.write(json.dumps(rec) + "\n")
                log.flush()
                run_loss, run_n = 0.0, 0
    model.save_pretrained(f"{out}/adapter")
    json.dump({"base": BASE, "epochs": epochs, "lr": lr, "rank": rank, "alpha": alpha, "accum_examples": accum_examples,
               "batch_tokens": batch_tokens, "max_len": max_len, "examples": len(data), "data_dir": data_dir, "steps": step,
               "minutes": (time.time() - t0) / 60, "seed": seed,
               "versions": {"torch": torch.__version__, "transformers": __import__("transformers").__version__,
                            "peft": __import__("peft").__version__}},
              open(f"{out}/train_config.json", "w"), indent=1)
    runs.commit()
    print("saved", out, flush=True)


@app.function(image=score_image, gpu="L40S", volumes={**VOLS, "/root/.cache/vllm": vllm_cache}, timeout=2 * 60 * 60)
def score(run_name: str, files: str = "test_sigir.jsonl,test_trec2021.jsonl", limit: int = 0, base_only: bool = False,
          data_dir: str = "data"):
    from vllm import LLM, SamplingParams
    from vllm.lora.request import LoRARequest

    out = f"/lora/runs/{run_name}"
    os.makedirs(out, exist_ok=True)
    rank = 16
    cfg_path = f"{out}/adapter/adapter_config.json"
    if os.path.exists(cfg_path):
        rank = json.load(open(cfg_path))["r"]
    llm = LLM(model=BASE, dtype="bfloat16", max_model_len=8192, gpu_memory_utilization=0.90,
              enable_lora=not base_only, max_lora_rank=max(16, rank), enable_prefix_caching=True)
    tok = llm.get_tokenizer()
    digit = {d: tok.convert_tokens_to_ids(str(d)) for d in (0, 1, 2)}
    sp = SamplingParams(max_tokens=1, temperature=0.0, logprobs=20)
    variants = [("base", None)] + ([] if base_only else [("lora", LoRARequest("ft", 1, f"{out}/adapter"))])
    for fn in files.split(","):
        rows = _read(f"/lora/{data_dir}/{fn}", limit or None)
        prompts = [tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True,
                                           enable_thinking=False) for r in rows]
        for name, lreq in variants:
            t0 = time.time()
            res = llm.generate(prompts, sp, lora_request=lreq)
            with open(f"{out}/scores_{name}_{fn}", "w") as f:
                for r, o in zip(rows, res):
                    lp = o.outputs[0].logprobs[0]
                    p = {d: (math.exp(lp[i].logprob) if i in lp else 0.0) for d, i in digit.items()}
                    z = sum(p.values()) or 1.0
                    f.write(json.dumps({"pid": r["pid"], "tid": r["tid"], "label": r["label"],
                                        "p": [p[0] / z, p[1] / z, p[2] / z], "mass": z,
                                        "score": (p[1] + 2 * p[2]) / z}) + "\n")
            print(f"{fn} {name}: {len(rows)} pairs in {time.time() - t0:.0f}s", flush=True)
    runs.commit()
