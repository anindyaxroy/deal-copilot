# deal-copilot

Turn customer discovery notes into an evidence-checked MEDDPICC scorecard, and turn a company name into a sourced research brief. Built for the first weeks of an enterprise AI engagement, where deals are won or lost on what you learn in discovery, how honestly you qualify it, and whether the value case survives a CFO's questions.

Runs on Claude by default. Mistral is a selectable alternative.

![Scorecard with deal stage](docs/screenshot-scorecard.png)

## What it does

| You give it | You get |
| --- | --- |
| Discovery call notes | A MEDDPICC scorecard where every "confirmed" element is backed by a quote found in your notes, the next question to ask for each gap, and the deal stage it has reached |
| A company and an industry | A research brief: where the problem hurts, questions to ask, concerns you will hear with a straight answer, competitors and alternatives, and every source |
| Business inputs | A value case with conservative, base and upside scenarios. No model involved |
| The scorecard | A proof-of-value plan with KPIs, phases, risks and a go/no-go rule |

![Research brief](docs/screenshot-research.png)

## Design decisions

- **The model extracts, code decides.** The model returns evidence and a status per element. The score, risk band, stage gates, source checks and ROI maths are plain Python, so the same evidence always gives the same result.
- **No quote, no credit.** A "confirmed" element needs a verbatim quote from your notes. If the quote is not found, the element drops to "partial" and the report says so.
- **Sourced, or labelled a guess.** Every claim in the research brief cites a source id: `N` for your notes, `W1...` for web pages found by Claude's search tool, `M1...` for the bundled market pack. Code removes ids that do not exist. A claim left with no valid source is shown as a hypothesis.
- **The brief grades itself with fixed rules.** Seven checks, no model: share of claims sourced, coverage of all eight MEDDPICC elements, evidence about this customer, source variety, competitors named, concerns answered, and gaps stated. The grade says how far to trust the brief.
- **Stage gates read the scorecard.** A stage is done only when the MEDDPICC elements it needs reach the required status, so a deal cannot advance on optimism.
- **Gaps become questions.** Every element that is not confirmed comes with the next question to ask.
- **Honest plans.** Where the notes give no baseline, the pilot plan says "to be measured" rather than inventing a number.

## How the research brief is made

1. **Plan.** Six things to learn, each tied to the MEDDPICC element it feeds: who they are, what leadership says about AI and cost, regulatory pressure, how their sector adopts AI, which vendors they already use, and what creates urgency.
2. **Load what we know.** The sourced market facts for the industry, plus your notes if included.
3. **Search the web.** Claude's web-search tool runs on those six goals.
4. **Write the brief.** The model combines findings, facts and notes. Each claim must cite a source.
5. **Check the sources.** Code verifies every cited id.
6. **Grade the brief.** Seven fixed checks. The app shows the full trace.

## Quick start

Requires Python 3.10 or newer and an Anthropic API key.

```bash
pip install -e ".[web]"
export ANTHROPIC_API_KEY=your-key      # PowerShell: $env:ANTHROPIC_API_KEY="your-key"
dealcopilot serve                      # open http://127.0.0.1:8000
```

The app listens on `127.0.0.1` only. Do not expose it to a network without adding authentication, because anyone who can reach it can spend your API credit.

With no key the app starts in **demo mode**. Results are pre-written for the bundled sample call and the fictional sample company Northwind Mutual, are not produced by a model, and are labelled as such.

### Run in the background on Windows

```powershell
$env:ANTHROPIC_API_KEY = "your-key"
$p = Start-Process -FilePath "dealcopilot" -ArgumentList "serve" -WindowStyle Hidden -PassThru `
  -RedirectStandardOutput "$PWD\app.log" -RedirectStandardError "$PWD\app.err.log"
$p.Id | Out-File "$PWD\app.pid"
```

After changing code, stop the old process before starting a new one. A running server does not pick up edited files.

```powershell
Stop-Process -Id (Get-Content app.pid) -Force
```

### Configuration

| Variable | Purpose |
| --- | --- |
| `ANTHROPIC_API_KEY` | Claude API key. Selects the Claude provider |
| `ANTHROPIC_MODEL` | Model name. Default `claude-sonnet-5-5` |
| `DEALCOPILOT_PROVIDER` | Force `claude` or `mistral` |
| `MISTRAL_API_KEY`, `MISTRAL_MODEL`, `MISTRAL_SERVER_URL` | Use Mistral, including a self-hosted endpoint. Install with `pip install -e ".[mistral]"` |
| `DEALCOPILOT_DEMO=1` | Force demo mode |

Live web search works with Claude only. With Mistral the brief uses the market pack and your notes.

## Command line

```bash
pip install -e ".[dev]"

