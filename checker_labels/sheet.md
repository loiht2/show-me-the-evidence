# Checker hand-labelling sheet

Label each test P (pass) or F (fail) in labels.csv.

1 exists: a tool issued this ID (the cited item is shown below), and the citation's signal equals the item's signal.
2 in_window: the citation timestamp lies inside the incident window AND inside the item's window.
3 component: the item's component equals the candidate, and the citation names that same component.
4 direction: compare the item's mean before vs after the alert time in the raw values below
  (metric = mean; trace latency = p90 ms; trace errors = error fraction). The change is "up" if it is at
  least +10% of the before value, "down" if at most -10%, otherwise "flat". P if this equals the
  citation's direction. (Minute offsets < 0 are before the alert, >= 0 after.)
If no item with the cited ID exists, mark all four F.

## X01  (incident re2-ob-0014)

- Incident window: 1705701412–1705702612; alert time 1705702012
- Candidate: **currencyservice**
- Citation: `{"evidence_id": "E6", "component": "currencyservice", "signal": "currencyservice_latency", "direction": "up", "timestamp": 1705704412}`
- Cited item: `{"id": "E6", "tool": "query_metrics", "kind": "metric", "component": "currencyservice", "signal": "currencyservice_latency", "t_start": 1705701412, "t_end": 1705702612, "before": 0.05044522331131219, "after": 0.21546513749458726, "direction": "up", "detail": {}}`
- Raw per-minute values (minute offset from alert: value): -10:0.0517, -9:0.0482, -8:0.0478, -7:0.0505, -6:0.0536, -5:0.0549, -4:0.0519, -3:0.047, -2:0.0461, -1:0.0528, 0:0.1499, 1:0.2231, 2:0.2244, 3:0.2225, 4:0.2224, 5:0.2235, 6:0.224, 7:0.2222, 8:0.2218, 9:0.2209

## X02  (incident re2-ob-0021)

- Incident window: 1705461470–1705462670; alert time 1705462070
- Candidate: **checkoutservice**
- Citation: `{"evidence_id": "E11", "component": "checkoutservice", "signal": "checkoutservice_cpu", "direction": "up", "timestamp": 1705462130}`
- Cited item: `{"id": "E11", "tool": "get_traces", "kind": "trace_latency", "component": "checkoutservice", "signal": "opentelemetry.proto.collector.trace.v1.TraceService/Export", "t_start": 1705461470, "t_end": 1705462670, "before": 4.112800000000001, "after": 1302.893, "direction": "up", "detail": {"unit": "p90 ms"}}`
- Raw per-minute values (minute offset from alert: value): -10:3.2229, -9:4.198, -8:2.8463, -7:5.1634, -6:4.039, -5:3.8239, -4:5.4578, -3:3.62, -2:4.3393, -1:4.088, 0:1262.8706, 1:1941.7437, 2:994.973, 3:1389.9196, 4:1286.2633, 5:1203.604, 6:1204.356, 7:1204.129, 8:1004.8951, 9:1104.807

## X03  (incident re2-ob-0004)

- Incident window: 1705353966–1705355166; alert time 1705354566
- Candidate: **checkoutservice**
- Citation: `{"evidence_id": "E99", "component": "checkoutservice", "signal": "checkoutservice_cpu", "direction": "up", "timestamp": 1705354626}`
- Cited item: **no item with this ID was issued**

## X04  (incident re2-ob-0021)

- Incident window: 1705461470–1705462670; alert time 1705462070
- Candidate: **checkoutservice**
- Citation: `{"evidence_id": "E6", "component": "frontend", "signal": "frontend_cpu", "direction": "flat", "timestamp": 1705462130}`
- Cited item: `{"id": "E6", "tool": "query_metrics", "kind": "metric", "component": "frontend", "signal": "frontend_cpu", "t_start": 1705461470, "t_end": 1705462670, "before": 8.52384482287753, "after": 8.233285819024388, "direction": "flat", "detail": {}}`
- Raw per-minute values (minute offset from alert: value): -10:8.556, -9:8.3766, -8:8.3239, -7:8.8871, -6:8.5277, -5:8.0319, -4:8.593, -3:8.6495, -2:8.7925, -1:8.5002, 0:8.6399, 1:8.5073, 2:7.9789, 3:8.4028, 4:8.6397, 5:8.2185, 6:7.7023, 7:8.0669, 8:8.1014, 9:8.0753

