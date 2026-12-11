# Review analyses (no LLM calls)

Checked citations (dev and test, every attempt, each counted once): 886, failed: 19. ReAct (B2) 80/2, B2-cite 267/11, ReAct + checker 267/3, Full agent 272/3

## A. Direction test under other measurement code and aggregation choices (threshold 10%)

EV-AC@1 lost: correct, verified top-1 answers on test whose citations would fail the direction test.

| Variant | Values differ | Direction changed | Changed in cases | EV-AC@1 lost, ReAct (B2) | EV-AC@1 lost, B2-cite | EV-AC@1 lost, ReAct + checker | EV-AC@1 lost, Full agent |
|---|---|---|---|---|---|---|---|
| independent code, same definitions | 0/886 | 0  |  | 0 | 0 | 0 | 0 |
| metric rows without a timestamp dropped | 15/886 | 1 {'metric': 1} | re2-ob-0011 | 0 | 0 | 0 | 0 |
| metric missing values dropped | 69/886 | 10 {'metric': 10} | re2-ob-0011, re2-ob-0024, re2-ob-0043, re2-ob-0051, re2-ob-0060, re2-ob-0083 ... | 1 | 3 | 1 | 1 |
| metric median | 714/886 | 94 {'metric': 94} | re2-ob-0001, re2-ob-0004, re2-ob-0006, re2-ob-0007, re2-ob-0010, re2-ob-0011 ... | 2 | 10 | 12 | 12 |
| trace latency p50 | 151/886 | 25 {'trace_latency': 25} | re2-ob-0004, re2-ob-0007, re2-ob-0011, re2-ob-0015, re2-ob-0016, re2-ob-0028 ... | 1 | 2 | 3 | 4 |
| trace latency p95 | 151/886 | 0  |  | 0 | 0 | 0 | 0 |
| skip 60 s after the alert | 882/886 | 13 {'metric': 6, 'trace_latency': 7} | re2-ob-0001, re2-ob-0007, re2-ob-0010, re2-ob-0011, re2-ob-0044, re2-ob-0049 ... | 1 | 1 | 3 | 3 |

## B. Direction threshold sweep (original measurement; claimed directions were made at 10%)

| Threshold | Direction test fails | By kind | EV-AC@1 lost, ReAct (B2) | EV-AC@1 lost, B2-cite | EV-AC@1 lost, ReAct + checker | EV-AC@1 lost, Full agent |
|---|---|---|---|---|---|---|
| 5% | 0 |  | 0 | 0 | 0 | 0 |
| 10% | 0 |  | 0 | 0 | 0 | 0 |
| 15% | 24 | {'metric': 22, 'trace_latency': 2} | 2 | 3 | 3 | 5 |
| 20% | 38 | {'metric': 36, 'trace_latency': 2} | 2 | 7 | 7 | 8 |
| 30% | 66 | {'metric': 61, 'log': 1, 'trace_latency': 4} | 2 | 10 | 12 | 14 |

## C. Citations by evidence kind (all four methods)

| Kind | Citations | Failed | Failed tests |
|---|---|---|---|
| log | 16 | 0 |  |
| metric | 714 | 2 | {'component': 2} |
| trace_errors | 5 | 2 | {'component': 2} |
| trace_latency | 151 | 15 | {'component': 15} |

Failed citations:

- b2_cite dev re2-ob-0065 (final, rank 1): trace_latency hipstershop.EmailService/SendOrderConfirmation about checkoutservice (cited as checkoutservice) for emailservice, truth emailservice [caller]; failed component
- b2_cite test re2-ob-0011 (final, rank 1): trace_latency hipstershop.ShippingService/ShipOrder about checkoutservice (cited as checkoutservice) for shippingservice, truth checkoutservice [caller]; failed component
- b2_cite test re2-ob-0011 (final, rank 1): trace_latency hipstershop.CheckoutService/PlaceOrder about checkoutservice (cited as checkoutservice) for shippingservice, truth checkoutservice [caller]; failed component
- b2 test re2-ob-0015 (final, rank 1): trace_latency hipstershop.EmailService/SendOrderConfirmation about checkoutservice (cited as checkoutservice) for emailservice, truth emailservice [caller]; failed component
- full test re2-ob-0015 (attempt 1, rank 1): trace_latency hipstershop.EmailService/SendOrderConfirmation about checkoutservice (cited as checkoutservice) for emailservice, truth emailservice [caller]; failed component
- b2 test re2-ob-0016 (final, rank 1): trace_latency hipstershop.EmailService/SendOrderConfirmation about checkoutservice (cited as checkoutservice) for emailservice, truth emailservice [caller]; failed component
- b2_cite test re2-ob-0016 (final, rank 1): trace_latency hipstershop.EmailService/SendOrderConfirmation about checkoutservice (cited as checkoutservice) for emailservice, truth emailservice [caller]; failed component
- b2_cite test re2-ob-0020 (final, rank 1): trace_latency hipstershop.CurrencyService/GetSupportedCurrencies about frontend (cited as frontend) for currencyservice, truth currencyservice [caller]; failed component
- b2_cite test re2-ob-0020 (final, rank 1): trace_latency hipstershop.CurrencyService/Convert about frontend (cited as frontend) for currencyservice, truth currencyservice [caller]; failed component
- b2_cite test re2-ob-0037 (final, rank 1): trace_latency hipstershop.EmailService/SendOrderConfirmation about checkoutservice (cited as checkoutservice) for emailservice, truth emailservice [caller]; failed component
- react_checker test re2-ob-0037 (attempt 2, rank 1): trace_latency hipstershop.EmailService/SendOrderConfirmation about checkoutservice (cited as checkoutservice) for emailservice, truth emailservice [caller]; failed component
- react_checker test re2-ob-0037 (attempt 2, rank 1): trace_errors hipstershop.EmailService/SendOrderConfirmation about checkoutservice (cited as checkoutservice) for emailservice, truth emailservice [caller]; failed component
- full test re2-ob-0037 (attempt 1, rank 1): trace_latency hipstershop.EmailService/SendOrderConfirmation about checkoutservice (cited as checkoutservice) for emailservice, truth emailservice [caller]; failed component
- full test re2-ob-0037 (attempt 1, rank 1): trace_errors hipstershop.EmailService/SendOrderConfirmation about checkoutservice (cited as checkoutservice) for emailservice, truth emailservice [caller]; failed component
- b2_cite test re2-ob-0059 (final, rank 1): metric checkoutservice_latency about checkoutservice (cited as checkoutservice) for shippingservice, truth checkoutservice [caller]; failed component
- b2_cite test re2-ob-0059 (final, rank 1): trace_latency hipstershop.ShippingService/ShipOrder about checkoutservice (cited as checkoutservice) for shippingservice, truth checkoutservice [caller]; failed component
- b2_cite test re2-ob-0067 (final, rank 1): metric checkoutservice_latency about checkoutservice (cited as checkoutservice) for redis, truth checkoutservice [no edge]; failed component
- b2_cite test re2-ob-0088 (final, rank 1): trace_latency hipstershop.EmailService/SendOrderConfirmation about checkoutservice (cited as checkoutservice) for emailservice, truth emailservice [caller]; failed component
- react_checker test re2-ob-0088 (attempt 2, rank 1): trace_latency hipstershop.EmailService/SendOrderConfirmation about checkoutservice (cited as checkoutservice) for emailservice, truth emailservice [caller]; failed component

