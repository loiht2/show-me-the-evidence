# dev results (RE2-OB, n = 30)

| Method | AC@1 [95% CI] | EV-AC@1 [95% CI] | AC@3 | Abstain | p95 time (s) | Tokens / incident | Skipped |
|---|---|---|---|---|---|---|---|
| baro/baro | 0.13 (4/30) [0.05, 0.30] | n/a | 0.87 | 0 | 0.1 | — | 0 |
| mmbaro/mmbaro | 0.13 (4/30) [0.05, 0.30] | n/a | 0.87 | 0 | 0.1 | — | 0 |
| b2/gemini-3.1-flash-lite | 0.80 (24/30) [0.63, 0.90] | 0.27 (8/30) [0.14, 0.44] | 0.87 | 0 | 147.4 | 23,444 | 0 |
| b2_cite/gemini-3.1-flash-lite | 0.80 (24/30) [0.63, 0.90] | 0.77 (23/30) [0.59, 0.88] | 0.97 | 0 | 320.9 | 23,507 | 0 |
| react_checker/gemini-3.1-flash-lite | 0.80 (24/30) [0.63, 0.90] | 0.80 (24/30) [0.63, 0.90] | 0.87 | 0 | 246.6 | 27,320 | 0 |
| full/gemini-3.1-flash-lite | 0.83 (25/30) [0.66, 0.93] | 0.83 (25/30) [0.66, 0.93] | 0.83 | 0 | 119.2 | 32,656 | 0 |

## Appendix (not part of the comparison)

| Method | AC@1 [95% CI] | EV-AC@1 [95% CI] | AC@3 | Abstain | p95 time (s) | Tokens / incident | Skipped |
|---|---|---|---|---|---|---|---|
| b2/hosted_vllm_qwen3-8b (harness failure: 26/30 unparseable answers) | 0.13 (4/30) [0.05, 0.30] | 0.07 (2/30) [0.02, 0.21] | 0.13 | 26 | 167.5 | 137,005 | 0 |

## AC@1 by fault

| Method | cpu | delay | disk | loss | mem | socket |
|---|---|---|---|---|---|---|
| baro/baro | 0/5 | 0/5 | 0/5 | 2/5 | 2/5 | 0/5 |
| mmbaro/mmbaro | 0/5 | 0/5 | 0/5 | 2/5 | 2/5 | 0/5 |
| b2/gemini-3.1-flash-lite | 5/5 | 3/5 | 5/5 | 4/5 | 4/5 | 3/5 |
| b2_cite/gemini-3.1-flash-lite | 5/5 | 3/5 | 5/5 | 4/5 | 4/5 | 3/5 |
| react_checker/gemini-3.1-flash-lite | 5/5 | 3/5 | 5/5 | 4/5 | 4/5 | 3/5 |
| full/gemini-3.1-flash-lite | 5/5 | 4/5 | 5/5 | 3/5 | 4/5 | 4/5 |

## AC@1 by hop

| Method | 1 | 2 |
|---|---|---|
| baro/baro | 3/24 | 1/6 |
| mmbaro/mmbaro | 3/24 | 1/6 |
| b2/gemini-3.1-flash-lite | 18/24 | 6/6 |
| b2_cite/gemini-3.1-flash-lite | 18/24 | 6/6 |
| react_checker/gemini-3.1-flash-lite | 18/24 | 6/6 |
| full/gemini-3.1-flash-lite | 20/24 | 5/6 |

## Paired comparisons

- react_checker vs b2 (AC@1): diff +0.00, Newcombe 95% CI [-0.07, 0.07], exact McNemar p = 1.000, only react_checker right / only b2 right = 0/0, n = 30
- react_checker vs b2 (EV-AC@1): diff +0.53, Newcombe 95% CI [0.33, 0.67], exact McNemar p = 0.000, only react_checker right / only b2 right = 16/0, n = 30
- react_checker vs b2_cite (AC@1): diff +0.00, Newcombe 95% CI [-0.07, 0.07], exact McNemar p = 1.000, only react_checker right / only b2_cite right = 0/0, n = 30
- react_checker vs b2_cite (EV-AC@1): diff +0.03, Newcombe 95% CI [-0.05, 0.13], exact McNemar p = 1.000, only react_checker right / only b2_cite right = 1/0, n = 30
- full vs react_checker (AC@1): diff +0.03, Newcombe 95% CI [-0.12, 0.19], exact McNemar p = 1.000, only full right / only react_checker right = 3/2, n = 30
- full vs react_checker (EV-AC@1): diff +0.03, Newcombe 95% CI [-0.12, 0.19], exact McNemar p = 1.000, only full right / only react_checker right = 3/2, n = 30
- full vs b2 (AC@1): diff +0.03, Newcombe 95% CI [-0.12, 0.19], exact McNemar p = 1.000, only full right / only b2 right = 3/2, n = 30
- full vs b2 (EV-AC@1): diff +0.57, Newcombe 95% CI [0.33, 0.72], exact McNemar p = 0.000, only full right / only b2 right = 18/1, n = 30

McNemar mmbaro/mmbaro vs BARO (AC@1): only mmbaro/mmbaro right = 0, only BARO right = 0, p = 1.000

McNemar b2/gemini-3.1-flash-lite vs BARO (AC@1): only b2/gemini-3.1-flash-lite right = 21, only BARO right = 1, p = 0.000

McNemar b2_cite/gemini-3.1-flash-lite vs BARO (AC@1): only b2_cite/gemini-3.1-flash-lite right = 21, only BARO right = 1, p = 0.000

McNemar react_checker/gemini-3.1-flash-lite vs BARO (AC@1): only react_checker/gemini-3.1-flash-lite right = 21, only BARO right = 1, p = 0.000

McNemar full/gemini-3.1-flash-lite vs BARO (AC@1): only full/gemini-3.1-flash-lite right = 23, only BARO right = 2, p = 0.000
