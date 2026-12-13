#!/usr/bin/env python3
"""FAC-12 reproducible arithmetic: human-error survey figures, single-path maintenance exposure,
procedure step errors with verification dependence, and public-incident timelines.

Every number printed here is used in book/12-facility-ops-human-error.md or its figures.
Standard library only. Values marked "illustrative" are assumed parameters, not measurements.

  python3 calc/12.py
"""

from datetime import datetime
from math import exp

HOURS_PER_YEAR = 8760
DAYS_PER_YEAR = 365

# FAC-04 section 3.1 illustrative single-path parameters: U1 = 8.9975e-4, MTTR = 8 h,
# MTBF ~ MTTR / U1 = 8,891 h, lambda ~ 0.985 /yr. Reused here so both chapters agree.
FAC04_CYCLE_H = 8 / 8.9975e-4
FAC04_LAMBDA_PER_YR = HOURS_PER_YEAR / FAC04_CYCLE_H
WINDOW_H = 8  # FAC-04: 4 windows x 8 h per path, 8 windows per year on a 2N system
WINDOWS_PER_YR = 8
RESTORE_MIN = 120  # FAC-04: back out the maintenance and re-energize within 2 h

# Illustrative: rate of silent faults on one path (no alarm, or an alarm nobody acts on):
# a power supply disabled without an indication, a breaker trip setting left from a test,
# a generator that lost fuel prime. 0.1 per path per year = once a decade.
SILENT_RATE_PER_YR = 0.1

# Illustrative procedure parameters
STEPS = 10  # critical switching steps that touch the live path in one window
P_STEP_DAY = 0.0005  # 0.05% per critical step, daytime, single performer
HEART_TIME_OF_DAY = 2.4  # Bell & Williams 2016: diurnal low (~03:00) vs high (~16:00)
P2_CHECKER = 0.10  # verifier's own independent miss probability
BETA_PEER = 0.5  # side-by-side check, same cues
BETA_IV = 0.05  # independent verification, separated in time and place
PRECHECK_COVERAGE = 0.8  # share of silent-fault types a pre-window check can see


def uptime_survey():
    """Uptime Institute resiliency survey, 'most common causes of major human error-related
    outages' (choose up to three). Annual Outage Analysis 2023 Fig. 13 (n=378), 2024 Fig. 13
    (n=418), 2025 Fig. 12 (n=397). The 85% union is from the 2025 press release.

    Inclusion-exclusion on the 2025 multi-select: both = follow + incorrect - union.
    """
    yes = {2023: 39, 2024: 39, 2025: 40}
    follow = {2023: 47, 2024: 48, 2025: 58}
    incorrect = {2023: 40, 2024: 45, 2025: 45}
    union_2025 = 85
    both_2025 = follow[2025] + incorrect[2025] - union_2025
    return yes, follow, incorrect, union_2025, both_2025


def p_random_second_fault(window_h=WINDOW_H, lam=FAC04_LAMBDA_PER_YR):
    """P(remaining path fails at random during one window) = 1 - exp(-lambda * w / 8760)."""
    return 1 - exp(-lam * window_h / HOURS_PER_YEAR)


def p_latent(days_since_check, rate=SILENT_RATE_PER_YR):
    """P(a silent fault is already present on the remaining path when the window opens),
    given the path was last fully verified `days_since_check` days earlier:
    q = 1 - exp(-lambda_s * tau)."""
    return 1 - exp(-rate * days_since_check / DAYS_PER_YEAR)


def crossover_hours(
    window_h=WINDOW_H, lam=FAC04_LAMBDA_PER_YR, rate=SILENT_RATE_PER_YR
):
    """tau* where the latent term equals the random term (small-probability approximation):
    lambda_s * tau* = lambda * w  ->  tau* = lambda * w / lambda_s."""
    return lam * window_h / rate


def p_latent_with_precheck(coverage, days_full=30, days_pre=1):
    """A pre-window check that can see a fraction `coverage` of silent-fault types resets
    those to `days_pre`; the rest still date from the last full verification `days_full`.
    q = (1 - c) * q(days_full) + c * q(days_pre)."""
    return (1 - coverage) * p_latent(days_full) + coverage * p_latent(days_pre)


