"""Run one ReAct method on one incident and keep everything needed to score it.

method "b2"            plain ReAct
method "b2_cite"       plain ReAct whose prompt and schema require citations (fair B2); no checker
method "react_checker" ablation: the checker runs in the loop; one retry with its
                       feedback, then the fail-safe answer "insufficient evidence"
method "full"          graph (get_neighbors over the env-var call graph) + the same checker loop
Errors: "api"/"bug" are never scored as diagnoses (re-run them); "limit" (the
agent ran out of model calls) and "format" (its final answer did not parse) are
the model's own failures and are scored as abstentions.
"""
import time
from dataclasses import dataclass

from google.adk.agents.run_config import RunConfig
from google.adk.runners import InMemoryRunner
from google.genai import types

from evrca.agents import build_react_agent
from evrca.checker import check_report, feedback_message
from evrca.config import MAX_TOOL_CHARS, TOOL_BUDGET
from evrca.evidence import EvidenceLog
from evrca.models import make_model
from evrca.prompt import INSTRUCTION, INSTRUCTION_CITE, INSTRUCTION_GRAPH, case_brief
from evrca.runner_parse import parse_report
from evrca.schema import RootCauseReport, StrictReport
from evrca.snapshot import Snapshot
from evrca.tools import build_tools

APP, USER = "evrca", "eval"


@dataclass(frozen=True)
class Method:
    instruction: str
    schema: type
    graph: bool
    checker: bool
    prompt_version: str


METHODS = {
    "b2": Method(INSTRUCTION, RootCauseReport, graph=False, checker=False, prompt_version="react-v1"),
    "b2_cite": Method(INSTRUCTION_CITE, StrictReport, graph=False, checker=False, prompt_version="react-v1-cite"),
    "react_checker": Method(INSTRUCTION, RootCauseReport, graph=False, checker=True, prompt_version="react-v1"),
    "full": Method(INSTRUCTION_GRAPH, RootCauseReport, graph=True, checker=True, prompt_version="graph-v1"),
}
API_MODULES = ("google.genai", "google.api_core", "httpx", "httpcore", "aiohttp", "litellm", "openai")


async def _turn(runner, session_id: str, text: str, rec: dict, t0: float, max_llm_calls: int):
    msg = types.Content(role="user", parts=[types.Part(text=text)])
    async for ev in runner.run_async(user_id=USER, session_id=session_id, new_message=msg,
                                     run_config=RunConfig(max_llm_calls=max_llm_calls)):
        if getattr(ev, "model_version", None):
            rec["model_version"] = ev.model_version
        if ev.usage_metadata:
            rec["usage"]["llm_calls"] += 1
            rec["usage"]["input_tokens"] += ev.usage_metadata.prompt_token_count or 0
            rec["usage"]["output_tokens"] += ev.usage_metadata.candidates_token_count or 0
        for fc in ev.get_function_calls():
            if fc.name != "set_model_response":
                rec["usage"]["tool_calls"] += 1
            rec["trajectory"].append({"t": round(time.time() - t0, 2), "tool": fc.name, "args": dict(fc.args or {})})
    session = await runner.session_service.get_session(app_name=APP, user_id=USER, session_id=session_id)
    return parse_report(session.state.get("report"))


def _error_kind(e: Exception) -> str:
    if "LlmCallsLimitExceeded" in type(e).__name__ or "ContextWindowExceeded" in type(e).__name__:
        return "limit"
    if type(e).__name__ == "ValidationError":   # the model's final answer did not fit RootCauseReport
        return "format"
    # ADK wraps some client errors (e.g. 429 quota) in its own subclasses, so check the whole class chain
    return "api" if any(k.__module__.startswith(API_MODULES) for k in type(e).__mro__) else "bug"


async def run_case(case_dir, model_name: str, method: str = "b2", max_llm_calls: int = 40) -> dict:
    m = METHODS[method]
    snap, log = Snapshot(case_dir), EvidenceLog()
    agent = build_react_agent(make_model(model_name), build_tools(snap, log, graph=m.graph),
                              name=method, instruction=m.instruction, schema=m.schema)
    runner = InMemoryRunner(agent=agent, app_name=APP)
    session = await runner.session_service.create_session(app_name=APP, user_id=USER)
    rec = {"case_id": snap.case_id, "method": method, "model": model_name, "prompt_version": m.prompt_version,
           "settings": {"max_tool_chars": MAX_TOOL_CHARS, "tool_budget": TOOL_BUDGET},
           "model_version": None, "report": None, "attempts": [], "evidence": [], "trajectory": [],
           "usage": {"input_tokens": 0, "output_tokens": 0, "llm_calls": 0, "tool_calls": 0, "wall_s": None},
           "error": None}
    t0 = time.time()
    try:
        report = await _turn(runner, session.id, case_brief(snap), rec, t0, max_llm_calls)
        rec["attempts"].append(report.model_dump() if report else None)
        if m.checker and report is not None and report.status == "diagnosed":
            verdict = check_report(report, log, snap)
            if not verdict.all_passed:
                report = await _turn(runner, session.id, feedback_message(verdict), rec, t0, max_llm_calls)
                rec["attempts"].append(report.model_dump() if report else None)
                if report is None or (report.status == "diagnosed" and not check_report(report, log, snap).all_passed):
                    report = RootCauseReport(status="insufficient_evidence", candidates=[],
                                             summary="fail-safe: the cited evidence failed the checker twice")
        rec["report"] = report.model_dump() if report else None
    except Exception as e:  # recorded; api/bug errors are re-run, never scored as diagnoses
        rec["error"] = {"kind": _error_kind(e), "type": type(e).__name__, "message": str(e)[:300]}
    rec["usage"]["wall_s"] = round(time.time() - t0, 2)
    rec["evidence"] = log.to_list()
    return rec
