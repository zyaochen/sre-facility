#!/usr/bin/env python3
"""Recompute the facility arithmetic used in the book (FAC-22 lists every formula).

  python3 tools/arith.py nplus 4 1                    # N+1 with N=4 -> max load per module
  python3 tools/arith.py afterloss 0.45 2             # 2 systems at 45% -> load after one is lost
  python3 tools/arith.py chain 0.995 0.94 0.98 0.9    # efficiencies in series -> overall
  python3 tools/arith.py series 0.9999 0.9995 0.9999  # availabilities in series
  python3 tools/arith.py parallel 0.9993 0.9993       # independent redundant paths
  python3 tools/arith.py downtime 0.99982             # availability -> hours and minutes per year
  python3 tools/arith.py betakoon 0.001 0.05 1 2      # beta-factor: Q per unit, beta, k-of-n
  python3 tools/arith.py relay 3 10 5 4 5             # utility loss to full generator load, s
  python3 tools/arith.py gensets 10000 1600 0.7       # site kW, unit kW, unlimited share -> N+1
  python3 tools/arith.py battlife 12 10 8             # 12-year battery, +10 C, halves every 8 C
  python3 tools/arith.py kva3 415 32 0.8              # 3-phase V_LL, breaker A, continuous factor
  python3 tools/arith.py neutral 30 20 10             # wye phase currents -> neutral current
  python3 tools/arith.py rms 144 48 0.5               # cyclic high, low, duty -> mean, RMS, I2R
  python3 tools/arith.py airflow 10 12                # 10 kW at dT 12 C -> m3/h, CFM
  python3 tools/arith.py airflow 10 12 1800           # ... at 1,800 m elevation
  python3 tools/arith.py bypass 2488 0.25             # IT airflow m3/h, bypass share -> supply
  python3 tools/arith.py fan 0.8                      # fan speed ratio -> flow, pressure, power
  python3 tools/arith.py liquid 100 10 water40        # 100 kW at dT 10 K -> L/min (water40|pg25|oil)
  python3 tools/arith.py hammer 1000 1200 2           # rho, wave speed m/s, dv m/s -> surge bar
  python3 tools/arith.py rise 1000 27430              # 1,000 kW into C kJ/C -> C/min
  python3 tools/arith.py tes 1000 15 6 0.85           # TES m3: kW, minutes, dT water, FOM
  python3 tools/arith.py returnperiod 100 30          # 100-year event over 30 years
  python3 tools/arith.py returnperiod 500 20 10       # ... across 10 independent sites
  python3 tools/arith.py rtt 100 1.5                  # 100 km apart, route factor 1.5 -> RTT ms
  python3 tools/arith.py maxdist 2 1.5                # 2 ms RTT budget -> max straight-line km
  python3 tools/arith.py commoncause 0.001 0.1        # zone unavailability, common-cause share
  python3 tools/arith.py afr 3 10920                  # failures, drive days -> AFR and 95% CI
  python3 tools/arith.py mtbf 1000000                 # MTBF hours -> AFR
  python3 tools/arith.py arrhenius 25 55 0.7          # use C, stress C, activation eV -> AF
  python3 tools/arith.py sample 0.01 0.95             # defect share 1%, 95% detection -> n
  python3 tools/arith.py spares 10000 0.015 14        # fleet, AFR, lead days -> spares for 99%
  python3 tools/arith.py jobmtbf 2048 2.34 24         # nodes, r/(1k node-d), hours -> MTBF, R(t)
  python3 tools/arith.py segspares 128 16 2.34 7      # nodes/seg, K segs, r, lead days -> spares
  python3 tools/arith.py trigger 0.3 3                # growth 30%/yr, lead 3 yr -> start-at load
  python3 tools/arith.py wue 0.5 1.3 1.8              # site WUE, PUE, EWIF -> source WUE
  python3 tools/arith.py run 23                       # run chapter calc/23.py (or `run all`)

Standard library only.
"""