## X05  (incident re2-ob-0021)

- Incident window: 1705461470–1705462670; alert time 1705462070
- Candidate: **checkoutservice**
- Citation: `{"evidence_id": "E11", "component": "checkoutservice", "signal": "opentelemetry.proto.collector.trace.v1.TraceService/Export", "direction": "up", "timestamp": 1705462130}`
- Cited item: `{"id": "E11", "tool": "get_traces", "kind": "trace_latency", "component": "checkoutservice", "signal": "opentelemetry.proto.collector.trace.v1.TraceService/Export", "t_start": 1705461470, "t_end": 1705462670, "before": 4.112800000000001, "after": 1302.893, "direction": "up", "detail": {"unit": "p90 ms"}}`
- Raw per-minute values (minute offset from alert: value): -10:3.2229, -9:4.198, -8:2.8463, -7:5.1634, -6:4.039, -5:3.8239, -4:5.4578, -3:3.62, -2:4.3393, -1:4.088, 0:1262.8706, 1:1941.7437, 2:994.973, 3:1389.9196, 4:1286.2633, 5:1203.604, 6:1204.356, 7:1204.129, 8:1004.8951, 9:1104.807

## X06  (incident re2-ob-0014)

- Incident window: 1705701412–1705702612; alert time 1705702012
- Candidate: **currencyservice**
- Citation: `{"evidence_id": "E6", "component": "currencyservice", "signal": "currencyservice_latency", "direction": "up", "timestamp": 1705702072}`
- Cited item: `{"id": "E6", "tool": "query_metrics", "kind": "metric", "component": "currencyservice", "signal": "currencyservice_latency", "t_start": 1705701412, "t_end": 1705702612, "before": 0.05044522331131219, "after": 0.21546513749458726, "direction": "up", "detail": {}}`
- Raw per-minute values (minute offset from alert: value): -10:0.0517, -9:0.0482, -8:0.0478, -7:0.0505, -6:0.0536, -5:0.0549, -4:0.0519, -3:0.047, -2:0.0461, -1:0.0528, 0:0.1499, 1:0.2231, 2:0.2244, 3:0.2225, 4:0.2224, 5:0.2235, 6:0.224, 7:0.2222, 8:0.2218, 9:0.2209

## X07  (incident re2-ob-0021)

- Incident window: 1705461470–1705462670; alert time 1705462070
- Candidate: **checkoutservice**
- Citation: `{"evidence_id": "E11", "component": "checkoutservice", "signal": "opentelemetry.proto.collector.trace.v1.TraceService/Export", "direction": "down", "timestamp": 1705462130}`
- Cited item: `{"id": "E11", "tool": "get_traces", "kind": "trace_latency", "component": "checkoutservice", "signal": "opentelemetry.proto.collector.trace.v1.TraceService/Export", "t_start": 1705461470, "t_end": 1705462670, "before": 4.112800000000001, "after": 1302.893, "direction": "up", "detail": {"unit": "p90 ms"}}`
- Raw per-minute values (minute offset from alert: value): -10:3.2229, -9:4.198, -8:2.8463, -7:5.1634, -6:4.039, -5:3.8239, -4:5.4578, -3:3.62, -2:4.3393, -1:4.088, 0:1262.8706, 1:1941.7437, 2:994.973, 3:1389.9196, 4:1286.2633, 5:1203.604, 6:1204.356, 7:1204.129, 8:1004.8951, 9:1104.807

## X08  (incident re2-ob-0004)

- Incident window: 1705353966–1705355166; alert time 1705354566
- Candidate: **checkoutservice**
- Citation: `{"evidence_id": "E1", "component": "checkoutservice", "signal": "checkoutservice_cpu", "direction": "down", "timestamp": 1705354626}`
- Cited item: `{"id": "E1", "tool": "query_metrics", "kind": "metric", "component": "checkoutservice", "signal": "checkoutservice_cpu", "t_start": 1705353966, "t_end": 1705355166, "before": 0.4303806542221226, "after": 18.082514194791088, "direction": "up", "detail": {}}`
- Raw per-minute values (minute offset from alert: value): -10:0.4845, -9:0.4308, -8:0.366, -7:0.3448, -6:0.4143, -5:0.5673, -4:0.3986, -3:0.4, -2:0.4346, -1:0.4629, 0:9.7529, 1:18.5882, 2:18.5273, 3:19.1942, 4:19.5128, 5:19.5541, 6:19.8802, 7:18.6847, 8:17.5137, 9:19.617

