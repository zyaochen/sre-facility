#!/usr/bin/env python3
"""FAC-03 reproducible arithmetic: rack PDU capacity, phase balance, breakers, oversubscription.

Every number printed here is used in book/03-rack-power-budget.md or its figures.
Standard library only. Values marked "illustrative" are assumed parameters, not measurements.
Real power is taken equal to apparent power (PF = 1) unless a power factor is printed.

  python3 calc/03.py
"""

import cmath
import math
from datetime import datetime

SQRT3 = math.sqrt(3)


def single_phase_kva(volts, amps):
    """Apparent power of a single-phase circuit: V x I (kVA).

    Source: Legrand/Server Technology, The iPDU Handbook, 3rd ed., 2.3.2.
    """
    return volts * amps / 1000


def three_phase_kva(v_line_to_line, amps):
    """Apparent power of a balanced three-phase circuit: sqrt(3) x V_LL x I (kVA).

    Real power is this times the power factor: P = sqrt(3) x V_LL x I x PF.
    Source: The iPDU Handbook, 2.3.2.
    """
    return SQRT3 * v_line_to_line * amps / 1000


def continuous_amps(rated_amps, factor=0.8):
    """Continuous current on a standard breaker under NEC 210.20(A).

    The device rating must be >= 125 % of the continuous load, so load <= rating / 1.25.
    """
    return rated_amps * factor


def phase_limited_kva(v_line_to_neutral, amps, heaviest_share):
    """Total wye load (kVA) a PDU can carry when the heaviest phase holds heaviest_share of it.

    Each phase can carry V_LN x I; the total is capped when the heaviest phase reaches that.
    """
    return v_line_to_neutral * amps / heaviest_share / 1000


def wye_neutral_current(ia, ib, ic):
    """Neutral current of a 4-wire wye with unity-PF linear loads: |Ia + Ib<-120 + Ic<120|.

    Equivalent closed form: sqrt(Ia^2 + Ib^2 + Ic^2 - IaIb - IbIc - IcIa).
    Harmonics (non-PFC loads) are not included; see Schneider WP 26 for the 1.7x bound.
    """
    a = cmath.rect(1, math.radians(-120))
    return abs(ia + ib * a + ic * a * a)


def delta_line_currents(i12, i23, i31):
    """Line currents of a 3-wire delta feeding line-to-line, unity-PF branch loads.

    Branch currents are in phase with V12 (30 deg), V23 (-90 deg), V31 (150 deg) for V1 at 0 deg.
    Kirchhoff at each line: I1 = I12 - I31, I2 = I23 - I12, I3 = I31 - I23.
    Check against Raritan (2011): 10 A on L1-L2 plus 10 A on L2-L3 gives 10 / 17.3 / 10 A.
    """
    b12 = cmath.rect(i12, math.radians(30))
    b23 = cmath.rect(i23, math.radians(-90))
    b31 = cmath.rect(i31, math.radians(150))
    return abs(b12 - b31), abs(b23 - b12), abs(b31 - b23)


def delta_headroom_w(branches_w, branch, v=208, limit=24.0):
    """Largest extra load (W) on one delta branch before any line current reaches limit.

    Bisection on the added watts; branches_w is (W12, W23, W31). Used to recompute the
    Cloudflare 2020 example (242 W on L1/L2, 298 W on L2/L3).
    """
    lo, hi = 0.0, 5000.0
    for _ in range(60):
        mid = (lo + hi) / 2
        w = list(branches_w)
        w[branch] += mid
        lines = delta_line_currents(*(x / v for x in w))
        if max(lines) > limit:
            hi = mid
        else:
            lo = mid
    return lo


def abb_s200_bc_max_amps(rated, ambient_c):
    """Max operating current of an ABB S 200 B/C MCB at an ambient temperature (catalog table).

    Values copied from ABB, Electrical installation solutions for buildings, technical details,
    2019, page 1/169 (S 200 / S 200 M / S 200 P / S 200 S, characteristics B, C).
    """
    table = {
        16: {30: 16.0, 40: 15.5, 50: 15.0, 60: 14.6},
        32: {30: 32.0, 40: 31.0, 50: 30.1, 60: 29.1},
    }
    return table[rated][ambient_c]


