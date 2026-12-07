"""Transparent value case: every number comes from an input you can challenge.

No model is involved. A customer's finance team can follow the arithmetic.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class RoiInputs(BaseModel):
    name: str = "Use case"
    annual_cases: float = Field(gt=0, description="Volume of cases per year")
    minutes_per_case: float = Field(gt=0, description="Handling time today")
    loaded_hourly_cost: float = Field(gt=0, description="Fully loaded cost per hour")
    automation_rate: float = Field(gt=0, le=1, description="Share of handling time removed")
    annual_run_cost: float = Field(ge=0, description="Licences, inference, support per year")
    one_off_cost: float = Field(ge=0, description="Implementation and change cost")
    years: int = Field(default=3, ge=1, le=10)
    discount_rate: float = Field(default=0.10, ge=0, lt=1)
    year1_ramp: float = Field(default=0.5, gt=0, le=1, description="Share of full benefit in year 1")
    currency: str = "EUR"


class RoiResult(BaseModel):
    scenario: str
    hours_saved_per_year: float
    full_annual_benefit: float
    net_cash_flows: list[float]
    npv: float
    roi_pct: float | None
    payback_months: float | None


def calculate(inputs: RoiInputs, scenario: str = "base", rate_factor: float = 1.0) -> RoiResult:
    rate = min(inputs.automation_rate * rate_factor, 1.0)
    hours = inputs.annual_cases * inputs.minutes_per_case / 60 * rate
    full_benefit = hours * inputs.loaded_hourly_cost

    flows = []
    for year in range(1, inputs.years + 1):
        share = inputs.year1_ramp if year == 1 else 1.0
        flows.append(full_benefit * share - inputs.annual_run_cost)

    npv = -inputs.one_off_cost + sum(
        f / (1 + inputs.discount_rate) ** y for y, f in enumerate(flows, 1)
    )

    roi = None
    if inputs.one_off_cost > 0:
        roi = (sum(flows) - inputs.one_off_cost) / inputs.one_off_cost * 100

    payback = None
    cumulative = -inputs.one_off_cost
    if cumulative >= 0:
        payback = 0.0
    else:
        for year, flow in enumerate(flows, 1):
            if flow > 0 and cumulative + flow >= 0:
                payback = 12 * (year - 1) + 12 * (-cumulative / flow)
                break
            cumulative += flow

    return RoiResult(
        scenario=scenario,
        hours_saved_per_year=round(hours, 1),
        full_annual_benefit=round(full_benefit, 2),
        net_cash_flows=[round(f, 2) for f in flows],
        npv=round(npv, 2),
        roi_pct=None if roi is None else round(roi, 1),
        payback_months=None if payback is None else round(payback, 1),
    )


def scenarios(inputs: RoiInputs) -> list[RoiResult]:
    """Conservative, base and upside cases on the automation rate only."""
    return [
        calculate(inputs, "conservative (60% of base rate)", 0.6),
        calculate(inputs, "base", 1.0),
        calculate(inputs, "upside (120% of base rate)", 1.2),
    ]


def to_markdown(inputs: RoiInputs, results: list[RoiResult]) -> str:
    cur = inputs.currency
    lines = [
        f"# Value case: {inputs.name}",
        "",
        f"{inputs.annual_cases:,.0f} cases a year at {inputs.minutes_per_case:g} minutes each, "
        f"{inputs.loaded_hourly_cost:g} {cur} per hour, {inputs.automation_rate:.0%} automated, "
        f"{inputs.years}-year horizon, {inputs.discount_rate:.0%} discount rate, "
        f"{inputs.year1_ramp:.0%} of benefit in year 1.",
        "",
        f"| Scenario | Hours saved / yr | Full annual benefit ({cur}) | NPV ({cur}) | ROI | Payback (months) |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        roi = "n/a" if r.roi_pct is None else f"{r.roi_pct:,.0f}%"
        pay = "beyond horizon" if r.payback_months is None else f"{r.payback_months:.1f}"
        lines.append(
            f"| {r.scenario} | {r.hours_saved_per_year:,.0f} | {r.full_annual_benefit:,.0f} "
            f"| {r.npv:,.0f} | {roi} | {pay} |"
        )
    lines += [
        "",
        f"One-off cost {inputs.one_off_cost:,.0f} {cur}, run cost {inputs.annual_run_cost:,.0f} {cur} per year.",
    ]
    return "\n".join(lines) + "\n"
