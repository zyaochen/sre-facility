#!/usr/bin/env python3
"""FAC-04 reproducible arithmetic: Tier field data, maintenance exposure, beta-factor redundancy.

Every number printed here is used in book/04-tier-availability-math.md or its figures.
Standard library only. Values marked "illustrative" are assumed parameters, not measurements.

  python3 calc/04.py
"""

from datetime import datetime
from math import comb, exp

HOURS_PER_YEAR = 8760
MINUTES_PER_YEAR = 525600

# FAC-01 section 4.3 illustrative element availabilities for one power path (series).
FAC01_PATH = {"xfmr": 0.9999, "ups": 0.9995, "pdu": 0.9999, "rack_pdu": 0.9998}


def availability_from_hours(down_hours, period_hours=HOURS_PER_YEAR):
    """Time-based availability: 1 - downtime / period."""
    return 1 - down_hours / period_hours


def hours_from_availability(avail, period_hours=HOURS_PER_YEAR):
    """Downtime hours per year implied by an availability: (1 - A) * 8760."""
    return (1 - avail) * period_hours


def uptime_field_hours():
    """Annual site-caused end-user downtime by Tier, rebuilt from the 2008 white paper's counts.

    Turner, Seader, Renaud, Brill, "Tier Classifications Define Site Infrastructure
    Performance" (Uptime Institute, 2008), Table 2 and text:
      Tier I  : two 12 h site-wide shutdowns per year + 1.2 failures/yr x 4 h IT recovery
      Tier II : three 12 h maintenance events over 2 years + 1 failure/yr x 4 h
      Tier III: one 4 h event every 2.5 years
      Tier IV : one 4 h event every 5 years
    """
    return {
        "Tier I": 2 * 12 + 1.2 * 4,
        "Tier II": 3 * 12 / 2 + 1 * 4,
        "Tier III": 4 / 2.5,
        "Tier IV": 4 / 5,
    }


# Turner and Brill, "Industry Standard Tier Classifications Define Site Infrastructure
# Performance" (Uptime Institute, 2001): the widely quoted percentages.
UPTIME_2001 = {
    "Tier I": 0.99671,
    "Tier II": 0.99741,
    "Tier III": 0.99982,
    "Tier IV": 0.99995,
}


def years_to_recover(outage_hours, target):
    """Years of perfect uptime needed to bring cumulative availability back to target.

    The 2008 white paper's example: 4 h outage against 99.999 % (5.26 min/yr) -> 45.6 years.
    """
    budget_min = (1 - target) * MINUTES_PER_YEAR
    return outage_hours * 60 / budget_min, budget_min


def series(*avail):
    """Availability of elements in series: product of the availabilities."""
    out = 1.0
    for a in avail:
        out *= a
    return out


def beta_koon(q_total, beta, k, n):
    """Unavailability of a k-out-of-n redundant group under the beta-factor model.

    NUREG/CR-5485 Appendix A, Eq. A.10-A.13: a fraction beta of each component's failure
    probability Q_t is common cause and fails all n components at once (Q_n = beta * Q_t);
    the rest, Q_1 = (1 - beta) * Q_t, is independent. The group fails when more than n - k
    components are down. Rare-event approximation: independent term + common-cause term.
    """
    q1 = (1 - beta) * q_total
    need_down = n - k + 1
    indep = 0.0
    for m in range(need_down, n + 1):
        indep += comb(n, m) * q1**m * (1 - q1) ** (n - m)
    return indep + beta * q_total


def minutes(u):
    """Unavailability -> expected minutes per year."""
    return u * MINUTES_PER_YEAR


def fmt_min(v):
    """Two decimals, or scientific notation for values below 0.01 min."""
    return f"{v:.2f}" if v >= 0.01 else f"{v:.1e}"


def path_failure_rate(u_path, mttr_h):
    """Failures per year of one path from its unavailability and mean repair time: U*8760/MTTR."""
    return u_path * HOURS_PER_YEAR / mttr_h


def maintenance_exposure(rate_per_yr, single_path_hours, restore_h):
    """Expected second-failure events and downtime while 2N runs on one path for maintenance.

    Expected events = rate * exposure hours / 8760; each event lasts restore_h (back out the
    maintenance, or repair). Illustrative parameters; Uptime Tier Standard 2.3.3 e) / 2.4.3 d)
    state the risk rises during maintenance but give no number.
    """
    events = rate_per_yr * single_path_hours / HOURS_PER_YEAR
    return events, events * restore_h * 60


def prob_at_least_one(p, n):
    """Probability of at least one event in n independent trials of probability p."""
    return 1 - (1 - p) ** n


