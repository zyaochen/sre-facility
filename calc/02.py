#!/usr/bin/env python3
"""FAC-02 reproducible arithmetic: UPS battery runtime, UPS-to-generator relay, fuel and ratings.

Every number printed here is used in book/02-ups-generator.md or its figures.
Standard library only. Values marked "illustrative" are assumed parameters, not measurements.

  python3 calc/02.py
"""

import math

# CSB HRL 12390W datasheet (RA240531), constant power discharge to 10.02 V (1.67 V per cell)
# at 25 C, watts per 12 V block. Minutes -> W.
# Constant-current table, same datasheet, 10.02 V end voltage (A per block): Peukert's own basis.
HRL12390W_CC = [
    (2, 532),
    (4, 456),
    (5, 416),
    (6, 386),
    (8, 334),
    (10, 298),
    (15, 230),
    (20, 186),
    (30, 138),
    (45, 99.6),
    (60, 78.9),
    (90, 56.8),
]
HRL12390W_CP = [
    (2, 5312),
    (4, 4557),
    (5, 4197),
    (6, 3919),
    (8, 3518),
    (10, 3141),
    (15, 2483),
    (20, 2039),
    (30, 1545),
    (45, 1130),
    (60, 906),
    (90, 663),
]

# Cat 3516 1600 ekW / 2000 kVA, 50 Hz standby, low fuel consumption (TSS-DM8366-03):
# fuel rate with fan at 25 / 50 / 75 / 100 % load, L/h.
CAT3516_FUEL = [(0.25, 132.1), (0.50, 226.0), (0.75, 317.5), (1.00, 420.9)]
CAT3516_EKW = 1600


def energy_by_rate():
    """Energy one block delivers when discharged at constant power to 1.67 VPC: E = P * t.

    Source: CSB HRL 12390W constant power table. Returns [(minutes, W, Wh)].
    """
    return [(t, p, p * t / 60) for t, p in HRL12390W_CP]


def fitted_exponent(t1, t2):
    """Peukert-style exponent k from two table points, t ~ P^-k: k = ln(t2/t1) / ln(P1/P2).

    Peukert (1897) wrote t = H (C / (I H))^k for constant current; here the same power-law
    form is fitted to the manufacturer's constant-power table, as an illustration only.
    """
    p = dict(HRL12390W_CP)
    return math.log(t2 / t1) / math.log(p[t1] / p[t2])


def runtime_min(watts_per_block):
    """Runtime (minutes) for a constant load per block, log-log interpolation in the table.

    Interpolates ln(t) linearly in ln(P) between the two bracketing datasheet points.
    Outside 2..90 min it returns None rather than extrapolating.
    """
    pts = HRL12390W_CP
    for (t_a, p_a), (t_b, p_b) in zip(pts, pts[1:]):
        if p_b <= watts_per_block <= p_a:
            f = (math.log(watts_per_block) - math.log(p_a)) / (
                math.log(p_b) - math.log(p_a)
            )
            return math.exp(math.log(t_a) + f * (math.log(t_b) - math.log(t_a)))
    return None


def strings_needed(load_kw, inv_eff, blocks, target_min, health):
    """Parallel strings so that a battery at `health` of new capacity still covers target_min.

    DC power = load / inverter efficiency. A block at health h is approximated as delivering
    h times the datasheet power for the same time (illustrative simplification). Per-block
    power needed = DC / (strings * blocks) <= h * P(target).
    """
    dc_w = load_kw * 1000 / inv_eff
    p = dict(HRL12390W_CP)[target_min]
    return dc_w, math.ceil(dc_w / (blocks * health * p))


def per_block_w(load_kw, inv_eff, strings, blocks, health=1.0):
    """Equivalent per-block power for a load: DC / (strings * blocks) / health."""
    return load_kw * 1000 / inv_eff / (strings * blocks) / health


def life_at_temp(life_25, delta_c, halving_c):
    """Service life after a temperature rise: life * 0.5 ** (delta / halving_step).

    Schneider WP 229: battery service life halves for every 8-10 C rise in average ambient.
    """
    return life_25 * 0.5 ** (delta_c / halving_c)


