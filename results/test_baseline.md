# test results (RE2-OB, n = 60)

| Method | AC@1 [95% CI] | EV-AC@1 [95% CI] | AC@3 | Abstain | p95 time (s) | Tokens / incident | Skipped |
|---|---|---|---|---|---|---|---|
| baro/baro | 0.15 (9/60) [0.08, 0.26] | n/a | 0.88 | 0 | 0.1 | — | 0 |
| mmbaro/mmbaro | 0.18 (11/60) [0.11, 0.30] | n/a | 0.88 | 0 | 0.1 | — | 0 |
| b2/gemini-3.1-flash-lite | 0.92 (55/60) [0.82, 0.96] | 0.17 (10/60) [0.09, 0.28] | 0.92 | 0 | 123.3 | 23,257 | 0 |
| b2_cite/gemini-3.1-flash-lite | 0.90 (54/60) [0.80, 0.95] | 0.83 (50/60) [0.72, 0.91] | 0.92 | 0 | 198.5 | 23,888 | 0 |
| react_checker/gemini-3.1-flash-lite | 0.88 (53/60) [0.78, 0.94] | 0.88 (53/60) [0.78, 0.94] | 0.90 | 2 | 58.6 | 28,887 | 0 |
| full/gemini-3.1-flash-lite | 0.93 (56/60) [0.84, 0.97] | 0.93 (56/60) [0.84, 0.97] | 0.93 | 0 | 52.3 | 33,445 | 0 |

## AC@1 by fault

| Method | cpu | delay | disk | loss | mem | socket |
|---|---|---|---|---|---|---|
| baro/baro | 0/10 | 0/10 | 2/10 | 4/10 | 3/10 | 0/10 |
| mmbaro/mmbaro | 0/10 | 0/10 | 1/10 | 5/10 | 5/10 | 0/10 |
| b2/gemini-3.1-flash-lite | 9/10 | 8/10 | 10/10 | 9/10 | 9/10 | 10/10 |
| b2_cite/gemini-3.1-flash-lite | 9/10 | 7/10 | 10/10 | 9/10 | 9/10 | 10/10 |
| react_checker/gemini-3.1-flash-lite | 8/10 | 9/10 | 10/10 | 7/10 | 10/10 | 9/10 |
| full/gemini-3.1-flash-lite | 8/10 | 8/10 | 10/10 | 10/10 | 10/10 | 10/10 |

## AC@1 by hop

| Method | 1 | 2 |
|---|---|---|
| baro/baro | 5/48 | 4/12 |
| mmbaro/mmbaro | 7/48 | 4/12 |
| b2/gemini-3.1-flash-lite | 43/48 | 12/12 |
| b2_cite/gemini-3.1-flash-lite | 43/48 | 11/12 |
| react_checker/gemini-3.1-flash-lite | 43/48 | 10/12 |
| full/gemini-3.1-flash-lite | 45/48 | 11/12 |

## Paired comparisons

- react_checker vs b2 (AC@1): diff -0.03, Newcombe 95% CI [-0.14, 0.07], exact McNemar p = 0.727, only react_checker right / only b2 right = 3/5, n = 60
- react_checker vs b2 (EV-AC@1): diff +0.72, Newcombe 95% CI [0.57, 0.80], exact McNemar p = 0.000, only react_checker right / only b2 right = 43/0, n = 60
- react_checker vs b2_cite (AC@1): diff -0.02, Newcombe 95% CI [-0.12, 0.09], exact McNemar p = 1.000, only react_checker right / only b2_cite right = 4/5, n = 60
- react_checker vs b2_cite (EV-AC@1): diff +0.05, Newcombe 95% CI [-0.05, 0.16], exact McNemar p = 0.508, only react_checker right / only b2_cite right = 6/3, n = 60
- full vs react_checker (AC@1): diff +0.05, Newcombe 95% CI [-0.06, 0.17], exact McNemar p = 0.549, only full right / only react_checker right = 7/4, n = 60
- full vs react_checker (EV-AC@1): diff +0.05, Newcombe 95% CI [-0.06, 0.17], exact McNemar p = 0.549, only full right / only react_checker right = 7/4, n = 60
- full vs b2 (AC@1): diff +0.02, Newcombe 95% CI [-0.09, 0.13], exact McNemar p = 1.000, only full right / only b2 right = 5/4, n = 60
- full vs b2 (EV-AC@1): diff +0.77, Newcombe 95% CI [0.63, 0.85], exact McNemar p = 0.000, only full right / only b2 right = 46/0, n = 60

McNemar mmbaro/mmbaro vs BARO (AC@1): only mmbaro/mmbaro right = 3, only BARO right = 1, p = 0.625

McNemar b2/gemini-3.1-flash-lite vs BARO (AC@1): only b2/gemini-3.1-flash-lite right = 46, only BARO right = 0, p = 0.000

McNemar b2_cite/gemini-3.1-flash-lite vs BARO (AC@1): only b2_cite/gemini-3.1-flash-lite right = 45, only BARO right = 0, p = 0.000

McNemar react_checker/gemini-3.1-flash-lite vs BARO (AC@1): only react_checker/gemini-3.1-flash-lite right = 45, only BARO right = 1, p = 0.000

McNemar full/gemini-3.1-flash-lite vs BARO (AC@1): only full/gemini-3.1-flash-lite right = 47, only BARO right = 0, p = 0.000