def p_procedure(p_step, steps):
    """At least one wrong critical step in a procedure of `steps` steps: 1 - (1 - p)^m."""
    return 1 - (1 - p_step) ** steps


def p_checker_miss(beta, p2):
    """Verifier misses the performer's error. Same form as the beta-factor model in FAC-04
    section 4.1: a fraction beta of misses is shared with the performer (same cue, same
    assumption), the rest is independent with miss probability p2.
    P(miss | error) = beta + (1 - beta) * p2."""
    return beta + (1 - beta) * p2


def scenarios():
    """Per-window outage probability = latent + random second fault + procedure error
    (small probabilities, summed). Annual = x 8 windows; minutes = x 120 min restore."""
    rand = p_random_second_fault()
    q30 = p_latent(30)
    q_pre = p_latent_with_precheck(PRECHECK_COVERAGE)
    op_day = p_procedure(P_STEP_DAY, STEPS)
    op_night = p_procedure(P_STEP_DAY * HEART_TIME_OF_DAY, STEPS)
    op_iv = p_procedure(P_STEP_DAY * p_checker_miss(BETA_IV, P2_CHECKER), STEPS)
    rows = [
        ("A no pre-check, day, single performer", q30, rand, op_day),
        ("B pre-check 80% coverage, day", q_pre, rand, op_day),
        ("C pre-check, window at 03:00", q_pre, rand, op_night),
        ("D pre-check, day, independent verification", q_pre, rand, op_iv),
        (
            "D' pre-check, day, side-by-side check only",
            q_pre,
            rand,
            p_procedure(P_STEP_DAY * p_checker_miss(BETA_PEER, P2_CHECKER), STEPS),
        ),
    ]
    out = []
    for name, q, r, o in rows:
        total = q + r + o
        per_yr = total * WINDOWS_PER_YR
        out.append((name, q, r, o, total, per_yr, per_yr * RESTORE_MIN))
    return out


def minutes_between(t0, t1):
    """Whole minutes between two 'YYYY-MM-DD HH:MM' timestamps in the same time zone."""
    fmt = "%Y-%m-%d %H:%M"
    return int(
        (datetime.strptime(t1, fmt) - datetime.strptime(t0, fmt)).total_seconds() // 60
    )


