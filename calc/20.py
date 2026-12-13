#!/usr/bin/env python3
"""FAC-20 reproducible arithmetic: efficiency and sustainability metrics versus reliability.

Site and source water (WUE, WUEsource) for evaporative versus air-cooled designs, CUE as
CEF x PUE, location-based versus market-based scope 2 from a published inventory, hourly
24/7 CFE scoring before and after shifting flexible load, the power a cluster sheds when
flexible CPU is curtailed, the demand-response window colliding with a regional failover,
ASHRAE relative failure rate (X-factor) at higher inlet temperatures, thermal ride-through
lost by raising the setpoint, UPS eco-mode energy saved versus exposure, and the NERC
2024-07-10 load-loss timeline.

Numbers in book/20-efficiency-sustainability.md and its figures come from this script; the per-slot
hourly score lines are a cross-check only.
Standard library only. Values marked "illustrative" are assumed parameters, not measurements.

  python3 calc/20.py
"""

from datetime import datetime

HOURS_PER_YEAR = 8760
LITERS_PER_GALLON = 3.78541


# ---------------------------------------------------------------- 1. xUE family
def wue_source(site_wue, pue, ewif):
    """WUEsource = EWIF x PUE + WUE_site, in L/kWh of IT energy.

    The Green Grid WP#35 (2011), equation 4. EWIF is the water consumed at the power plant per
    kWh delivered; WP#35 gives 1.8 L/kWh as the U.S. aggregate and 0 for wind and PV.
    """
    return ewif * pue + site_wue


def cue(cef, pue):
    """CUE = CEF x PUE, in kgCO2e per kWh of IT energy (The Green Grid WP#32, 2010, equation 2)."""
    return cef * pue


def overhead_cut(pue_a, pue_b):
    """Share of non-IT overhead removed going from pue_a to pue_b: 1 - (pue_b - 1)/(pue_a - 1)."""
    return 1 - (pue_b - 1) / (pue_a - 1)


# ---------------------------------------------------------------- 2. scope 2 and 24/7 CFE
GOOGLE_2024_SCOPE2 = {  # tCO2e, Google 2025 Environmental Report, Alphabet schedule by region
    "North America": (8_293_200, 1_161_200),
    "EMEA": (1_033_800, 82_700),
    "Latin America": (147_100, 13_900),
    "Asia Pacific": (1_809_100, 1_801_300),
    "Global": (11_283_200, 3_059_100),
}


def cfe_score(load, contracted_gen, grid_cfe):
    """Hourly CFE score over a day (Google, 24/7 CFE Methodologies and Metrics, 2021, eq. 1-3).

    contracted CFE(h) = min(load(h), gen(h)); consumed grid CFE(h) = (load - contracted) x grid%.
    Excess contracted generation in an hour does not carry into other hours.
    Returns (score, contracted_total, grid_total). Inputs are per-slot averages in MW; slots have
    equal length so the ratio is the same as with MWh.
    """
    contracted = [min(l, g) for l, g in zip(load, contracted_gen)]
    grid = [(l - c) * grid_cfe for l, c in zip(load, contracted)]
    return (sum(contracted) + sum(grid)) / sum(load), sum(contracted), sum(grid)


def shift_flexible(gen, inflexible, flex_total, cap):
    """Greedy day-ahead shaping: fill flexible load into the slots with the most contracted CFE,
    up to the cluster cap, keeping daily flexible work constant (sum of deltas = 0, as in
    Radovanovic et al. 2023). Units: MW per slot."""
    load = [inflexible] * len(gen)
    left = flex_total
    for i in sorted(range(len(gen)), key=lambda k: -gen[k]):
        add = min(cap - inflexible, left)
        load[i] += add
        left -= add
        if left <= 0:
            break
    return load


