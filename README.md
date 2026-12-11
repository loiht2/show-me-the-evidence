# Show Me the Evidence: evidence-checked root-cause diagnosis with Google ADK

Term project for the Machine Learning & AI course (Fall 2026).

**Question:** when an LLM agent names the root cause of a microservice incident, do the pieces of evidence it cites actually exist and say what it claims? This repository builds the baselines, the scorer and the evidence checker, and evaluates them on [RCAEval](https://github.com/phamquiluan/RCAEval) RE2-OB: 90 incidents in Online Boutique with metrics, logs and traces.

## How it works

```
blind case (RCAEval task view, labels kept apart)
   └─ Snapshot.measure()  ← one before/after rule, shared by tools and checker
        ├─ tools: scan_metric_anomalies · query_metrics · get_logs · get_traces
        │     every result = numbered evidence items (E1, E2, …): component, signal, window, before, after, direction
        ├─ agent (Google ADK LlmAgent) → RootCauseReport: top-3 services, each with cited evidence IDs
        └─ checker: exists · in_window · component · direction  (re-derived from the raw snapshot)
scorer: AC@1, AC@3, EV-AC@1 (top-1 correct AND all its citations pass), Wilson 95% CI, exact McNemar, slices
```

| Method | What it is |
| --- | --- |
| BARO | RCAEval's reference statistical method (metrics only) |
| Multi-source BARO | BARO on metrics plus log and trace time series, windowed as in RCAEval's `main.py` |
| B2 · plain ReAct | ADK `LlmAgent` with the four tools, structured output, no graph, no checker |
| B2-cite | B2 with a prompt and output schema that require at least one citation per candidate, no checker |
| ReAct + checker | B2 plus the checker in the loop: one retry with its feedback, then "insufficient evidence" |
| Full agent | ReAct + checker plus `get_neighbors` over the service call graph |

## Registration, freeze and results

- Claims and decision rules, registered before the full agent ran: [`prereg/2026-12-04-claims-and-decision-rules.md`](prereg/2026-12-04-claims-and-decision-rules.md).
- Code freeze: tag `freeze-2026-12-04`, details in [`splits/FROZEN`](splits/FROZEN). One model for every method: `gemini-3.1-flash-lite`, temperature 0.
- Dev results: [`results/dev_baseline.md`](results/dev_baseline.md); rules applied mechanically: [`results/dev_verdict.md`](results/dev_verdict.md) (`scripts/verdict.py`).
- BARO configuration check against RCAEval's own pipeline: [`results/baro_check.md`](results/baro_check.md).
- Checker stress test (planted errors, threshold sweep): [`results/checker_stress.md`](results/checker_stress.md).
- LLM runs go through `scripts/run_queue.sh <method> <split>`, which holds one lock and retries provider errors without changing the model.

## Reproduce

```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
# 1. data: RE2-OB.zip (1.1 GB) from https://zenodo.org/records/14590730, extracted to data/RE2/RE2-OB
mkdir -p data/RE2 && curl -L -o RE2-OB.zip "https://zenodo.org/records/14590730/files/RE2-OB.zip?download=1" \
  && unzip -q RE2-OB.zip -d data/RE2 && rm RE2-OB.zip
# 2. blind export, dev/test split, test-set seal, leakage audit
PATH=$PWD/.venv/bin:$PATH .venv/bin/python scripts/prepare_data.py
# 3. run methods on the dev split (resumable)
.venv/bin/python scripts/run_method.py --method baro
export EVRCA_CREDENTIALS=/path/to/file/with/gemini/key   # or GOOGLE_API_KEY=...
.venv/bin/python scripts/run_method.py --method b2 --model gemini-3.1-flash-lite
VLLM_API_BASE=http://127.0.0.1:8000/v1 .venv/bin/python scripts/run_method.py --method b2 --model hosted_vllm/qwen3-8b
# 4. score -> results/dev_baseline.{md,json}; cross-check with RCAEval's evaluator
.venv/bin/python scripts/score.py
.venv/bin/rcaeval-agent evaluate --answers data/agent_tasks/re2-ob.dev.answers.jsonl \
  --predictions runs/baro/baro/predictions.jsonl
# 5. robustness analyses of the checker (after the test runs; no model calls, ~20 min)
#    -> results/review_analyses.{md,json}
.venv/bin/python scripts/review_analyses.py
#    why the call graph adds little -> results/graph_analysis.{md,json} (~2 min)
.venv/bin/python scripts/graph_analysis.py
# 6. demo: replay one recorded run and re-check its citations (no model calls, ~5 s)
.venv/bin/python scripts/demo_replay.py re2-ob-0037 --method full   # add --step to pause between steps
# tests
.venv/bin/pytest -q
```

The test split (`splits/test.txt`, sealed by `splits/test.sha256`) stayed closed until the code freeze; `run_method.py --split test` refuses to run without `splits/FROZEN`, which was written at the freeze.

## Layout

`src/evrca/`: `snapshot.py` (replay), `tools.py` (collector), `checker.py`, `scorer.py`, `stats.py`, `graph.py` (call graph from Deployment `*_ADDR` env vars), `agents.py` / `runner.py` (ADK), `baro.py`. `scripts/`: data preparation, runs, scoring, checker labelling, robustness and graph analyses, demo replay. `runs/`: every incident's report, evidence log, tool trajectory and token usage. `results/`: tables.

## Licences

Code: licence not chosen yet. RE2 data: CC BY 4.0 (Zenodo record 14590730); RCAEval code: MIT; Online Boutique manifest (`testbeds/online-boutique/`): Apache-2.0.
