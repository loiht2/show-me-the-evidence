# Run-to-run variation on dev (n = 30, temperature 0)

| Method | Repeat | Scored | AC@1 | EV-AC@1 |
|---|---|---|---|---|
| react_checker | r0 | 30 | 24 | 24 |
| react_checker | r1 | 30 | 23 | 23 |
| react_checker | r2 | 30 | 23 | 23 |
| full | r0 | 30 | 25 | 25 |
| full | r1 | 30 | 25 | 25 |
| full | r2 | 21 | 18 | 18 |

- react_checker (runs r0, r1, r2): the top-1 answer changes in 1 of the 30 incidents scored in every run (re2-ob-0065); correctness changes in 1.
- full (runs r0, r1, r2): the top-1 answer changes in 0 of the 21 incidents scored in every run (none); correctness changes in 0.

Full agent vs ReAct + checker on AC@1, same repeat index:

- r0: n = 30, wins 3, losses 2, net +1, Newcombe 95% CI [-0.121, 0.189], exact McNemar p = 1.000
- r1: n = 30, wins 3, losses 1, net +2, Newcombe 95% CI [-0.069, 0.208], exact McNemar p = 0.625
- r2: n = 21, wins 2, losses 1, net +1, Newcombe 95% CI [-0.130, 0.230], exact McNemar p = 1.000
