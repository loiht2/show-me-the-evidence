"""Turn an agent's final output (dict or JSON text) into a RootCauseReport, or None."""
import json

from evrca.schema import RootCauseReport


def parse_report(raw) -> RootCauseReport | None:
    if raw is None:
        return None
    if isinstance(raw, str):
        text = raw.strip()
        if text.startswith("```"):
            text = text.strip("`").removeprefix("json").strip()
        try:
            raw = json.loads(text)
        except json.JSONDecodeError:
            return None
    try:
        return RootCauseReport.model_validate(raw)
    except Exception:
        return None
