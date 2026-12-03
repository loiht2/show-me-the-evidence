# BARO configuration check (4 Dec 2026)

Question (Prof. Cho, 3 Dec): BARO's AC@1 of 0.13 on the 30 dev incidents looks low for RCAEval's reference method. Is it mis-configured?

| Check | Result |
| --- | --- |
| Published RE2-OB number to compare with | None. The RCAEval paper (arXiv 2412.17015) reports its RE2 results table for Train Ticket only; there BARO's average AC@1 is 0.67 and Avg@5 is 0.80. |
| RCAEval's own pipeline (`main.py --method baro --dataset re2-ob`, defaults: `--length 20`, i.e. ±10 min), RCAEval source at commit 3c3e25f | AC@1 13/90 = 0.14 (dev: 4/30 = 0.13); AC@3 0.88; Avg@5 by fault: CPU 0.64, MEM 0.87, DISK 0.81, SOCKET 0.67, DELAY 0.67, LOSS 0.80 |
| Same for multi-source BARO (`--method mmbaro`: metrics, logs, traces) | AC@1 15/90 = 0.17 (dev: 4/30 = 0.13); AC@3 0.88; Avg@5: CPU 0.65, MEM 0.89, DISK 0.80, SOCKET 0.71, DELAY 0.67, LOSS 0.81 |
| Our wrappers vs `main.py` on the 30 dev incidents | identical top-5 service ranking in 30/30 (BARO) and 30/30 (multi-source BARO) |
| Why AC@1 is low | BARO ranks `redis` (the cart cache, never an injected service in RE2-OB) first in 26 of 30 dev incidents. Its metrics move in every incident, so the true service usually comes 2nd or 3rd (AC@3 0.87). |

**Conclusion:** BARO is run with RCAEval's default settings and all signals, and matches RCAEval's own pipeline exactly. Its low AC@1 on RE2-OB is a property of the method on this system, not a configuration error. Both BARO and multi-source BARO are reported.
