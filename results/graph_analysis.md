# Why the call graph did not help (no LLM calls)

## A. Static call graph (manifest)

16 calls edges. Candidate services in every brief: 12.

| Service | Hop from frontend | Injected incidents (dev+test) |
|---|---|---|
| frontend | 0 | 0 |
| adservice | 1 | 0 |
| cartservice | 1 | 0 |
| checkoutservice | 1 | 18 |
| currencyservice | 1 | 18 |
| productcatalogservice | 1 | 18 |
| recommendationservice | 1 | 18 |
| shippingservice | 1 | 0 |
| emailservice | 2 | 18 |
| paymentservice | 2 | 0 |
| redis | 2 | 0 |
| frontend-external | None | 0 |

## B. Trace-derived graph (all 90 incidents)

Services with spans: checkoutservice, currencyservice, emailservice, frontend, paymentservice, productcatalogservice, recommendationservice.

Edges in traces: 9 (9 in every incident). In both graphs: 9. Manifest only: cartservice->redis, checkoutservice->cartservice, checkoutservice->shippingservice, frontend->adservice, frontend->cartservice, frontend->shippingservice, loadgenerator->frontend. Traces only: none.

## C. How each method investigated (test, n = 60)

| | ReAct (B2) | B2-cite | ReAct + checker | Full agent |
|---|---|---|---|---|
| Mean tool calls | 5.27 | 5.23 | 5.38 | 6.13 |
| Incidents with a get_neighbors call | 0 | 0 | 0 | 22 |
| get_neighbors calls | 0 | 0 | 0 | 23 |
| First tool is the anomaly scan | 60 | 60 | 60 | 60 |
| Faulty service first in its scan | 9 | 9 | 9 | 9 |
| redis first in its scan | 51 | 51 | 51 | 51 |
| First service examined is the faulty one | 53 | 54 | 53 | 44 |
| Top-1 is the first service examined | 51 | 55 | 48 | 47 |
| Mean services examined | 2.02 | 2.15 | 2.2 | 2.73 |
| AC@1 | 55 | 54 | 53 | 56 |
| AC@1 when the first service examined is the faulty one | 50 | 52 | 47 | 44 |
| AC@1 otherwise | 5 | 2 | 6 | 12 |

## D. Incidents where the full agent and ReAct + checker disagree (test)

| Incident | Truth (hop) | ReAct + checker top-1 | Full top-1 | Full wins | Full get_neighbors calls | Scan top (RC / full) |
|---|---|---|---|---|---|---|
| re2-ob-0002 | emailservice (2) | emailservice | checkoutservice | no | 0 | redis / redis |
| re2-ob-0009 | currencyservice (1) | currencyservice | checkoutservice | no | 1 | redis / redis |
| re2-ob-0011 | checkoutservice (1) | redis | checkoutservice | yes | 0 | redis / redis |
| re2-ob-0012 | productcatalogservice (1) | redis | productcatalogservice | yes | 2 | redis / redis |
| re2-ob-0037 | emailservice (2) | None | emailservice | yes | 0 | redis / redis |
| re2-ob-0044 | productcatalogservice (1) | redis | productcatalogservice | yes | 1 | redis / redis |
| re2-ob-0053 | currencyservice (1) | currencyservice | cartservice | no | 1 | redis / redis |
| re2-ob-0067 | checkoutservice (1) | redis | checkoutservice | yes | 1 | redis / redis |
| re2-ob-0083 | productcatalogservice (1) | recommendationservice | productcatalogservice | yes | 0 | productcatalogservice / productcatalogservice |
| re2-ob-0084 | productcatalogservice (1) | productcatalogservice | recommendationservice | no | 0 | redis / redis |
| re2-ob-0088 | emailservice (2) | None | emailservice | yes | 0 | redis / redis |

## E. Failed caller items about the faulty service: caller span vs the service's own span

| Incident | Fault | Service | Caller | Caller p90 ms (before -> after) | Own p90 ms (before -> after) |
|---|---|---|---|---|---|
| re2-ob-0065 | delay | emailservice | checkoutservice | 4.56 -> 205 (up) | 0.402 -> 0.431 (flat) |
| re2-ob-0015 | loss | emailservice | checkoutservice | 4.89 -> 280 (up) | 0.472 -> 0.499 (flat) |
| re2-ob-0016 | socket | emailservice | checkoutservice | 4.89 -> 81.9 (up) | 0.421 -> 0.529 (up) |
| re2-ob-0020 | loss | currencyservice | frontend | 45.7 -> 1.82e+03 (up) | 0.248 -> 0.237 (flat) |
| re2-ob-0020 | loss | currencyservice | frontend | 57.5 -> 554 (up) | 0.212 -> 0.213 (flat) |
| re2-ob-0037 | loss | emailservice | checkoutservice | 4.68 -> 218 (up) | 0.42 -> 0.445 (flat) |
| re2-ob-0088 | delay | emailservice | checkoutservice | 4.8 -> 205 (up) | 0.447 -> 0.414 (flat) |
