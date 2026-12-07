"""Data models and deterministic scoring for MEDDPICC qualification.

The model extracts evidence. This module decides the score, so the same
evidence always produces the same number.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

ELEMENTS = [
    "Metrics",
    "Economic Buyer",
    "Decision Criteria",
    "Decision Process",
    "Paper Process",
    "Identify Pain",
    "Champion",
    "Competition",
]

Status = Literal["confirmed", "partial", "missing"]
WEIGHTS = {"confirmed": 1.0, "partial": 0.5, "missing": 0.0}


class Element(BaseModel):
    name: str
    status: Status = "missing"
    evidence: str = ""
    evidence_verified: bool = False
    gap_question: str = ""


class Scorecard(BaseModel):
    elements: list[Element]
    summary: str = ""
    next_actions: list[str] = Field(default_factory=list)

    @property
    def score(self) -> int:
        total = sum(WEIGHTS[e.status] for e in self.elements)
        return round(100 * total / len(ELEMENTS))

    @property
    def risk(self) -> str:
        if self.score >= 75:
            return "low"
        if self.score >= 45:
            return "medium"
        return "high"
