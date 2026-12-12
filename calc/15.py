#!/usr/bin/env python3
"""FAC-15 reproducible arithmetic: the repair loop and the spare pool.

Remediation funnel (how few alerts become hands-on repairs), pull rate inflated by no fault
found (NFF), the stage timeline of one failed node, machines sitting in the repair pipeline
(Little's law), Poisson spare-pool sizing for a 99% no-stockout target, pooled versus per-site
pools, what a batch failure does to a pool sized for the average, and the cost of repair versus
replace versus fail in place.

Every number printed here is used in book/15-repair-rma-spares.md or its figures.
Standard library only. Values marked "illustrative" are assumed parameters, not measurements.

  python3 calc/15.py
"""

from datetime import datetime
from math import exp, log

DAYS_PER_YEAR = 365


# ---------------------------------------------------------------- Poisson helpers
def poisson_cdf(k, lam):
    """P(D <= k) for D ~ Poisson(lam): sum_{i=0..k} e^-lam lam^i / i!  (NIST e-Handbook 1.3.6.6.19).

    Computed in log space so that lam in the hundreds does not underflow e^-lam.
    """
    if k < 0:
        return 0.0
    log_term = -lam  # i = 0
    total = exp(log_term)
    for i in range(1, k + 1):
        log_term += log(lam) - log(i)
        total += exp(log_term)
    return min(total, 1.0)


def spares_for(lam, target=0.99):
    """Smallest S with P(D <= S) >= target: the base-stock level that covers demand during one
    replenishment cycle with probability `target`.

    By the M/G/inf result (Palm's theorem in inventory terms) the number of parts out for
    replenishment at a random moment is Poisson with mean (failure rate x mean turnaround),
    whatever the turnaround distribution, so the same S gives P(no backorder) >= target.
    """
    s = 0
    while poisson_cdf(s, lam) < target:
        s += 1
    return s


def demand(n, afr, lead_days):
    """Mean demand during the replenishment lead time: lam = N x AFR x L / 365."""
    return n * afr * lead_days / DAYS_PER_YEAR


# ---------------------------------------------------------------- 1. remediation funnel
def meta_funnel():
    """Lin et al., Hardware Remediation at Scale (DSN-W 2018), Fig. 2, motherboard alerts in
    two weeks of 2017. FBAR: 38.6% cleared, 32.0% false alarm, 10.9% other, 18.5% to repair.
    Of those sent on, Cyborg: 45.6% fixed by low-level software, 28.2% repair ticket, 26.2% other.
    Per 100 alerts."""
    alerts = 100.0
    fbar = {"cleared": 38.6, "false_alarm": 32.0, "other": 10.9, "to_repair": 18.5}
    to_cyborg = alerts * fbar["to_repair"] / 100
    cyborg = {
        "fixed": to_cyborg * 0.456,
        "ticket": to_cyborg * 0.282,
        "other": to_cyborg * 0.262,
    }
    return fbar, to_cyborg, cyborg


# ---------------------------------------------------------------- 2. NFF
def pull_rate(true_afr, nff):
    """Parts pulled per year when a fraction `nff` of pulled parts turn out fine:
    pulled = true failures / (1 - nff). Spares are consumed by pulled parts, not true failures."""
    return true_afr / (1 - nff)


# ---------------------------------------------------------------- 3. one node's timeline
def narya_timeline():
    """Levy et al., Narya (OSDI 2020), Table 1: events for one production node (UTC-less
    timestamps as printed in the paper, year not given; 2020 used only for arithmetic)."""
    ev = [
        ("predicted to fail (p=0.7)", "03-14 18:00:00"),
        ("node agent crashed, 17 VMs offline", "03-16 01:09:12"),
        ("controller marks node unhealthy", "03-16 01:31:00"),
        ("controller tries restart", "03-16 02:07:37"),
        ("no reboot success signal", "03-16 02:23:02"),
        ("VMs recreated on another node", "03-16 02:23:33"),
        ("node sent out for repair", "03-16 04:40:17"),
        ("offline diagnosis: disk fault suspected", "03-16 06:13:21"),
    ]
    t = [
        (name, datetime.strptime("2020-" + ts, "%Y-%m-%d %H:%M:%S")) for name, ts in ev
    ]
    crash = t[1][1]
    return t, crash


