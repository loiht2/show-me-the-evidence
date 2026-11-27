"""Model handles for ADK: Gemini by name (with retries), or a vLLM model via LiteLLM.

The API key is read from GOOGLE_API_KEY, or from the file named by
EVRCA_CREDENTIALS. It is never printed or written anywhere.
"""
import os
import re
from pathlib import Path

from google.genai import types

RETRY = types.HttpRetryOptions(attempts=6, initial_delay=5.0, max_delay=120.0, exp_base=2.0, jitter=1.0,
                               http_status_codes=[408, 429, 500, 502, 503, 504])


def _read_key(path: Path) -> str:
    lines = [ln.strip().strip("\"'`") for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip()]
    if len(lines) == 2 and re.search(r"google|gemini", lines[0], re.I):
        return lines[1]
    if len(lines) == 1:
        m = re.fullmatch(r"(?:export\s+)?[A-Za-z_]+\s*[:=]\s*(.+)", lines[0])
        return (m.group(1) if m else lines[0]).strip("\"'")
    raise RuntimeError("could not read one key from the credentials file (details suppressed)")


def ensure_google_key() -> None:
    os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")
    if os.environ.get("GOOGLE_API_KEY"):
        return
    path = os.environ.get("EVRCA_CREDENTIALS")
    if not path:
        raise RuntimeError("set GOOGLE_API_KEY or EVRCA_CREDENTIALS")
    os.environ["GOOGLE_API_KEY"] = _read_key(Path(path))


def make_model(name: str):
    if name.startswith("hosted_vllm/"):
        from google.adk.models.lite_llm import LiteLlm
        return LiteLlm(model=name, api_base=os.environ["VLLM_API_BASE"], api_key="none",
                       extra_body={"chat_template_kwargs": {"enable_thinking": False}})
    from google.adk.models.google_llm import Gemini
    ensure_google_key()
    return Gemini(model=name, retry_options=RETRY)
