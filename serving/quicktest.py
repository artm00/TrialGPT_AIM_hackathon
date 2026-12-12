"""Quick test of the Modal vLLM endpoint + TrialGPT matching on a few SIGIR pairs.

Usage (from repo root):
    .venv/bin/python serving/quicktest.py [n_patients] [trials_per_patient]
Reads VLLM_API_KEY from .env.modal. Writes results/quicktest_matching_sigir.json.
"""
import json, os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = os.getenv("MODAL_VLLM_URL", "https://artem-sp28--trialgpt-vllm-serve.us-east.modal.run")
MODEL = os.getenv("MODEL_NAME", "Qwen/Qwen3-8B")

for line in open(os.path.join(ROOT, ".env.modal")):
    k, _, v = line.strip().partition("=")
    if k: os.environ.setdefault(k, v)
os.environ["OPENAI_BASE_URL"] = URL + "/v1"
os.environ["OPENAI_API_KEY"] = os.environ["VLLM_API_KEY"]

import requests
print("Waiting for server (cold start can take a few minutes)...")
t0 = time.time()
while True:
    try:
        r = requests.get(URL + "/v1/models", headers={"Authorization": f"Bearer {os.environ['VLLM_API_KEY']}"}, timeout=600)
        if r.ok:
            print(f"Up after {time.time()-t0:.0f}s:", [m["id"] for m in r.json()["data"]]); break
        print("status", r.status_code)
    except Exception as e:
        print("not ready:", type(e).__name__)
    time.sleep(10)

sys.path.insert(0, os.path.join(ROOT, "trialgpt_matching"))
import nltk
nltk.download("punkt", quiet=True); nltk.download("punkt_tab", quiet=True)
from nltk.tokenize import sent_tokenize
from TrialGPT import client, trialgpt_matching

t = time.time()
resp = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": "Reply with exactly: pong"}],
                                      temperature=0, extra_body={"chat_template_kwargs": {"enable_thinking": False}})
print(f"Hello test ({time.time()-t:.1f}s):", resp.choices[0].message.content.strip())

n_pat = int(sys.argv[1]) if len(sys.argv) > 1 else 2
n_trial = int(sys.argv[2]) if len(sys.argv) > 2 else 2
data = json.load(open(os.path.join(ROOT, "dataset/sigir/retrieved_trials.json")))
out = {}
for inst in data[:n_pat]:
    sents = sent_tokenize(inst["patient"])
    sents.append("The patient will provide informed consent, and will comply with the trial protocol without any practical issues.")
    patient = "\n".join(f"{i}. {s}" for i, s in enumerate(sents))
    for label in ["2", "0"]:  # one eligible-labelled and one excluded-labelled trial per patient
        for trial in inst.get(label, [])[: max(1, n_trial // 2)]:
            t = time.time()
            res = trialgpt_matching(trial, patient, MODEL)
            ok = all(isinstance(res[k], dict) for k in res)
            print(f"patient {inst['patient_id']} trial {trial['NCTID']} (gold label {label}): "
                  f"{time.time()-t:.1f}s, parsed_json={ok}, n_inc={len(res['inclusion']) if ok else '?'}, n_exc={len(res['exclusion']) if ok else '?'}")
            out.setdefault(inst["patient_id"], {}).setdefault(label, {})[trial["NCTID"]] = res
os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
json.dump(out, open(os.path.join(ROOT, "results/quicktest_matching_sigir.json"), "w"), indent=2)
print("Saved results/quicktest_matching_sigir.json")
