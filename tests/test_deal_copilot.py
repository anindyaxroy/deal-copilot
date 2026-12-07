import json

import pytest

from dealcopilot import pilot, qualify, value
from dealcopilot.llm import MistralLLM, parse_json_text
from dealcopilot.schema import ELEMENTS

NOTES = (
    'Marta says "we handle about 120,000 first-notice claims a year". '
    "The claims team lead is enthusiastic and shared sample data."
)


class FakeLLM:
    def __init__(self, payload):
        self.payload = payload
        self.calls = []

    def complete_json(self, system, user):
        self.calls.append((system, user))
        return self.payload


def test_verified_quote_stays_confirmed_and_fabricated_quote_is_downgraded():
    payload = {
        "elements": [
            {"name": "Metrics", "status": "confirmed",
             "evidence": "we handle about 120,000 first-notice claims a year"},
            {"name": "Champion", "status": "confirmed",
             "evidence": "the VP promised to sponsor the deal"},
            {"name": "Unknown Element", "status": "confirmed", "evidence": "x"},
        ],
        "summary": "Early stage.",
        "next_actions": ["Find the economic buyer"],
    }
    card = qualify.qualify(NOTES, FakeLLM(payload))
    by_name = {e.name: e for e in card.elements}

    assert [e.name for e in card.elements] == ELEMENTS
    assert by_name["Metrics"].status == "confirmed" and by_name["Metrics"].evidence_verified
    assert by_name["Champion"].status == "partial" and not by_name["Champion"].evidence_verified
    assert by_name["Competition"].status == "missing"
    assert by_name["Competition"].gap_question


def test_score_is_deterministic_and_bands_risk():
    payload = {"elements": [
        {"name": "Metrics", "status": "confirmed",
         "evidence": "we handle about 120,000 first-notice claims a year"},
        {"name": "Champion", "status": "partial", "evidence": "enthusiastic"},
    ]}
    card = qualify.qualify(NOTES, FakeLLM(payload))
    # 1.0 + 0.5 out of 8 elements = 18.75, rounded
    assert card.score == 19
    assert card.risk == "high"


def test_markdown_flags_unverified_quotes():
    payload = {"elements": [{"name": "Champion", "status": "partial", "evidence": "invented"}]}
    md = qualify.to_markdown(qualify.qualify(NOTES, FakeLLM(payload)))
    assert "quote not found in notes" in md


def test_roi_matches_hand_calculation():
    inputs = value.RoiInputs(
        annual_cases=10_000, minutes_per_case=30, loaded_hourly_cost=60,
        automation_rate=0.5, annual_run_cost=20_000, one_off_cost=50_000,
        year1_ramp=1.0,
    )
    result = value.calculate(inputs)
    assert result.hours_saved_per_year == 2500
    assert result.full_annual_benefit == 150_000
    assert result.net_cash_flows == [130_000, 130_000, 130_000]
    assert result.npv == pytest.approx(273_290.5, abs=1)
    assert result.roi_pct == pytest.approx(680.0)
    assert result.payback_months == pytest.approx(4.6, abs=0.1)


def test_roi_reports_payback_beyond_horizon():
    inputs = value.RoiInputs(
        annual_cases=1_000, minutes_per_case=10, loaded_hourly_cost=40,
        automation_rate=0.2, annual_run_cost=50_000, one_off_cost=100_000,
    )
    assert value.calculate(inputs).payback_months is None


def test_scenarios_are_ordered():
    inputs = value.RoiInputs.model_validate_json(
        '{"annual_cases": 120000, "minutes_per_case": 18, "loaded_hourly_cost": 48,'
        ' "automation_rate": 0.35, "annual_run_cost": 150000, "one_off_cost": 250000}'
    )
    low, base, high = value.scenarios(inputs)
    assert low.npv < base.npv < high.npv


def test_pilot_plan_validates_and_renders():
    payload = {
        "objective": "Cut triage time.",
        "kpis": [{"name": "Minutes per case", "baseline": "18", "target": "12", "measurement": "workflow logs"}],
        "phases": [{"name": "Setup", "weeks": 2, "activities": ["Connect data"]},
                   {"name": "Build", "weeks": 4, "activities": ["Tune prompts"]}],
        "risks": [{"risk": "Data residency", "mitigation": "EU hosting"}],
        "go_no_go": "Go if two KPIs hit target.",
    }
    plan = pilot.build_pilot(NOTES, FakeLLM(payload))
    assert "6 weeks" in pilot.to_markdown(plan)


def test_pilot_rejects_malformed_output():
    with pytest.raises(ValueError):
        pilot.build_pilot(NOTES, FakeLLM({"objective": "only this"}))


def test_parse_json_text_handles_code_fences():
    assert parse_json_text('```json\n{"a": 1}\n```') == {"a": 1}
    with pytest.raises(ValueError):
        parse_json_text("[1, 2]")


def test_mistral_wrapper_sends_json_mode_and_parses_reply():
    class Msg:
        content = json.dumps({"ok": True})

    class Choice:
        message = Msg()

    class Resp:
        choices = [Choice()]

    class Chat:
        def __init__(self):
            self.kwargs = None

        def complete(self, **kwargs):
            self.kwargs = kwargs
            return Resp()

    class Client:
        chat = Chat()

    llm = MistralLLM(model="mistral-small-latest", client=Client())
    assert llm.complete_json("sys", "usr") == {"ok": True}
    sent = Client.chat.kwargs
    assert sent["model"] == "mistral-small-latest"
    assert sent["response_format"] == {"type": "json_object"}
    assert sent["messages"][0]["role"] == "system"


def test_missing_api_key_is_a_clear_error(monkeypatch):
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="MISTRAL_API_KEY"):
        MistralLLM()