def relay_budget(detect_s, start_s, sync_s, steps, step_gap_s):
    """Automatic utility-to-generator sequence, seconds (illustrative values).

    detect: utility-loss confirmation delay (Rehlko: 1-3 s typical);
    start: engine start to rated speed/voltage and first breaker closing (NFPA 110 Type 10 is 10 s
    for the whole Level 1 sequence); sync: remaining units synchronise and close;
    steps x step_gap: loads added in steps; the 5 s gap is illustrative, sized against the
    3-6 s frequency/voltage recovery times of ISO 8528-5 classes G2/G3 quoted by Cummins.
    """
    return detect_s + start_s + sync_s + steps * step_gap_s


def fuel_rate(load_frac):
    """Cat 3516 1600 ekW standby fuel rate at a load fraction, linear between table points (L/h)."""
    pts = CAT3516_FUEL
    for (x_a, y_a), (x_b, y_b) in zip(pts, pts[1:]):
        if x_a <= load_frac <= x_b:
            return y_a + (load_frac - x_a) / (x_b - x_a) * (y_b - y_a)
    raise ValueError(load_frac)


def site_fuel(site_kw, units):
    """Total site fuel rate when `units` identical Cat 3516 sets share site_kw evenly (L/h)."""
    frac = site_kw / units / CAT3516_EKW
    return frac, fuel_rate(frac), units * fuel_rate(frac)


def units_for(site_kw, unit_kw, unlimited_frac, redundant=1):
    """Units needed for N + redundant when each unit may run unlimited at unit_kw * frac.

    Uptime Tier Standard: continuous ratings run unlimited at nameplate; prime ratings must be
    derated to 70 % (ISO 8528-1) unless the manufacturer certifies another unlimited value.
    """
    n = math.ceil(site_kw / (unit_kw * unlimited_frac))
    return n, n + redundant


def minutes_between(h1, m1, h2, m2):
    """Clock difference in minutes (same day)."""
    return (h2 * 60 + m2) - (h1 * 60 + m1)


