"""Web app: a small FastAPI service and a single-page UI.

The API key is read from the environment on the server and never sent to the browser.
Without a key the app runs in demo mode on the bundled sample call.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import market, pilot, process, qualify, research, value
from .demo import DemoLLM, sample_notes
from .framework import GUIDE, SCORING
from .llm import LLM, make_llm, model_label, provider_name

STATIC = Path(__file__).parent / "static"


class NotesIn(BaseModel):
    notes: str = Field(min_length=20, max_length=20_000)


class ResearchIn(BaseModel):
    company: str = Field(min_length=2, max_length=120)
    industry: str = Field(default="", max_length=120)
    notes: str = Field(default="", max_length=20_000)


def _short(exc: Exception) -> str:
    text = " ".join(str(exc).split())
    return text[:300] or exc.__class__.__name__


def create_app(llm: LLM | None = None, force_demo: bool | None = None) -> FastAPI:
    """Build the app. Pass `llm` to inject a backend (tests), or rely on the environment."""
    demo = force_demo if force_demo is not None else (
        llm is None and (os.environ.get("DEALCOPILOT_DEMO") == "1" or provider_name() is None)
    )
    provider = None if demo else (provider_name() if llm is None else getattr(llm, "provider", "custom"))
    model_name = model_label(provider) if llm is None else getattr(llm, "model", None)
    state: dict[str, Any] = {"llm": llm}
    app = FastAPI(title="Deal Copilot", docs_url=None, redoc_url=None)

    def backend(notes: str) -> LLM:
        if demo:
            if " ".join(notes.split()) != " ".join(sample_notes().split()):
                raise HTTPException(
                    400,
                    "Demo mode only analyses the built-in sample call. "
                    "Set ANTHROPIC_API_KEY and restart to analyse your own notes.",
                )
            return DemoLLM()
        if state["llm"] is None:
            try:
                state["llm"] = make_llm(provider)
            except RuntimeError as exc:
                raise HTTPException(500, str(exc)) from exc
        return state["llm"]

    def run(fn, *args):
        try:
            return fn(*args)
        except HTTPException:
            raise
        except Exception as exc:  # surface model/API problems to the UI without a stack trace
            raise HTTPException(502, f"The analysis failed: {_short(exc)}") from exc

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    @app.get("/api/status")
    def status() -> dict[str, Any]:
        searching = bool(getattr(state["llm"], "can_search", False)) if state["llm"] else provider == "claude"
        return {"mode": "demo" if demo else "live", "provider": provider, "model": None if demo else model_name,
                "web_search": searching and not demo}

    @app.get("/api/framework")
    def framework() -> dict[str, Any]:
        return {"elements": GUIDE, "scoring": SCORING}

    @app.get("/api/sample")
    def sample() -> dict[str, str]:
        return {"notes": sample_notes()}

    @app.post("/api/qualify")
    def api_qualify(body: NotesIn) -> dict[str, Any]:
        card = run(qualify.qualify, body.notes, backend(body.notes))
        return {**card.model_dump(), "score": card.score, "risk": card.risk, "gates": process.gate_readiness(card)}

    @app.post("/api/pilot")
    def api_pilot(body: NotesIn) -> dict[str, Any]:
        plan = run(pilot.build_pilot, body.notes, backend(body.notes))
        return plan.model_dump()

    @app.post("/api/research")
    def api_research(body: ResearchIn) -> dict[str, Any]:
        if demo and " ".join(body.company.lower().split()) != "northwind mutual":
            raise HTTPException(
                400,
                "Demo mode researches only the sample company, Northwind Mutual. "
                "Set ANTHROPIC_API_KEY and restart to research any company on the live web.",
            )
        llm_ = DemoLLM() if demo else backend(body.notes)
        notes = body.notes or (sample_notes() if demo else "")
        brief = run(research.build_brief, body.company, body.industry, notes, llm_)
        return {**brief.model_dump(), "sourced_share": brief.sourced_share}

    @app.get("/api/market")
    def api_market(industry: str = "") -> dict[str, Any]:
        data = market.pack()
        return {"as_of": data["as_of"], "note": data["note"], "facts": market.facts_for(industry) if industry else data["facts"]}

    @app.get("/api/process")
    def api_process() -> dict[str, Any]:
        return {"stages": process.definition()}

    @app.post("/api/roi")
    def api_roi(inputs: value.RoiInputs) -> dict[str, Any]:
        return {"inputs": inputs.model_dump(), "scenarios": [r.model_dump() for r in value.scenarios(inputs)]}

    return app


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    import uvicorn

    uvicorn.run(create_app(), host=host, port=port)
