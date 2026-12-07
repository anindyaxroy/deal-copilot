"""LLM backends that return parsed JSON.

The rest of the package depends only on the `LLM` protocol, so tests use a fake
and a deployment can swap backends. Claude is the default; Mistral (including a
self-hosted endpoint via `server_url`) stays available. Only `ClaudeLLM` can
search the web, which the research brief needs.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any, Protocol

DEFAULT_MODEL = "mistral-large-latest"  # Mistral default, kept for backward compatibility
CLAUDE_MODEL = "claude-sonnet-5-5"
SEARCH_TOOL = "web_search_20250305"


class LLM(Protocol):
    def complete_json(self, system: str, user: str) -> dict[str, Any]: ...


def _load_client_class():
    # Newer SDK releases expose the client under `mistralai.client`.
    try:
        from mistralai.client import Mistral
    except ImportError:
        from mistralai import Mistral
    return Mistral


def parse_json_text(text: str) -> dict[str, Any]:
    """Parse a JSON object from model output, tolerating code fences."""
    cleaned = text.strip()
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, flags=re.DOTALL)
    if fenced:
        cleaned = fenced.group(1)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        # Models sometimes add a sentence around the object; take the outermost braces.
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise
        data = json.loads(cleaned[start : end + 1])
    if not isinstance(data, dict):
        raise ValueError("Model returned JSON that is not an object")
    return data


def _message_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    # Some responses return a list of content chunks.
    return "".join(getattr(chunk, "text", "") or "" for chunk in content)


class MistralLLM:
    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        server_url: str | None = None,
        client: Any = None,
    ) -> None:
        self.model = model or os.environ.get("MISTRAL_MODEL", DEFAULT_MODEL)
        if client is None:
            key = api_key or os.environ.get("MISTRAL_API_KEY")
            if not key:
                raise RuntimeError("Set MISTRAL_API_KEY (see .env.example).")
            url = server_url or os.environ.get("MISTRAL_SERVER_URL")
            kwargs: dict[str, Any] = {"api_key": key}
            if url:
                kwargs["server_url"] = url
            client = _load_client_class()(**kwargs)
        self.client = client

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        response = self.client.chat.complete(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={"type": "json_object"},
            temperature=0,
        )
        return parse_json_text(_message_text(response.choices[0].message.content))


class WebSource:
    """A page the model found while searching."""

    def __init__(self, url: str, title: str = "", page_age: str = "") -> None:
        self.url, self.title, self.page_age = url, title, page_age


class ClaudeLLM:
    """Claude via the Anthropic API, with the server-side web search tool."""

    can_search = True

    def __init__(self, model: str | None = None, api_key: str | None = None, client: Any = None) -> None:
        self.model = model or os.environ.get("ANTHROPIC_MODEL", CLAUDE_MODEL)
        if client is None:
            key = api_key or os.environ.get("ANTHROPIC_API_KEY")
            if not key:
                raise RuntimeError("Set ANTHROPIC_API_KEY (see .env.example).")
            import anthropic

            client = anthropic.Anthropic(api_key=key)
        self.client = client

    @staticmethod
    def _text(message: Any) -> str:
        return "".join(getattr(b, "text", "") or "" for b in message.content if getattr(b, "type", "") == "text")

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        """Ask for a JSON object through a tool call.

        The API returns tool input already parsed, so a missing comma in free text
        cannot break it. tool_choice is left on auto because some models reject a
        forced tool. If no tool block comes back, fall back to parsing text, and
        retry once before giving up.
        """
        last: Exception | None = None
        text = ""
        for _ in range(2):
            message = self.client.messages.create(
                model=self.model,
                max_tokens=8192,
                system=system + "\nAnswer by calling the submit tool exactly once, with the complete JSON object as its input.",
                tools=[{
                    "name": "submit",
                    "description": "Submit the finished answer as a JSON object.",
                    "input_schema": {"type": "object", "additionalProperties": True},
                }],
                messages=[{"role": "user", "content": user}],
            )
            if getattr(message, "stop_reason", "") == "max_tokens":
                raise RuntimeError("The model's answer was cut off before it finished. Raise max_tokens in llm.py or ask for fewer items.")
            for block in message.content:
                if getattr(block, "type", "") == "tool_use":
                    data = block.input
                    if isinstance(data, str):
                        try:
                            data = parse_json_text(data)
                        except ValueError as exc:
                            last = exc
                            continue
                    if isinstance(data, dict) and data:
                        return data
            text = self._text(message)
            try:
                return parse_json_text(text)
            except ValueError as exc:
                last = exc
        pos = getattr(last, "pos", 0)
        near = " ".join(text[max(0, pos - 60): pos + 60].split())
        raise RuntimeError(f"The model returned no usable JSON ({last}). Near: ...{near}...") from last

    def search(self, prompt: str, max_searches: int = 6) -> tuple[str, list[WebSource]]:
        """Run a web-research turn. Returns the findings text and the pages consulted."""
        messages: list[dict[str, Any]] = [{"role": "user", "content": prompt}]
        tools = [{"type": SEARCH_TOOL, "name": "web_search", "max_uses": max_searches}]
        texts: list[str] = []
        sources: dict[str, WebSource] = {}
        for _ in range(4):  # a search turn can pause; resume a few times at most
            message = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=(
                    "You are a research analyst preparing for a sales call. Search the web, then write "
                    "concise findings. Give facts with figures and dates. Say clearly when something "
                    "could not be found. Never invent numbers."
                ),
                tools=tools,
                messages=messages,
            )
            for block in message.content:
                kind = getattr(block, "type", "")
                if kind == "text":
                    texts.append(block.text)
                elif kind == "web_search_tool_result" and isinstance(getattr(block, "content", None), list):
                    for item in block.content:
                        url = getattr(item, "url", "")
                        if url and url not in sources:
                            sources[url] = WebSource(url, getattr(item, "title", "") or "", getattr(item, "page_age", "") or "")
            if getattr(message, "stop_reason", "") != "pause_turn":
                break
            messages = [messages[0], {"role": "assistant", "content": message.content}]
        return "\n".join(texts).strip(), list(sources.values())


def provider_name() -> str | None:
    """Pick a provider from the environment. DEALCOPILOT_PROVIDER forces one."""
    forced = os.environ.get("DEALCOPILOT_PROVIDER", "").strip().lower()
    if forced in ("claude", "anthropic"):
        return "claude"
    if forced == "mistral":
        return "mistral"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "claude"
    if os.environ.get("MISTRAL_API_KEY"):
        return "mistral"
    return None


def make_llm(provider: str | None = None, model: str | None = None, server_url: str | None = None) -> LLM:
    provider = provider or provider_name()
    if provider == "claude":
        return ClaudeLLM(model=model)
    if provider == "mistral":
        return MistralLLM(model=model, server_url=server_url)
    raise RuntimeError("No API key found. Set ANTHROPIC_API_KEY (or MISTRAL_API_KEY); see .env.example.")


def model_label(provider: str | None) -> str | None:
    if provider == "claude":
        return os.environ.get("ANTHROPIC_MODEL", CLAUDE_MODEL)
    if provider == "mistral":
        return os.environ.get("MISTRAL_MODEL", DEFAULT_MODEL)
    return None