dealcopilot qualify  examples/discovery_notes.md
dealcopilot pilot    examples/discovery_notes.md
dealcopilot roi      examples/roi_inputs.json
dealcopilot research "Company name" --industry banking [--notes examples/discovery_notes.md]
```

Add `--json` for machine-readable output, or `--provider mistral --model mistral-small-latest` to compare providers.

## The web app

| View | What it is |
| --- | --- |
| Workspace | Notes in. Scorecard with stage gates, pilot plan and value case out |
| Research | Company brief with the trace, the grade and every source |
| Market intel | The sourced fact pack, each with link, date and a caveat |
| Deal process | The five stages and the scorecard gate for each |
| How it works | The process and scoring rules |
| MEDDPICC guide | What each letter means, good evidence, what to ask, red flags, and the AI-deployment angle |

The API key is read on the server and never sent to the browser.

## Deal process

| Stage | Gate: needs on the scorecard |
| --- | --- |
| Discover | Identify Pain and Champion at least partial |
| Qualify | Metrics, Economic Buyer, Decision Criteria and Competition at least partial |
| Prove | Identify Pain, Metrics, Decision Criteria and Champion confirmed; Economic Buyer at least partial |
| Commit | Economic Buyer and Decision Process confirmed; Paper Process at least partial |
| Close | Paper Process, Decision Process, Economic Buyer and Champion confirmed |

## Scoring

Confirmed counts 1, partial 0.5, missing 0. Score is points divided by 8, times 100. Risk is low at 75 or above, medium from 45 to 74, high below 45.

## Example: value case

`dealcopilot roi examples/roi_inputs.json` (fictional customer, no API key needed):

| Scenario | Hours saved / yr | Full annual benefit (EUR) | NPV (EUR) | ROI | Payback (months) |
| --- | --- | --- | --- | --- | --- |
| conservative (60% of base rate) | 7,560 | 362,880 | 114,456 | 83% | 24.3 |
| base | 12,600 | 604,800 | 606,111 | 325% | 14.6 |
| upside (120% of base rate) | 15,120 | 725,760 | 851,939 | 446% | 12.8 |

Inputs: 120,000 claims a year, 18 minutes each, EUR 48 per hour, 35% automated, EUR 250,000 one-off, EUR 150,000 run cost a year, 3-year horizon, 10% discount rate, 50% of benefit in year 1.

## Market intelligence pack

`src/dealcopilot/data/market_intel.json` holds 15 facts about why AI projects stall, European sovereignty demand, EU AI Act timing, the vendor landscape, and two industry proof points. Each fact has a source URL, a date and a caveat. The pack was researched on 6 December 2026. Figures are the publishers' own claims, several come from vendor-run surveys, and some are forecasts. Re-check dates and figures before quoting them to a customer, in particular the EU AI Act dates, which were still being formally adopted when researched.

## Project layout

```
src/dealcopilot/
  llm.py        Claude (tool call, web search) and Mistral backends, provider selection
  schema.py     MEDDPICC elements and deterministic scoring
  qualify.py    prompt, evidence verification, scorecard rendering
  research.py   research brief: goals, source-id verification, trace, grading
  market.py     loader for the market pack
  process.py    five-stage deal process and gate readiness
  pilot.py      proof-of-value plan
  value.py      ROI and scenario model
  framework.py  MEDDPICC guide content, shared by the prompt and the UI
  web.py        FastAPI app and JSON API
  demo.py       pre-written responses for demo mode
  static/       single-page UI
  data/         sample notes and market pack
  cli.py        command line
tests/          40 offline tests
```

## Testing and known limits

The 40 tests run offline with fake LLM and fake Anthropic clients. They cover scoring, the evidence downgrade, ROI arithmetic against a hand calculation, the Claude request shape, the web-search loop, source-id verification, stage gates, grading, provider selection and the web API. The UI was checked in a headless browser in demo mode. Live runs against the Claude API were done by hand and are not part of the automated tests.

- Source checking confirms that a cited id exists. It cannot confirm that the page supports the claim, so spot-check the links before using a figure with a customer.
- The grade measures sourcing and coverage, not truth.
- Research quality depends on what is public. For a company with little public information the brief says so and leans on the market pack.
- Notes and company names are sent to the model provider. Do not paste material you are not allowed to share with it.
- Web search must be enabled for your Anthropic organisation.

## Ideas for next steps

- Compare two scorecards from consecutive calls to show how a deal moved.
- Accept call transcripts with speaker labels.
- Stream the research trace live instead of showing it when the run finishes.
- Evaluate model sizes and providers on scorecard agreement over annotated notes.

## Licence

MIT
