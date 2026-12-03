"""ADK agents. B2 = plain ReAct: the shared tools, prompt and output format; no graph, no checker."""
from google.adk.agents import LlmAgent
from google.genai import types

from evrca.prompt import INSTRUCTION
from evrca.schema import RootCauseReport


def build_react_agent(model, tools, name: str = "b2_react", instruction: str = INSTRUCTION,
                      schema=RootCauseReport) -> LlmAgent:
    return LlmAgent(
        name=name,
        model=model,
        instruction=instruction,
        tools=tools,
        output_schema=schema,    # ADK adds a set_model_response tool for the final answer
        output_key="report",              # the validated answer lands in session.state["report"]
        generate_content_config=types.GenerateContentConfig(temperature=0.0),
    )
