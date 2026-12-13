#!/usr/bin/env python3
"""FAC-13 reproducible arithmetic: annualized failure rate (AFR) from drive days, confidence
intervals for small samples, datasheet MTBF versus field rates, expected failures per day in a
fleet, Weibull clustering of replacements, SSD and DRAM field statistics, and the arithmetic of
correlated (same batch, same firmware) failures.

Every number printed here is used in book/13-hardware-failure-rates.md or its figures.
Standard library only. Values marked "illustrative" are assumed parameters, not measurements.

  python3 calc/13.py
"""

from math import exp, gamma, lgamma, log

HOURS_PER_YEAR = 8760
DAYS_PER_YEAR = 365


# ---------------------------------------------------------------- 1. AFR from drive days
def afr(failures, drive_days):
    """Backblaze: AFR = failures / (drive days / 365) * 100 (Drive Stats Q3 2016 post).

    A drive day is one drive reporting in the daily snapshot for one day, so the denominator
    is exposure (drive-years), not the number of drives that ever appeared.
    """
    return failures / (drive_days / DAYS_PER_YEAR)


def backblaze_q2_2026():
    """Backblaze Drive Stats for Q2 2026, totals rows of the quarterly and lifetime tables.

    Quarterly: 354,415 drives, 31,553,350 drive days, 1,498 failures, AFR 1.73%.
    Lifetime:  353,041 drives, 558,148,607 drive days, 21,609 failures, AFR 1.41%.
    Q2 = April 1 .. June 30 = 91 days.
    """
    q = {"drives": 354_415, "drive_days": 31_553_350, "failures": 1_498, "days": 91}
    life = {"drives": 353_041, "drive_days": 558_148_607, "failures": 21_609}
    return q, life


def count_vs_exposure():
    """Illustrative: why the denominator is drive days. 1,000 drives join on day 61 of a
    91-day quarter (31 days in service) and 2 fail. Failures / drive count says 0.2% for the
    quarter (0.8% if multiplied by 4); failures / drive-years says 2.35%.
    """
    drives, days_in_service, failures = 1_000, 31, 2
    by_count = failures / drives
    by_exposure = afr(failures, drives * days_in_service)
    return drives, days_in_service, failures, by_count, by_count * 4, by_exposure


# ---------------------------------------------------------------- 2. confidence intervals
def chi2_cdf_even(x, dof):
    """CDF of chi-square with an even number of degrees of freedom 2k:
    P(X <= x) = 1 - sum_{i<k} e^{-x/2} (x/2)^i / i!  (Poisson-chi-square identity)."""
    k = dof // 2
    half = x / 2
    if half <= 0:
        return 0.0
    # terms in log space so that large dof (thousands of failures) does not underflow
    logs = [-half + i * log(half) - lgamma(i + 1) for i in range(k)]
    top = max(logs)
    s = exp(top) * sum(exp(t - top) for t in logs)
    return max(0.0, 1 - s)


def chi2_ppf_even(p, dof):
    """Inverse of chi2_cdf_even by bisection."""
    lo, hi = 0.0, 10.0 * dof + 100
    for _ in range(200):
        mid = (lo + hi) / 2
        if chi2_cdf_even(mid, dof) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def afr_ci(failures, drive_days, conf=0.95):
    """Two-sided interval for a constant failure rate, time-censored data (NIST/SEMATECH
    e-Handbook 8.4.5.1): MTBF in [2T / chi2(1-a/2; 2(r+1)), 2T / chi2(a/2; 2r)].
    Taking reciprocals, rate in [chi2(a/2; 2r) / 2T, chi2(1-a/2; 2(r+1)) / 2T], T in years.
    With r = 0 only the upper rate bound exists: -ln(alpha) / T (one-sided).
    """
    a = 1 - conf
    t_years = drive_days / DAYS_PER_YEAR
    lo = chi2_ppf_even(a / 2, 2 * failures) / (2 * t_years) if failures else 0.0
    hi = chi2_ppf_even(1 - a / 2, 2 * (failures + 1)) / (2 * t_years)
    return lo, hi


def zero_failure_upper(drive_days, alpha=0.05):
    """NIST: with zero failures, MTBF_lower = T / -ln(alpha); rate upper = -ln(alpha) / T."""
    return -log(alpha) / (drive_days / DAYS_PER_YEAR)


