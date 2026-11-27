# dev results (RE2-OB, n = 30)

| Method | AC@1 [95% CI] | EV-AC@1 [95% CI] | AC@3 | Abstain | p95 time (s) | Tokens / incident | Skipped |
|---|---|---|---|---|---|---|---|
| b2/gemini-3.1-flash-lite | 0.80 (24/30) [0.63, 0.90] | 0.27 (8/30) [0.14, 0.44] | 0.87 | 0 | 147.4 | 23,444 | 0 |
| b2/hosted_vllm_qwen3-8b | 0.13 (4/30) [0.05, 0.30] | 0.07 (2/30) [0.02, 0.21] | 0.13 | 26 | 167.5 | 137,005 | 0 |
| baro/baro | 0.13 (4/30) [0.05, 0.30] | n/a | 0.87 | 0 | 0.1 | — | 0 |
| react_checker/gemini-3.1-flash-lite | 0.80 (24/30) [0.63, 0.90] | 0.80 (24/30) [0.63, 0.90] | 0.87 | 0 | 246.6 | 27,320 | 0 |

## AC@1 by fault

| Method | cpu | delay | disk | loss | mem | socket |
|---|---|---|---|---|---|---|
| b2/gemini-3.1-flash-lite | 5/5 | 3/5 | 5/5 | 4/5 | 4/5 | 3/5 |
| b2/hosted_vllm_qwen3-8b | 0/5 | 0/5 | 1/5 | 2/5 | 0/5 | 1/5 |
| baro/baro | 0/5 | 0/5 | 0/5 | 2/5 | 2/5 | 0/5 |
| react_checker/gemini-3.1-flash-lite | 5/5 | 3/5 | 5/5 | 4/5 | 4/5 | 3/5 |

## AC@1 by hop

| Method | 1 | 2 |
|---|---|---|
| b2/gemini-3.1-flash-lite | 18/24 | 6/6 |
| b2/hosted_vllm_qwen3-8b | 3/24 | 1/6 |
| baro/baro | 3/24 | 1/6 |
| react_checker/gemini-3.1-flash-lite | 18/24 | 6/6 |

McNemar b2/gemini-3.1-flash-lite vs BARO (AC@1): only b2/gemini-3.1-flash-lite right = 21, only BARO right = 1, p = 0.000

McNemar b2/hosted_vllm_qwen3-8b vs BARO (AC@1): only b2/hosted_vllm_qwen3-8b right = 3, only BARO right = 3, p = 1.000

McNemar react_checker/gemini-3.1-flash-lite vs BARO (AC@1): only react_checker/gemini-3.1-flash-lite right = 21, only BARO right = 1, p = 0.000
