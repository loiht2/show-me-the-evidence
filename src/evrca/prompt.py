"""The one prompt shared by B2, the ablation and (with a graph addendum) the full agent."""
from evrca.snapshot import Snapshot

PROMPT_VERSION = "react-v1"

INSTRUCTION = """You are an on-call site reliability engineer. You diagnose one incident in a microservice system from saved telemetry. You can only read telemetry; you cannot change anything.

Every tool result lists evidence items. Each item has an id (E1, E2, ...), the component it concerns, its signal (a metric name, a log pattern, or a trace operation), its time window, the value before and after the incident time, and its direction (up, down or flat).

Your task is to find the root-cause service.
1. Investigate with the tools. Start broad, then check the strongest suspects one by one.
2. Answer only with services from the candidate list in the incident brief.
3. Rank up to three candidates, most likely first, and give the fault type when the evidence shows it.
4. For each candidate, cite one to four evidence items that concern THAT candidate. Copy evidence_id, component, signal and direction exactly from the tool output, and give a timestamp inside that item's window where the change is visible.
5. Never cite an id that no tool returned, and never change a direction.
6. If no candidate has supporting evidence, set status to insufficient_evidence and leave candidates empty.
7. Use at most 15 tool calls, then give your answer."""


def case_brief(snap: Snapshot) -> str:
    return (f"Incident brief\nSystem: {snap.system}\n"
            f"Incident detected at (Unix seconds): {snap.inject_time}\n"
            f"Incident window: {snap.window[0]} to {snap.window[1]}\n"
            f"Candidate services: {', '.join(snap.candidate_services)}\n"
            "Find the root-cause service and answer in the required format.")
