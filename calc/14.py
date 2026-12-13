#!/usr/bin/env python3
"""FAC-14 reproducible arithmetic: what a burn-in of hours to days can screen, how much a hotter
chamber accelerates it, what burn-in costs (staging slots, SSD endurance, power-on hours), how
many units a lot sample needs to see a defect, what a canary rack can and cannot detect, the
power-on-hour arithmetic of firmware "time bombs", the silent-data-corruption (SDC) screening
figures published by Meta, and the time budget of GPU acceptance with DCGM diagnostics.

Every number printed here is used in book/14-burn-in-acceptance.md or its figures.
Standard library only. Values marked "illustrative" are assumed parameters, not measurements.

  python3 calc/14.py
"""

from math import ceil, exp, log

HOURS_PER_YEAR = 8760
HOURS_PER_MONTH = HOURS_PER_YEAR / 12  # 730 h


# ---------------------------------------------------------------- 1. burn-in screening
def screened(t_burn, theta):
    """Fraction of a weak sub-population (exponential life, mean theta hours) that fails, and is
    therefore caught, during a burn-in of t_burn hours: 1 - exp(-t/theta).

    Two-population (mixture) model, illustrative: a 'short' weak group with mean life 12 h
    (dead-on-arrival like defects) and a 'long' weak group with mean life 720 h (about one month,
    the 'several weeks to a few months' early-failure period of the NIST bathtub description).
    """
    return 1 - exp(-t_burn / theta)


def mixture_example():
    """Illustrative intake of 10,000 units: 0.5% short-weak (theta 12 h), 1% long-weak
    (theta 720 h), the rest strong with AFR 1%/yr. Burn-in 72 h."""
    n, w_s, w_l, theta_s, theta_l, afr_strong, t = (
        10_000,
        0.005,
        0.01,
        12,
        720,
        0.01,
        72,
    )
    caught_s = n * w_s * screened(t, theta_s)
    caught_l = n * w_l * screened(t, theta_l)
    strong = n * (1 - w_s - w_l)
    strong_fail = strong * (1 - exp(-afr_strong * t / HOURS_PER_YEAR))
    escaped = n * w_s + n * w_l - caught_s - caught_l
    return {
        "n": n,
        "short": n * w_s,
        "long": n * w_l,
        "caught_s": caught_s,
        "caught_l": caught_l,
        "strong_fail": strong_fail,
        "escaped": escaped,
    }


def ssd_infant_window(t_burn=72):
    """Maneas et al. FAST'20: SSD failure rates rise for 12-15 months. A 72 h burn-in as a share
    of that window (one month = 730 h)."""
    return t_burn / (12 * HOURS_PER_MONTH), t_burn / (15 * HOURS_PER_MONTH)


# ---------------------------------------------------------------- 2. Arrhenius acceleration
def arrhenius_af(t1_c, t2_c, dh_ev):
    """NIST/SEMATECH 8.1.5.1: AF = exp[dH * 11605 * (1/(T1+273.16) - 1/(T2+273.16))],
    dH activation energy in eV, typically 0.3-0.4 up to 1.5."""
    return exp(dh_ev * 11605 * (1 / (t1_c + 273.16) - 1 / (t2_c + 273.16)))


# ---------------------------------------------------------------- 3. what burn-in costs
def staging_slots(units_per_week=1_000, burn_h=48, handling_h=24):
    """Little's law L = arrival rate x time in system (illustrative intake rate)."""
    rate = units_per_week / (7 * 24)
    return rate, burn_h + handling_h, rate * (burn_h + handling_h)


def ssd_endurance(write_gbps=1.0, hours=48, cap_tb=3.84, dwpd=1, years=5):
    """Illustrative: 48 h of sequential write at 1 GB/s against a 3.84 TB, 1 DWPD, 5-year drive.
    TBW = capacity x DWPD x 365 x years."""
    written_tb = write_gbps * 3600 * hours / 1000
    tbw = cap_tb * dwpd * 365 * years
    return written_tb, tbw, written_tb / tbw


# ---------------------------------------------------------------- 4. lot sampling
def p_detect(n, p):
    """Probability that a random sample of n units contains at least one defective unit when the
    lot's defect fraction is p: 1 - (1-p)^n (attribute sampling, NIST 6.2)."""
    return 1 - (1 - p) ** n


def n_for(p, conf=0.95):
    """Smallest n with p_detect(n, p) >= conf: n = ceil(ln(1-conf) / ln(1-p))."""
    return ceil(log(1 - conf) / log(1 - p))


