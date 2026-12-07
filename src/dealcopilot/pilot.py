"""Discovery notes to a proof-of-value plan with measurable exit criteria."""
from __future__ import annotations

from pydantic import BaseModel, Field, ValidationError

from .llm import LLM

SYSTEM = """You are an AI deployment strategist designing a proof of value for an enterprise customer.
Rules:
- Base the plan only on the notes. If a baseline number is not in the notes, write "to be measured" instead of inventing one.
- Every success KPI needs a baseline, a target and how it is measured.
- Keep the pilot to 6 to 8 weeks with 3 phases.
- Include an explicit go/no-go rule for moving to production.
Return a single JSON object."""

USER_TEMPLATE = """Notes:
\"\"\"
{notes}
\"\"\"

Return JSON with this shape:
{{
  "objective": "<one sentence>",
  "kpis": [{{"name": "", "baseline": "", "target": "", "measurement": ""}}],
  "phases": [{{"name": "", "weeks": 2, "activities": [""]}}],
  "risks": [{{"risk": "", "mitigation": ""}}],
  "go_no_go": "<rule for moving to production>"
}}"""


class Kpi(BaseModel):
    name: str
    baseline: str = "to be measured"
    target: str
    measurement: str


class Phase(BaseModel):
    name: str
    weeks: int = Field(ge=1, le=12)
    activities: list[str]


class Risk(BaseModel):
    risk: str
    mitigation: str


class PilotPlan(BaseModel):
    objective: str
    kpis: list[Kpi]
    phases: list[Phase]
    risks: list[Risk] = Field(default_factory=list)
    go_no_go: str


def build_pilot(notes: str, llm: LLM) -> PilotPlan:
    raw = llm.complete_json(SYSTEM, USER_TEMPLATE.format(notes=notes.strip()))
    try:
        return PilotPlan.model_validate(raw)
    except ValidationError as exc:
        raise ValueError(f"Model output did not match the pilot plan schema: {exc}") from exc


def to_markdown(plan: PilotPlan) -> str:
    total_weeks = sum(p.weeks for p in plan.phases)
    lines = [f"# Proof of value plan ({total_weeks} weeks)", "", plan.objective, "", "## Success KPIs", ""]
    lines += ["| KPI | Baseline | Target | Measured by |", "| --- | --- | --- | --- |"]
    for k in plan.kpis:
        lines.append(f"| {k.name} | {k.baseline} | {k.target} | {k.measurement} |")
    lines += ["", "## Phases", ""]
    for p in plan.phases:
        lines.append(f"### {p.name} ({p.weeks} weeks)")
        lines += [f"- {a}" for a in p.activities]
        lines.append("")
    if plan.risks:
        lines += ["## Risks", ""]
        lines += [f"- {r.risk} Mitigation: {r.mitigation}" for r in plan.risks]
        lines.append("")
    lines += ["## Go / no-go", "", plan.go_no_go]
    return "\n".join(lines) + "\n"