# ---------------------------------------------------------------- 3. MTBF versus field
def afr_from_mtbf(mtbf_h):
    """Linear (small-rate) conversion AFR ~ 8760 / MTBF, and the exponential form."""
    return HOURS_PER_YEAR / mtbf_h, 1 - exp(-HOURS_PER_YEAR / mtbf_h)


# ---------------------------------------------------------------- 4. fleet per day
def poisson_tail(k, lam):
    """P(N >= k) for N ~ Poisson(lam)."""
    term, s = exp(-lam), 0.0
    for i in range(k):
        if i > 0:
            term *= lam / i
        s += term
    return 1 - s


def poisson_quantile(q, lam):
    """Smallest k with P(N <= k) >= q."""
    term, s, k = exp(-lam), exp(-lam), 0
    while s < q:
        k += 1
        term *= lam / k
        s += term
    return k


# ---------------------------------------------------------------- 5. Weibull clustering
def weibull_within(x_over_mean, shape):
    """P(next replacement within x) for a Weibull time-between-replacements with given mean.
    scale = mean / Gamma(1 + 1/shape); P = 1 - exp(-(x/scale)^shape)."""
    scale = 1 / gamma(1 + 1 / shape)
    return 1 - exp(-((x_over_mean / scale) ** shape))


# ---------------------------------------------------------------- 6. SSD
def ssd_numbers():
    """Schroeder, Lagisetty, Merchant FAST 2016: final read errors affect 2-6 of 1,000 drive
    days; 4-10% of drives replaced within 4 years. Maneas et al. FAST 2020 (NetApp): ARR
    0.22% average, 0.07%-1.2% by model; 12-15 months of rising failure rate; 20-40% of a
    5-year life in infant mortality."""
    fleet = 10_000
    per_day = (fleet * 2 / 1000, fleet * 6 / 1000)
    per_drive_year = (DAYS_PER_YEAR * 2 / 1000, DAYS_PER_YEAR * 6 / 1000)
    annualized = (1 - (1 - 0.04) ** 0.25, 1 - (1 - 0.10) ** 0.25)
    netapp_spread = 1.2 / 0.07
    infant_months = (0.20 * 60, 0.40 * 60)
    return fleet, per_day, per_drive_year, annualized, netapp_spread, infant_months


# ---------------------------------------------------------------- 7. DRAM
def dram_numbers():
    """Schroeder, Pinheiro, Weber SIGMETRICS 2009, Table 1 (overall row):
    per machine: CE incidence 32.2%, mean 22,696 CE/yr, median (affected) 277, UE 1.29%;
    per DIMM:    CE incidence 8.2%,  mean 3,751 CE/yr,  median (affected) 64,  UE 0.22%.
    Abstract: 25,000-70,000 errors per billion device hours per Mbit.
    Meza et al. DSN 2015: mean exceeds median by ~55x; top 1% of servers >97.8% of CEs.
    """
    mbit_2gb = 2 * 1024 * 8
    fit_lo, fit_hi = 25_000, 70_000
    per_dimm_lo = fit_lo * 1e-9 * mbit_2gb * HOURS_PER_YEAR
    per_dimm_hi = fit_hi * 1e-9 * mbit_2gb * HOURS_PER_YEAR
    dimm_mean_over_median = 3751 / 64
    machine_mean_over_median = 22696 / 277
    fleet = 10_000
    ue_per_year = fleet * 0.013
    return (
        mbit_2gb,
        per_dimm_lo,
        per_dimm_hi,
        dimm_mean_over_median,
        machine_mean_over_median,
        fleet,
        ue_per_year,
    )


def replace_on_ce(dimms=100, p_month_lo=0.001, p_month_hi=0.023):
    """SIGMETRICS 2009 Conclusion 2: after a CE, the absolute probability of a UE is
    0.1-2.3% per month. Replacing every DIMM that showed a CE: how many would have had a UE
    in the next month, and how many were replaced without one (false positives)."""
    return dimms * p_month_lo, dimms * p_month_hi, dimms * (1 - p_month_hi)


# ---------------------------------------------------------------- 8. correlated failures
def hours_to_ydh(hours):
    """Split power-on hours into 365-day years, days and hours (as the HPE bulletins do)."""
    days, h = divmod(hours, 24)
    y, d = divmod(days, DAYS_PER_YEAR)
    return int(y), int(d), int(h)


def independent_same_day(n=3, afr_=0.01):
    """Illustrative: n drives with independent constant hazard (AFR 1%) all failing on the
    same calendar day, expected occurrences per year = 365 * p_day^n."""
    p_day = 1 - (1 - afr_) ** (1 / DAYS_PER_YEAR)
    return p_day, DAYS_PER_YEAR * p_day**n