# ---------------------------------------------------------------- 5. canary rack
def canary(n_drives=500, days=30, afr=0.015):
    """Expected failures in a canary of n drives over `days`, Poisson P(0) and P(>=1)."""
    mu = n_drives * afr * days / 365
    return mu, exp(-mu), 1 - exp(-mu)


# ---------------------------------------------------------------- 6. firmware time bombs
def hours_to_ydh(hours):
    days = hours / 24
    y = int(days // 365)
    rem_days = days - 365 * y
    d = int(rem_days)
    h = round((rem_days - d) * 24)
    return days, y, d, h


def maneas_raid():
    """Maneas et al.: P(replacement in a random week) 0.0504%; within a week after a previous
    replacement 9.39%; 46% of consecutive replacements within one day."""
    return 9.39 / 0.0504


# ---------------------------------------------------------------- 7. SDC screening (Meta)
def meta_sdc():
    """Dixit et al. 2022, Table 1: Fleetscanner ~68 million tests and ~4 billion fleet seconds
    (lifetime); Ripple ~2.5 billion tests and ~100 million fleet seconds per month. Unique
    coverage 23% (Fleetscanner) and 7% (Ripple); Ripple reaches 70% within ~15 days, the same
    70% takes Fleetscanner ~6 months; Fleetscanner covers 93% of detected SDCs."""
    fs_tests, fs_sec = 68e6, 4e9
    rp_tests, rp_sec = 2.5e9, 100e6
    month_s = 30 * 86_400
    return {
        "fs_sec_per_test": fs_sec / fs_tests,
        "fs_machine_years": fs_sec / (HOURS_PER_YEAR * 3600),
        "rp_ms_per_test": rp_sec / rp_tests * 1000,
        "rp_machines_continuous": rp_sec / month_s,
        "ripple_total": 100 - 23,  # paper: Ripple catches 77%, 23% left to Fleetscanner
        "union": 93 + 7,
    }


def sdc_intake(cpus=20_000, rate=1 / 1000, intake_coverage=0.5, cadence_days=180):
    """Illustrative: 10,000 two-socket servers at Meta's 'one in thousand silicon devices';
    intake burn-in coverage 50% (assumed); opportunistic re-test every 180 days on average,
    a defect that appears at a random time waits half a cadence if re-tests are strictly periodic,
    or a full mean interval if they come at random (exponential gaps), Meta's case."""
    expected = cpus * rate
    escaped = expected * (1 - intake_coverage)
    return expected, escaped, cadence_days / 2, cadence_days


# ---------------------------------------------------------------- 8. GPU acceptance budget
def dcgm_budget(nodes=128):
    """DCGM Diagnostics run levels measured on Hopper 8-GPU systems: r1 < 2.5 s, r2 < 10.5 min,
    r3 < 35 min, r4 < 2.25 h. Node-hours if every node runs the level once."""
    levels = {"r1": 2.5 / 3600, "r2": 10.5 / 60, "r3": 35 / 60, "r4": 2.25}
    return {k: v * nodes for k, v in levels.items()}


def busbw_factor(n):
    """nccl-tests PERFORMANCE.md, all_reduce: busbw = algbw x 2(n-1)/n."""
    return 2 * (n - 1) / n


def bisect_rounds(nodes=64):
    """Halving search for one slow node among `nodes`: ceil(log2(nodes)) rounds."""
    return ceil(log(nodes, 2))


# ---------------------------------------------------------------- main
def main():
    print("== 1. Burn-in screening, two-population model (illustrative)")
    for t in (24, 48, 72, 168, 336, 720):
        print(
            f"  burn-in {t:>3} h: short-weak (12 h) caught {screened(t, 12):.1%}, "
            f"long-weak (720 h) caught {screened(t, 720):.1%}"
        )
    m = mixture_example()
    print(
        f"  10,000 units: {m['short']:.0f} short-weak, {m['long']:.0f} long-weak; 72 h caught "
        f"{m['caught_s']:.2f} + {m['caught_l']:.2f} = {m['caught_s'] + m['caught_l']:.1f}; "
        f"strong units failing during burn-in {m['strong_fail']:.2f}; weak escaped {m['escaped']:.1f}"
    )
    gain = screened(168, 720) - screened(72, 720)
    print(
        f"  72 h -> 168 h adds {gain * 100:.1f} percentage points on the long-weak group"
    )
    a, b = ssd_infant_window()
    print(f"  72 h vs SSD infant-mortality rise of 12 / 15 months: {a:.2%} / {b:.2%}")

    print("== 2. Arrhenius acceleration (NIST 8.1.5.1)")
    print(
        f"  check NIST example 25->125 C: dH 0.5 -> {arrhenius_af(25, 125, 0.5):.0f}, "
        f"dH 1.0 -> {arrhenius_af(25, 125, 1.0):,.0f}"
    )
    for dh in (0.3, 0.7, 1.0):
        af = arrhenius_af(25, 35, dh)
        print(f"  25->35 C, dH {dh}: AF {af:.2f}; 48 h ~ {48 * af:.0f} h at 25 C")
    for dh in (0.3, 0.7, 1.0):
        print(
            f"  device temp 70->80 C (NIST: use the temperature where failure occurs), dH {dh}: "
            f"AF {arrhenius_af(70, 80, dh):.2f}"
        )

    print("== 3. Burn-in costs (illustrative)")
    rate, t_sys, slots = staging_slots()
    print(
        f"  1,000 units/week = {rate:.2f}/h x {t_sys} h in burn-in = {slots:.1f} slots -> {ceil(slots)}"
    )
    w, tbw, share = ssd_endurance()
    print(
        f"  48 h at 1 GB/s = {w:.1f} TB written; 3.84 TB x 1 DWPD x 5 y = {tbw:,.0f} TB TBW; "
        f"share {share:.2%}"
    )
    print(f"  72 h burn-in vs 40,000 power-on hours: {72 / 40_000:.2%}")

    print("== 4. Lot sampling: P(at least one defective in sample)")
    for p in (0.05, 0.01, 0.001):
        row = ", ".join(
            f"n={n}: {p_detect(n, p):.1%}" for n in (10, 30, 100, 300, 1000, 3000)
        )
        print(f"  p={p:.1%}: {row}; n for 95% = {n_for(p):,}")

    print("== 5. Canary rack: 500 drives x 30 days (Poisson)")
    for afr in (0.015, 0.03, 0.472):
        mu, p0, p1 = canary(afr=afr)
        print(
            f"  AFR {afr:.1%}: expected {mu:.2f} failures, P(0)={p0:.1%}, P(>=1)={p1:.1%}"
        )

    print("== 6. Firmware power-on-hour thresholds")
    for hrs in (32_768, 40_000):
        days, y, d, h = hours_to_ydh(hrs)
        print(f"  {hrs:,} h = {days:,.1f} days = {y} y {d} d {h} h")
    print(
        f"  drive at 35,000 POH has {(40_000 - 35_000) / 24:.1f} days before 40,000 h"
    )
    print(f"  HN estimate 39,984-40,032 h: window {40_032 - 39_984} h")
    print(f"  HN primary died ~23:00 PST, standby ~06:00: {(6 + 24) - 23} h apart")
    print(f"  Maneas RAID: 9.39% / 0.0504% = {maneas_raid():.0f}x")

    print("== 7. SDC screening (Meta 2022, Table 1)")
    s = meta_sdc()
    print(
        f"  Fleetscanner {s['fs_sec_per_test']:.0f} s per test, lifetime {s['fs_machine_years']:.0f} machine-years"
    )
    print(
        f"  Ripple {s['rp_ms_per_test']:.0f} ms per test, {s['rp_machines_continuous']:.1f} machines busy all month"
    )
    print(
        f"  Ripple total coverage {s['ripple_total']}%, Fleetscanner + Ripple unique = {s['union']}%"
    )
    exp_def, esc, wait, wait_rand = sdc_intake()
    print(
        f"  20,000 CPUs x 1/1000 = {exp_def:.0f} defective; intake coverage 50% -> {esc:.0f} escape; "
        f"180-day cadence -> mean wait {wait:.0f} days if strictly periodic, {wait_rand:.0f} days if random"
    )
    print(
        f"  sample 100 of a lot at p=0.1%: detect {p_detect(100, 0.001):.1%}, miss {1 - p_detect(100, 0.001):.1%}"
    )

    print("== 8. GPU acceptance budget (DCGM on 8-GPU Hopper)")
    b = dcgm_budget()
    print("  128 nodes: " + ", ".join(f"{k} {v:.1f} node-hours" for k, v in b.items()))
    for n in (8, 128):
        print(f"  all_reduce busbw factor n={n}: {busbw_factor(n):.3f}")
    print(f"  algbw 100 GB/s on 8 GPUs -> busbw {100 * busbw_factor(8):.0f} GB/s")
    print(f"  halving search among 64 nodes: {bisect_rounds()} rounds")


if __name__ == "__main__":
    main()
