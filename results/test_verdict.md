# test verdict (registered rules)

- C2 (full vs react_checker, AC@1): wins 7, losses 4; diff +0.050, Newcombe 95% CI [-0.065, 0.166], exact McNemar p = 0.549, n = 60; needs diff >= 6/60, p < 0.05 and all guards to hold (guards hold): not supported.
- C1 (react_checker vs B2, EV-AC@1): react_checker right alone 43, B2 right alone 0; diff +0.717, Newcombe 95% CI [0.575, 0.803], exact McNemar p = 0.000, n = 60. AC@1 LOWERED (wins - losses = -2).
- C1 (react_checker vs B2-cite, EV-AC@1): react_checker right alone 6, B2-cite right alone 3; diff +0.050, Newcombe 95% CI [-0.052, 0.155], exact McNemar p = 0.508, n = 60. AC@1 LOWERED (wins - losses = -1).
- Guard EV-AC@1: pass (full 56 vs react_checker 53 (tolerance 2)).
- Guard mean tokens: pass (full 33,445 vs 2 x react_checker 57,775).
- Guard p95 time: pass (full 52.3 s (cap 300 s)).

| Rule | Status |
|---|---|
| C2 | not supported |
| C1_b2 | reported |
| C1_b2c | reported |
| guard: EV-AC@1 | pass |
| guard: mean tokens | pass |
| guard: p95 time | pass |
