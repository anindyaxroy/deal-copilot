"""Canned responses for demo mode, so the UI can be explored without an API key.

These are authored sample outputs for the bundled sample call only. They are not
produced by a model. The web layer refuses any other notes in demo mode.
"""
from __future__ import annotations

from importlib import resources
from typing import Any


def sample_notes() -> str:
    return resources.files("dealcopilot").joinpath("data/sample_notes.md").read_text(encoding="utf-8")


QUALIFY_PAYLOAD: dict[str, Any] = {
    "elements": [
        {"name": "Metrics", "status": "confirmed",
         "evidence": "We handle about 120,000 first-notice claims a year and each one takes an adjuster roughly 18 minutes to triage.",
         "gap_question": ""},
        {"name": "Economic Buyer", "status": "partial",
         "evidence": "owns the claims operations budget up to EUR 300,000",
         "gap_question": "Will the full rollout exceed EUR 300,000, and has the COO seen the business case?"},
        {"name": "Decision Criteria", "status": "partial",
         "evidence": "requires that customer data stays in the EU",
         "gap_question": "Beyond data residency, what accuracy and audit requirements must the solution meet?"},
        {"name": "Decision Process", "status": "partial",
         "evidence": "wants to review the architecture before any pilot starts",
         "gap_question": "Who sits on the architecture review and what are the dates?"},
        {"name": "Paper Process", "status": "missing", "evidence": "",
         "gap_question": "Who handles procurement, the data processing agreement and contract signature, and how long does that usually take?"},
        {"name": "Identify Pain", "status": "confirmed",
         "evidence": "Two audits last year flagged inconsistent routing",
         "gap_question": ""},
        {"name": "Champion", "status": "partial",
         "evidence": "He offered to introduce us to the data protection officer.",
         "gap_question": "Does the team lead have influence with Marta and the COO, and will he help us reach them?"},
        {"name": "Competition", "status": "partial",
         "evidence": "It was dropped because it broke whenever claim formats changed.",
         "gap_question": "Which other vendors or internal options is the customer considering?"},
    ],
    "summary": "The pain and the baseline numbers are solid. Budget authority, the security review and the contracting path are the open risks.",
    "next_actions": [
        "Confirm whether the full rollout exceeds EUR 300,000 and request a short meeting with the COO.",
        "Ask for the security review date and the reviewers, and offer to send the architecture document first.",
        "Identify procurement and legal contacts and start the data processing agreement in parallel with the pilot.",
        "Use the team lead's offer to meet the data protection officer, and ask him to arrange it this week.",
        "Ask directly which other vendors and internal teams are being considered.",
    ],
}

PILOT_PAYLOAD: dict[str, Any] = {
    "objective": "Show within eight weeks that automated claim triage cuts handling time and makes routing consistent enough to satisfy the next audit.",
    "kpis": [
        {"name": "Triage time per claim", "baseline": "18 minutes", "target": "12 minutes or less",
         "measurement": "Workflow timestamps on a sample of claims, before and during the pilot"},
        {"name": "Routing consistency", "baseline": "to be measured", "target": "to be agreed with the audit team",
         "measurement": "Blind comparison of routing decisions against an adjuster-reviewed set"},
        {"name": "Data residency", "baseline": "not applicable", "target": "All customer data processed in the EU",
         "measurement": "Architecture review sign-off"},
    ],
    "phases": [
        {"name": "Set-up and baseline", "weeks": 2,
         "activities": ["Pass the architecture and security review", "Measure current triage time and routing consistency", "Agree the evaluation set with claims operations"]},
        {"name": "Build and tune", "weeks": 4,
         "activities": ["Connect sample claim data", "Tune prompts and routing rules against the evaluation set", "Weekly review with the claims team lead"]},
        {"name": "Measure and decide", "weeks": 2,
         "activities": ["Run the final measurement on unseen claims", "Present results to the economic buyer", "Agree the production scope and contract path"]},
    ],
    "risks": [
        {"risk": "The security review is not scheduled and delays the start.", "mitigation": "Ask for the review date now and send the architecture document in advance."},
        {"risk": "Claim formats change, as they did for the earlier RPA bot.", "mitigation": "Test on claim formats from several months and include format change in the evaluation set."},
    ],
    "go_no_go": "Go to production planning if triage time reaches the target and routing consistency meets the level agreed with the audit team. Otherwise stop and write up what was learned.",
}


