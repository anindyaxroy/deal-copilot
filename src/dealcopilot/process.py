"""Stage-gated deal process. Gates read the MEDDPICC scorecard, so a stage cannot be
declared done on optimism: each gate lists the evidence it needs and the question to get it."""
from __future__ import annotations

from typing import Any

from .schema import WEIGHTS, Scorecard

# Each gate item is (element, minimum status).
STAGES: list[dict[str, Any]] = [
    {
        "id": "discover", "name": "Discover",
        "purpose": "Find a pain that is real, costly and owned by someone.",
        "activities": ["Run a structured discovery call", "Find and test a champion", "Write the pain in the customer's words"],
        "exit": "The customer has said, unprompted, what the problem costs and who is affected.",
        "gate": [("Identify Pain", "partial"), ("Champion", "partial")],
    },
    {
        "id": "qualify", "name": "Qualify",
        "purpose": "Decide if this deal is worth the next month of effort.",
        "activities": ["Quantify the pain", "Name the economic buyer", "Learn how they will decide", "Find out who else is in the deal"],
        "exit": "A metric, a buyer and a set of criteria are written down and the customer agrees with them.",
        "gate": [("Metrics", "partial"), ("Economic Buyer", "partial"), ("Decision Criteria", "partial"), ("Competition", "partial")],
    },
    {
        "id": "prove", "name": "Prove",
        "purpose": "Show value on the customer's own data, against agreed success measures.",
        "activities": ["Agree pilot scope, measures and a go/no-go rule", "Clear security and data-protection review", "Run the pilot with the champion"],
        "exit": "Success measures and the go/no-go rule are signed off by the economic buyer before the pilot starts.",
        "gate": [("Identify Pain", "confirmed"), ("Metrics", "confirmed"), ("Decision Criteria", "confirmed"), ("Champion", "confirmed"), ("Economic Buyer", "partial")],
    },
    {
        "id": "commit", "name": "Commit",
        "purpose": "Turn pilot results into a funded decision.",
        "activities": ["Present results to the economic buyer", "Walk the decision process step by step", "Start legal, security and procurement early"],
        "exit": "The buyer has confirmed budget and the dated steps to signature.",
        "gate": [("Economic Buyer", "confirmed"), ("Decision Process", "confirmed"), ("Paper Process", "partial")],
    },
    {
        "id": "close", "name": "Close",
        "purpose": "Get from verbal yes to signed contract with no surprises.",
        "activities": ["Agree contract and security terms", "Confirm signatories and dates", "Plan the handover to delivery"],
        "exit": "Every approval has an owner and a date.",
        "gate": [("Paper Process", "confirmed"), ("Decision Process", "confirmed"), ("Economic Buyer", "confirmed"), ("Champion", "confirmed")],
    },
]


def gate_readiness(card: Scorecard) -> dict[str, Any]:
    by_name = {e.name: e for e in card.elements}
    stages = []
    current = None
    for stage in STAGES:
        blockers = []
        for element, need in stage["gate"]:
            have = by_name[element].status
            if WEIGHTS[have] < WEIGHTS[need]:
                blockers.append({
                    "element": element, "need": need, "have": have,
                    "question": by_name[element].gap_question,
                })
        passed = not blockers
        if not passed and current is None:
            current = stage["id"]
        stages.append({
            "id": stage["id"], "name": stage["name"], "purpose": stage["purpose"],
            "activities": stage["activities"], "exit": stage["exit"],
            "gate": [{"element": e, "need": n} for e, n in stage["gate"]],
            "passed": passed, "blockers": blockers,
        })
    return {"current": current or STAGES[-1]["id"], "stages": stages}


def definition() -> list[dict[str, Any]]:
    return [{**s, "gate": [{"element": e, "need": n} for e, n in s["gate"]]} for s in STAGES]