def shifted_threshold(multiple, ambient_c, ref_c=30, drop_per_10k=0.06):
    """Rough shift of an MCB's thermal thresholds (multiples of In) with ambient temperature.

    ABB catalog (2019, page 1/4): B and C thermal releases are calibrated at 30 C, and "the
    current values fall by ca. 6 % for each 10 K temperature rise". Linear; an estimate only.
    """
    return multiple * (1 - drop_per_10k * (ambient_c - ref_c) / 10)


def headroom_from_peak(peak_fraction):
    """Extra machines that fit if provisioning uses the observed group peak: 1 / peak - 1.

    Peak fractions are cluster-level observed peaks (Table 3) of Fan, Weber, Barroso (ISCA 2007).
    """
    return 1 / peak_fraction - 1


def normal_tail(z):
    """P(Z > z) for a standard normal variable."""
    return 0.5 * math.erfc(z / math.sqrt(2))


def exceed_probability(n, mean_w, sd_w, rho, budget_w):
    """P(sum of n server powers > budget), normal approximation with pairwise correlation rho.

    Var(sum) = sd^2 * (n + n (n - 1) rho). Illustrative model, not a measured distribution.
    """
    sd_sum = sd_w * math.sqrt(n + n * (n - 1) * rho)
    z = (budget_w - n * mean_w) / sd_sum
    return normal_tail(z), sd_sum


def span(t0, t1):
    """Minutes between two 'YYYY-MM-DD HH:MM' timestamps in the same zone."""
    fmt = "%Y-%m-%d %H:%M"
    return (
        datetime.strptime(t1, fmt) - datetime.strptime(t0, fmt)
    ).total_seconds() / 60


def hm(minutes):
    return f"{int(minutes // 60)} h {int(minutes % 60)} min"


def section_capacity():
    print("== 1. Branch circuit capacity (iPDU Handbook Figure 5 rows, recomputed)")
    rows = [
        ("120 V 1ph 20 A (16 A)", single_phase_kva(120, 16)),
        ("208 V 1ph 30 A (24 A)", single_phase_kva(208, 24)),
        ("208 V 3ph 30 A (24 A)", three_phase_kva(208, 24)),
        ("415 V 3ph 30 A (24 A)", three_phase_kva(415, 24)),
        ("415 V 3ph 60 A (48 A)", three_phase_kva(415, 48)),
        ("230 V 1ph 32 A", single_phase_kva(230, 32)),
        ("400 V 3ph 16 A", three_phase_kva(400, 16)),
        ("400 V 3ph 32 A", three_phase_kva(400, 32)),
        ("400 V 3ph 63 A", three_phase_kva(400, 63)),
    ]
    for name, kva in rows:
        print(f"  {name}: {kva:.2f} kVA")
    print(f"  415/240 V via 3 x 240 V x 24 A: {3 * 240 * 24 / 1000:.2f} kVA")
    print(
        f"  415 V 3ph 24 A vs 208 V 1ph 24 A: {three_phase_kva(415, 24) / single_phase_kva(208, 24):.1f}x"
    )
    print(
        f"  kW at PF 0.95 for 415 V 3ph 24 A: {three_phase_kva(415, 24) * 0.95:.2f} kW"
    )
    print(
        f"  V_LN: 415/sqrt3 = {415 / SQRT3:.1f} V, 400/sqrt3 = {400 / SQRT3:.1f} V, 208/sqrt3 = {208 / SQRT3:.1f} V"
    )


