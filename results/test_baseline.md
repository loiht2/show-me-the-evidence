# test results (RE2-OB, n = 60)

| Method | AC@1 [95% CI] | EV-AC@1 [95% CI] | AC@3 | Abstain | p95 time (s) | Tokens / incident | Skipped |
|---|---|---|---|---|---|---|---|
| baro/baro | 0.15 (9/60) [0.08, 0.26] | n/a | 0.88 | 0 | 0.1 | — | 0 |
| mmbaro/mmbaro | 0.18 (11/60) [0.11, 0.30] | n/a | 0.88 | 0 | 0.1 | — | 0 |
| b2/gemini-3.1-flash-lite | 0.94 (31/33) [0.80, 0.98] | 0.21 (7/33) [0.11, 0.38] | 0.94 | 0 | 126.2 | 22,123 | 27 |
| b2_cite/gemini-3.1-flash-lite | 0.90 (54/60) [0.80, 0.95] | 0.83 (50/60) [0.72, 0.91] | 0.92 | 0 | 198.5 | 23,888 | 0 |
| react_checker/gemini-3.1-flash-lite | 0.88 (53/60) [0.78, 0.94] | 0.88 (53/60) [0.78, 0.94] | 0.90 | 2 | 58.6 | 28,887 | 0 |
| full/gemini-3.1-flash-lite | 0.93 (56/60) [0.84, 0.97] | 0.93 (56/60) [0.84, 0.97] | 0.93 | 0 | 52.3 | 33,445 | 0 |

## AC@1 by fault

| Method | cpu | delay | disk | loss | mem | socket |
|---|---|---|---|---|---|---|
| baro/baro | 0/10 | 0/10 | 2/10 | 4/10 | 3/10 | 0/10 |
| mmbaro/mmbaro | 0/10 | 0/10 | 1/10 | 5/10 | 5/10 | 0/10 |
| b2/gemini-3.1-flash-lite | 4/5 | 4/4 | 5/5 | 6/6 | 4/5 | 8/8 |
| b2_cite/gemini-3.1-flash-lite | 9/10 | 7/10 | 10/10 | 9/10 | 9/10 | 10/10 |
| react_checker/gemini-3.1-flash-lite | 8/10 | 9/10 | 10/10 | 7/10 | 10/10 | 9/10 |
| full/gemini-3.1-flash-lite | 8/10 | 8/10 | 10/10 | 10/10 | 10/10 | 10/10 |

## AC@1 by hop

| Method | 1 | 2 |
|---|---|---|
| baro/baro | 5/48 | 4/12 |
| mmbaro/mmbaro | 7/48 | 4/12 |
| b2/gemini-3.1-flash-lite | 24/26 | 7/7 |
| b2_cite/gemini-3.1-flash-lite | 43/48 | 11/12 |
| react_checker/gemini-3.1-flash-lite | 43/48 | 10/12 |
| full/gemini-3.1-flash-lite | 45/48 | 11/12 |

## Paired comparisons

- react_checker vs b2 (AC@1): diff -0.06, Newcombe 95% CI [-0.21, 0.07], exact McNemar p = 0.625, only react_checker right / only b2 right = 1/3, n = 33
- react_checker vs b2 (EV-AC@1): diff +0.67, Newcombe 95% CI [0.46, 0.78], exact McNemar p = 0.000, only react_checker right / only b2 right = 22/0, n = 33
- react_checker vs b2_cite (AC@1): diff -0.02, Newcombe 95% CI [-0.12, 0.09], exact McNemar p = 1.000, only react_checker right / only b2_cite right = 4/5, n = 60
- react_checker vs b2_cite (EV-AC@1): diff +0.05, Newcombe 95% CI [-0.05, 0.16], exact McNemar p = 0.508, only react_checker right / only b2_cite right = 6/3, n = 60
- full vs react_checker (AC@1): diff +0.05, Newcombe 95% CI [-0.06, 0.17], exact McNemar p = 0.549, only full right / only react_checker right = 7/4, n = 60
- full vs react_checker (EV-AC@1): diff +0.05, Newcombe 95% CI [-0.06, 0.17], exact McNemar p = 0.549, only full right / only react_checker right = 7/4, n = 60
- full vs b2 (AC@1): diff +0.00, Newcombe 95% CI [-0.15, 0.15], exact McNemar p = 1.000, only full right / only b2 right = 2/2, n = 33
- full vs b2 (EV-AC@1): diff +0.73, Newcombe 95% CI [0.53, 0.84], exact McNemar p = 0.000, only full right / only b2 right = 24/0, n = 33

McNemar mmbaro/mmbaro vs BARO (AC@1): only mmbaro/mmbaro right = 3, only BARO right = 1, p = 0.625

McNemar b2/gemini-3.1-flash-lite vs BARO (AC@1): only b2/gemini-3.1-flash-lite right = 27, only BARO right = 0, p = 0.000

McNemar b2_cite/gemini-3.1-flash-lite vs BARO (AC@1): only b2_cite/gemini-3.1-flash-lite right = 45, only BARO right = 0, p = 0.000

McNemar react_checker/gemini-3.1-flash-lite vs BARO (AC@1): only react_checker/gemini-3.1-flash-lite right = 45, only BARO right = 1, p = 0.000

McNemar full/gemini-3.1-flash-lite vs BARO (AC@1): only full/gemini-3.1-flash-lite right = 47, only BARO right = 0, p = 0.000