import cmath
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HOURS_PER_YEAR = 8760
DAYS_PER_YEAR = 365
RHO_AIR = 1.20  # kg/m3 at sea level
CP_AIR = 1.005  # kJ/(kg K)
RHO_WATER, CP_WATER = 999.0, 4.186
C_KM_S = 299_792.458
N_FIBER = 1.468  # group index of standard single-mode fiber
# volumetric heat capacity, kJ/(L K): density kg/m3 * cp kJ/(kg K) / 1000
FLUIDS = {
    "water40": 992.2 * 4.179 / 1000,
    "pg25": 1012.0 * 3.940 / 1000,
    "oil": 790.0 * 2.220 / 1000,
}


def module_load_limit(n, r=1):
    """N+r parallel modules: each may run at most N/(N+r) so N survivors carry 100%."""
    return n / (n + r)


def load_after_loss(load, k):
    """Per-system load after one of k equally loaded systems drops out: x * k / (k - 1)."""
    if k < 2:
        raise ValueError("need at least 2 systems")
    return load * k / (k - 1)


def product(values):
    out = 1.0
    for v in values:
        out *= v
    return out


def parallel(values):
    """Independent redundant elements: 1 - prod(1 - A_i)."""
    return 1 - product(1 - a for a in values)


def downtime(avail):
    """Hours and minutes per year implied by an availability."""
    h = (1 - avail) * HOURS_PER_YEAR
    return h, h * 60


def beta_koon(q, beta, k, n):
    """k-out-of-n group unavailability, beta-factor common cause (NUREG/CR-5485 App. A)."""
    q1 = (1 - beta) * q
    indep = sum(
        math.comb(n, m) * q1**m * (1 - q1) ** (n - m) for m in range(n - k + 1, n + 1)
    )
    return indep + beta * q


def relay_budget(detect_s, start_s, sync_s, steps, gap_s):
    """Utility loss to full generator load: detect + start + sync + steps * gap."""
    return detect_s + start_s + sync_s + steps * gap_s


def gensets(site_kw, unit_kw, unlimited_frac, redundant=1):
    """Units for N + redundant when each runs unlimited at unit_kw * frac."""
    n = math.ceil(site_kw / (unit_kw * unlimited_frac))
    return n, n + redundant


def battery_life(life, delta_c, halving_c):
    """Service life after a temperature rise: life * 0.5 ** (delta / halving step)."""
    return life * 0.5 ** (delta_c / halving_c)


def three_phase(v_ll, amps, factor=0.8):
    """Three-phase kVA at the breaker rating and at the continuous (80%) limit."""
    kva = math.sqrt(3) * v_ll * amps / 1000
    return kva, kva * factor


def neutral_current(ia, ib, ic):
    """Neutral current of a 4-wire wye with unity-PF linear loads: |Ia + Ib<-120 + Ic<120|."""
    a = cmath.rect(1, math.radians(-120))
    return abs(ia + ib * a + ic * a * a)


def cyclic_rms(high, low, duty=0.5):
    """Two-level cyclic load: mean, RMS, and I^2*R conductor heating multiplier vs mean."""
    if not 0 < duty <= 1 or high <= 0 or low < 0:
        raise ValueError("need high > 0, low >= 0, duty in (0, 1]")
    mean = duty * high + (1 - duty) * low
    rms = math.sqrt(duty * high**2 + (1 - duty) * low**2)
    return mean, rms, (rms / mean) ** 2


def air_density(altitude_m):
    """Standard-atmosphere air density at elevation."""
    return RHO_AIR * (1.0 - 2.25577e-5 * altitude_m) ** 4.25588


def airflow(kw, dt, altitude_m=0.0):
    """Sensible-heat airflow Q = P / (rho cp dT): (m3/h, CFM)."""
    q = kw / (air_density(altitude_m) * CP_AIR * dt)
    return q * 3600, q * 2118.880003


def bypass(q_it, beta):
    """Bypass share beta: supply Q_IT/(1-beta), amplification, fan power multiplier."""
    if not 0 <= beta < 1:
        raise ValueError("bypass share must be in [0, 1)")
    amp = 1 / (1 - beta)
    return q_it * amp, amp, amp**3


def fan_affinity(ratio):
    """Fan affinity laws: flow ~ N, pressure ~ N^2, power ~ N^3."""
    return ratio, ratio**2, ratio**3


