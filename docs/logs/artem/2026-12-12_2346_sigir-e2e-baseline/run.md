# sigir-e2e-baseline

- Run folder: `docs/logs/artem/2026-12-12_2346_sigir-e2e-baseline`
- Agent: artem | Started (UTC): 2026-12-12T23:46:19+00:00 | Status: ok
- Proposed by: human:Artem
- Journal entry: see docs/artem_journal.md (entry id = ARTEM-<run folder date+time>)
- Code: artems-branch @ fbf762d
- Cohort / patients: sigir / all

## Hypothesis (written before the run)
Full paper pipeline with Qwen3-8B bf16 and our own retrieval (top 50) reaches NDCG@10 around 0.5-0.6 on sigir (end-to-end, unlabeled=0); retrieval recall@50 of relevant trials ~0.6.

## Changes to the pipeline and why
First run of `fullpipe` (artems-branch): the whole paper pipeline connected in code, nothing read from `id2queries.json` or `retrieved_trials.json` (proposed by human:Artem).
- Model swapped from GPT-4 to Qwen3-8B bf16 on vLLM/Modal, thinking off, temperature 0 (human:Artem).
- Retrieval method as in the paper (BM25 + MedCPT, RRF k=20, N=2000, condition weight 1/(i+1)); top 50 per patient sent to matching, the rest kept below in retrieval order (llm:Artem's Claude).
- Bug fix: `diseases_list`/`drugs_list` are strings in corpus.jsonl and were joined character by character; parsed into lists (llm:Artem's Claude).
- Answer caps: keywords 2048, matching 4096, aggregation 2048 tokens; one retry when the JSON does not parse (llm:Artem's Claude).

## Result
- End-to-end NDCG@10 **0.342**, P@10 0.348 (unlabeled retrieved trials count as 0, ideal from all judged trials).
- Pool definition (judged trials only, as Sasha's evaluate.py): NDCG@10 0.514, P@10 0.507.
- Retrieval recall of label>=1 trials: @10 0.19, @50 0.56, @100 0.71, @200 0.84, @2000 0.985.
- 2,900 pairs, 25 with an unparsable matching answer (23 exclusion, all cut at 4096 tokens), 11.5M input / 4.6M output tokens, 27 min matching at 1.8 pairs/s.
- No earlier run to compare with; first end-to-end number.

## Conclusion
baseline: end-to-end NDCG@10 0.342 (pool 0.514); retrieval recall@50 0.56 limits it