# ---------------------------------------------------------------- 3. flexible load as a grid resource
def cluster_power(p_max, idle_frac, util):
    """Linear power model P = P_idle + (P_max - P_idle) x u (illustrative; Radovanovic et al. use a
    piecewise-linear CPU-to-power model with < 5% daily error for > 95% of power domains)."""
    return p_max * (idle_frac + (1 - idle_frac) * util)


def dr_failover(cap, inflex, flex, dr_target, failover_in, window_h):
    """Demand-response window in region A while region B fails over part of its load into A.

    Returns (load_during_window, extra_needed_mw, extra_possible_mw, dr_shortfall_mw,
    load_after_window, headroom_after, backlog_mwh). All values illustrative MW / MWh.
    Backlog assumes the failover lands at the start of the window and both pauses (the DR pause
    and the extra pause) last the whole window.
    """
    paused = min(
        flex, inflex + flex - dr_target
    )  # flexible MW paused to reach the DR target
    during = inflex + (flex - paused) + failover_in
    extra_needed = during - dr_target
    extra_possible = flex - paused
    shortfall = extra_needed - extra_possible
    after = inflex + flex + failover_in
    backlog = paused * window_h + extra_possible * window_h
    return during, extra_needed, extra_possible, shortfall, after, cap - after, backlog


# ---------------------------------------------------------------- 4. efficiency versus reliability
X_FACTOR = {  # ASHRAE TC 9.9 2011 whitepaper, Appendix C, Table C-1 (avg, lower, upper), 7x24x365
    15.0: (0.72, 0.72, 0.72),
    17.5: (0.87, 0.80, 0.95),
    20.0: (1.00, 0.88, 1.14),
    22.5: (1.13, 0.96, 1.31),
    25.0: (1.24, 1.04, 1.43),
    27.5: (1.34, 1.12, 1.54),
    30.0: (1.42, 1.19, 1.63),
    32.5: (1.48, 1.27, 1.69),
    35.0: (1.55, 1.35, 1.74),
}


def failures(servers, afr_at_20c, temp):
    """Expected hardware events per year at a continuous inlet temperature: N x AFR(20 C) x X(T)."""
    avg, lo, hi = X_FACTOR[temp]
    base = servers * afr_at_20c
    return base * avg, base * lo, base * hi


def minutes_to(limit_c, start_c, slope_c_per_min):
    """Minutes from start_c to limit_c after total loss of cooling at a constant coupled slope.
    The slope 2.19 C/min for 10 kW racks comes from FAC-08 section 4.1."""
    return (limit_c - start_c) / slope_c_per_min


def eco_mode(it_mw, eff_online, eff_eco, pue, cef):
    """UPS input power saved by eco-mode, its share of facility power, MWh/yr and tCO2e/yr.

    UPS input = IT / efficiency (UPS losses only; cooling of the losses ignored).
    Efficiencies follow Schneider WP 157: bypass path 98-99%, double conversion 94-97%.
    """
    saved_mw = it_mw / eff_online - it_mw / eff_eco
    facility_mw = it_mw * pue
    mwh = saved_mw * HOURS_PER_YEAR
    return saved_mw, saved_mw / facility_mw, mwh, mwh * cef


def nerc_timeline():
    """NERC Incident Review (2025-01-08), Table 1: six voltage depressions on 2024-07-10."""
    t = [
        "19:00:23.351",
        "19:00:23.883",
        "19:00:39.211",
        "19:00:44.630",
        "19:01:39.600",
        "19:01:45.016",
    ]
    dur = [42, 66, 58, 50, 66, 59]
    t0 = datetime.strptime(t[0], "%H:%M:%S.%f")
    offs = [(datetime.strptime(x, "%H:%M:%S.%f") - t0).total_seconds() for x in t]
    return offs, dur


