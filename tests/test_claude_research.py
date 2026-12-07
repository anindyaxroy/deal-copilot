"""Claude backend, research brief, stage gates and provider selection. No network."""
from types import SimpleNamespace as NS

import pytest

from dealcopilot import demo, market, process, qualify, research
from dealcopilot.llm import ClaudeLLM, make_llm, parse_json_text, provider_name
from dealcopilot.schema import ELEMENTS, Element, Scorecard


def _msg(blocks, stop="end_turn"):
    return NS(content=blocks, stop_reason=stop)


class FakeAnthropic:
    """Stands in for anthropic.Anthropic: replays queued messages and records calls."""

    def __init__(self, *messages):
        self.queue, self.calls = list(messages), []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.queue.pop(0)


def test_complete_json_returns_object_even_with_surrounding_text():
    client = FakeAnthropic(_msg([NS(type="text", text='Here you go: {"a": 1} Thanks.')]))
    assert ClaudeLLM(client=client).complete_json("s", "u") == {"a": 1}
    assert "JSON" in client.calls[0]["system"]


def test_parse_json_text_rejects_non_object():
    with pytest.raises(ValueError):
        parse_json_text("[1, 2]")


def test_search_collects_text_and_sources_and_resumes_after_pause():
    first = _msg(
        [NS(type="text", text="Part one."),
         NS(type="web_search_tool_result", content=[NS(url="https://a.example", title="A", page_age="1 day")])],
        stop="pause_turn",
    )
    second = _msg(
        [NS(type="text", text="Part two."),
         NS(type="web_search_tool_result", content=[NS(url="https://a.example", title="A"), NS(url="https://b.example", title="B")])]
    )
    client = FakeAnthropic(first, second)
    text, pages = ClaudeLLM(client=client).search("research X")
    assert "Part one." in text and "Part two." in text
    assert [p.url for p in pages] == ["https://a.example", "https://b.example"]
    assert client.calls[0]["tools"][0]["type"].startswith("web_search")
    assert client.calls[1]["messages"][-1]["role"] == "assistant"


def test_search_ignores_error_results_without_a_list():
    client = FakeAnthropic(_msg([NS(type="web_search_tool_result", content=NS(type="web_search_tool_result_error")),
                                 NS(type="text", text="Nothing found.")]))
    text, pages = ClaudeLLM(client=client).search("x")
    assert text == "Nothing found." and pages == []


