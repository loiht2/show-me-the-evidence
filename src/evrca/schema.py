"""The structured answer every agent returns (proposal §5: top-3 with cited evidence)."""
from typing import Literal

from pydantic import BaseModel, Field


class Citation(BaseModel):
    evidence_id: str = Field(description="ID of an evidence item returned by a tool, e.g. E7.")
    component: str = Field(description="The component of that evidence item, copied from the tool output.")
    signal: str = Field(description="The signal of that evidence item, copied from the tool output.")
    direction: Literal["up", "down", "flat"] = Field(description="The item's direction, copied from the tool output.")
    timestamp: int = Field(description="Unix seconds inside the item's window where the change is visible.")


class Candidate(BaseModel):
    component: str = Field(description="A service from the candidate list.")
    fault_type: Literal["cpu", "mem", "disk", "delay", "loss", "socket", "unknown"] = Field(
        default="unknown", description="Fault type if the evidence shows it, else unknown.")
    citations: list[Citation] = Field(default_factory=list,
                                      description="One to four evidence items about THIS component.")
    rationale: str = Field(default="", description="One sentence on why this candidate.")


class RootCauseReport(BaseModel):
    status: Literal["diagnosed", "insufficient_evidence"]
    candidates: list[Candidate] = Field(default_factory=list,
                                        description="Up to three candidates, most likely first.")
    summary: str = Field(default="", description="Two sentences for the on-call engineer.")


class StrictCandidate(Candidate):
    citations: list[Citation] = Field(min_length=1,
                                      description="One to four evidence items about THIS component; at least one is required.")


class StrictReport(RootCauseReport):
    """B2-cite: the same answer, but every candidate must cite at least one item."""
    candidates: list[StrictCandidate] = Field(default_factory=list,
                                              description="Up to three candidates, most likely first.")
