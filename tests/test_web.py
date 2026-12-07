from pathlib import Path

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from dealcopilot.demo import sample_notes  # noqa: E402
from dealcopilot.web import create_app  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


class FakeLLM:
    def __init__(self, payload=None, error=None):
        self.payload, self.error = payload or {}, error

    def complete_json(self, system, user):
        if self.error:
            raise self.error
        return self.payload


def _no_keys(monkeypatch):
    for name in ("ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "DEALCOPILOT_PROVIDER", "DEALCOPILOT_DEMO"):
        monkeypatch.delenv(name, raising=False)


def test_sample_file_in_examples_matches_packaged_copy():
    assert (ROOT / "examples" / "discovery_notes.md").read_text(encoding="utf-8") == sample_notes()


def test_demo_mode_scores_sample_and_every_quote_is_verified(monkeypatch):
    _no_keys(monkeypatch)
    client = TestClient(create_app())
    assert client.get("/api/status").json() == {"mode": "demo", "provider": None, "model": None, "web_search": False}
    data = client.post("/api/qualify", json={"notes": sample_notes()}).json()
    assert data["score"] == 56 and data["risk"] == "medium"
    assert all(e["evidence_verified"] for e in data["elements"] if e["evidence"])


def test_demo_mode_refuses_other_notes(monkeypatch):
    _no_keys(monkeypatch)
    res = TestClient(create_app()).post("/api/qualify", json={"notes": "Some other call notes, long enough to pass."})
    assert res.status_code == 400 and "sample call" in res.json()["detail"]


def test_live_mode_uses_injected_backend_and_applies_grounding_check():
    notes = "The customer said: we lose two days per month to manual reporting."
    payload = {"elements": [
        {"name": "Metrics", "status": "confirmed", "evidence": "we lose two days per month to manual reporting"},
        {"name": "Champion", "status": "confirmed", "evidence": "a quote that is not in the notes"},
    ]}
    client = TestClient(create_app(llm=FakeLLM(payload)))
    assert client.get("/api/status").json()["mode"] == "live"
    data = client.post("/api/qualify", json={"notes": notes}).json()
    by_name = {e["name"]: e for e in data["elements"]}
    assert by_name["Metrics"]["status"] == "confirmed"
    assert by_name["Champion"]["status"] == "partial"


def test_backend_errors_become_a_clean_502():
    client = TestClient(create_app(llm=FakeLLM(error=RuntimeError("upstream timeout"))))
    res = client.post("/api/qualify", json={"notes": "x" * 40})
    assert res.status_code == 502 and "upstream timeout" in res.json()["detail"]


def test_input_validation():
    client = TestClient(create_app(llm=FakeLLM()))
    assert client.post("/api/qualify", json={"notes": "short"}).status_code == 422
    assert client.post("/api/qualify", json={"notes": "x" * 20_001}).status_code == 422
    bad_roi = {"annual_cases": 0, "minutes_per_case": 1, "loaded_hourly_cost": 1,
               "automation_rate": 0.5, "annual_run_cost": 0, "one_off_cost": 0}
    assert client.post("/api/roi", json=bad_roi).status_code == 422


def test_roi_endpoint_and_framework_endpoint():
    client = TestClient(create_app(llm=FakeLLM()))
    roi = client.post("/api/roi", json={"annual_cases": 10000, "minutes_per_case": 30, "loaded_hourly_cost": 60,
                                        "automation_rate": 0.5, "annual_run_cost": 20000, "one_off_cost": 50000,
                                        "year1_ramp": 1.0}).json()
    assert [s["scenario"].split(" ")[0] for s in roi["scenarios"]] == ["conservative", "base", "upside"]
    assert len(client.get("/api/framework").json()["elements"]) == 8
    assert client.get("/").status_code == 200


def test_qualify_response_includes_stage_gates(monkeypatch):
    _no_keys(monkeypatch)
    data = TestClient(create_app()).post("/api/qualify", json={"notes": sample_notes()}).json()
    assert data["gates"]["current"] == "prove"
    assert [s["id"] for s in data["gates"]["stages"]] == ["discover", "qualify", "prove", "commit", "close"]


def test_research_demo_only_for_sample_company(monkeypatch):
    _no_keys(monkeypatch)
    client = TestClient(create_app())
    ok = client.post("/api/research", json={"company": "Northwind Mutual", "industry": "insurance"})
    assert ok.status_code == 200 and ok.json()["sourced_share"] == 100
    other = client.post("/api/research", json={"company": "Acme Bank", "industry": "banking"})
    assert other.status_code == 400 and "ANTHROPIC_API_KEY" in other.json()["detail"]


def test_research_live_uses_backend_and_reports_failures_briefly():
    payload = {"snapshot": "s", "pains": [{"pain": "p", "source_ids": ["M1"]}]}
    res = TestClient(create_app(llm=FakeLLM(payload))).post("/api/research", json={"company": "Acme", "industry": "banking"})
    assert res.status_code == 200 and res.json()["pains"][0]["basis"] == "sourced"
    bad = TestClient(create_app(llm=FakeLLM(error=RuntimeError("rate limited")))).post(
        "/api/research", json={"company": "Acme", "industry": ""})
    assert bad.status_code == 502 and "rate limited" in bad.json()["detail"]


def test_market_and_process_endpoints(monkeypatch):
    _no_keys(monkeypatch)
    client = TestClient(create_app())
    market = client.get("/api/market").json()
    assert market["as_of"] and len(market["facts"]) >= 10
    assert all(f["url"].startswith("https://") for f in market["facts"])
    assert {f["id"] for f in client.get("/api/market", params={"industry": "manufacturing"}).json()["facts"]} >= {"M14"}
    assert len(client.get("/api/process").json()["stages"]) == 5