def test_provider_selection(monkeypatch):
    for n in ("ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "DEALCOPILOT_PROVIDER"):
        monkeypatch.delenv(n, raising=False)
    assert provider_name() is None
    monkeypatch.setenv("MISTRAL_API_KEY", "m")
    assert provider_name() == "mistral"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a")
    assert provider_name() == "claude"  # Claude wins when both keys exist
    monkeypatch.setenv("DEALCOPILOT_PROVIDER", "mistral")
    assert provider_name() == "mistral"
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    monkeypatch.delenv("MISTRAL_API_KEY")
    monkeypatch.delenv("DEALCOPILOT_PROVIDER")
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        make_llm()


def test_market_pack_is_complete_and_filters_by_industry():
    facts = market.pack()["facts"]
    ids = [f["id"] for f in facts]
    assert len(ids) == len(set(ids))
    for f in facts:
        assert f["url"].startswith("https://") and f["date"] and f["caveat"] and f["claim"]
    ins = {f["id"] for f in market.facts_for("insurance")}
    assert "M12" in ins and "M13" not in ins and "M14" not in ins
    assert "M13" in {f["id"] for f in market.facts_for("banking")}


class SearchingFake:
    """Fake backend with search + a synthesis that cites one real and one invented id."""

    can_search = True

    def search(self, prompt, max_searches=6):
        from dealcopilot.llm import WebSource

        return "Acme reported a cost programme.", [WebSource("https://acme.example/news", "Acme news", "2026-11")]

    def complete_json(self, system, user):
        assert "untrusted" in system.lower()
        assert "[W1] Acme news" in user and "Acme reported a cost programme." in user
        return {
            "snapshot": "Acme is under cost pressure.",
            "pains": [
                {"pain": "Costs are rising", "why_it_hurts": "Margin", "element": "metrics", "source_ids": ["W1", "W99"]},
                {"pain": "Unsupported guess", "why_it_hurts": "?", "element": "Champion", "source_ids": ["W99"]},
                {"pain": "", "source_ids": ["W1"]},
            ],
            "questions": [{"question": "What does it cost today?", "element": "Metrics"}],
            "concerns": [{"concern": "Data location", "plain_answer": "Show the diagram.", "source_ids": ["M4"]}],
            "competitors": [{"name": "Do nothing", "source_ids": []}],
            "answer_plan": ["Claim, proof, ask."],
        }


def test_brief_drops_invented_source_ids_and_labels_unsourced_claims():
    brief = research.build_brief("Acme", "banking", "", SearchingFake())
    assert [p.pain for p in brief.pains] == ["Costs are rising", "Unsupported guess"]
    assert brief.pains[0].source_ids == ["W1"] and brief.pains[0].basis == "sourced"
    assert brief.pains[0].element == "Metrics"  # canonical element name
    assert brief.pains[1].source_ids == [] and brief.pains[1].basis == "hypothesis"
    assert brief.concerns[0].basis == "sourced" and brief.competitors[0].basis == "hypothesis"
    assert {s.id for s in brief.sources} == {"W1", "M4"}  # only cited sources are listed
    assert brief.web_search is True and brief.sourced_share == 50


def test_brief_without_search_backend_uses_market_pack_only():
    class NoSearch:
        def complete_json(self, system, user):
            assert "(no web research available)" in user
            return {"pains": [{"pain": "p", "source_ids": ["M1"]}]}

    brief = research.build_brief("Acme", "", "", NoSearch())
    assert brief.web_search is False and brief.pains[0].basis == "sourced"


def test_demo_brief_is_fully_sourced_and_markdown_renders():
    brief = research.build_brief("Northwind Mutual", "insurance", demo.sample_notes(), demo.DemoLLM())
    assert brief.sourced_share == 100 and len(brief.questions) >= 8
    assert {q.element for q in brief.questions} <= set(ELEMENTS)
    md = research.to_markdown(brief)
    assert "## Where it hurts" in md and "[M1]" in md


def _card(**status):
    return Scorecard(elements=[Element(name=n, status=status.get(n.replace(" ", "_"), "missing")) for n in ELEMENTS])


def test_stage_gates_block_on_missing_evidence():
    card = qualify.qualify(demo.sample_notes(), demo.DemoLLM())
    gates = process.gate_readiness(card)
    assert gates["current"] == "prove"
    prove = next(s for s in gates["stages"] if s["id"] == "prove")
    # Sample call: Metrics and Pain are confirmed, but criteria and champion are only partial.
    assert {b["element"] for b in prove["blockers"]} == {"Decision Criteria", "Champion"}
    assert all(b["have"] != b["need"] for b in prove["blockers"])


def test_gates_all_pass_when_everything_confirmed_and_none_when_empty():
    full = process.gate_readiness(_card(**{n.replace(" ", "_"): "confirmed" for n in ELEMENTS}))
    assert all(s["passed"] for s in full["stages"]) and full["current"] == "close"
    empty = process.gate_readiness(_card())
    assert empty["current"] == "discover" and not any(s["passed"] for s in empty["stages"])


def test_complete_json_uses_tool_call_and_ignores_malformed_text():
    # The reported failure: free-text JSON with a missing comma. The tool input is already parsed.
    bad_text = NS(type="text", text='{"a": [{"x": 1} {"x": 2}]}')
    tool = NS(type="tool_use", input={"a": [{"x": 1}, {"x": 2}]})
    client = FakeAnthropic(_msg([bad_text, tool]))
    assert ClaudeLLM(client=client).complete_json("s", "u") == {"a": [{"x": 1}, {"x": 2}]}
    call = client.calls[0]
    assert "tool_choice" not in call  # some models reject a forced tool
    assert call["tools"][0]["input_schema"]["type"] == "object"


def test_complete_json_retries_once_after_a_bad_answer():
    bad = _msg([NS(type="text", text='{"a": [1 2]}')])
    good = _msg([NS(type="tool_use", input={"a": [1, 2]})])
    client = FakeAnthropic(bad, good)
    assert ClaudeLLM(client=client).complete_json("s", "u") == {"a": [1, 2]}
    assert len(client.calls) == 2


def test_complete_json_text_fallback_error_shows_where_it_broke():
    bad = _msg([NS(type="text", text='{"a": [{"x": 1} {"x": 2}]}')])
    client = FakeAnthropic(bad, bad)
    with pytest.raises(RuntimeError, match=r"no usable JSON.*Near: .*\{\"x\": 1\}"):
        ClaudeLLM(client=client).complete_json("s", "u")


def test_complete_json_reports_truncation():
    client = FakeAnthropic(_msg([NS(type="text", text="{")], stop="max_tokens"))
    with pytest.raises(RuntimeError, match="cut off"):
        ClaudeLLM(client=client).complete_json("s", "u")


def test_trace_has_six_steps_and_explains_what_was_searched():
    brief = research.build_brief("Acme", "banking", "", SearchingFake())
    assert [s.n for s in brief.trace] == [1, 2, 3, 4, 5, 6]
    assert len(brief.trace[0].items) == len(research.GOALS) == 6
    assert brief.trace[2].status == "done" and "acme.example" in brief.trace[2].items[0]
    check = brief.trace[4]
    assert check.status == "warn" and "2 did not match any real source" in check.items[0]  # W99 cited twice
    assert all(g[0] in research.RESEARCH_PROMPT for g in research.GOALS)


def test_trace_marks_search_skipped_without_a_searching_backend():
    brief = research.build_brief("Northwind Mutual", "insurance", demo.sample_notes(), demo.DemoLLM())
    assert brief.trace[2].status == "skipped"


def test_evaluation_is_deterministic_and_flags_a_thin_brief():
    thin = research.build_brief("Acme", "banking", "", SearchingFake())
    names = {c.name: c.passed for c in thin.evaluation.checks}
    assert names["Every MEDDPICC element has a question"] is False  # fake returns one question
    assert names["Gaps are stated"] is False and thin.evaluation.total == 7
    assert thin.evaluation.grade.startswith("Thin")
    full = research.build_brief("Northwind Mutual", "insurance", demo.sample_notes(), demo.DemoLLM())
    assert full.evaluation.passed >= 6 and full.evaluation.grade == "Strong"