def section_running_example():
    print("== 2. Running example: A/B rack, 415 V 3ph 30 A wye PDU per side")
    name_side = three_phase_kva(415, 30)
    cont_side = three_phase_kva(415, continuous_amps(30))
    print(
        f"  one side nameplate = {name_side:.2f} kVA; A + B nameplate = {2 * name_side:.1f} kVA"
    )
    print(f"  one side continuous (80 %) = {cont_side:.2f} kVA")
    print(
        f"  rack budget under 2N = {cont_side:.2f} kVA, i.e. {cont_side / 2:.2f} kVA per side normally"
    )
    print(
        f"  per-side normal load as share of side nameplate = {cont_side / 2 / name_side:.0%}"
    )
    print(
        f"  rack budget as share of A+B nameplate = {cont_side / (2 * name_side):.0%}"
    )
    per_phase = 415 / SQRT3 * 24 / 1000
    imb = phase_limited_kva(415 / SQRT3, continuous_amps(30), 0.40)
    print(
        f"  per-phase continuous = {per_phase:.2f} kVA; heaviest phase 40/30/30 -> {imb:.1f} kVA"
    )
    print(f"  40/30/30 budget as share of balanced = {imb / cont_side:.0%}")
    print("  IEC counterpart: 400/230 V 3ph 32 A, rated at nominal current")
    print(
        f"    side = {three_phase_kva(400, 32):.2f} kVA, 40/30/30 -> {phase_limited_kva(400 / SQRT3, 32, 0.40):.1f} kVA"
    )


def section_delta():
    print("== 3. Delta 208 V, 30 A input (24 A continuous): line currents")
    print(
        "  Raritan 2011 check: 10 A on L1-L2 + 10 A on L2-L3 -> "
        + " / ".join(f"{x:.1f}" for x in delta_line_currents(10, 10, 0))
        + " A"
    )
    ib = continuous_amps(30) / SQRT3
    print(f"  balanced branch current that brings lines to 24 A = {ib:.2f} A")
    l1, l2, l3 = delta_line_currents(ib, ib, ib)
    print(
        f"  three branches at {ib:.2f} A -> lines {l1:.1f} / {l2:.1f} / {l3:.1f} A, load {3 * 208 * ib / 1000:.2f} kVA"
    )
    l1, l2, l3 = delta_line_currents(ib, ib, 0)
    print(
        f"  branches 1-2 and 2-3 only -> lines {l1:.1f} / {l2:.1f} / {l3:.1f} A, load {2 * 208 * ib / 1000:.2f} kVA"
    )
    print(f"  share of balanced capacity = {2 / 3:.0%}")
    print("  Cloudflare 2020: 4 x 1800 W chassis, 2 on L1/L2, 1 on L2/L3, 1 on L3/L1")
    w = (3600.0, 1800.0, 1800.0)
    lines = delta_line_currents(*(x / 208 for x in w))
    print(
        "    lines "
        + " / ".join(f"{x:.1f}" for x in lines)
        + f" A, total {sum(w) / 1000:.1f} kW"
    )
    print(f"    margin to 24 A on L1/L2: {24 - round(lines[0], 1):.1f} A")
    print(
        f"    headroom on L1/L2 = {math.floor(delta_headroom_w(w, 0))} W, on L2/L3 = {math.floor(delta_headroom_w(w, 1))} W"
    )
    w2 = (3600.0, 1800.0 + 298, 1800.0 + 298)
    lines2 = delta_line_currents(*(x / 208 for x in w2))
    print(
        "    +298 W on L2/L3 and L3/L1 -> lines "
        + " / ".join(f"{x:.1f}" for x in lines2)
        + f" A, total {sum(w2) / 1000:.1f} kW of {three_phase_kva(208, 24):.1f}"
    )
    print(f"    branch fuse 20 A at 208 V = {208 * 20 / 1000:.2f} kW")


def section_neutral():
    print("== 4. Wye neutral current (unity PF, linear loads)")
    cases = [
        ("balanced 24/24/24", (24, 24, 24)),
        ("24/16/8", (24, 16, 8)),
        ("one phase off 0/24/24", (0, 24, 24)),
        ("one phase only 24/0/0", (24, 0, 0)),
    ]
    for name, c in cases:
        print(f"  {name}: I_N = {wye_neutral_current(*c):.1f} A")
    print(f"  WP 26 theoretical harmonic bound 1.7 x 24 A = {1.7 * 24:.1f} A")