def hms(seconds):
    seconds = int(round(seconds))
    sign = "-" if seconds < 0 else "+"
    seconds = abs(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{sign}{h}h{m:02d}m{s:02d}s"


def stage_hours():
    """Illustrative stage durations (hours) for one machine leaving and re-entering the pool.
    detect + automatic remediation 1 h; wait for the daily technician sweep up to 24 h
    (Barroso 7.4); swap 1 h (Barroso 7.5 assumes 1 h per repair); validation burn-in 3 h
    (Lin et al.: stressapptest reproduced memory errors within 3 h for 256 GB). Without an
    on-site spare the part has to arrive first: 48 h assumed (vendor ships one business day
    after the on-site steps per the Wikimedia DC-ops runbook, plus transit)."""
    detect, sweep, swap, validate, wait_part = 1, 24, 1, 3, 48
    with_spare = detect + sweep + swap + validate
    without = detect + sweep + wait_part + swap + validate
    return detect, sweep, swap, validate, wait_part, with_spare, without


# ---------------------------------------------------------------- 4. machines in repair
def in_repair(servers, afr, days):
    """Little's law: machines in the repair pipeline = arrival rate x time in pipeline."""
    per_day = servers * afr / DAYS_PER_YEAR
    return per_day, per_day * days


def barroso_example():
    """Barroso, Hoelzle, Ranganathan, The Datacenter as a Computer, 3rd ed., 7.3: 2,000
    servers, 1.2-2 crashes per year for mature servers; 99% of restarts are back in < 2 days;
    'as few as 20 spare machines'. Also 7.5: 1 h per repair, 5% annual failure rate,
    40,000 servers keep one technician busy; cost 5% x ($100 + 10% x $2,000) = $15 = 0.75%."""
    servers = 2_000
    lo, hi = servers * 1.2 / DAYS_PER_YEAR, servers * 2 / DAYS_PER_YEAR
    gap_lo_h, gap_hi_h = 24 / hi, 24 / lo
    book_spares = 10 * 2
    lam_all_two_days = 10 * 2  # the book's 10 crashes/day x 2 days
    lam_upper = hi * 2  # upper bound 2 crashes/yr
    tech_repairs = 40_000 * 0.05
    cost = 0.05 * (100 + 0.10 * 2_000)
    return (
        lo,
        hi,
        gap_lo_h,
        gap_hi_h,
        book_spares,
        lam_all_two_days,
        lam_upper,
        tech_repairs,
        cost,
    )


# ---------------------------------------------------------------- 5. spare pool
def main_pool():
    """Illustrative: 100,000 drives, AFR 1.5%/yr (the FAC-13 example), 14-day RMA turnaround."""
    n, afr, lead = 100_000, 0.015, 14
    lam = demand(n, afr, lead)
    return n, afr, lead, lam


def pooled_vs_sites(sites=50, per_site=2_000, afr=0.015, lead_site=14, lead_pool=17):
    """Illustrative: 50 sites x 2,000 drives. Per-site pools with 14-day turnaround versus one
    shared pool whose replenishment includes 3 extra days of transport (17 days)."""
    lam_site = demand(per_site, afr, lead_site)
    s_site = spares_for(lam_site)
    lam_pool = demand(sites * per_site, afr, lead_pool)
    s_pool = spares_for(lam_pool)
    return lam_site, s_site, sites * s_site, lam_pool, s_pool


# ---------------------------------------------------------------- case numbers
def pc1008():
    """Wikimedia Phabricator T247787 (2020-03-17): fio on idle pc1008 versus pc1007 serving
    traffic. randread 8k x16: 36,145 vs 62,342 IOPS; randwrite 64k x8: 890 vs 3,460 IOPS.
    After recreating the RAID, measured while it was still initializing (2020-03-18): randread
    60,495, randwrite 8,951; re-measured after initialization: 73,316 / 4,443."""
    return 36_145 / 62_342, 890 / 3_460, 60_495 / 62_342


def wikimedia_times():
    """Incident reports: labstore1001 down 16:22, back 19:26 (2014-11-06); Cloud VPS
    cloudvirt1024 RAID alert 2019-02-10 09:47, noticed 2019-02-13 13:00; drained by
    2019-02-14 05:49; cloudvirt1018 first alert 2019-02-13 12:10."""
    lab = datetime(2014, 11, 6, 19, 26) - datetime(2014, 11, 6, 16, 22)
    ignored = datetime(2019, 2, 13, 13, 0) - datetime(2019, 2, 10, 9, 47)
    drain = datetime(2019, 2, 14, 5, 49) - datetime(2019, 2, 13, 12, 10)
    return lab, ignored, drain


# ---------------------------------------------------------------- 6. repair versus replace
def vishwanath_costs():
    """Vishwanath & Nagappan (SoCC 2010): $100 technician + 10% of a $2,000 server = $300 per
    repair; AFR ~8%; 100,000 servers; 6 repairs approach the price of a new server."""
    per_repair = 100 + 0.10 * 2_000
    fleet = 100_000 * 0.08 * per_repair
    return per_repair, fleet, 6 * per_repair


def fail_in_place(afr, years):
    """Constant failure rate, no repair: surviving fraction e^{-AFR x T}; capacity to buy up
    front so that the original capacity remains at year T: e^{AFR x T}."""
    return exp(-afr * years), exp(afr * years)


def main():
    print("== 1. Remediation funnel: Meta motherboard alerts per 100 (DSN-W 2018)")
    fbar, to_cyborg, cyborg = meta_funnel()
    print(
        f"  FBAR: cleared {fbar['cleared']}, false alarm {fbar['false_alarm']}, "
        f"other {fbar['other']}, sent to repair {fbar['to_repair']}  (sum {sum(fbar.values()):.1f})"
    )
    print(
        f"  Cyborg on {to_cyborg:.1f}: fixed {cyborg['fixed']:.1f}, ticket {cyborg['ticket']:.1f}, "
        f"other {cyborg['other']:.1f}"
    )
    print(
        f"  hands-on repair tickets = {cyborg['ticket']:.1f} per 100 alerts "
        f"(paper: 'only 5%'); auto-resolved = {fbar['cleared'] + cyborg['fixed']:.1f}"
    )
    print(f"  one ticket per {100 / cyborg['ticket']:.1f} alerts")

    print("== 2. No fault found inflates the pull rate (pulled = true / (1 - NFF))")
    for nff in (0.15, 0.20, 0.30, 0.43, 0.60):
        print(
            f"  true AFR 1.5%, NFF {nff:.0%}: pulled {pull_rate(0.015, nff):.2%} per year, "
            f"x{1 / (1 - nff):.2f}"
        )

    print("== 3. Narya Table 1: one node, offsets from the crash")
    t, crash = narya_timeline()
    for name, ts in t:
        print(f"  {hms((ts - crash).total_seconds()):>12}  {name}")

    d, sw, sp, v, wp, ws, wo = stage_hours()
    print(
        f"  illustrative stages: detect {d} h + sweep {sw} h + swap {sp} h + validate {v} h = {ws} h with a spare; "
        f"+ part wait {wp} h = {wo} h without ({wo / ws:.1f}x)"
    )

    print(
        "== 4. Machines in the repair pipeline (Little's law), illustrative 10,000 servers, AFR 8%"
    )
    for days in (1, 3, 7, 21):
        per_day, n = in_repair(10_000, 0.08, days)
        print(
            f"  {per_day:.2f} per day x {days:>2} days in pipeline = {n:.1f} machines "
            f"({n / 10_000:.2%} of fleet)"
        )
    lo, hi, glo, ghi, book, lam2, lam_up, tech, cost = barroso_example()
    print(
        f"  Barroso: 2,000 servers x 1.2-2 crashes/yr = {lo:.1f}-{hi:.1f} per day, "
        f"one every {glo:.1f}-{ghi:.1f} h; book spares 10/day x 2 days = {book}"
    )
    print(
        f"  if every crash stayed out 2 days: Poisson mean {lam2:.1f}, 99% needs "
        f"{spares_for(lam2)} spares; P(<= 20) = {poisson_cdf(20, lam2):.1%}"
    )
    print(
        f"  upper bound 2 crashes/yr: Poisson mean {lam_up:.1f}, 99% needs "
        f"{spares_for(lam_up)} spares; P(<= 20) = {poisson_cdf(20, lam_up):.1%}"
    )
    print(
        f"  technician: 40,000 x 5% = {tech:,.0f} repairs x 1 h = {tech:,.0f} h/yr; "
        f"cost per server ${cost:.0f} = {cost / 2_000:.2%} of $2,000"
    )

    print(
        "== 5. Spare pool for a 99% no-stockout target (Poisson demand over lead time)"
    )
    n, afr, lead, lam = main_pool()
    s99 = spares_for(lam)
    print(
        f"  N={n:,}, AFR {afr:.1%}, L={lead} d: lam = {lam:.2f}; S99 = {s99} "
        f"({s99 / n:.3%} of fleet); covers {s99 / (n * afr / DAYS_PER_YEAR):.1f} days of mean demand"
    )
    for s in (40, 50, 58, 65, 70, s99, 80, 85):
        print(f"    S={s:>3}: P(D <= S) = {poisson_cdf(s, lam):.1%}")
    print(
        f"  safety stock above mean = {s99 - lam:.1f} = {(s99 - lam) / lam**0.5:.2f} sqrt(lam); "
        f"S99 covers {s99 / (n * afr / DAYS_PER_YEAR) - lead:.1f} days beyond the {lead}-day lead time"
    )
    print(
        f"  stocking the mean (58): stockout in {1 - poisson_cdf(58, lam):.1%} of cycles"
    )
    print("  lead-time sensitivity (N=100,000, AFR 1.5%):")
    for lead_d in (3, 7, 14, 30, 60):
        lm = demand(n, afr, lead_d)
        s = spares_for(lm)
        print(f"    L={lead_d:>2} d: lam {lm:6.2f}, S99 {s:>3}, ratio {s / n:.3%}")
    print(
        f"    60 d / 3 d spares: x{spares_for(demand(n, afr, 60)) / spares_for(demand(n, afr, 3)):.1f}"
    )
    print("  fleet-size sensitivity (AFR 1.5%, L=14 d):")
    for nn in (500, 2_000, 10_000, 100_000):
        lm = demand(nn, afr, 14)
        s = spares_for(lm)
        print(f"    N={nn:>7,}: lam {lm:6.2f}, S99 {s:>3}, ratio {s / nn:.2%}")
    print("  NFF inflation: pulled rate 2.63% (NFF 43%) at N=100,000, L=14:")
    lm = demand(n, pull_rate(0.015, 0.43), 14)
    print(f"    lam {lm:.2f}, S99 {spares_for(lm)}")
    print("  higher target (N=100,000, AFR 1.5%, L=14):")
    for tgt in (0.90, 0.95, 0.99, 0.999):
        print(f"    target {tgt:.1%}: S {spares_for(lam, tgt)}")

    print("== 6. Pooled versus per-site (illustrative 50 sites x 2,000 drives)")
    lam_site, s_site, s_sites, lam_pool, s_pool = pooled_vs_sites()
    print(f"  per site L=14: lam {lam_site:.2f}, S99 {s_site}; 50 sites = {s_sites}")
    print(
        f"  one pool L=17: lam {lam_pool:.2f}, S99 {s_pool}; "
        f"saves {s_sites - s_pool} ({(s_sites - s_pool) / s_sites:.0%})"
    )
    lam_pool14 = demand(100_000, 0.015, 14)
    print(f"  one pool L=14 (no transport penalty): S99 {spares_for(lam_pool14)}")

    print("== 7. Batch failure against a pool sized for the average (illustrative)")
    base = spares_for(demand(100_000, 0.015, 14))
    daily = (80_000 * 0.015 + 20_000 * 0.472) / DAYS_PER_YEAR
    lam_b = daily * 14
    print(
        f"  pool S99 = {base}; 20,000 of 100,000 drives jump to AFR 47.2%: "
        f"{daily:.2f} per day, lam(14 d) = {lam_b:.1f}"
    )
    print(
        f"  pool lasts {base / daily:.1f} days; P(D <= {base}) over 14 d = {poisson_cdf(base, lam_b):.2e}"
    )
    print(
        f"  fleet-wide AFR on the dashboard: {(80_000 * 0.015 + 20_000 * 0.472) / 100_000:.1%}"
    )
    print(
        f"  normal daily demand {100_000 * 0.015 / DAYS_PER_YEAR:.2f} -> x{daily / (100_000 * 0.015 / DAYS_PER_YEAR):.1f}"
    )

    print("== 8a. Case numbers")
    r, w, after = pc1008()
    print(
        f"  pc1008 degradation 18:00 -> 19:24 = {(datetime(2020, 3, 16, 19, 24) - datetime(2020, 3, 16, 18, 0)).seconds // 60} min"
    )
    print(
        f"  pc1008 randread {r:.1%} of pc1007, randwrite {w:.1%}; after RAID rebuild randread {after:.1%}"
    )
    lab, ign, drain = wikimedia_times()
    print(
        f"  labstore1001 outage {lab}; cloudvirt1024 alert to notice {ign}; "
        f"cloudvirt1018 first alert to both drained {drain}"
    )

    print("== 8. Repair versus replace")
    per_repair, fleet_cost, six = vishwanath_costs()
    print(
        f"  Vishwanath: ${per_repair:.0f} per repair; 100,000 x 8% x ${per_repair:.0f} = "
        f"${fleet_cost / 1e6:.1f}M per year; 6 repairs = ${six:,.0f} vs $2,000 server"
    )
    print(
        "  Barroso contracts: 24 h on-site 5-15% of value per year; 4 h roughly doubles -> 10-30%"
    )
    for afr_, label in ((0.08, "8%/yr"), (0.01, "1%/yr (one-eighth)")):
        surv, over = fail_in_place(afr_, 5)
        print(
            f"  fail in place 5 years at {label}: {surv:.1%} still working; "
            f"buy x{over:.2f} up front"
        )


if __name__ == "__main__":
    main()
