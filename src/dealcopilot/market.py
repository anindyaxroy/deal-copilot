"""Bundled market-intelligence pack: sourced facts the research brief can cite."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

DATA = Path(__file__).parent / "data" / "market_intel.json"


@lru_cache(maxsize=1)
def pack() -> dict[str, Any]:
    return json.loads(DATA.read_text(encoding="utf-8"))


def facts_for(industry: str = "") -> list[dict[str, Any]]:
    """Facts that apply to everyone plus those tagged for this industry."""
    wanted = " ".join(industry.lower().split())
    out = []
    for fact in pack()["facts"]:
        sectors = fact["sectors"]
        if "all" in sectors or any(s in wanted or wanted in s for s in sectors if wanted):
            out.append(fact)
    return out


def as_prompt(facts: list[dict[str, Any]]) -> str:
    return "\n".join(
        f"[{f['id']}] {f['claim']} (Source: {f['source']}, {f['date']}. Caveat: {f['caveat']})" for f in facts
    )