def main():
    print(
        "== 1. Energy per 12 V block by discharge time (CSB HRL 12390W, 1.67 VPC, 25 C)"
    )
    rows = energy_by_rate()
    e90 = rows[-1][2]
    for t, p, e in rows:
        print(
            f"  {t:>3} min @ {p:>5} W -> {e:7.1f} Wh  ({e / e90 * 100:5.1f}% of 90-min energy)"
        )
    print(f"  fitted exponent 5..60 min: k = {fitted_exponent(5, 60):.2f}")
    print(f"  fitted exponent 30..90 min: k = {fitted_exponent(30, 90):.2f}")
    cc = dict(HRL12390W_CC)
    for t1, t2 in ((5, 60), (30, 90)):
        k = math.log(t2 / t1) / math.log(cc[t1] / cc[t2])
        print(f"  constant-current fit {t1}..{t2} min: k = {k:.3f}")
    for t in (30, 15):
        p = dict(HRL12390W_CP)[t]
        print(
            f"  one of two strings lost: {t} min point at 2x power -> {runtime_min(2 * p):.1f} min"
        )

    print(
        "\n== 2. String sizing (illustrative: 1,000 kW UPS output, inverter 96%, 40 blocks/string)"
    )
    load, eff, blocks = 1000, 0.96, 40
    dc_w, n_new = strings_needed(load, eff, blocks, 10, 1.0)
    _, n_eol = strings_needed(load, eff, blocks, 10, 0.8)
    print(f"  DC power from battery = {dc_w / 1000:.1f} kW")
    print(f"  strings for 10 min, new battery: {n_new}")
    print(f"  strings for 10 min at 80% health: {n_eol}")
    s = n_eol
    cases = [
        ("new, full load", per_block_w(load, eff, s, blocks)),
        ("80% health, full load", per_block_w(load, eff, s, blocks, 0.8)),
        ("new, one string open", per_block_w(load, eff, s - 1, blocks)),
        ("80% health, one string open", per_block_w(load, eff, s - 1, blocks, 0.8)),
        ("new, half load", per_block_w(load / 2, eff, s, blocks)),
    ]
    for name, w in cases:
        print(f"  {s} strings, {name}: {w:.0f} W/block -> {runtime_min(w):.1f} min")
    full, half = runtime_min(cases[0][1]), runtime_min(cases[4][1])
    print(f"  half load / full load runtime = {round(half, 1) / round(full, 1):.1f}x")

    print("\n== 2b. WP 229 1 MW / 6 min example: Li-ion vs VRLA")
    print(
        f"  service life ratio 12 / 4 = {12 / 4:.0f}x, footprint 2.2 / 5.4 = {2.2 / 5.4 * 100:.0f}%,"
        f" weight 2,767 / 11,340 = {2767 / 11340 * 100:.0f}%"
    )

    print("\n== 3. Temperature and battery life (Schneider WP 229 rule of thumb)")
    for life in (4, 12):
        lo, hi = life_at_temp(life, 10, 8), life_at_temp(life, 10, 10)
        print(f"  service life {life} yr at 25 C -> at 35 C: {lo:.1f}-{hi:.1f} yr")

    print("\n== 4. Relay budget (illustrative automatic sequence)")
    auto = relay_budget(detect_s=3, start_s=10, sync_s=5, steps=4, step_gap_s=5)
    print(f"  detect 3 s + start 10 s + sync 5 s + 4 steps x 5 s = {auto} s")
    for design_min in (5, 10):
        print(
            f"  share of a {design_min}-min UPS: {auto / (design_min * 60) * 100:.1f}%"
        )
    print("  minutes from source loss to load loss in public reports:")
    print(f"    AWS 2012 (19:57 -> 20:04): {minutes_between(19, 57, 20, 4)} min")
    print(
        f"    AWS 2012 gap between the two utility losses (19:24 -> 19:57): "
        f"{minutes_between(19, 24, 19, 57)} min"
    )
    print(
        f"    Cloudflare 2023 (~11:40 -> 11:44): {minutes_between(11, 40, 11, 44)} min"
        " (batteries said to last ~10 min; speculation section of the postmortem)"
    )
    print(
        f"    Azure West US 2026 (07:54 -> 07:58): {minutes_between(7, 54, 7, 58)} min"
    )
    print(
        f"    Google europe-west2 2026 (06:53 -> 07:00): {minutes_between(6, 53, 7, 0)} min"
    )
    print(
        f"    Azure South Central US 2024 restoration start (18:40 -> 20:13): "
        f"{minutes_between(18, 40, 20, 13)} min"
    )
    print(
        f"    Azure South Central US 2024 restore (18:40 -> 20:56): "
        f"{minutes_between(18, 40, 20, 56)} min"
    )
    print(
        f"    Google europe-west2 2026 power back (06:53 -> 08:20): "
        f"{minutes_between(6, 53, 8, 20)} min"
    )
    print(
        f"    Azure West US 2026 on generators 100% (07:54 -> 11:29): "
        f"{minutes_between(7, 54, 11, 29)} min"
    )

    print("\n== 5. Fuel (Cat 3516 1600 ekW standby, illustrative 10 MW site)")
    for frac, lph in CAT3516_FUEL:
        print(
            f"  {frac * 100:.0f}% load: {lph} L/h = {lph / (CAT3516_EKW * frac):.3f} L/kWh"
        )
    site = 10000
    for units in (8, 7):
        frac, per, total = site_fuel(site, units)
        print(
            f"  {units} units: {frac * 100:.1f}% each, {per:.1f} L/h each, site {total:.0f} L/h"
        )
    _, _, total8 = site_fuel(site, 8)
    for hours in (12, 24, 48):
        print(f"  {hours} h at 8 units: {total8 * hours:,.0f} L")

    print(
        "\n== 6. Generator rating vs unit count (illustrative 10 MW, 1,600 kW units, N+1)"
    )
    for name, frac in (("continuous (100%)", 1.0), ("prime derated to 70%", 0.7)):
        n, total = units_for(site, 1600, frac)
        print(
            f"  {name}: {1600 * frac:,.0f} kW counted per unit, N = {n}, N+1 = {total}"
        )


if __name__ == "__main__":
    main()