def section_breakers():
    print(
        "== 5. Breakers: NEC 80 %, IEC 60898-1 thresholds (ABB catalog), ambient and grouping"
    )
    for rated in (15, 20, 30, 60):
        print(f"  NEC: {rated} A breaker -> {continuous_amps(rated):.0f} A continuous")
    print(
        f"  IEC 60898-1, In = 32 A: non-trip 1.13 In = {1.13 * 32:.1f} A (> 1 h), trip 1.45 In = {1.45 * 32:.1f} A (< 1 h)"
    )
    for curve, lo, hi in (("B", 3, 5), ("C", 5, 10), ("D", 10, 20)):
        print(f"  {curve}16: magnetic band {lo * 16}-{hi * 16} A")
    for amb in (30, 40, 50):
        a = abb_s200_bc_max_amps(32, amb)
        print(f"  ABB S200 B/C 32 A at {amb} C: {a:.1f} A ({a / 32:.0%})")
    for amb in (40, 50):
        print(
            f"  estimate at {amb} C: non-trip ~{shifted_threshold(1.13, amb):.3f} In = {shifted_threshold(1.13, amb) * 32:.1f} A for In 32 A"
        )
    print(f"  ABB S200 B/C 16 A at 50 C: {abb_s200_bc_max_amps(16, 50):.1f} A")
    print(
        f"  ABB example S 202 C 16 at 40 C with 8 adjacent devices: 15.1 x 0.77 = {15.1 * 0.77:.2f} A ({15.1 * 0.77 / 16:.0%})"
    )
    print("  Dynamo trip-time points (read from the paper's text):")
    print(
        f"    rack / RPP 10 % overdraw ~17 min = {17 * 60} s; RPP 40 % ~60 s; MSB 15 % ~60 s; MSB ~5 % in 2 min = 120 s"
    )


def section_inrush():
    print(
        "== 6. Inrush (HP 2004: 50 A per PSU for <= 2 ms; additive) and outlet sequencing"
    )
    print(f"  20 PSUs energised together, worst-case arithmetic sum = {20 * 50} A")
    print(f"  Vertiv GU2 default 0.25 s step: 24 outlets take {24 * 0.25:.0f} s")


def section_nameplate():
    print("== 7. Nameplate vs measured")
    nameplate = 213 / 0.85
    print(
        f"  Google 2007: 213 W DC / 0.85 = {nameplate:.0f} W nameplate; 145 W measured = {145 / nameplate:.1%}"
    )
    print(
        f"  HP 2004 DL360: 192 / 292 = {192 / 292:.1%}; 42 x (292 - 192) = {42 * (292 - 192)} W; 42 x 192 = {42 * 192} W"
    )
    print(
        "  extra machines if provisioned at observed cluster peak (1/peak - 1), Table 3 peaks:"
    )
    for name, p in (
        ("Websearch", 0.935),
        ("Webmail", 0.865),
        ("Mapreduce", 0.901),
        ("Mix", 0.854),
        ("Real DC", 0.719),
    ):
        print(f"    {name} peak {p:.1%}: {headroom_from_peak(p):.1%}")
    fit = math.floor(2500 / 520)
    print(
        f"  fragmentation: 2.5 kW / 520 W -> {fit} servers, {fit * 520} W used, stranded {1 - fit * 520 / 2500:.1%}"
    )


def section_ab():
    print("== 8. A/B rack after one feed is lost")
    print(
        f"  HP example: two 16 A PDUs at 12 A each -> survivor {12 * 2} A = {24 / 16:.0%} of rating, "
        f"{24 / continuous_amps(16):.1%} of 80 % allowance"
    )
    print(
        f"  2N with 80 % rule: per-side normal load <= {0.8 / 2:.0%} of breaker rating"
    )


def section_oversubscription():
    print("== 9. Oversubscription")
    print(f"  Dynamo MSB: 4 x 1.25 MW children / 2.5 MW = {4 * 1.25 / 2.5:.1f}x")
    print(
        f"  Flex 4N/3: allocatable {3 / 4:.0%}, extra servers {4 / 3 - 1:.0%}, failover load {4 / 3:.0%}"
    )
    n, mu, sd, budget = 400, 300, 60, 140_000
    print(
        f"  Correlation model (illustrative): {n} servers, mean {mu} W, sd {sd} W, budget {budget / 1000:.0f} kW"
    )
    print(
        f"    mean sum = {n * mu / 1000:.0f} kW; nameplate 500 W x {n} = {500 * n / 1000:.0f} kW; "
        f"budget/nameplate = {budget / (500 * n):.0%}; margin over mean = {(budget - n * mu) / 1000:.0f} kW"
    )
    for rho in (0.0, 0.05, 0.1, 0.2, 0.3):
        p, s = exceed_probability(n, mu, sd, rho, budget)
        print(f"    rho={rho:.2f}: sd_sum = {s / 1000:.2f} kW, P(exceed) = {p:.2%}")