RESEARCH_PAYLOAD = {
    "snapshot": "Northwind Mutual is a fictional insurer used for this demo, so no live web search ran. The brief combines the sample discovery notes with the bundled market pack. The pressure is a manual claims intake queue, two audit findings on routing, and a security team that wants data kept in the EU.",
    "pains": [
        {"pain": "Manual first-notice triage absorbs about 36,000 adjuster hours a year.",
         "why_it_hurts": "120,000 claims at 18 minutes each is skilled time spent sorting, not settling.", "element": "Metrics", "source_ids": ["N"]},
        {"pain": "Routing is inconsistent and two audits flagged it.",
         "why_it_hurts": "Leadership wants it fixed before the next audit cycle, so there is a date and a reputational cost.", "element": "Identify Pain", "source_ids": ["N"]},
        {"pain": "The last automation attempt failed. A rules-based RPA bot broke whenever claim formats changed.",
         "why_it_hurts": "The team has seen automation fail once, so trust must be earned with evidence on real claims.", "element": "Decision Criteria", "source_ids": ["N"]},
        {"pain": "AI pilots usually stall on integration and workflow fit, not on the model.",
         "why_it_hurts": "MIT's report puts the cause in integration, and Gartner expects over 40% of agentic projects to be cancelled by end of 2027. Northwind's sponsor risks a visible failed pilot.", "element": "Decision Criteria", "source_ids": ["M1", "M2"]},
        {"pain": "Data must stay in the EU and security reviews the architecture before any pilot.",
         "why_it_hurts": "No review date exists, so the start date is unknown. 62% of European organisations are seeking sovereign solutions, and banking and public services lead.", "element": "Paper Process", "source_ids": ["N", "M4"]},
    ],
    "questions": [
        {"question": "If triage fell from 18 minutes to a lower number, what would that free up in euros or in claims handled?", "element": "Metrics",
         "why_ask": "Turns time saved into a number the economic buyer cares about.", "listen_for": "Good: a euro or capacity figure. Bad: 'it would be nice'."},
        {"question": "What routing error rate did the auditors flag, and what level would close the finding?", "element": "Identify Pain",
         "why_ask": "Gives a measurable target tied to a date.", "listen_for": "Good: a named finding and a target. Bad: 'they just said it was inconsistent'."},
        {"question": "Who signs above EUR 300,000, and what do they need to see to say yes?", "element": "Economic Buyer",
         "why_ask": "Marta's authority stops at EUR 300,000. The COO decides beyond it.", "listen_for": "Good: a name and a meeting. Bad: 'we'll sort that out later'."},
        {"question": "What must the pilot show before you take it to production, and who agreed that list?", "element": "Decision Criteria",
         "why_ask": "Fixes the go/no-go rule before the pilot, so results cannot be argued away.", "listen_for": "Good: written criteria. Bad: different answers from different people."},
        {"question": "Walk me from a good pilot result to a signed contract: who, in what order, by when?", "element": "Decision Process",
         "why_ask": "Exposes steps nobody has mentioned yet.", "listen_for": "Good: dated steps. Bad: 'procurement handles that'."},
        {"question": "What do security and the data protection officer need before claim data can be shared, and how long did the last vendor take?", "element": "Paper Process",
         "why_ask": "The architecture review has no date and can block the start.", "listen_for": "Good: a checklist and a calendar slot. Bad: no owner."},
        {"question": "If we hit resistance, who inside will argue for this, and what do they gain?", "element": "Champion",
         "why_ask": "Tests whether the enthusiastic team lead has influence, not just interest.", "listen_for": "Good: a named person with access to Marta and the COO. Bad: enthusiasm without access."},
        {"question": "What else have you looked at, including building this yourselves?", "element": "Competition",
         "why_ask": "Nobody has named another vendor yet, so the field is unknown.", "listen_for": "Good: a named list and criteria. Bad: 'no one', which usually means 'not looked yet'."},
    ],
    "concerns": [
        {"concern": "Will claim data leave the EU?", "raised_by": "Security / CISO",
         "plain_answer": "Say where the model runs and where data is stored, and show the data-flow diagram before the pilot. If the standard setup cannot meet EU-only processing, say so now and offer the setup that can.",
         "source_ids": ["N", "M9", "M10"]},
        {"concern": "Is claims triage a high-risk use under the EU AI Act?", "raised_by": "Data protection officer / Legal",
         "plain_answer": "That depends on the exact use, so ask Legal to classify it before the pilot. The agreed Omnibus moves high-risk duties for stand-alone systems from August 2026 to 2 December 2027. Keep a human decision on every payout.",
         "source_ids": ["M6", "M12"]},
        {"concern": "Most AI pilots fail. Why would this one work?", "raised_by": "COO / CFO",
         "plain_answer": "Pilots fail on integration, not on the model. So the pilot runs on Northwind's own claims, with measures and a go/no-go rule agreed first. MIT's report found vendor partnerships succeeded more often than internal builds, but it is one study and does not guarantee this result.",
         "source_ids": ["M1", "M2"]},
        {"concern": "Will this break when claim formats change, as the RPA bot did?", "raised_by": "Head of Claims Operations",
         "plain_answer": "A language model reads claims more flexibly than fixed rules, but we do not ask you to take that on trust. The test set includes claims from several months and deliberate format changes, and we report the failures.",
         "source_ids": ["N"]},
        {"concern": "Will adjusters lose control of decisions?", "raised_by": "Claims team lead",
         "plain_answer": "The system proposes a route and an adjuster confirms. Payout decisions stay with people. Allianz describes the same human-in-the-loop principle for its claims agents.",
         "source_ids": ["M12"]},
        {"concern": "What will it cost to run at 120,000 claims a year?", "raised_by": "CFO",
         "plain_answer": "Give a cost per claim in the value case, using measured pilot usage. About one in five organisations say operating costs, including tokens, limit their AI use, so this question will come.",
         "source_ids": ["M3"]},
    ],
    "competitors": [
        {"name": "Do nothing / add adjusters", "positioning": "Keep the current process and hire for peaks.",
         "strength": "No project risk and no security review.", "weakness": "The audit findings stay open and the 36,000 hours remain.",
         "our_response": "Compare the cost of the open audit findings and the lost hours with the pilot cost.", "source_ids": ["N"]},
        {"name": "Build in-house", "positioning": "Use the internal IT or data team.",
         "strength": "Full control and no vendor dependence.", "weakness": "MIT's report found internal builds succeed about a third as often as purchased tools and partnerships.",
         "our_response": "Offer a joint build with a named hand-over of prompts, evaluation set and code.", "source_ids": ["M1"]},
        {"name": "Rules-based RPA again", "positioning": "Cheap, deterministic automation.",
         "strength": "Predictable and easy to audit.", "weakness": "Northwind already tried it and dropped it when claim formats changed.",
         "our_response": "Keep rules where they work and use the model for the unstructured intake, measured on format-change cases.", "source_ids": ["N"]},
        {"name": "Hyperscaler sovereign options (AWS European Sovereign Cloud, Google Distributed Cloud)", "positioning": "Run foundation models inside EU-operated or customer-hosted infrastructure.",
         "strength": "Strong answer to data-location questions. AWS is generally available in Brandenburg. Google offers Gemini on-premises, including air-gapped.", "weakness": "They supply infrastructure and models. Someone still has to build, tune and measure the triage workflow.",
         "our_response": "Say we can deploy on the customer's chosen cloud and own the triage outcome.", "source_ids": ["M9", "M10"]},
        {"name": "European sovereign model vendors (Mistral, Cohere with Aleph Alpha)", "positioning": "Sovereign, open-weight or private models for regulated industries.",
         "strength": "Mistral raised EUR 3bn and reports 125+ enterprise customers. Cohere and Aleph Alpha signed a combination agreement.", "weakness": "The Cohere and Aleph Alpha deal still needs regulatory approval. Both are far smaller than the US labs on valuation.",
         "our_response": "Ask what model quality and support the customer needs, and test on their claims rather than on benchmarks.", "source_ids": ["M7", "M8", "M11"]},
    ],
    "answer_plan": [
        "Lead with their number: 120,000 claims at 18 minutes is about 36,000 hours a year.",
        "Use claim, proof, ask: one claim, one piece of evidence, one question that moves the deal.",
        "Say what we cannot prove. Allianz's 80% cut is for simple claims and is not a promise for Northwind.",
        "Promise nothing on data residency, accuracy or timeline before the architecture review.",
        "End every call with a dated next step and a named owner.",
    ],
    "unknowns": [
        "Whether Northwind's claim types fall under an EU AI Act high-risk category. Legal must classify the use.",
        "Which cloud and model providers Northwind already uses. The customer is fictional, so there is nothing public to find.",
        "How the COO views spend above EUR 300,000.",
    ],
}


class DemoLLM:
    """Returns the canned payload that matches the prompt being asked."""

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        if "pre-sales strategist" in system.lower():
            return RESEARCH_PAYLOAD
        if "proof of value" in system.lower():
            return PILOT_PAYLOAD
        return QUALIFY_PAYLOAD
