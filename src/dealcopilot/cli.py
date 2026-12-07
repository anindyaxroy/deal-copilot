"""Command line entry point: dealcopilot qualify | pilot | research | roi | serve."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import pilot, process, qualify, research, value
from .llm import make_llm


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dealcopilot", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    for name, helptext in (
        ("qualify", "Score discovery notes against MEDDPICC"),
        ("pilot", "Draft a proof-of-value plan from discovery notes"),
    ):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("notes", type=Path, help="Markdown or text file with discovery notes")
        p.add_argument("--provider", choices=["claude", "mistral"], default=None, help="Default: from the API key found")
        p.add_argument("--model", default=None, help="Model name (default: claude-sonnet-5-5 or mistral-large-latest)")
        p.add_argument("--server-url", default=None, help="Self-hosted Mistral endpoint")
        p.add_argument("--json", action="store_true", help="Print JSON instead of Markdown")

    rp = sub.add_parser("research", help="Research a company and write a customer brief (Claude, with web search)")
    rp.add_argument("company")
    rp.add_argument("--industry", default="")
    rp.add_argument("--notes", type=Path, default=None, help="Optional discovery notes file")
    rp.add_argument("--provider", choices=["claude", "mistral"], default=None)
    rp.add_argument("--model", default=None)
    rp.add_argument("--json", action="store_true")

    serve = sub.add_parser("serve", help="Run the web app")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)

    roi = sub.add_parser("roi", help="Build a value case from a JSON inputs file")
    roi.add_argument("inputs", type=Path)
    roi.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.command == "serve":
        try:
            from .web import serve
        except ImportError:
            print('error: the web app needs extra packages: pip install -e ".[web]"', file=sys.stderr)
            return 2
        serve(args.host, args.port)
        return 0

    if args.command == "roi":
        inputs = value.RoiInputs.model_validate_json(args.inputs.read_text(encoding="utf-8"))
        results = value.scenarios(inputs)
        if args.json:
            print(json.dumps([r.model_dump() for r in results], indent=2))
        else:
            print(value.to_markdown(inputs, results), end="")
        return 0

    try:
        llm = make_llm(args.provider, args.model, getattr(args, "server_url", None))
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.command == "research":
        notes = args.notes.read_text(encoding="utf-8") if args.notes else ""
        brief = research.build_brief(args.company, args.industry, notes, llm)
        print(brief.model_dump_json(indent=2) if args.json else research.to_markdown(brief), end="")
        return 0

    notes = args.notes.read_text(encoding="utf-8")
    if args.command == "qualify":
        card = qualify.qualify(notes, llm)
        if args.json:
            print(json.dumps({**card.model_dump(), "score": card.score, "risk": card.risk, "gates": process.gate_readiness(card)}, indent=2))
        else:
            print(qualify.to_markdown(card), end="")
    else:
        plan = pilot.build_pilot(notes, llm)
        print(plan.model_dump_json(indent=2) if args.json else pilot.to_markdown(plan), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