def section_illustrative_rack():
    print(
        "== 10. Illustrative rack (section 5.4): 400/230 V 3ph 32 A per side, B side under maintenance"
    )
    vln = 400 / SQRT3
    loads = (7.5, 5.0, 4.0)
    side = three_phase_kva(400, 32)
    amps = [kw * 1000 / vln for kw in loads]
    print(
        f"  rack total {sum(loads):.1f} kW = {sum(loads) / side:.1%} of one side {side:.2f} kVA"
    )
    print(
        f"  normal per side, L1 = {amps[0] / 2:.1f} A ({amps[0] / 2 / 32:.0%} of 32 A)"
    )
    print(
        "  phase currents on A alone: "
        + ", ".join(f"{a:.1f} A ({a / 32:.1%})" for a in amps)
    )
    print(f"  neutral on A alone: {wye_neutral_current(*amps):.1f} A")
    print(
        f"  L1 vs ABB S200 32 A at 50 C ({abb_s200_bc_max_amps(32, 50):.1f} A): {amps[0] / abb_s200_bc_max_amps(32, 50):.0%}"
    )
    print(
        f"  L1 as multiple of In: {amps[0] / 32:.2f}; 1.13 In = {1.13 * 32:.1f} A at 30 C, ~{shifted_threshold(1.13, 50) * 32:.1f} A at 50 C (estimate)"
    )
    rebalanced = sum(loads) / 3 * 1000 / vln
    print(
        f"  same 16.5 kW balanced on A alone: {rebalanced:.1f} A per phase ({rebalanced / 32:.0%})"
    )


def section_timelines():
    print("== 11. Incident timelines (from the public reports)")
    print(
        f"  Monnit 2026-10-05 15:05 -> 16:13 MT: {span('2026-10-05 15:05', '2026-10-05 16:13'):.0f} min"
    )
    print(
        f"  Monnit 15:05 -> 15:57 failover start: {span('2026-10-05 15:05', '2026-10-05 15:57'):.0f} min"
    )
    print(
        f"  Monnit 15:05 -> 16:50 power restored at main DC: {span('2026-10-05 15:05', '2026-10-05 16:50'):.0f} min"
    )
    print(
        f"  Monnit 15:05 -> 17:05 primary servers back: {hm(span('2026-10-05 15:05', '2026-10-05 17:05'))}"
    )
    a_lost, b_lost = "2018-10-12 14:16", "2018-10-14 14:15"
    print(f"  eqsin feed A lost -> feed B lost: {hm(span(a_lost, b_lost))}")
    print(
        f"  eqsin repool 10-13 03:07 -> feed B lost: {hm(span('2018-10-13 03:07', b_lost))}"
    )
    print(f"  eqsin dark 14:15 -> 16:25: {hm(span(b_lost, '2018-10-14 16:25'))}")
    print(
        f"  eqsin 14:15 -> 14:26 DNS TTL expiry: {span(b_lost, '2018-10-14 14:26'):.0f} min"
    )
    print(
        f"  eqsin 14:38 call -> 16:02 work order: {span('2018-10-14 14:38', '2018-10-14 16:02'):.0f} min"
    )
    print(
        f"  eqsin 16:02 work order -> 16:25 breaker reset: {span('2018-10-14 16:02', '2018-10-14 16:25'):.0f} min"
    )


def main():
    section_capacity()
    section_running_example()
    section_delta()
    section_neutral()
    section_breakers()
    section_inrush()
    section_nameplate()
    section_ab()
    section_oversubscription()
    section_illustrative_rack()
    section_timelines()


if __name__ == "__main__":
    main()
