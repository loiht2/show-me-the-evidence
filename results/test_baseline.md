# test results (RE2-OB, n = 60)

| Method | AC@1 [95% CI] | EV-AC@1 [95% CI] | AC@3 | Abstain | p95 time (s) | Tokens / incident | Skipped |
|---|---|---|---|---|---|---|---|
| baro/baro | 0.15 (9/60) [0.08, 0.26] | n/a | 0.88 | 0 | 0.1 | — | 0 |
| mmbaro/mmbaro | 0.18 (11/60) [0.11, 0.30] | n/a | 0.88 | 0 | 0.1 | — | 0 |
| b2_cite/gemini-3.1-flash-lite | 0.88 (14/16) [0.64, 0.97] | 0.81 (13/16) [0.57, 0.93] | 0.88 | 0 | 58.4 | 22,912 | 44 |
| react_checker/gemini-3.1-flash-lite | 0.88 (53/60) [0.78, 0.94] | 0.88 (53/60) [0.78, 0.94] | 0.90 | 2 | 58.6 | 28,887 | 0 |
| full/gemini-3.1-flash-lite | 0.93 (56/60) [0.84, 0.97] | 0.93 (56/60) [0.84, 0.97] | 0.93 | 0 | 52.3 | 33,445 | 0 |

## AC@1 by fault

| Method | cpu | delay | disk | loss | mem | socket |
|---|---|---|---|---|---|---|
| baro/baro | 0/10 | 0/10 | 2/10 | 4/10 | 3/10 | 0/10 |
| mmbaro/mmbaro | 0/10 | 0/10 | 1/10 | 5/10 | 5/10 | 0/10 |
| b2_cite/gemini-3.1-flash-lite | 2/3 | 2/3 | — | 4/4 | 1/1 | 5/5 |
| react_checker/gemini-3.1-flash-lite | 8/10 | 9/10 | 10/10 | 7/10 | 10/10 | 9/10 |
| full/gemini-3.1-flash-lite | 8/10 | 8/10 | 10/10 | 10/10 | 10/10 | 10/10 |

## AC@1 by hop

| Method | 1 | 2 |
|---|---|---|
| baro/baro | 5/48 | 4/12 |
| mmbaro/mmbaro | 7/48 | 4/12 |
| b2_cite/gemini-3.1-flash-lite | 11/12 | 3/4 |
| react_checker/gemini-3.1-flash-lite | 43/48 | 10/12 |
| full/gemini-3.1-flash-lite | 45/48 | 11/12 |

## Paired comparisons

- react_checker vs b2_cite (AC@1): diff +0.00, Newcombe 95% CI [-0.21, 0.21], exact McNemar p = 1.000, only react_checker right / only b2_cite right = 1/1, n = 16
- react_checker vs b2_cite (EV-AC@1): diff +0.06, Newcombe 95% CI [-0.17, 0.29], exact McNemar p = 1.000, only react_checker right / only b2_cite right = 2/1, n = 16
- full vs react_checker (AC@1): diff +0.05, Newcombe 95% CI [-0.06, 0.17], exact McNemar p = 0.549, only full right / only react_checker right = 7/4, n = 60
- full vs react_checker (EV-AC@1): diff +0.05, Newcombe 95% CI [-0.06, 0.17], exact McNemar p = 0.549, only full right / only react_checker right = 7/4, n = 60

McNemar mmbaro/mmbaro vs BARO (AC@1): only mmbaro/mmbaro right = 3, only BARO right = 1, p = 0.625

McNemar b2_cite/gemini-3.1-flash-lite vs BARO (AC@1): only b2_cite/gemini-3.1-flash-lite right = 13, only BARO right = 0, p = 0.000

McNemar react_checker/gemini-3.1-flash-lite vs BARO (AC@1): only react_checker/gemini-3.1-flash-lite right = 45, only BARO right = 1, p = 0.000

McNemar full/gemini-3.1-flash-lite vs BARO (AC@1): only full/gemini-3.1-flash-lite right = 47, only BARO right = 0, p = 0.000
