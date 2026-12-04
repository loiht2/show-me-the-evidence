# dev verdict (registered rules)

- R1 (full vs B2, EV-AC@1): wins 18, losses 1, net +17 (needs +2): met; diff +0.567, Newcombe 95% CI [0.330, 0.717], exact McNemar p = 0.000, n = 30.
- R2 (full vs react_checker, AC@1): wins 3, losses 2, net +1 (needs +2): count not met; diff +0.033, Newcombe 95% CI [-0.121, 0.189], exact McNemar p = 1.000, n = 30. The interval contains 0: graph effect not detectable on dev.
- C1 (react_checker vs B2, EV-AC@1): react_checker right alone 16, B2 right alone 0; diff +0.533, Newcombe 95% CI [0.326, 0.670], exact McNemar p = 0.000, n = 30. AC@1 not lowered (wins - losses = +0).
- C1 (react_checker vs B2-cite, EV-AC@1): react_checker right alone 1, B2-cite right alone 0; diff +0.033, Newcombe 95% CI [-0.051, 0.126], exact McNemar p = 1.000, n = 30. AC@1 not lowered (wins - losses = +0).
- Guard EV-AC@1: pass (full 25 vs react_checker 24 (tolerance 1)).
- Guard mean tokens: pass (full 32,656 vs 2 x react_checker 54,641).
- Guard p95 time: pass (full 119.2 s (cap 300 s)).

| Rule | Status |
|---|---|
| R1 | met |
| R2 | not met |
| C1_b2 | reported |
| C1_b2c | reported |
| guard: EV-AC@1 | pass |
| guard: mean tokens | pass |
| guard: p95 time | pass |