def main():
    print("== 1. xUE family")
    print(
        "  Google fleet TTM PUE 2008 Q3 1.21 -> 2025 1.09: overhead cut = %.0f%%"
        % (100 * overhead_cut(1.21, 1.09))
    )
    print(
        "  Google 1.09 vs Uptime 2026 average 1.52: overhead lower by %.0f%%"
        % (100 * overhead_cut(1.52, 1.09))
    )
    print(
        "  Microsoft WUE 0.49 (2021) -> 0.30 L/kWh: improvement %.0f%%"
        % (100 * (1 - 0.30 / 0.49))
    )
    water_l = 8_135e6 * LITERS_PER_GALLON
    dc_kwh = 30_825_600e3
    print(
        "  Google 2024 water consumption 8,135 Mgal = %.1f billion L; / DC electricity "
        "30,825,600 MWh = %.2f L/kWh (rough ratio, not WUE)"
        % (water_l / 1e9, water_l / dc_kwh)
    )
    print("  Site vs source water per IT kWh (illustrative designs):")
    designs = [("A evaporative", 1.15, 0.30), ("B air-cooled zero-evap", 1.35, 0.00)]
    for ewif in (1.8, 0.0):
        for name, pue, wue in designs:
            print(
                "    EWIF %.1f  %-24s PUE %.2f  WUE %.2f  WUEsource %.2f L/kWh"
                % (ewif, name, pue, wue, wue_source(wue, pue, ewif))
            )
    it_mwh = 10 * HOURS_PER_YEAR
    a_tot, b_tot = it_mwh * 1.15, it_mwh * 1.35
    print(
        "  10 MW IT = %.0f MWh/yr IT; total A %.0f MWh, B %.0f MWh, B uses %.0f MWh (%.1f%%) more"
        % (it_mwh, a_tot, b_tot, b_tot - a_tot, 100 * (b_tot / a_tot - 1))
    )
    print(
        "  Source water per year at EWIF 1.8: A %.0f ML, B %.0f ML"
        % (
            wue_source(0.30, 1.15, 1.8) * it_mwh / 1000,
            wue_source(0.0, 1.35, 1.8) * it_mwh / 1000,
        )
    )

    print("\n== 2. Scope 2 and CUE")
    for region, (lb, mb) in GOOGLE_2024_SCOPE2.items():
        print(
            "  %-14s location %10s  market %10s  ratio %.2f  (10^4 t: %.1f / %.1f)"
            % (region, f"{lb:,}", f"{mb:,}", lb / mb, lb / 1e4, mb / 1e4)
        )
    for label, cef, pue in [
        ("grid 0.60, PUE 1.40", 0.60, 1.40),
        ("grid 0.60, PUE 1.10", 0.60, 1.10),
        ("grid 0.10, PUE 1.40", 0.10, 1.40),
    ]:
        c = cue(cef, pue)
        print(
            "  CUE %-20s = %.2f kgCO2e/kWh_IT -> 10 MW IT: %.0f tCO2e/yr (vs base %+.1f%%)"
            % (label, c, c * it_mwh, 100 * (c / cue(0.60, 1.40) - 1))
        )
    s, c, g = cfe_score([35], [15], 0.60)
    print(
        "  Google worked example: contracted 15, load 35, grid 60%%: score %.0f%%"
        % (100 * s)
    )

    slots = ["00", "02", "04", "06", "08", "10", "12", "14", "16", "18", "20", "22"]
    solar = [0, 0, 0, 20, 160, 320, 360, 260, 80, 0, 0, 0]  # MW, illustrative PPA
    flat = [100] * 12
    print(
        "  PPA energy %d MWh/day vs load %d MWh/day (annual-style match %.0f%%)"
        % (2 * sum(solar), 2 * sum(flat), 100 * sum(solar) / sum(flat))
    )
    s0, c0, g0 = cfe_score(flat, solar, 0.40)
    print(
        "  flat 100 MW, grid CFE 40%%: contracted %.0f MWh + grid %.0f MWh -> hourly CFE %.1f%%"
        % (2 * c0, 2 * g0, 100 * s0)
    )
    shaped = shift_flexible(solar, 80, 240, 130)
    s1, c1, g1 = cfe_score(shaped, solar, 0.40)
    print("  shaped load (80 inflexible + 480 MWh flexible, cap 130 MW):", shaped)
    print(
        "  shaped: contracted %.0f MWh + grid %.0f MWh -> hourly CFE %.1f%% (+%.1f points)"
        % (2 * c1, 2 * g1, 100 * s1, 100 * (s1 - s0))
    )
    print(
        "  hourly score by slot, flat :",
        [round(100 * cfe_score([l], [g], 0.40)[0]) for l, g in zip(flat, solar)],
    )
    print(
        "  hourly score by slot, shaped:",
        [round(100 * cfe_score([l], [g], 0.40)[0]) for l, g in zip(shaped, solar)],
    )

    print("\n== 3. Flexible load")
    p_hi = cluster_power(20, 0.40, 0.70)
    p_lo = cluster_power(20, 0.40, 0.50)
    print(
        "  20 MW cluster, idle 40%%: util 70%% -> %.1f MW, 50%% -> %.1f MW; shed %.1f MW "
        "(%.1f%% of power for %.1f%% less CPU)"
        % (p_hi, p_lo, p_hi - p_lo, 100 * (p_hi - p_lo) / p_hi, 100 * (1 - 0.50 / 0.70))
    )
    during, need, possible, short, after, head, backlog = dr_failover(
        cap=24, inflex=12, flex=6, dr_target=14, failover_in=6, window_h=4
    )
    print(
        "  DR + failover: during window %.0f MW vs target 14 (need %.0f more, can pause %.0f, "
        "shortfall %.0f MW); after window %.0f MW vs cap 24 (headroom %.0f MW); backlog %.0f MWh"
        % (during, need, possible, short, after, head, backlog)
    )

    print("\n== 4. Efficiency versus reliability")
    print("  ASHRAE example: 4 per 1000 x 1.2 = %.1f per 1000" % (4 * 1.2))
    for t in (20.0, 22.5, 25.0, 27.5, 30.0, 32.5, 35.0):
        avg, lo, hi = failures(10_000, 0.03, t)
        print(
            "  10,000 servers, 3%%/yr at 20 C, continuous %.1f C: %.0f events/yr (%.0f-%.0f), +%.0f"
            % (t, avg, lo, hi, avg - 300)
        )
    for start in (20, 22, 25, 27):
        print(
            "  start %d C at 2.19 C/min: to 32 C %.1f min, to 40 C %.1f min"
            % (start, minutes_to(32, start, 2.19), minutes_to(40, start, 2.19))
        )
    for start in (22, 27):
        print(
            "  start %d C: FAC-08 thresholds T1-T5 (28/31/34/37/40 C) reached at %s min"
            % (
                start,
                ", ".join(
                    "%.1f" % minutes_to(t, start, 2.19) for t in (28, 31, 34, 37, 40)
                ),
            )
        )
    for eff_on in (0.96, 0.97):
        mw, share, mwh, t = eco_mode(20, eff_on, 0.99, 1.30, 0.40)
        print(
            "  eco-mode 20 MW IT, online %.0f%% -> bypass 99%%: saves %.3f MW = %.1f%% of "
            "facility, %.0f MWh/yr, %.0f tCO2e/yr at CEF 0.40"
            % (100 * eff_on, mw, 100 * share, mwh, t)
        )
    print(
        "  disturbance 42-66 ms vs ITIC 20 ms dropout limit: %.1f-%.1f x"
        % (42 / 20, 66 / 20)
    )

    print("\n== 5. NERC 2024-07-10")
    offs, dur = nerc_timeline()
    for i, (o, d) in enumerate(zip(offs, dur), 1):
        print("  depression %d at +%.1f s, %d ms" % (i, o, d))
    print(
        "  third depression %.1f s after the first (< 60 s, trips a 3-in-1-min scheme)"
        % offs[2]
    )
    print("  sustained 1,260 of 1,500 MW = %.0f%%" % (100 * 1260 / 1500))


if __name__ == "__main__":
    main()
