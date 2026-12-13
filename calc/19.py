#!/usr/bin/env python3
"""FAC-19 reproducible arithmetic: grid interconnection queues, long-lead equipment,
transformer sizing, siting (electricity price), capacity-planning lead time, and the
large-load-loss events reviewed by NERC.

Numbers used in book/19-power-capacity-supply-chain.md or its figures come from this script; some
printed lines are cross-checks only (e.g. 2028 average GW, PJM CAGR, doubling years, 1,260 / 1,500)
and do not appear in the text. Standard library only. Parameters marked "illustrative" are assumptions for worked
examples, not data from any site.

  python3 calc/19.py
"""

import math
from decimal import ROUND_HALF_UP, Decimal

HOURS_PER_YEAR = 8760
DAYS_PER_MONTH = 365.25 / 12


def avg_power_gw(twh):
    """Average power in GW for an annual energy in TWh: GW = TWh * 1000 / 8760.

    LBNL 2024 United States Data Center Energy Usage Report: 176 TWh in 2023,
    325-580 TWh in 2028.
    """
    return twh * 1000.0 / HOURS_PER_YEAR


def demand_gw(twh, utilization):
    """Installed demand in GW at an average capacity utilization: GW = TWh*1000/8760/u.

    LBNL 2024 states that 325-580 TWh at 50% utilization is 74-132 GW.
    """
    return avg_power_gw(twh) / utilization


def cagr(start, end, years):
    """Compound annual growth rate: (end/start)^(1/years) - 1."""
    return (end / start) ** (1.0 / years) - 1.0


def doubling_years(growth):
    """Years to double at a constant growth rate: ln 2 / ln(1 + g)."""
    return math.log(2.0) / math.log(1.0 + growth)


def weeks_to_months(weeks):
    """Weeks to months: weeks * 7 / (365.25 / 12)."""
    return weeks * 7.0 / DAYS_PER_MONTH


def facility_kw(it_kw, pue):
    """Facility power from IT power: P_facility = P_IT * PUE (PUE from Uptime 2024: 1.56)."""
    return it_kw * pue


def kva(kw, pf):
    """Apparent power: S (kVA) = P (kW) / power factor (Schneider WP 15 definition)."""
    return kw / pf


def it_from_substation(limit_mw, pue):
    """IT load that fits under a substation load limit: P_IT = P_limit / PUE.

    Dominion's planning criterion caps load on one substation at 300 MW (NERC LLTF white
    paper, 2025).
    """
    return limit_mw / pue


def transformer_plan(s_kva, unit_kva, topology):
    """Units and installed kVA for one load S on transformers of a given unit rating.

    "2N": two independent paths, each path holds ceil(S/unit) units.
    "N+1": ceil(S/unit) + 1 units on one path.
    Returns (units, installed_kva, normal_loading_per_unit).
    """
    n = math.ceil(s_kva / unit_kva)
    if topology == "2N":
        units = 2 * n
    elif topology == "N+1":
        units = n + 1
    else:
        raise ValueError(topology)
    installed = units * unit_kva
    return units, installed, s_kva / installed


def annual_cost_musd(avg_mw, cents_per_kwh):
    """Annual energy cost in million USD: MW * 8760 h * 1000 kWh/MWh * cents / 100 / 1e6."""
    return avg_mw * HOURS_PER_YEAR * 1000.0 * cents_per_kwh / 100.0 / 1e6


def trigger_utilization(growth, lead_years):
    """Utilization at which the next block must be started so it lands just as the current
    capacity fills: u* = 1 / (1 + g)^L (illustrative planning arithmetic).
    """
    return 1.0 / (1.0 + growth) ** lead_years


def headroom_years(capacity, load, growth):
    """Years until load reaches capacity at constant growth: T = ln(C / L0) / ln(1 + g)."""
    return math.log(capacity / load) / math.log(1.0 + growth)