def main():
    q, life = backblaze_q2_2026()
    print("== 1. AFR = failures / (drive days / 365)  [Backblaze Q2 2026]")
    qy = q["drive_days"] / DAYS_PER_YEAR
    print(
        f"  quarter: {q['failures']:,} failures / ({q['drive_days']:,} / 365 = {qy:,.1f} drive-years)"
        f" = {afr(q['failures'], q['drive_days']):.2%}"
    )
    ly = life["drive_days"] / DAYS_PER_YEAR
    print(
        f"  lifetime: {life['failures']:,} / ({life['drive_days']:,} / 365 = {ly:,.1f} drive-years)"
        f" = {afr(life['failures'], life['drive_days']):.2%}"
    )
    print(
        f"  average drives in service = {q['drive_days']:,} / 91 = {q['drive_days'] / q['days']:,.0f}"
        f" (vs {q['drives']:,} analyzed at quarter end)"
    )
    print(
        f"  failures per day in Q2 = {q['failures']:,} / 91 = {q['failures'] / q['days']:.1f}"
    )
    d, s, f, c, c4, e = count_vs_exposure()
    print(
        f"  illustrative: {d:,} drives join with {s} days left, {f} fail:"
        f" by count {c:.1%} (x4 = {c4:.1%}), by drive-years {e:.2%}"
    )

    print("== 2. 95% confidence intervals (chi-square, NIST e-Handbook 8.4.5.1)")
    cases = [
        ("quarterly threshold, 1 failure", 1, 10_000),
        ("120 drives x 91 days, 3 failures (illustrative)", 3, 120 * 91),
        ("120 drives x 91 days, 1 failure (illustrative)", 1, 120 * 91),
        ("Q2 2026 all drives", q["failures"], q["drive_days"]),
    ]
    for name, r, dd in cases:
        lo, hi = afr_ci(r, dd)
        print(
            f"  {name}: {dd:,} drive days, AFR {afr(r, dd):.2%}, 95% CI [{lo:.2%}, {hi:.2%}],"
            f" width x{hi / lo:.1f}"
        )
    print(
        "  same observed AFR 3.65% (1 failure per 10,000 drive days) at growing exposure:"
    )
    for dd in (10_000, 50_000, 100_000, 1_000_000, 10_000_000):
        r = dd // 10_000
        lo, hi = afr_ci(r, dd)
        print(f"    {dd:>10,} drive days, {r:>5,} failures: [{lo:.2%}, {hi:.2%}]")
    st10_days = 86_092  # drive days as listed in the Backblaze Q2 2026 table
    lo, hi = afr_ci(22, st10_days)
    print(
        f"  ST10000NM0086 Q2 2026: 22 failures in {st10_days:,} drive days -> AFR {22 / st10_days * DAYS_PER_YEAR:.2%},"
        f" 95% CI [{lo:.2%}, {hi:.2%}]"
    )
    print(
        f"  zero failures in 50,000 drive days: one-sided 95% upper AFR = {zero_failure_upper(50_000):.2%}"
    )
    print(
        f"  zero failures in 10,000 drive days: one-sided 95% upper AFR = {zero_failure_upper(10_000):.2%}"
    )

    print("== 3. Datasheet MTBF vs field rates")
    for m in (1_000_000, 1_500_000, 2_500_000):
        lin, ex = afr_from_mtbf(m)
        print(
            f"  MTBF {m:,} h -> AFR ~ 8760/MTBF = {lin:.2%} (exponential {ex:.2%}); {m / HOURS_PER_YEAR:.1f} years"
        )
    print(
        f"  Schroeder & Gibson weighted ARR 3.01% / 0.88% = {3.01 / 0.88:.1f}x; without COM3 2.86% / 0.88% = {round(2.86 / 0.88 + 1e-9, 1)}x"
    )
    print(
        f"  Backblaze lifetime 1.41% / 0.35% = {1.41 / 0.35:.1f}x; field-equivalent MTBF = 8760 / 1.41% = {HOURS_PER_YEAR / 0.0141:,.0f} h"
    )

    print("== 4. Expected failures per day in a fleet (Poisson)")
    n, a = 100_000, 0.015
    lam = n * a / DAYS_PER_YEAR
    print(
        f"  illustrative fleet {n:,} drives, AFR {a:.1%}: {lam:.2f} per day, {lam * 7:.1f} per week"
    )
    for k in (8, 10):
        p = poisson_tail(k, lam)
        print(
            f"    P(>= {k} in one day) = {p:.2%} -> {p * DAYS_PER_YEAR:.1f} days a year"
        )
    print(
        f"    99th percentile per day = {poisson_quantile(0.99, lam)}, per week = {poisson_quantile(0.99, lam * 7)}"
    )
    lam_bb = q["drives"] * 0.0173 / DAYS_PER_YEAR
    print(f"  Backblaze scale {q['drives']:,} drives at 1.73%: {lam_bb:.1f} per day")

    print(
        "== 5. Weibull time between replacements (Schroeder & Gibson fits: Weibull shape 0.71-0.76,"
        " Gamma 0.59-0.65; 0.7 and 0.8 below are two illustrative values)"
    )
    for x in (0.05, 0.1, 0.25, 0.5, 1.0):
        e1 = weibull_within(x, 1.0)
        w7, w8 = weibull_within(x, 0.7), weibull_within(x, 0.8)
        print(
            f"  P(next within {x:.2f} x mean): exponential {e1:.1%}, shape 0.8 {w8:.1%}"
            f" ({w8 / e1:.1f}x), shape 0.7 {w7:.1%} ({w7 / e1:.1f}x)"
        )

    print("== 6. Bathtub figures from Backblaze (2013 / 2021 / 2025 runs)")
    print("  2013 phases: 0-18 months 5.1%, 18 months-3 years 1.4%, 3-4 years 11.8%")
    print(
        f"  peaks: 2013 13.73% @ 3y3m, 2021 14.24% @ 7y9m, 2025 4.25% @ 10y3m;"
        f" 2013 peak / 2025 peak = {13.73 / 4.25:.1f}x"
    )
    print(
        f"  Pinheiro: 1.7% (first year) -> 8.6% (3-year-old population) = {8.6 / 1.7:.1f}x"
    )

    fleet, per_day, per_dy, ann, spread, infant = ssd_numbers()
    print("== 7. SSD field statistics")
    print(
        f"  {fleet:,} SSDs x 2-6 per 1,000 drive days with final read errors ="
        f" {per_day[0]:.0f}-{per_day[1]:.0f} drives per day; {per_dy[0]:.2f}-{per_dy[1]:.2f} days per drive-year"
    )
    print(f"  4-10% replaced within 4 years -> annualized {ann[0]:.2%}-{ann[1]:.2%}")
    print(
        f"  NetApp ARR by model 0.07%-1.2%: spread {spread:.0f}x; infant mortality 20-40% of 60 months ="
        f" {infant[0]:.0f}-{infant[1]:.0f} months"
    )

    (mbit, lo, hi, dmm, mmm, dfleet, ue) = dram_numbers()
    print("== 8. DRAM errors")
    print(
        f"  2 GB DIMM = {mbit:,} Mbit; 25,000-70,000 FIT/Mbit -> {lo:,.0f}-{hi:,.0f} CE per DIMM-year"
        f" if errors were spread evenly"
    )
    print(
        f"  per-DIMM mean/median = 3,751 / 64 = {dmm:.1f}x; per-machine 22,696 / 277 = {mmm:.1f}x"
    )
    print(
        f"  {dfleet:,} machines x 1.3% UE per machine-year = {ue:.0f} per year, {ue / DAYS_PER_YEAR:.2f} per day"
    )
    l, h, fp = replace_on_ce()
    print(
        f"  replace 100 DIMMs on first CE: {l:.1f}-{h:.1f} would see a UE next month; >= {fp:.1f} replaced without one"
    )

    print("== 9. Correlated failures")
    for hrs in (32_768, 40_000):
        y, d, h = hours_to_ydh(hrs)
        print(f"  {hrs:,} power-on hours = {hrs / 24:,.1f} days = {y} y {d} d {h} h")
    print(f"  32,768 = 2^15: {2**15 == 32_768}")
    p_day, per_year = independent_same_day()
    print(
        f"  independent, AFR 1%: p_day = {p_day:.3e}; 3 drives on the same day = {per_year:.1e} per year"
    )
    print(
        f"  Backblaze ST3000DM001: 1,423 / 4,829 = {1423 / 4829:.1%} failed by 2015-03-31;"
        f" July 2014 189 failures / 31 days = {189 / 31:.1f} per day"
    )
    print(
        f"  2014 share of drives failed 47.2% (by drive count, not AFR) vs 2013 5.4% = {47.2 / 5.4:.1f}x"
    )


if __name__ == "__main__":
    main()