def liquid_flow(kw, dt, fluid="water40"):
    """Coolant flow in L/min: P * 60 / (volumetric heat capacity * dT)."""
    if dt <= 0:
        raise ValueError("dT must be positive")
    return kw * 60 / (FLUIDS[fluid] * dt)


def joukowsky(rho, wave_speed, dv):
    """Water-hammer surge for instantaneous valve closure, bar: rho * a * dv / 1e5."""
    return rho * wave_speed * dv / 1e5


def rise_rate(kw, c_kj_per_c):
    """Adiabatic temperature rise rate in C/min: P / C * 60."""
    return kw / c_kj_per_c * 60


def tes_volume(kw, minutes, dt, fom):
    """Stratified chilled-water storage volume, m3: P t / (rho cp dT FOM)."""
    return kw * minutes * 60 / (RHO_WATER * CP_WATER * dt * fom)


def exceedance(return_period, years, sites=1):
    """P(at least one exceedance) = 1 - (1 - 1/T)^(years * sites)."""
    return 1 - (1 - 1 / return_period) ** (years * sites)


def rtt_ms(d_km, route_factor, overhead_ms=0.2):
    """Round trip over fiber: 2 * route_factor * d * n / c + overhead."""
    return 2 * route_factor * d_km * N_FIBER / C_KM_S * 1000 + overhead_ms


def max_distance(budget_ms, route_factor, overhead_ms=0.2):
    """Straight-line km whose RTT fits the budget (inverse of rtt_ms)."""
    return (budget_ms - overhead_ms) / 1000 * C_KM_S / (2 * N_FIBER * route_factor)


def joint_two(u, beta):
    """Two zones down together: beta*u + (1 - beta*u) * ((1 - beta) u)^2."""
    common = beta * u
    return common + (1 - common) * ((1 - beta) * u) ** 2