def years_1dp(months):
    """Months as years to one decimal, rounding half up (87 months = 7.25 -> 7.3)."""
    return (Decimal(months) / 12).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def critical_path(chains):
    """Lead time of parallel chains that start together: the longest serial chain wins.
    Each chain is a list of step durations in months.
    """
    return max(sum(c) for c in chains)


def main():
    print("== 1. Data center electricity, background (LBNL 2024) ==")
    print(f"2023: 176 TWh -> average {avg_power_gw(176):.1f} GW")
    for label, twh in [("2028 low", 325), ("2028 high", 580)]:
        print(
            f"{label}: {twh} TWh -> average {avg_power_gw(twh):.1f} GW, "
            f"at 50% utilization {demand_gw(twh, 0.5):.0f} GW"
        )
    print(f"2023 -> 2028 multiple: {325 / 176:.1f}x to {580 / 176:.1f}x")

    print("\n== 2. Interconnection queues ==")
    print(
        f"Queued Up 2026: median IR->COD 61 months = {61 / 12:.1f} years; "
        f"vs 22 months in 2008: {61 / 22:.1f}x"
    )
    print(
        f"13% of 2000-2020 requested capacity built -> {1 / 0.13:.1f} GW requested per GW built"
    )
    print(f"ERCOT large loads tracked 410 GW vs record peak 91.1 GW: {410 / 91.1:.1f}x")
    print(f"  data center share ~87%: {410 * 0.87:.0f} GW")
    print(f"ERCOT record 91.1 GW vs 85.5 GW: +{91.1 / 85.5 - 1:.1%} (EIA rounds to 6%)")
    base_2026 = 222106 - 65733
    print(
        f"PJM summer peak base = 222,106 - 65,733 = {base_2026:,} MW; "
        f"10-year CAGR {cagr(base_2026, 222106, 10):.2%}"
    )
    print(f"PJM 3.6%/yr doubling time: {doubling_years(0.036):.1f} years")
    print(
        f"ERCOT crypto LEL events: 26 in Jan 2023-Sep 2025 (33 months) -> "
        f"{26 / 33 * 12:.1f} per year"
    )

    print("\n== 3. Long-lead equipment ==")
    print(
        f"WoodMac via NIAC: 50 -> 120 weeks = {120 / 50:.1f}x; "
        f"120 weeks = {weeks_to_months(120):.1f} months"
    )
    print(
        f"large transformers 80-210 weeks = {weeks_to_months(80):.1f}-"
        f"{weeks_to_months(210):.1f} months"
    )
    print(f"50 weeks = {weeks_to_months(50):.1f} months")
    print(f"NREL: up to 24 months = 4x pre-2022 -> pre-2022 about {24 / 4:.0f} months")

    print("\n== 4. Transformer sizing (illustrative: IT 20 MW, PUE 1.56, PF 0.95) ==")
    it_kw, pue, pf = 20000, 1.56, 0.95
    p = facility_kw(it_kw, pue)
    s = kva(p, pf)
    print(f"facility {p:,.0f} kW -> {s:,.0f} kVA = {s / 1000:.1f} MVA")
    for topo in ("2N", "N+1"):
        units, inst, load = transformer_plan(s, 2500, topo)
        print(
            f"  2,500 kVA units, {topo}: {units} units, installed {inst / 1000:.1f} MVA "
            f"({inst / s:.0%} of load), normal loading {load:.0%}"
        )
    for topo, unit in (("2N", 40000), ("N+1", 20000)):
        units, inst, load = transformer_plan(s, unit, topo)
        print(
            f"  {unit / 1000:.0f} MVA main units, {topo}: {units} units, installed "
            f"{inst / 1000:.0f} MVA, normal loading {load:.0%}"
        )
    it_cap = it_from_substation(300, pue)
    print(f"300 MW substation cap / PUE 1.56 = {it_cap:.1f} MW IT")
    print(
        f"1,000 MW campus at 300 MW per substation: {math.ceil(1000 / 300)} substations"
    )
    print(f"NERC 1,500 MW event vs 300 MW per-substation N-1 limit: {1500 / 300:.0f}x")
    print(f"sustained 1,260 of 1,500 MW: {1260 / 1500:.0%}")

    print(
        "\n== 5. Electricity price, 100 MW average load (EIA Table 5.6.A, industrial, Sep 2026) =="
    )
    print(f"energy: {100 * HOURS_PER_YEAR:,} MWh per year")
    prices = [
        ("Texas", 6.99),
        ("Washington", 7.59),
        ("U.S. total", 9.52),
        ("Virginia", 9.86),
        ("California", 24.17),
    ]
    for name, c in prices:
        print(
            f"  {name} {c} cents/kWh -> {annual_cost_musd(100, c):.1f} M USD per year"
        )
    diff = annual_cost_musd(100, 24.17) - annual_cost_musd(100, 6.99)
    print(
        f"  California - Texas: {diff:.1f} M USD; ratio "
        f"{annual_cost_musd(100, 24.17) / annual_cost_musd(100, 6.99):.1f}x"
    )
    print(f"LBNL water 21.2 -> 66 billion liters (2014 -> 2023): {66 / 21.2:.1f}x")

    print("\n== 6. Planning lead time (illustrative) ==")
    for g in (0.10, 0.20, 0.30):
        row = ", ".join(
            f"L={L}y {trigger_utilization(g, L):.1%}" for L in (2, 3, 4, 5, 6, 7)
        )
        print(f"g={g:.0%}: {row}")
    print(f"PJM-like g=3.6%, L=5y: {trigger_utilization(0.036, 5):.1%}")
    print(
        f"headroom: 100 MW at 60 MW, g=30%: {headroom_years(100, 60, 0.30):.2f} years"
    )
    print(
        f"headroom: 100 MW at 35 MW, g=30%: {headroom_years(100, 35, 0.30):.2f} years"
    )

    site, study, xfmr, install, design, build, line = 6, 18, 28, 3, 6, 18, 60
    building = [site, design, build, install]
    plans = [
        ("A order transformer after study", [[site, study, xfmr, install], building]),
        (
            "B pre-order transformer at site selection",
            [[site, xfmr, install], [site, study, install], building],
        ),
        ("C new transmission line needed", [[site, study, line, install], building]),
    ]
    print(
        f"steps (months): site {site}, study {study}, transformer {xfmr}, "
        f"install {install}, design {design}, build {build}, line {line}"
    )
    print(f"building chain alone: {sum(building)} months")
    for name, chains in plans:
        m = critical_path(chains)
        print(
            f"  {name}: {m} months = {years_1dp(m)} years; trigger at g=30% "
            f"{trigger_utilization(0.30, m / 12):.1%}, at g=10% "
            f"{trigger_utilization(0.10, m / 12):.1%}"
        )

    print(
        f"plan A with study delayed 36 more months (Dominion upper bound): "
        f"{critical_path(plans[0][1]) + 36} months"
    )

    print(
        "\n== 7. Transformer slips 12 months (illustrative: 100 MW block, g=30%, plan A) =="
    )
    lead = critical_path(plans[0][1])
    u0 = trigger_utilization(0.30, lead / 12)
    print(
        f"plan A {lead} months, start at utilization {u0:.1%} ({u0 * 100:.1f} MW of 100 MW)"
    )
    at_plan = u0 * 1.3 ** (lead / 12)
    at_slip = u0 * 1.3 ** ((lead + 12) / 12)
    print(
        f"load at planned date {at_plan:.0%}, at slipped date {at_slip:.0%} "
        f"-> {at_slip * 100 - 100:.0f} MW demand without capacity"
    )
    print(
        f"to absorb a 12-month slip, plan for {lead + 12} months and start at "
        f"{trigger_utilization(0.30, (lead + 12) / 12):.1%}"
    )


if __name__ == "__main__":
    main()
