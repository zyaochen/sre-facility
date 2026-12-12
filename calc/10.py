#!/usr/bin/env python3
"""FAC-10 reproducible arithmetic: hazard return periods, flood levels, lightning frequency,
seismic design force on equipment, fuel and incident durations.

Every computed number printed here is used in book/10-natural-hazards-siting.md or its figures.
Standard library only. Parameters marked "illustrative" are assumptions, not site data.

  python3 calc/10.py
"""

import math
from datetime import datetime

FT_TO_M = 0.3048
GAL_TO_L = 3.785411784
G = 9.80665


def exceedance(return_period, years):
    """P(at least one exceedance in N years) = 1 - (1 - 1/T)^N.

    Independent years with annual exceedance probability 1/T.
    Source: USGS SIR 2024-5031, equation 4 (100-year flood has 26% chance in 30 years).
    """
    return 1.0 - (1.0 - 1.0 / return_period) ** years


def return_period_for(target_p, years):
    """Smallest T with exceedance(T, N) <= target_p: T = 1 / (1 - (1 - p)^(1/N))."""
    return 1.0 / (1.0 - (1.0 - target_p) ** (1.0 / years))


def fleet_exceedance(return_period, years, sites):
    """P(at least one of M independent sites exceeds in N years) = 1 - (1 - 1/T)^(M*N).

    Illustrative: assumes the sites' hazards are independent (different river basins).
    """
    return 1.0 - (1.0 - 1.0 / return_period) ** (years * sites)


def collection_area(length, width, height):
    """IEC 62305-2 Annex A equivalent collection area of an isolated rectangular structure:
    A_D = L*W + 2*(3H)*(L+W) + pi*(3H)^2  [m^2]. Source: DEHN Lightning Protection Guide 3.2.3.
    """
    r = 3.0 * height
    return length * width + 2.0 * r * (length + width) + math.pi * r * r


def strikes_direct(ng, ad, cd=1.0):
    """N_D = N_G * A_D * C_D * 1e-6 per year. Source: DEHN guide 3.2.3."""
    return ng * ad * cd * 1e-6


def strikes_line(ng, line_m, ci, ce, ct, near=False):
    """Surges >= 1 kV on an incoming line per year.

    Direct to line: N_L = N_G * A_L * C_I * C_E * C_T * 1e-6, A_L = 40 * L_L.
    Near the line:  N_I = N_G * A_I * C_I * C_E * C_T * 1e-6, A_I = 4000 * L_L.
    L_L = 1000 m is the guide's worst-case default. Source: DEHN guide 3.2.3, Fig 3.2.3.3.
    """
    area = (4000.0 if near else 40.0) * line_m
    return ng * area * ci * ce * ct * 1e-6


def rolling_sphere(i_ka):
    """Final striking distance r = 10 * I^0.65 [m], I in kA. Source: DEHN guide 5.1.1."""
    return 10.0 * i_ka**0.65


def poisson_at_least_one(rate, years):
    """P(>=1 event) = 1 - exp(-lambda * N) for a Poisson process."""
    return 1.0 - math.exp(-rate * years)


def seismic_fp(sds, ip, wp_kg, z_over_h, car_rpo=1.0):
    """ASCE 7-22 Eq. 13.3-1 via the UFC 3-301-01 design guide:
    F_p = 0.4 S_DS I_p W_p (H_f / R_mu) (C_AR / R_po), clamped to [0.3, 1.6] * S_DS I_p W_p.
    At or below grade: H_f = 1.0, R_mu = 1.0. Above grade: H_f = 1 + 2.5 z/h, R_mu = 1.3
    (structure's system unknown). C_AR/R_po = 1.0 is an illustrative assumption.
    Returns (W_p kN, F_p kN, F_p / W_p).
    """
    wp = wp_kg * G / 1000.0
    if z_over_h <= 0.0:
        hf, rmu = 1.0, 1.0
    else:
        hf, rmu = 1.0 + 2.5 * z_over_h, 1.3
    raw = 0.4 * sds * ip * wp * (hf / rmu) * car_rpo
    fp = max(0.3 * sds * ip * wp, min(1.6 * sds * ip * wp, raw))
    return wp, fp, fp / wp


def hours(t0, t1):
    """Elapsed hours between 'YYYY-MM-DD HH:MM' stamps in one time zone."""
    fmt = "%Y-%m-%d %H:%M"
    return (
        datetime.strptime(t1, fmt) - datetime.strptime(t0, fmt)
    ).total_seconds() / 3600.0