def redline_loads(modules, module_kw, n_needed, redline):
    """Per-module load of an N+1 UPS group with a redline on N capacity (illustrative sizes).

    Usable load = redline * N * module_kw (2008 white paper: Tier III/IV typically 90 % of N).
    Returns usable kW, per-module fraction normal / one in maintenance / maintenance + failure.
    """
    usable = redline * n_needed * module_kw
    return (
        usable,
        usable / modules / module_kw,
        usable / (modules - 1) / module_kw,
        usable / (modules - 2) / module_kw,
    )


def minutes_between(t0, t1):
    """Minutes between two 'YYYY-MM-DD HH:MM' timestamps in the same zone."""
    fmt = "%Y-%m-%d %H:%M"
    return (
        datetime.strptime(t1, fmt) - datetime.strptime(t0, fmt)
    ).total_seconds() / 60


def main():
    print("== 1. Uptime 2008 field data rebuilt (hours/yr -> availability)")
    field = uptime_field_hours()
    for tier, h in field.items():
        print(
            f"  {tier}: {h:.1f} h/yr = {h * 60:.0f} min/yr -> {availability_from_hours(h):.3%}"
        )
    print(f"  Tier I maintenance alone 2 x 12 h -> {availability_from_hours(24):.2%}")
    print("== 2. The 2001 percentages turned back into hours/yr")
    for tier, a in UPTIME_2001.items():
        h = hours_from_availability(a)
        print(f"  {tier}: {a:.3%} -> {h:.2f} h/yr = {h * 60:.1f} min/yr")
    print(f"  Tier IV event year, 4 h in 8760 h -> {availability_from_hours(4):.3%}")
    print(
        f"  Tier IV 4 h / 5 yr averaged -> {availability_from_hours(4, 5 * HOURS_PER_YEAR):.4%}"
    )
    yrs, budget = years_to_recover(4, 0.99999)
    print(
        f"  five nines budget = {budget:.3f} min/yr; 4 h outage -> {yrs:.1f} yr "
        f"(paper rounds budget to 5.26 -> {240 / 5.26:.1f} yr)"
    )
    print(
        f"  Tier IV field 48 min/yr vs five nines {budget:.2f} min/yr -> {48 / budget:.1f}x"
    )
    for a in (0.999, 0.9999, 0.99999):
        print(f"  {a:.3%} -> {minutes(1 - a):.2f} min/yr")

    print("== 3. Beta-factor model on FAC-01's illustrative path")
    a_path = series(*FAC01_PATH.values())
    u = 1 - a_path
    print(f"  single path A = {a_path:.7f}, U = {u:.4e}, {minutes(u):.2f} min/yr")
    betas = [0.0, 0.01, 0.02, 0.05, 0.10]
    configs = [("1oo2 (2N)", 1, 2), ("2oo3 (3-way DR)", 2, 3), ("1oo3", 1, 3)]
    for name, k, n in configs:
        row = ", ".join(
            f"b={b:.0%}: {fmt_min(minutes(beta_koon(u, b, k, n)))}" for b in betas
        )
        print(f"  {name} min/yr -> {row}")
    for b in (0.01, 0.05, 0.10):
        u2 = beta_koon(u, b, 1, 2)
        print(
            f"  2N b={b:.0%}: A = {1 - u2:.6%}, gain over one path = {u / u2:.1f}x "
            f"(ceiling 1/b = {1 / b:.0f}x), CCF share = {b * u / u2:.1%}"
        )
    u2_ind = beta_koon(u, 0.0, 1, 2)
    print(f"  2N independent gain over one path = {u / u2_ind:.0f}x")
    print(
        f"  NUREG/CR-5485 Table 3-1 screening g, 1-of-2: staggered 5% -> "
        f"{minutes(beta_koon(u, 0.05, 1, 2)):.2f}, non-staggered 10% -> "
        f"{minutes(beta_koon(u, 0.10, 1, 2)):.2f} min/yr"
    )

    print(
        "== 4. Maintenance exposure on 2N (illustrative: MTTR 8 h, 4 windows x 8 h per path)"
    )
    mttr = 8
    rate = path_failure_rate(u, mttr)
    print(
        f"  path failure rate = {rate:.3f} /yr (MTBF+MTTR {HOURS_PER_YEAR / rate:,.0f} h)"
    )
    windows, win_h = 8, 8
    single_h = windows * win_h
    p_win = 1 - exp(-rate * win_h / HOURS_PER_YEAR)
    print(
        f"  single-path hours/yr = {single_h}; P(second failure in one {win_h} h window) = {p_win:.3%}"
    )
    print(
        f"  P(at least one in 10 yr = {windows * 10} windows) = {prob_at_least_one(p_win, windows * 10):.1%}"
    )
    for restore in (2, 8):
        ev, mins = maintenance_exposure(rate, single_h, restore)
        print(f"  restore {restore} h: {ev:.4f} events/yr, {mins:.2f} min/yr")
    print(
        f"  compare 2N both paths down in normal operation: {minutes(u2_ind):.2f} min/yr"
    )
    p_err = 0.005
    ev_err = windows * p_err
    print(
        f"  maintenance-induced trip {p_err:.1%} per window (illustrative): "
        f"{ev_err:.2f} events/yr, x 2 h = {ev_err * 2 * 60:.1f} min/yr"
    )

    print(
        "== 5. Redline and single-path load (illustrative 4 x 500 kW UPS, N = 3, redline 90%)"
    )
    usable, normal, maint, maint_fail = redline_loads(4, 500, 3, 0.9)
    print(
        f"  usable = {usable:,.0f} kW; per module normal {normal:.1%} ({usable / 4:.1f} kW), "
        f"one in maintenance {maint:.1%}, maintenance + one failure {maint_fail:.1%}"
    )
    usable100, n100, m100, mf100 = redline_loads(4, 500, 3, 1.0)
    print(
        f"  without redline: usable {usable100:,.0f} kW; normal {n100:.1%}, maintenance {m100:.1%}, "
        f"maintenance + failure {mf100:.1%}"
    )

    print("== 6. Site = power x cooling (illustrative)")
    u_power = beta_koon(u, 0.05, 1, 2)
    a_cool = 0.9995
    u_site = 1 - (1 - u_power) * a_cool
    print(f"  power 2N b=5%: {minutes(u_power):.2f} min/yr")
    print(
        f"  cooling single distribution path A={a_cool}: {minutes(1 - a_cool):.2f} min/yr"
    )
    print(
        f"  site: {minutes(u_site):.2f} min/yr; cooling share {minutes(1 - a_cool) / minutes(u_site):.1%}"
    )
    u_site_ind = 1 - (1 - u2_ind) * a_cool
    print(f"  site with power b=0: {minutes(u_site_ind):.2f} min/yr")
    u_cool_2n = beta_koon(1 - a_cool, 0.05, 1, 2)
    u_site_both = 1 - (1 - u_power) * (1 - u_cool_2n)
    print(
        f"  cooling 2 paths b=5%: {minutes(u_cool_2n):.2f} min/yr; site {minutes(u_site_both):.2f} min/yr"
    )

    print("== 7. Illustrative design report: 2N 'six nines' vs beta and IT recovery")
    a_report = 1 - u2_ind
    print(f"  report (independent): A = {a_report:.7f}, {minutes(u2_ind):.2f} min/yr")
    ccf_rate = 0.05 * rate
    print(
        f"  b=5%: common-cause events {ccf_rate:.3f} /yr (one per {1 / ccf_rate:.0f} yr), "
        f"facility minutes {minutes(u_power):.2f}/yr, "
        f"plus 4 h IT recovery each -> {ccf_rate * 240:.1f} min/yr, "
        f"total {minutes(u_power) + ccf_rate * 240:.1f} min/yr"
    )

    print("== 8. Incident timelines (from the public summaries)")
    t = [
        (
            "2016-06-04 22:25",
            "2016-06-04 23:46",
            "AWS Sydney utility loss -> power restored (PDT)",
        ),
        ("2016-06-04 22:25", "2016-06-05 01:00", "AWS Sydney -> 80% instances back"),
        ("2016-06-04 22:25", "2016-06-05 08:00", "AWS Sydney -> nearly all instances"),
        (
            "2024-10-23 18:22",
            "2024-10-23 18:39",
            "GCP europe-west3 arc flash -> alerted",
        ),
        (
            "2024-10-23 18:22",
            "2024-10-23 20:43",
            "GCP europe-west3 -> precautionary shutdown",
        ),
        (
            "2024-10-23 18:22",
            "2024-10-23 21:44",
            "GCP europe-west3 -> power manually restored",
        ),
        (
            "2024-10-23 18:22",
            "2024-10-24 00:30",
            "GCP europe-west3 -> traffic reintroduced",
        ),
        ("2024-10-23 18:22", "2024-10-24 02:01", "GCP europe-west3 -> incident end"),
    ]
    for a, b, label in t:
        m = minutes_between(a, b)
        print(f"  {label}: {m:.0f} min = {int(m // 60)} h {int(m % 60)} min")


if __name__ == "__main__":
    main()