## X09  (incident re2-ob-0004)

- Incident window: 1705353966–1705355166; alert time 1705354566
- Candidate: **checkoutservice**
- Citation: `{"evidence_id": "E1", "component": "checkoutservice", "signal": "checkoutservice_cpu", "direction": "up", "timestamp": 1705354626}`
- Cited item: `{"id": "E1", "tool": "query_metrics", "kind": "metric", "component": "checkoutservice", "signal": "checkoutservice_cpu", "t_start": 1705353966, "t_end": 1705355166, "before": 0.4303806542221226, "after": 18.082514194791088, "direction": "up", "detail": {}}`
- Raw per-minute values (minute offset from alert: value): -10:0.4845, -9:0.4308, -8:0.366, -7:0.3448, -6:0.4143, -5:0.5673, -4:0.3986, -3:0.4, -2:0.4346, -1:0.4629, 0:9.7529, 1:18.5882, 2:18.5273, 3:19.1942, 4:19.5128, 5:19.5541, 6:19.8802, 7:18.6847, 8:17.5137, 9:19.617

## X10  (incident re2-ob-0014)

- Incident window: 1705701412–1705702612; alert time 1705702012
- Candidate: **currencyservice**
- Citation: `{"evidence_id": "E7", "component": "frontend", "signal": "frontend_cpu", "direction": "flat", "timestamp": 1705702072}`
- Cited item: `{"id": "E7", "tool": "query_metrics", "kind": "metric", "component": "frontend", "signal": "frontend_cpu", "t_start": 1705701412, "t_end": 1705702612, "before": 8.428747124793457, "after": 7.728282621997517, "direction": "flat", "detail": {}}`
- Raw per-minute values (minute offset from alert: value): -10:7.8304, -9:8.1845, -8:8.258, -7:8.6012, -6:8.7707, -5:8.4379, -4:8.6036, -3:8.6138, -2:8.5426, -1:8.4448, 0:7.8653, 1:7.7416, 2:7.7532, 3:7.737, 4:7.725, 5:7.9494, 6:7.5981, 7:7.4411, 8:7.4901, 9:7.9821

## X11  (incident re2-ob-0004)

- Incident window: 1705353966–1705355166; alert time 1705354566
- Candidate: **checkoutservice**
- Citation: `{"evidence_id": "E6", "component": "frontend", "signal": "frontend_cpu", "direction": "flat", "timestamp": 1705354626}`
- Cited item: `{"id": "E6", "tool": "query_metrics", "kind": "metric", "component": "frontend", "signal": "frontend_cpu", "t_start": 1705353966, "t_end": 1705355166, "before": 6.372057184314302, "after": 6.4703869440009, "direction": "flat", "detail": {}}`
- Raw per-minute values (minute offset from alert: value): -10:6.4793, -9:6.454, -8:6.2189, -7:6.4072, -6:6.3834, -5:6.2786, -4:6.2839, -3:6.3791, -2:6.5662, -1:6.27, 0:6.2536, 1:6.3896, 2:6.5397, 3:6.6506, 4:6.3211, 5:6.4282, 6:6.7258, 7:6.4714, 8:6.1778, 9:6.746

## X12  (incident re2-ob-0014)

- Incident window: 1705701412–1705702612; alert time 1705702012
- Candidate: **currencyservice**
- Citation: `{"evidence_id": "E6", "component": "currencyservice", "signal": "currencyservice_latency", "direction": "down", "timestamp": 1705702072}`
- Cited item: `{"id": "E6", "tool": "query_metrics", "kind": "metric", "component": "currencyservice", "signal": "currencyservice_latency", "t_start": 1705701412, "t_end": 1705702612, "before": 0.05044522331131219, "after": 0.21546513749458726, "direction": "up", "detail": {}}`
- Raw per-minute values (minute offset from alert: value): -10:0.0517, -9:0.0482, -8:0.0478, -7:0.0505, -6:0.0536, -5:0.0549, -4:0.0519, -3:0.047, -2:0.0461, -1:0.0528, 0:0.1499, 1:0.2231, 2:0.2244, 3:0.2225, 4:0.2224, 5:0.2235, 6:0.224, 7:0.2222, 8:0.2218, 9:0.2209