def hm(h):
    """Format hours as 'X h Y min'."""
    total = round(h * 60)
    return f"{total // 60} h {total % 60} min"


def main():
    print("== 1. Return period vs cumulative probability  P = 1 - (1 - 1/T)^N")
    horizons = [10, 15, 20, 25, 30, 50]
    for t in (50, 100, 500):
        row = ", ".join(f"{n}y={exceedance(t, n) * 100:.1f}%" for n in horizons)
        print(f"  T={t}: {row}")
    print(f"  T for <=5% in 30 y: {return_period_for(0.05, 30):.0f} years")
    print(f"  T for <=1% in 30 y: {return_period_for(0.01, 30):.0f} years")
    print(
        f"  Fleet, 10 sites each at 500-yr line, 20 y: {fleet_exceedance(500, 20, 10) * 100:.1f}%"
    )
    print(f"  Illustrative park at 100-yr line, 12 y: {exceedance(100, 12) * 100:.1f}%")
    print(
        f"  Fleet, 10 sites each at 100-yr line, 20 y: {fleet_exceedance(100, 20, 10) * 100:.1f}%"
    )

    print("\n== 2. Flood levels (NHC Sandy TCR; FM DS 5-32 freeboard)")
    print(
        f"  Sandy tropical-storm-force wind field ~870 n mi across = {870 * 1.15078:,.0f} statute miles"
    )
    tide, jump = 14.06, 4.36
    print(f"  Battery storm tide 14.06 ft = {tide * FT_TO_M:.2f} m MLLW")
    print(f"  previous record {tide - jump:.2f} ft = {(tide - jump) * FT_TO_M:.2f} m")
    print(f"  record exceeded by 4.36 ft = {jump * FT_TO_M:.2f} m")
    print(f"  FM freeboard 1-2 ft = {1 * FT_TO_M:.1f}-{2 * FT_TO_M:.1f} m")
    print(f"  jump / max freeboard (2 ft) = {jump / 2:.1f}x")

    print("\n== 3. Fuel arithmetic (media reports, Sakura notice)")
    print(
        f"  Peer 1: 40 gal/h = {40 * GAL_TO_L:.1f} L/h; 48 h = {40 * 48:,} gal = {40 * 48 * GAL_TO_L:,.0f} L"
    )
    print(
        f"  Internap header tank 1,200 gal / 12 h = {1200 / 12:.0f} gal/h = {1200 / 12 * GAL_TO_L:.1f} L/h"
    )
    print(f"  Internap 20,000 gal / 10 days = {20000 / 240:.1f} gal/h")
    run = hours("2018-09-06 03:08", "2018-09-08 14:05")
    print(
        f"  Sakura Ishikari quake -> generators stopped 09-06 03:08 -> 09-08 14:05 = {run:.2f} h ({hm(run)}); "
        "not full-load runtime: ~50% utility supply back from 09-07 00:26"
    )
    print(f"  vs 48 h on-site fuel: over by {run - 48:.2f} h ({hm(run - 48)})")

    print("\n== 4. Lightning: LPL rolling sphere, collection area, strike frequency")
    for lpl, imin in (("I", 3), ("II", 5), ("III", 10), ("IV", 16)):
        print(
            f"  LPL {lpl}: I_min={imin} kA -> r = 10*I^0.65 = {rolling_sphere(imin):.1f} m"
        )
    length, width, height = 120.0, 60.0, 15.0
    ad = collection_area(length, width, height)
    print(
        f"  Building {length:.0f} x {width:.0f} x {height:.0f} m: footprint {length * width:,.0f} m2, "
        f"A_D = {ad:,.0f} m2 ({ad / (length * width):.1f}x footprint)"
    )
    ng = 3.0
    nd = strikes_direct(ng, ad)
    nd_half = strikes_direct(ng, ad, 0.5)
    print(
        f"  N_G={ng}: N_D (C_D=1) = {nd:.4f}/yr = once per {1 / nd:.1f} yr; C_D=0.5 -> {nd_half:.4f}/yr"
    )
    print(
        f"  P(>=1 direct strike in 20 y, C_D=1) = {poisson_at_least_one(nd, 20) * 100:.1f}%"
    )
    nl_mv = strikes_line(ng, 1000, 1.0, 1.0, 0.2)
    ni_mv = strikes_line(ng, 1000, 1.0, 1.0, 0.2, near=True)
    ni_mv_bur = strikes_line(ng, 1000, 0.5, 1.0, 0.2, near=True)
    ni_lv = strikes_line(ng, 1000, 1.0, 1.0, 1.0, near=True)
    print(
        f"  MV overhead line 1000 m rural (C_T=0.2): N_L = {nl_mv:.3f}/yr, N_I = {ni_mv:.1f}/yr"
    )
    print(
        f"  MV buried (C_I=0.5): N_I = {ni_mv_bur:.1f}/yr; LV overhead (C_T=1): N_I = {ni_lv:.1f}/yr"
    )
    print(f"  N_I(MV overhead) / N_D = {ni_mv / nd:.1f}x")
    for i_ka, re_ohm in ((100, 10.0), (100, 1.0), (200, 1.0)):
        print(
            f"  GPR U_E = I*R_E: {i_ka} kA x {re_ohm:g} ohm = {i_ka * re_ohm:,.0f} kV"
        )

    print(
        "\n== 5. Seismic F_p, illustrative 2,000 kg battery cabinet, S_DS = 1.0 g, C_AR/R_po = 1.0"
    )
    cases = [
        ("grade, Ip=1.0", 1.0, 0.0),
        ("grade, Ip=1.5", 1.5, 0.0),
        ("mid z/h=0.5, Ip=1.5", 1.5, 0.5),
        ("roof z/h=1.0, Ip=1.0", 1.0, 1.0),
        ("roof z/h=1.0, Ip=1.5", 1.5, 1.0),
    ]
    res = {}
    for name, ip, zh in cases:
        wp, fp, ratio = seismic_fp(1.0, ip, 2000.0, zh)
        res[name] = fp
        print(f"  {name}: W_p={wp:.2f} kN, F_p={fp:.2f} kN ({ratio:.2f} W_p)")
    print(
        f"  roof Ip=1.5 / grade Ip=1.0 = {res['roof z/h=1.0, Ip=1.5'] / res['grade, Ip=1.0']:.2f}x"
    )
    print(
        f"  roof / grade, same Ip=1.0 = {res['roof z/h=1.0, Ip=1.0'] / res['grade, Ip=1.0']:.2f}x"
    )

    print("\n== 6. Incident timelines")
    gce = hours("2015-08-13 09:25", "2015-08-16 09:35")
    print(f"  GCE #15056 dashboard window 08-13 09:25 -> 08-16 09:35 PDT = {hm(gce)}")
    print(
        f"  GCE first post 11:14 after 09:19 strike = {hm(hours('2015-08-13 09:19', '2015-08-13 11:14'))}"
    )
    print(
        f"  GCE loss < 1e-8 of space: per 1 PB allocated < {1e15 * 1e-8 / 1e6:.0f} MB"
    )
    vsts = hours("2018-09-04 09:45", "2018-09-06 00:05")
    print(f"  VSTS SCUS 09-04 09:45 UTC -> 09-06 00:05 UTC = {hm(vsts)}")
    print(
        f"  Azure SCUS 08:42 swell -> 09:29 storage shutdown = {hours('2018-09-04 08:42', '2018-09-04 09:29') * 60:.0f} min"
    )
    print(
        f"  Azure 09:29 -> most mitigated 09-05 11:00 = {hm(hours('2018-09-04 09:29', '2018-09-05 11:00'))}"
    )
    print(
        f"  Azure 09:29 -> full mitigation 09-07 08:40 = {hm(hours('2018-09-04 09:29', '2018-09-07 08:40'))}"
    )
    print(
        f"  Sakura manual start 03:08 -> 03:54 = {hours('2018-09-06 03:08', '2018-09-06 03:54') * 60:.0f} min"
    )
    print(
        f"  Sakura power restored 03:08 -> 07:44 = {hm(hours('2018-09-06 03:08', '2018-09-06 07:44'))}"
    )
    print(
        f"  Sakura service confirmed 03:08 -> 08:04 = {hm(hours('2018-09-06 03:08', '2018-09-06 08:04'))}"
    )
    print(
        f"  Sakura UPS restart wait 03:54 -> 07:44 = {hm(hours('2018-09-06 03:54', '2018-09-06 07:44'))}"
    )
    print(
        f"  OCCTO quake 03:07 -> blackout 03:25 = {hours('2018-09-06 03:07', '2018-09-06 03:25') * 60:.0f} min"
    )
    print(
        f"  Inference: UPS bridge if feed lost at 03:25 blackout -> 03:54 manual start = {hours('2018-09-06 03:25', '2018-09-06 03:54') * 60:.0f} min (upper bound; feed-loss time not published)"
    )


if __name__ == "__main__":
    main()
