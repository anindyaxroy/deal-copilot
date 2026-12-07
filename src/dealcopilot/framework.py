"""MEDDPICC reference content.

One source of truth: the same definitions feed the model prompt and the UI guide.
"""
from __future__ import annotations

GUIDE: list[dict[str, str]] = [
    {
        "letter": "M",
        "name": "Metrics",
        "meaning": "The measurable business outcome the customer wants, in their own numbers.",
        "good": "A baseline, a target and a date. For example 18 minutes per claim today, 12 by the end of Q3.",
        "ask": "What number would tell you this worked, and what is it today?",
        "red_flag": "Goals such as \"be more efficient\" with no number attached.",
        "ai_lens": "Baseline the process before the pilot starts, or you cannot prove value afterwards.",
    },
    {
        "letter": "E",
        "name": "Economic Buyer",
        "meaning": "The person who can release budget and say yes without asking anyone else.",
        "good": "A named person with budget authority who has seen the business case.",
        "ask": "Who signs off spend of this size, and have they seen the case?",
        "red_flag": "You only meet people who \"have influence\" and nobody who owns the budget.",
        "ai_lens": "AI budgets often sit with a business owner while security and IT hold a veto. Map both.",
    },
    {
        "letter": "D",
        "name": "Decision Criteria",
        "meaning": "The formal and informal requirements a solution must meet to be chosen.",
        "good": "A written list, such as EU data residency, an accuracy threshold and integration with a named system.",
        "ask": "What must be true for you to select a solution?",
        "red_flag": "The criteria were written by a competitor, or nobody can state them.",
        "ai_lens": "Expect data residency, evaluation accuracy, auditability, latency and integration effort.",
    },
    {
        "letter": "D",
        "name": "Decision Process",
        "meaning": "The steps, people and dates between today and a signed decision.",
        "good": "Mapped steps with owners and dates, including any security or architecture review.",
        "ask": "Walk me through what happens after this meeting until a decision is made.",
        "red_flag": "No timeline, or a next step that depends on someone checking their calendar.",
        "ai_lens": "Security and data-protection reviews often gate the start of a pilot. Ask for their dates early.",
    },
    {
        "letter": "P",
        "name": "Paper Process",
        "meaning": "The legal, procurement, security and compliance steps needed to get a contract signed.",
        "good": "Named procurement and legal contacts, a contract template and a realistic lead time.",
        "ask": "What do procurement, legal and security require, and how long did the last similar contract take?",
        "red_flag": "You find out about the data processing agreement or vendor review after the pilot ends.",
        "ai_lens": "Data processing agreements and model-risk sign-off can add weeks. Start them in parallel with the pilot.",
    },
    {
        "letter": "I",
        "name": "Identify Pain",
        "meaning": "A problem that costs the customer enough that they will act on it.",
        "good": "A quantified consequence and a trigger with a date, such as an audit or a regulatory deadline.",
        "ask": "What happens if you do nothing for another year?",
        "red_flag": "It is a nice-to-have, or the pain belongs to a team that has no budget.",
        "ai_lens": "Anchor on the workflow cost or risk, not on the technology.",
    },
    {
        "letter": "C",
        "name": "Champion",
        "meaning": "Someone with influence who wants you to win and sells for you when you are not in the room.",
        "good": "They share real data, make introductions and tell you how the organisation decides.",
        "ask": "Would you introduce me to the economic buyer?",
        "red_flag": "Friendly and enthusiastic, but no access to the budget holder and no power of their own.",
        "ai_lens": "Look for the person who shares real data and gets you in front of security.",
    },
    {
        "letter": "C",
        "name": "Competition",
        "meaning": "Every alternative, including other vendors, an in-house build and doing nothing.",
        "good": "You know the alternatives, why the customer is considering each, and how you differ.",
        "ask": "What else are you looking at, including building it yourselves?",
        "red_flag": "\"Nobody else.\" Assume the real competitor is the status quo or an internal team.",
        "ai_lens": "Past RPA attempts, in-house builds and other model vendors all count.",
    },
]

SCORING = {
    "weights": {"confirmed": 1.0, "partial": 0.5, "missing": 0.0},
    "bands": [
        {"risk": "low", "min": 75},
        {"risk": "medium", "min": 45},
        {"risk": "high", "min": 0},
    ],
}


def definitions_for_prompt() -> str:
    return "\n".join(f"- {g['name']}: {g['meaning']}" for g in GUIDE)