def chi2_ppf_even(p, dof):
    """Chi-square quantile for even dof via the Poisson identity and bisection."""

    def cdf(x):
        half = x / 2
        if half <= 0:
            return 0.0
        logs = [
            -half + i * math.log(half) - math.lgamma(i + 1) for i in range(dof // 2)
        ]
        top = max(logs)
        return max(0.0, 1 - math.exp(top) * sum(math.exp(t - top) for t in logs))

    lo, hi = 0.0, 10.0 * dof + 100
    for _ in range(200):
        mid = (lo + hi) / 2
        if cdf(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def afr(failures, drive_days, conf=0.95):
    """AFR = failures / drive-years with a chi-square interval (NIST 8.4.5.1)."""
    years = drive_days / DAYS_PER_YEAR
    a = 1 - conf
    lo = chi2_ppf_even(a / 2, 2 * failures) / (2 * years) if failures else 0.0
    hi = chi2_ppf_even(1 - a / 2, 2 * (failures + 1)) / (2 * years)
    return failures / years, lo, hi


def afr_from_mtbf(mtbf_h):
    """Linear AFR 8760/MTBF and the exponential form 1 - exp(-8760/MTBF)."""
    return HOURS_PER_YEAR / mtbf_h, 1 - math.exp(-HOURS_PER_YEAR / mtbf_h)


def arrhenius(t_use_c, t_stress_c, ev):
    """Arrhenius acceleration factor (NIST 8.1.5.1), Boltzmann 1/11605 eV/K."""
    return math.exp(ev * 11605 * (1 / (t_use_c + 273.16) - 1 / (t_stress_c + 273.16)))


def sample_for(p, conf=0.95):
    """Smallest n with 1 - (1-p)^n >= conf."""
    return math.ceil(math.log(1 - conf) / math.log(1 - p))


def poisson_cdf(k, lam):
    log_term = -lam
    total = math.exp(log_term)
    for i in range(1, k + 1):
        log_term += math.log(lam) - math.log(i)
        total += math.exp(log_term)
    return min(total, 1.0)


def spares(n, afr_, lead_days, target=0.99):
    """Poisson base stock: lambda = N * AFR * L / 365, smallest S with P(D <= S) >= target."""
    lam = n * afr_ * lead_days / DAYS_PER_YEAR
    s = 0
    while poisson_cdf(s, lam) < target:
        s += 1
    return lam, s


def job_mtbf(nodes, rate_per_knode_day, hours=24.0):
    """Tightly coupled job MTBF (h) = 24 / (N * r_f / 1000) and survival exp(-t / MTBF)."""
    if nodes <= 0 or rate_per_knode_day <= 0 or hours < 0:
        raise ValueError("need positive nodes and rate, non-negative hours")
    mtbf_h = 24.0 / (nodes * rate_per_knode_day / 1000.0)
    return mtbf_h, math.exp(-hours / mtbf_h)


def segmented_spares(n_seg, k_segs, rate_per_knode_day, lead_days, target=0.99):
    """Spares across K isolated segments: [P(D_seg <= s)]^K >= target."""
    if n_seg <= 0 or k_segs < 1 or not 0 < target < 1:
        raise ValueError("need n_seg > 0, k_segs >= 1, target in (0, 1)")
    lam_seg = n_seg * rate_per_knode_day * lead_days / 1000.0
    per_seg = target ** (1.0 / k_segs)
    s = 0
    while poisson_cdf(s, lam_seg) < per_seg:
        s += 1
    total = s * k_segs
    return lam_seg, s, total, total / (n_seg * k_segs)


def trigger(growth, lead_years):
    """Start the next block at utilization 1/(1+g)^L so it lands as capacity fills."""
    return 1 / (1 + growth) ** lead_years


def wue_source(site_wue, pue, ewif):
    """WUE_source = EWIF * PUE + WUE_site (The Green Grid WP#35)."""
    return ewif * pue + site_wue


def run(cmd, a):
    f = [float(x) for x in a if x not in FLUIDS]
    if cmd == "nplus":
        return f"max load per module {module_load_limit(int(f[0]), int(f[1]) if len(f) > 1 else 1):.1%}"
    if cmd == "afterloss":
        return f"load after one loss {load_after_loss(f[0], int(f[1])):.1%}"
    if cmd in ("chain", "series"):
        p = product(f)
        if cmd == "chain":
            return f"overall efficiency {p:.2%}"
        h, m = downtime(p)
        return f"availability {p:.6f} ({h:.2f} h, {m:.1f} min per year)"
    if cmd == "parallel":
        p = parallel(f)
        return f"availability {p:.8f} ({downtime(p)[1]:.2f} min per year)"
    if cmd == "downtime":
        h, m = downtime(f[0])
        return f"{h:.2f} h = {m:.1f} min per year"
    if cmd == "betakoon":
        u = beta_koon(f[0], f[1], int(f[2]), int(f[3]))
        return f"group unavailability {u:.3e} ({downtime(1 - u)[1]:.2f} min per year)"
    if cmd == "relay":
        return f"{relay_budget(*f[:3], int(f[3]), f[4]):g} s from utility loss to full load"
    if cmd == "gensets":
        n, total = gensets(f[0], f[1], f[2], int(f[3]) if len(f) > 3 else 1)
        return f"N = {n}, install {total}"
    if cmd == "battlife":
        return f"life {battery_life(*f[:3]):.1f} years"
    if cmd == "kva3":
        kva, cont = three_phase(f[0], f[1], f[2] if len(f) > 2 else 0.8)
        return f"{kva:.1f} kVA at rating, {cont:.1f} kVA continuous"
    if cmd == "neutral":
        return f"neutral {neutral_current(*f[:3]):.1f} A"
    if cmd == "rms":
        mean, rms, mult = cyclic_rms(f[0], f[1], f[2] if len(f) > 2 else 0.5)
        return f"mean {mean:.1f}, RMS {rms:.1f}, I2R heating x{mult:.2f}"
    if cmd == "airflow":
        m3h, cfm = airflow(f[0], f[1], f[2] if len(f) > 2 else 0.0)
        return f"{m3h:,.0f} m3/h = {cfm:,.0f} CFM"
    if cmd == "bypass":
        q, amp, fan = bypass(f[0], f[1])
        return f"supply {q:,.0f} (x{amp:.2f}), fan power x{fan:.2f}"
    if cmd == "fan":
        q, p, w = fan_affinity(f[0])
        return f"flow x{q:.2f}, pressure x{p:.2f}, power x{w:.3f}"
    if cmd == "liquid":
        fluid = next((x for x in a if x in FLUIDS), "water40")
        return f"{liquid_flow(f[0], f[1], fluid):.1f} L/min ({fluid})"
    if cmd == "hammer":
        return f"surge {joukowsky(*f[:3]):.1f} bar"
    if cmd == "rise":
        return f"{rise_rate(f[0], f[1]):.2f} C/min"
    if cmd == "tes":
        return f"{tes_volume(*f[:4]):.1f} m3"
    if cmd == "returnperiod":
        return (
            f"P(at least one) = {exceedance(f[0], f[1], f[2] if len(f) > 2 else 1):.1%}"
        )
    if cmd == "rtt":
        return f"RTT {rtt_ms(f[0], f[1]):.2f} ms"
    if cmd == "maxdist":
        return f"max {max_distance(f[0], f[1]):.0f} km straight-line"
    if cmd == "commoncause":
        u = joint_two(f[0], f[1])
        return f"both down {u:.3e} (x{u / f[0] ** 2:.0f} vs independent)"
    if cmd == "afr":
        rate, lo, hi = afr(int(f[0]), f[1])
        return f"AFR {rate:.2%}, 95% CI [{lo:.2%}, {hi:.2%}]"
    if cmd == "mtbf":
        lin, exp_ = afr_from_mtbf(f[0])
        return f"AFR {lin:.3%} (exponential {exp_:.3%})"
    if cmd == "arrhenius":
        return f"acceleration factor {arrhenius(*f[:3]):.1f}"
    if cmd == "sample":
        return f"n = {sample_for(f[0], f[1] if len(f) > 1 else 0.95)}"
    if cmd == "spares":
        lam, s = spares(f[0], f[1], f[2], f[3] if len(f) > 3 else 0.99)
        return f"mean demand {lam:.2f}, spares {s}"
    if cmd == "jobmtbf":
        hrs = f[2] if len(f) > 2 else 24.0
        mtbf_h, surv = job_mtbf(f[0], f[1], hrs)
        return f"job MTBF {mtbf_h:.2f} h, {hrs:g}h survival {surv:.2%}"
    if cmd == "segspares":
        k = int(f[1])
        lam_s, s, tot, ratio = segmented_spares(
            f[0], k, f[2], f[3], f[4] if len(f) > 4 else 0.99
        )
        return f"lambda/seg {lam_s:.2f}, {s}/seg x {k} = {tot} spares ({ratio:.2%})"
    if cmd == "trigger":
        u = trigger(f[0], f[1])
        return f"start the next block at {u:.1%} of current capacity"
    if cmd == "wue":
        return f"WUE_source {wue_source(*f[:3]):.2f} L/kWh"
    raise ValueError(f"unknown command {cmd}")


def run_chapter_script(target="all"):
    """Run one or all chapter calc/NN.py scripts under <repo>/calc/."""
    calc_dir = ROOT / "calc"
    scripts = (
        sorted(calc_dir.glob("[0-9][0-9].py"))
        if target == "all"
        else [calc_dir / f"{int(target):02d}.py"]
    )
    if not scripts:
        raise ValueError("no chapter calc scripts found")
    for p in scripts:
        if not p.is_file():
            raise ValueError(f"not found: {p}")
        cmd = [sys.executable, str(p)]
        if "--selftest" in p.read_text(encoding="utf-8"):
            cmd.append("--selftest")
        subprocess.run(cmd, check=True)
    return f"ran {len(scripts)} chapter calc script(s) OK"


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv and argv[0] in ("-h", "--help") else 2
    if argv[0] == "run":
        target = argv[1] if len(argv) > 1 else "all"
        try:
            print(run_chapter_script(target))
        except (ValueError, subprocess.CalledProcessError) as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        return 0
    if len(argv) < 2:
        print(__doc__)
        return 2
    try:
        print(run(argv[0], argv[1:]))
    except (ValueError, IndexError, ZeroDivisionError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