def main():
    print("== 1. Uptime human-error survey (choose up to three)")
    yes, follow, incorrect, union_2025, both_2025 = uptime_survey()
    for y in (2023, 2024, 2025):
        print(
            f"  {y}: yes={yes[y]}%, failing to follow procedure={follow[y]}%, incorrect procedures={incorrect[y]}%"
        )
    print(
        f"  2025 follow - 2024 follow = {follow[2025] - follow[2024]} percentage points"
    )
    print(
        f"  2025 union {union_2025}% -> both selected = {follow[2025]} + {incorrect[2025]} - {union_2025} = {both_2025}%"
    )

    print(
        "\n== 2. Single-path window: random second fault vs latent silent fault (illustrative)"
    )
    rand = p_random_second_fault()
    print(
        f"  FAC-04 path: MTBF+MTTR={FAC04_CYCLE_H:,.0f} h, lambda={FAC04_LAMBDA_PER_YR:.3f} /yr"
    )
    print(f"  random second fault in one {WINDOW_H} h window = {rand:.3%}")
    print(f"  silent-fault rate lambda_s = {SILENT_RATE_PER_YR} /yr per path")
    for d in (1, 7, 30, 35, 90, 365):
        q = p_latent(d)
        print(
            f"  last full verification {d:>3} d ago: latent q = {q:.3%}  ({q / rand:.1f}x random)"
        )
    tau = crossover_hours()
    print(f"  crossover tau* = lambda*w/lambda_s = {tau:.1f} h = {tau / 24:.1f} d")
    tau2 = crossover_hours(rate=0.2)
    print(f"  sensitivity lambda_s = 0.2 /yr: tau* = {tau2:.1f} h = {tau2 / 24:.1f} d")
    print(
        f"  pre-check coverage {PRECHECK_COVERAGE:.0%} (30 d full, 1 d pre): "
        f"q = {p_latent_with_precheck(PRECHECK_COVERAGE):.3%}"
    )

    print("\n== 3. Procedure errors (illustrative p_step = 0.05% per critical step)")
    for m in (10, 20, 40):
        print(
            f"  {m} steps: day {p_procedure(P_STEP_DAY, m):.2%}, "
            f"03:00 x{HEART_TIME_OF_DAY} {p_procedure(P_STEP_DAY * HEART_TIME_OF_DAY, m):.2%}"
        )
    for label, beta in (
        ("peer check side by side", BETA_PEER),
        ("independent verification", BETA_IV),
    ):
        miss = p_checker_miss(beta, P2_CHECKER)
        print(
            f"  {label}: beta={beta}, p2={P2_CHECKER} -> P(miss|error)={miss:.3f}, "
            f"error reduced {1 / miss:.1f}x; 10-step window {p_procedure(P_STEP_DAY * miss, STEPS):.3%}"
        )
    print(
        f"  naive independent assumption: P(miss|error)={P2_CHECKER:.2f} -> {1 / P2_CHECKER:.0f}x"
    )
    restore_steps = 9  # ABB DPA 500 MBC manual 6.3: return to normal has 9 steps
    print(
        f"  9-step return from maintenance bypass: day {p_procedure(P_STEP_DAY, restore_steps):.2%}, "
        f"03:00 {p_procedure(P_STEP_DAY * HEART_TIME_OF_DAY, restore_steps):.2%}"
    )

    print("\n== 4. Per-window decomposition (8 windows/yr, 2 h restore)")
    for name, q, r, o, total, per_yr, mins in scenarios():
        print(
            f"  {name}: latent {q:.3%} + random {r:.3%} + procedure {o:.3%} = {total:.2%}"
            f" -> {per_yr:.3f} /yr, {mins:.1f} min/yr"
        )
    print("  FAC-04 reference: both paths down in normal 2N operation = 0.43 min/yr")

    print("\n== 5. Public incident arithmetic")
    print(
        f"  Azure West Europe 6S_Q-JT8: trip setting 160 A / design 380 A = {160 / 380:.1%}"
    )
    print(
        f"    held on two feeds, tripped on one -> 160 A < load < {2 * 160} A (inferred, even split)"
    )
    print(
        f"    09:44->10:00 = {minutes_between('2023-01-18 09:44', '2023-01-18 10:00')} min; "
        f"09:44->13:10 = {minutes_between('2023-01-18 09:44', '2023-01-18 13:10')} min; "
        f"ToR 3/20 = {3 / 20:.0%}"
    )
    gcp_days = (datetime(2016, 8, 22) - datetime(2016, 7, 18)).days
    print(
        f"  GCE #16017: latent {gcp_days} d = {gcp_days * 24} h; alert "
        f"{minutes_between('2016-08-22 07:05', '2016-08-22 07:14')} min; outage "
        f"{minutes_between('2016-08-22 07:05', '2016-08-22 07:30')} min"
    )
    wm = minutes_between("2018-10-13 03:07", "2018-10-14 14:15")
    print(
        f"  Wikimedia eqsin: repool 10-13 03:07 -> feed B off 10-14 14:15 = {wm} min = "
        f"{wm // 60} h {wm % 60} min ({wm / 60:.1f} h); outage "
        f"{minutes_between('2018-10-14 14:15', '2018-10-14 16:25')} min"
    )
    print(f"  Clemente & Hesla 2014: generator without fuel prime 14 d = {14 * 24} h")
    print(
        f"  Cologix MIN1: 13:53->14:48 = {minutes_between('2026-08-06 13:53', '2026-08-06 14:48')} min; "
        f"->15:36 = {minutes_between('2026-08-06 13:53', '2026-08-06 15:36')} min; "
        f"->08-07 12:39 = {minutes_between('2026-08-06 13:53', '2026-08-07 12:39')} min"
    )
    print(
        f"  Backblaze 2014-02-05: 09:08->10:51 = {minutes_between('2014-02-05 09:08', '2014-02-05 10:51')} min"
    )
    print(
        f"  Azure Australia East VVTQ-J98: sag 08:41 -> last chiller group 09:45 = "
        f"{minutes_between('2023-08-30 08:41', '2023-08-30 09:45')} min; local AEST 18:41"
    )


if __name__ == "__main__":
    main()
