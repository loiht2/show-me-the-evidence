# Checker stress test

| kind | n | pass all 4 | expected test failed | unexpected failures |
|---|---|---|---|---|
| CLEAN | 87 | 87 | - | - |
| UNISSUED | 87 | 0 | 87 | in_window:87, component:87, direction:87 |
| SIGNAL | 87 | 0 | 87 | - |
| WINDOW | 87 | 0 | 87 | - |
| COMPONENT | 87 | 0 | 87 | - |
| DIRECTION | 87 | 0 | 87 | - |

| direction threshold | dev citations whose verdict differs from 0.10 | labelled direction agreement (of 12) |
|---|---|---|
| 0.05 | 0 / 87 | 11 |
| 0.10 | 0 / 87 | 12 |
| 0.15 | 3 / 87 | 12 |
| 0.20 | 3 / 87 | 12 |

False passes per planted-error kind: {'UNISSUED': 0, 'SIGNAL': 0, 'WINDOW': 0, 'COMPONENT': 0, 'DIRECTION': 0}; false-reject rate on clean citations: 0.000.
Moving the direction threshold from 0.10 to 0.05 or 0.20 changes the direction verdict of 0 and 3 of 87 dev citations.
Example X10 changes -0.083 (claimed flat, human P): t=0.05: F, t=0.10: P, t=0.15: P, t=0.20: P.
