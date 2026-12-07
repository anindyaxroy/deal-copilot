"""Discovery notes to MEDDPICC scorecard.

Design rule: the model quotes evidence, code verifies the quote exists in the
notes, and a "confirmed" element without a verified quote is downgraded.
"""
from __future__ import annotations

from typing import Any

from .llm import LLM
from .framework import definitions_for_prompt
from .schema import ELEMENTS, WEIGHTS, Element, Scorecard

SYSTEM = """You are a sales-qualification analyst at an enterprise AI vendor.
Assess customer discovery notes against the MEDDPICC framework.
Rules:
- Use only what the notes say. Never infer or invent facts.
- For each element, "evidence" must be a short quote copied verbatim from the notes.
- status is "confirmed" (clear, specific evidence), "partial" (vague or one-sided) or "missing" (nothing in the notes).
- For partial or missing elements, give one concrete question the seller should ask next.
Return a single JSON object."""

USER_TEMPLATE = """Elements, in this order: {elements}

Definitions:
{definitions}

Notes:
\"\"\"
{notes}
\"\"\"

Return JSON with this shape:
{{
  "elements": [{{"name": "<element>", "status": "confirmed|partial|missing", "evidence": "<verbatim quote or empty>", "gap_question": "<next question or empty>"}}],
  "summary": "<two sentences on deal health>",
  "next_actions": ["<up to five concrete actions, most important first>"]
}}"""


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def normalise(raw: dict[str, Any], notes: str) -> Scorecard:
    canon = {_norm(name): name for name in ELEMENTS}
    notes_norm = _norm(notes)
    found: dict[str, Element] = {}

    for item in raw.get("elements", []):
        name = canon.get(_norm(str(item.get("name", ""))))
        if name is None or name in found:
            continue
        status = item.get("status", "missing")
        if status not in WEIGHTS:
            status = "missing"
        evidence = str(item.get("evidence") or "").strip()
        verified = bool(evidence) and _norm(evidence) in notes_norm
        if status == "confirmed" and not verified:
            status = "partial"
        if status == "missing":
            evidence, verified = "", False
        found[name] = Element(
            name=name,
            status=status,
            evidence=evidence,
            evidence_verified=verified,
            gap_question=str(item.get("gap_question") or "").strip(),
        )

    elements = []
    for name in ELEMENTS:
        element = found.get(name) or Element(name=name)
        if element.status != "confirmed" and not element.gap_question:
            element.gap_question = f"What do we know about {name.lower()}?"
        elements.append(element)

    actions = [str(a) for a in raw.get("next_actions", []) if str(a).strip()][:5]
    return Scorecard(elements=elements, summary=str(raw.get("summary") or ""), next_actions=actions)


def qualify(notes: str, llm: LLM) -> Scorecard:
    user = USER_TEMPLATE.format(
        elements=", ".join(ELEMENTS), definitions=definitions_for_prompt(), notes=notes.strip()
    )
    return normalise(llm.complete_json(SYSTEM, user), notes)


def _cell(text: str) -> str:
    return text.replace("|", "/").replace("\n", " ")


def to_markdown(card: Scorecard) -> str:
    lines = [
        f"# MEDDPICC scorecard: {card.score}/100 (risk: {card.risk})",
        "",
        card.summary,
        "",
        "| Element | Status | Evidence | Next question |",
        "| --- | --- | --- | --- |",
    ]
    for e in card.elements:
        evidence = _cell(e.evidence) if e.evidence else ""
        if e.evidence and not e.evidence_verified:
            evidence += " (quote not found in notes)"
        lines.append(f"| {e.name} | {e.status} | {evidence} | {_cell(e.gap_question)} |")
    if card.next_actions:
        lines += ["", "## Next actions", ""]
        lines += [f"{i}. {a}" for i, a in enumerate(card.next_actions, 1)]
    return "\n".join(lines) + "\n"