## D/E. Test EV-AC@1 under changed checker rules

Cells: EV-AC@1 / verified but wrong top-1 / abstained (checker methods) / approximate replays.

| Rule | ReAct (B2) | B2-cite | ReAct + checker | Full agent |
|---|---|---|---|---|
| original | 10/60 / 1 | 50/60 / 3 | 53/60 / 5 / 2 / 0 | 56/60 / 4 / 0 / 0 |
| without exists | 10/60 / 1 | 50/60 / 3 | 53/60 / 5 / 2 / 0 | 56/60 / 4 / 0 / 0 |
| without in_window | 10/60 / 1 | 50/60 / 3 | 53/60 / 5 / 2 / 0 | 56/60 / 4 / 0 / 0 |
| without component | 12/60 / 1 | 54/60 / 6 | 55/60 / 5 / 0 / 0 | 56/60 / 4 / 0 / 0 |
| without direction | 10/60 / 1 | 50/60 / 3 | 53/60 / 5 / 2 / 0 | 56/60 / 4 / 0 / 0 |
| caller accepted | 12/60 / 1 | 54/60 / 5 | 55/60 / 5 / 0 / 0 | 56/60 / 4 / 0 / 0 |
| neighbour accepted | 12/60 / 1 | 54/60 / 5 | 55/60 / 5 / 0 / 0 | 56/60 / 4 / 0 / 0 |
| caller accepted with own evidence | 12/60 / 1 | 54/60 / 5 | 55/60 / 5 / 0 / 0 | 56/60 / 4 / 0 / 0 |

## F. EV-AC@3 and partial credit (test, final reports)

| Method | AC@1 | EV-AC@1 | Partial EV-AC@1 (one valid top-1 citation) | AC@3 | EV-AC@3 |
|---|---|---|---|---|---|
| ReAct (B2) | 55/60 | 10 | 12 | 55 | 10 |
| B2-cite | 54/60 | 50 | 54 | 55 | 51 |
| ReAct + checker | 53/60 | 53 | 53 | 54 | 54 |
| Full agent | 56/60 | 56 | 56 | 56 | 56 |

## G. Worked examples

```json
{
 "valid": {
  "method": "full",
  "split": "test",
  "case": "re2-ob-0037",
  "where": "final",
  "candidate": "emailservice",
  "truth": "emailservice",
  "evidence_id": "E2",
  "tool": "scan_metric_anomalies",
  "kind": "metric",
  "component": "emailservice",
  "signal": "emailservice_mem",
  "window": [
   1705739814,
   1705741014
  ],
  "before": 43760230.4,
  "after": 80856651.09333333,
  "item_direction": "up",
  "cited_component": "emailservice",
  "cited_direction": "up",
  "tests": {
   "exists": true,
   "in_window": true,
   "component": true,
   "direction": true
  }
 },
 "caller_for_callee": {
  "method": "react_checker",
  "split": "test",
  "case": "re2-ob-0037",
  "where": "attempt 2",
  "candidate": "emailservice",
  "truth": "emailservice",
  "evidence_id": "E17",
  "tool": "get_traces",
  "kind": "trace_latency",
  "component": "checkoutservice",
  "signal": "hipstershop.EmailService/SendOrderConfirmation",
  "window": [
   1705739814,
   1705741014
  ],
  "before": 4.6816,
  "after": 218.2672000000001,
  "item_direction": "up",
  "cited_component": "checkoutservice",
  "cited_direction": "up",
  "tests": {
   "exists": true,
   "in_window": true,
   "component": false,
   "direction": true
  }
 }
}
```
