# Registration: reworded claims and decision rules

Registered on 4 Dec 2026 (KST); the thresholds were chosen on the evening of 3 Dec. This file is committed and pushed **before any run of the full agent**. The commit timestamp on GitHub is the registration time.

**Context:** the second rule below was added **after seeing the checker ablation on the development set** (27 Nov results: ReAct + checker EV-AC@1 = AC@1 = 24/30). The original rule is kept unchanged next to it.

## 1. Claims (replace the single headline of the proposal)

EV-AC@1 can never exceed AC@1. ReAct + checker already has EV-AC@1 = AC@1 on dev, so one headline about "+10 pp EV-AC@1" would mean different things for different baselines. It is split into two claims:

- **C1 (checker → grounding).** With the checker in the loop, EV-AC@1 rises above plain ReAct without lowering plain AC@1. The plain ReAct comparisons are B2 and B2-cite. B2-cite is the fair baseline: its prompt and output schema require citations, but it has no checker loop. C1 is shown on dev and confirmed once on test.
- **C2 (graph → diagnosis).** The full agent (graph + checker) raises **plain AC@1** above ReAct + checker. **This is the primary comparison on the 60 sealed test incidents.**

## 2. Decision rules on the development set (30 incidents)

- **R1 (original, registered 18 Nov, unchanged):** full agent ≥ B2 + 2/30 on EV-AC@1.
- **R2 (added 4 Dec, after the checker ablation):** full agent vs ReAct + checker on plain AC@1, paired by incident.
  - **Count:** wins − losses ≥ +2.
  - **Always reported:** the Newcombe paired 95% interval for the difference and the exact McNemar p.
  - **Not decided on the count alone:** with n = 30, +2 is below run-to-run noise. If the interval contains 0, the graph's effect is reported as "not detectable on dev", whatever the count.
- **No-harm guards (full agent vs ReAct + checker):**
  - EV-AC@1 not lower by more than 1/30 on dev, or 2/60 on test;
  - mean tokens per incident ≤ 2×;
  - p95 time to diagnosis ≤ 300 s.

## 3. Success rule on the test set (60 sealed incidents)

- **C2 holds if** full agent − ReAct + checker on plain AC@1 is **≥ +6/60** and the **exact McNemar p < 0.05**. For example, 6 wins and 0 losses give p ≈ 0.03, while 6 wins and 3 losses do not.
- The Newcombe paired 95% interval is always reported.
- The guards above must hold.
- C1 is reported with the same statistics against both B2 and B2-cite.

## 4. Frozen configuration

| Item | Value |
| --- | --- |
| Main model (all LLM methods) | `gemini-3.1-flash-lite` (stable version string "3.1-flash-lite-05-2026"; the served version is recorded per run), temperature 0 |
| Prompts | `react-v1` (B2, ReAct + checker), `react-v1-cite` (B2-cite), `graph-v1` (full agent) |
| Tools | results ≤ 6,000 characters; ≤ 15 tool calls per incident; `max_llm_calls` 40 |
| Checker | four tests; direction threshold 10%; one retry with feedback, then "insufficient evidence" |
| Graph | *calls* edges from `*_ADDR` env vars in the Online Boutique v0.9.0 manifest; not from traces |
| Non-LLM baselines | BARO (metrics) and multi-source BARO (metrics, logs, traces) via RCAEval 1.12.3 |
| Rule | no model, prompt or setting changes after the test runs start |

## 5. Limitations stated in advance

- Dev and test are repetitions of the same 30 service × fault pairs, so the test set is not independent of the development set.
- All RE2 faults are telemetry-only.
- The hop-2 slice is a single service (emailservice, 6 dev incidents), so hop is confounded with service. No conclusion is drawn from hop 2.
- The 12 hand labels that validate the checker were designed by the author; a larger automatic stress test follows after the freeze.
- Qwen3-8B produced no parseable answer in 26 of 30 dev runs, a harness failure. It is reported in an appendix only.
