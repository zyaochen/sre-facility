#!/usr/bin/env python3
"""FAC-17 reproducible arithmetic: rack and GPU power density progression, three-phase AC vs DC
distribution currents, rack branch circuits and rPDU sizing (DGX H100 N+1 and Schneider WP 126
Table 2), row feeders and power blocks, air-cooling limits vs 85:15 hybrid liquid/air row cooling,
synchronous vs asynchronous training load swings, RMS conductor heating of cyclic square waves,
GPU hardware smoothing dynamic range, GB300 65 J/GPU capacitor storage frequency boundary, and
the two illustrative failure scenarios in Chapter 5.

Every calculated number printed here matches book/17-gpu-rack-power-density.md and its 9 figures.
Standard library only. Assumed parameters are explicitly labeled "illustrative".

  python3 calc/17.py
"""

import math
import random

SQRT3 = math.sqrt(3)
PF = 0.95  # AC power factor used in NVIDIA DGX SuperPOD H100 Electrical Table 7
CFM_TO_M3H = 1.699011  # 1 ft3/min = 0.02831685 m3/min = 1.699011 m3/h
AIR_RHO_CP = 1.191  # kJ/(m3*K), dry air near 25 C (consistent with FAC-07)
WATER_RHO_CP = 4.146  # kJ/(L*K), pure water at 40 C (consistent with FAC-07)
PG25_RHO_CP = 3.987  # kJ/(L*K), 25% propylene glycol at 40 C (consistent with FAC-07)


def density_progression():
    """Published rack and accelerator power densities across generations.

    Sources:
    - Uptime Institute 2020 Global Data Center Survey: mean 8.4 kW/rack (outliers >30 kW removed).
    - NVIDIA DGX SuperPOD H100 Planning Guide: 10.2 kW max per DGX H100, 4 systems/rack = 40.8 kW,
      8 racks per SU = 326.4 kW.
    - NVIDIA DGX GB Rack User Guide: ~120 kW rack; 8 power shelves x (6 x 5.5 kW = 33 kW) = 264 kW
      installed; N+N redundancy gives 4 x 33 = 132 kW per side.
    - NVIDIA GB300 NVL72 AI Factory Reference Architecture: up to 142 kW per rack.
    - Microsoft Fairwater Atlanta (2025): ~140 kW per rack, 1,360 kW per row.
    - NVIDIA BCM 11 Power Shelf Guide & Schneider WP 213: Vera Rubin RA 4 x 110 kW = 440 kW
      installed (WP 213 practical 48-54 VDC threshold ~400 kW; AC PSU threshold ~170 kW).
    - Schneider WP 110 Rev 3 Table 2: V100 300 W, A100 400 W, H100 700 W, B200 1,000 W, B300 1,400 W.
    """
    uptime_mean = 8.4
    h100_sys = 10.2
    h100_rack = 4 * h100_sys
    h100_su = 8 * h100_rack
    gb200_rack = 120.0
    shelf_kw = 6 * 5.5
    installed_kw = 8 * shelf_kw
    usable_nn_kw = installed_kw / 2
    gb300_rack = 142.0
    fair_rack, fair_row = 140.0, 1360.0
    ra_installed = 4 * 110.0
    tdp = [("V100", 300), ("A100", 400), ("H100", 700), ("B200", 1000), ("B300", 1400)]
    return dict(
        uptime_mean=uptime_mean,
        h100_sys=h100_sys,
        h100_rack=h100_rack,
        h100_su=h100_su,
        h100_over_mean=h100_rack / uptime_mean,
        gb200_rack=gb200_rack,
        shelf_kw=shelf_kw,
        installed_kw=installed_kw,
        usable_nn_kw=usable_nn_kw,
        nn_margin=usable_nn_kw / gb200_rack,
        gb200_over_mean=gb200_rack / uptime_mean,
        gb200_over_h100=gb200_rack / h100_rack,
        gb300_rack=gb300_rack,
        gb300_over_mean=gb300_rack / uptime_mean,
        fair_rack=fair_rack,
        fair_row=fair_row,
        fair_equiv_racks=fair_row / fair_rack,
        ra_installed=ra_installed,
        tdp=tdp,
        tdp_ratio=1400 / 300,
    )


def amps_3ph(p_w, v_ll, pf=PF):
    """Three-phase AC line current: I = P / (sqrt(3) * V_LL * PF)."""
    return p_w / (SQRT3 * v_ll * pf)


def amps_dc(p_w, v_dc):
    """DC current: I = P / V_DC."""
    return p_w / v_dc


def voltage_current_comparison(p_kw=120.0):
    """Line or busbar current for a single 120 kW rack across AC and DC voltages.

    Formula: three-phase AC uses PF = 0.95; DC uses I = P / V.
    """
    p = p_kw * 1000.0
    return [
        ("208 V AC 3ph", amps_3ph(p, 208)),
        ("400 V AC 3ph", amps_3ph(p, 400)),
        ("415 V AC 3ph", amps_3ph(p, 415)),
        ("480 V AC 3ph", amps_3ph(p, 480)),
        ("50 V DC busbar", amps_dc(p, 50)),
        ("51 V DC busbar", amps_dc(p, 51)),
        ("54 V DC busbar", amps_dc(p, 54)),
        ("800 V DC", amps_dc(p, 800)),
    ]


def busbar_and_orv3_limits():
    """Busbar and connector ratings from NVIDIA GB200 OCP contribution and OCP ORv3 specs.

    - NVIDIA GB200 NVL72 busbar rated 1,400 A (2x prior standard).
    - OCP Open Rack V3 Base Spec 12.1 & 12.2: nominal 51 VDC (opt 1) or 54 VDC (opt 2);
      IT gear input connector rated 100 A continuous on power and ground paths.
    - OCP Open Rack V3 HPR V2 72 kW shelf: 6 x 12 kW PSUs = 72 kW installed, 60 kW at N+1.
    """
    return dict(
        bb_50=1400 * 50 / 1000,
        bb_51=1400 * 51 / 1000,
        bb_54=1400 * 54 / 1000,
        conn_51=100 * 51 / 1000,
        conn_54=100 * 54 / 1000,
        hpr_installed=6 * 12,
        hpr_n1=5 * 12,
    )


def rpdu_usable_kw(v_ll, amps, derate):
    """Usable three-phase rPDU capacity (kW at PF = 1.0, matching Schneider WP 126 Table 2):
    P = sqrt(3) * V_LL * I * derate / 1000."""
    return SQRT3 * v_ll * amps * derate / 1000.0


def branch_and_rpdu_sizing():
    """Rack branch circuits and rPDU counts from Schneider WP 126, WP 213, and NVIDIA DGX H100.

    - WP 126 Challenge 4: 120/208 V 60 A circuit at 80% = 120 * 3 * 60 * 0.8 = 17.28 kW (17.3 kW);
      80 kW rack requires 5 circuits at 1N and 10 circuits at 2N (exceeds max 6 vertical rPDUs).
    - WP 126 Table 2: Non-IEC 240/415 V at 80% (NEC) and IEC 230/400 V at 100%.
    - WP 213 Table 1 footnote: 3 x 100 A 415 V rPDUs at 80% = 172.5 kW (~173 kW -> ~170 kW limit).
    - NVIDIA DGX SuperPOD H100 Table 7: PF = 0.95, 3-circuit N+1 for 40.8 kW rack (max 20.4 kW
      per circuit after 1 circuit loss); 400 V 32 A (100%) = 21.1 kW, 415 V 32 A (100%) = 21.8 kW,
      415 V 60 A (80%) = 32.8 kW (table prints 21, 21.8, 32.7).
    """
    c208_kw = 120 * 3 * 60 * 0.8 / 1000.0
    c208_1n = math.ceil(80.0 / c208_kw)
    non_iec = [(a, rpdu_usable_kw(415, a, 0.8)) for a in (40, 60, 100, 125, 150, 175)]
    iec = [(a, rpdu_usable_kw(400, a, 1.0)) for a in (32, 63, 125, 150, 160)]
    three_100a = 3 * rpdu_usable_kw(415, 100, 0.8)

    h100_rack = 4 * 10.2
    h100_normal = h100_rack / 3.0
    h100_failover = h100_rack / 2.0
    h100_400_32 = SQRT3 * 400 * 32 * 1.0 * PF / 1000.0
    h100_415_32 = SQRT3 * 415 * 32 * 1.0 * PF / 1000.0
    h100_415_60 = SQRT3 * 415 * 60 * 0.8 * PF / 1000.0

    return dict(
        c208_kw=c208_kw,
        c208_1n=c208_1n,
        c208_2n=2 * c208_1n,
        non_iec=non_iec,
        iec=iec,
        two_60_non_iec=2 * round(rpdu_usable_kw(415, 60, 0.8), 1),
        two_63_iec=2 * round(rpdu_usable_kw(400, 63, 1.0), 1),
        two_125_non_iec=2 * round(rpdu_usable_kw(415, 125, 0.8), 1),
        three_100a=three_100a,
        h100_rack=h100_rack,
        h100_normal=h100_normal,
        h100_failover=h100_failover,
        h100_400_32=h100_400_32,
        h100_415_32=h100_415_32,
        h100_415_60=h100_415_60,
        stranded_415_32=round(h100_415_32, 1) - h100_failover,
    )


def row_feeders_and_blocks():
    """Row-level busway currents and upstream PDU/RPP block capacities.

    - Illustrative row: 8 x 120 kW racks = 960 kW IT load (PF = 0.95).
    - Published Fairwater row: 1,360 kW (PF = 0.95).
    - Schneider WP 126 Challenge 2: legacy 300 kW PDU/RPP block supports 2.5 racks of 120 kW
      (3.0 racks of 100 kW); Reference Design 108 uses 100%-rated 800 A breaker at 415 V ->
      sqrt(3) * 415 * 800 = 575.0 kVA (575 kW at unity PF, 546.3 kW at PF 0.95).
    """
    row_kw = 8 * 120.0
    rd108_kva = SQRT3 * 415 * 800 / 1000.0
    return dict(
        row_kw=row_kw,
        i400=amps_3ph(row_kw * 1000, 400),
        i415=amps_3ph(row_kw * 1000, 415),
        i480=amps_3ph(row_kw * 1000, 480),
        fair_i415=amps_3ph(1360e3, 415),
        fair_i480=amps_3ph(1360e3, 480),
        racks_per_300=300.0 / 120.0,
        rd108_kva=rd108_kva,
        rd108_kw_pf95=rd108_kva * PF,
        racks_per_575=575.0 / 120.0,
    )


def lpm(p_kw, rho_cp, dt_k):
    """Liquid coolant volumetric flow rate (L/min): Q = 60 * P_kW / (rho_cp * dT)."""
    return 60.0 * p_kw / (rho_cp * dt_k)


def air_m3h(p_kw, dt_k):
    """Air volumetric flow rate (m3/h): Q = 3600 * P_kW / (rho_cp_air * dT)."""
    return 3600.0 * p_kw / (AIR_RHO_CP * dt_k)


def cooling_boundaries(liquid_share=0.85):
    """Air-cooling ceiling and hybrid 85:15 liquid/air row thermal budget.

    - NVIDIA DGX SuperPOD H100 Planning Guide: minimum 157 CFM/kW (4.445 m3/min = 266.7 m3/h/kW).
    - Schneider WP 110 Rev 3: 42U rack holds four 10U air-cooled 8-GPU servers (32 GPUs) vs
      twenty-one 2U liquid-cooled 8-GPU servers (168 GPUs, 5.25x).
    - Illustrative 8 x 120 kW = 960 kW row with 85:15 liquid-to-air heat split (same 85:15 ratio
      as FAC-07): 816 kW to liquid cold plates, 144 kW residual heat to room air.
    """
    m3h_per_kw = 157 * CFM_TO_M3H
    implied_dt = 3600.0 / (AIR_RHO_CP * m3h_per_kw)
    rack_air = [(kw, 157 * kw, 157 * kw * CFM_TO_M3H) for kw in (8.4, 40.8, 120.0)]
    gpus_air, gpus_liq = 4 * 8, 21 * 8

    row_kw = 8 * 120.0
    liq_kw = row_kw * liquid_share
    air_kw = row_kw - liq_kw
    res_air_dt15_m3h = air_m3h(air_kw, 15.0)
    res_air_157_cfm = 157 * air_kw

    return dict(
        m3h_per_kw=m3h_per_kw,
        implied_dt=implied_dt,
        rack_air=rack_air,
        gpus_air=gpus_air,
        gpus_liq=gpus_liq,
        gpu_ratio=gpus_liq / gpus_air,
        row_kw=row_kw,
        liq_kw=liq_kw,
        air_kw=air_kw,
        w_dt10=lpm(liq_kw, WATER_RHO_CP, 10.0),
        w_dt10_rack=lpm(liq_kw / 8, WATER_RHO_CP, 10.0),
        pg_dt10=lpm(liq_kw, PG25_RHO_CP, 10.0),
        pg_dt10_rack=lpm(liq_kw / 8, PG25_RHO_CP, 10.0),
        w_dt15=lpm(liq_kw, WATER_RHO_CP, 15.0),
        w_dt15_rack=lpm(liq_kw / 8, WATER_RHO_CP, 15.0),
        pg_dt15=lpm(liq_kw, PG25_RHO_CP, 15.0),
        pg_dt15_rack=lpm(liq_kw / 8, PG25_RHO_CP, 15.0),
        res_air_dt15_m3h=res_air_dt15_m3h,
        res_air_dt15_cfm=res_air_dt15_m3h / CFM_TO_M3H,
        res_air_157_cfm=res_air_157_cfm,
        res_air_157_m3h=res_air_157_cfm * CFM_TO_M3H,
        all_air_row_cfm=157 * row_kw,
        all_air_row_m3h=157 * row_kw * CFM_TO_M3H,
    )


def square_wave(t, period, phase, low=0.40, high=1.00):
    """50%-duty square wave between low and high (fraction of nominal power)."""
    return high if ((t / period + phase) % 1.0) < 0.5 else low


def swings_heating_and_storage(low=0.40, high=1.00):
    """Synchronous vs asynchronous swings, cyclic RMS heating, and GB300 capacitor smoothing.

    - Schneider WP 213: training loads drop to ~40% of nominal during synchronization and swing
      40% to 100% over hundreds of milliseconds to seconds (with <50 ms spikes up to ~150%).
    - Choukse et al. (arXiv:2508.14318): FFT energy concentrated in 0.2-3 Hz; GB200 MPF <= 90% TDP
      and EDP >= 1.1x TDP leaves >= 20% TDP dynamic range (20 MW on a 100 MW job vs 10 MW spec);
      90% TDP floor adds 10.5% energy overhead.
    - NVIDIA GB300 Power Smoothing blog: 65 J/GPU electrolytic capacitors in power shelves ->
      65 * 72 = 4,680 J per NVL72 rack.
    """
    rng = random.Random(17)
    n_racks = 200
    period = 2.0  # 0.5 Hz, inside Choukse et al.'s 0.2-3 Hz band
    phases = [rng.random() for _ in range(n_racks)]
    xs = [i * 0.25 for i in range(13)]
    sync = [
        round(
            100
            * sum(square_wave(t, period, 0.0, low, high) for _ in range(n_racks))
            / n_racks,
            1,
        )
        for t in xs
    ]
    asyn = [
        round(
            100 * sum(square_wave(t, period, p, low, high) for p in phases) / n_racks, 1
        )
        for t in xs
    ]
    fine = [
        100 * sum(square_wave(i * 0.01, period, p, low, high) for p in phases) / n_racks
        for i in range(401)
    ]

    cluster_100_mw = 100 * 120.0 / 1000.0  # 12.0 MW for 100 racks
    cluster_100_swing = cluster_100_mw * (high - low)

    mean = 0.5 * (high + low)
    rms = math.sqrt(0.5 * (high**2 + low**2))
    extra_i2r = (rms / mean) ** 2 - 1.0

    # GB300 65 J/GPU x 72 GPUs = 4,680 J per rack
    e_rack_j = 65 * 72
    dp_w = 120_000.0 * (high - low)  # 72 kW peak-to-peak
    half_w = dp_w / 2.0  # 36 kW above/below mean
    cover_ms = 1000.0 * e_rack_j / half_w
    f_min = half_w / (2.0 * e_rack_j)
    need_3hz_kj = (half_w / (2.0 * 3.0)) / 1000.0
    need_1hz_kj = (half_w / (2.0 * 1.0)) / 1000.0
    need_02hz_kj = (half_w / (2.0 * 0.2)) / 1000.0

    return dict(
        xs=xs,
        sync=sync,
        asyn=asyn,
        asyn_min=min(fine),
        asyn_max=max(fine),
        cluster_100_mw=cluster_100_mw,
        cluster_100_swing=cluster_100_swing,
        mean=mean,
        rms=rms,
        extra_i2r=extra_i2r,
        dyn_range=1.10 - 0.90,
        job100_swing_mw=100.0 * (1.10 - 0.90),
        e_rack_j=e_rack_j,
        dp_kw=dp_w / 1000.0,
        half_kw=half_w / 1000.0,
        cover_ms=cover_ms,
        f_min=f_min,
        need_3hz_kj=need_3hz_kj,
        need_1hz_kj=need_1hz_kj,
        need_02hz_kj=need_02hz_kj,
        ratio_02hz=need_02hz_kj * 1000.0 / e_rack_j,
    )


def chapter5_illustrative_cases():
    """Illustrative scenarios in Sections 5.3 and 5.4.

    - Section 5.3 (illustrative busway thermal-memory trip): 8 x 120 kW row fed by a 1,250 A
      415 V busway (PF = 0.95 -> 853.6 kW capacity). 15-minute SCADA meter shows 96 kW/rack mean
      (768 kW, 1,125 A = 90.0% of rating). Under 0.5 Hz 50%-duty synchronous cycling between
      48 kW (40%) and 144 kW (120% transient excursion), the 15-minute mean is still 96 kW/rack,
      but true RMS is 107.3 kW/rack (858.6 kW row -> 1,257 A = 100.6% of rating, +25.0% I^2R
      heating above steady 96 kW/rack); a sustained 120 kW/rack compute phase draws 960 kW
      (1,406 A = 112.5% of rating).
    - Section 5.4 (illustrative diesel generator step-load trip): four 2.5 MW gensets (10.0 MW
      total) during a utility outage carry 2.1 MW cooling/aux + a 6.0 MW training cluster paused
      at 40% (2.4 MW) -> 4.5 MW initial load (45.0%). Simultaneous checkpoint resume steps the
      cluster to 6.0 MW in milliseconds: +3.6 MW step (36.0% of genset rating) to 8.1 MW (81.0%).
    """
    rating_a = 1250.0
    cap_kw = SQRT3 * 415 * rating_a * PF / 1000.0
    mean_rack_kw = 96.0
    mean_row_kw = 8 * mean_rack_kw
    i_mean = amps_3ph(mean_row_kw * 1000, 415)

    low_kw, high_kw = 48.0, 144.0
    rms_rack_kw = math.sqrt(0.5 * (low_kw**2 + high_kw**2))
    rms_row_kw = 8 * rms_rack_kw
    i_rms = amps_3ph(rms_row_kw * 1000, 415)
    extra_heat = (rms_rack_kw / mean_rack_kw) ** 2 - 1.0

    sust_row_kw = 8 * 120.0
    i_sust = amps_3ph(sust_row_kw * 1000, 415)

    gens_mw = 4 * 2.5
    aux_mw = 2.1
    cluster_mw = 6.0
    idle_mw = cluster_mw * 0.40
    before_mw = aux_mw + idle_mw
    step_mw = cluster_mw - idle_mw
    after_mw = aux_mw + cluster_mw

    return dict(
        rating_a=rating_a,
        cap_kw=cap_kw,
        mean_rack_kw=mean_rack_kw,
        mean_row_kw=mean_row_kw,
        i_mean=i_mean,
        mean_pct=100 * i_mean / rating_a,
        rms_rack_kw=rms_rack_kw,
        rms_row_kw=rms_row_kw,
        i_rms=i_rms,
        rms_pct=100 * i_rms / rating_a,
        extra_heat=100 * extra_heat,
        sust_row_kw=sust_row_kw,
        i_sust=i_sust,
        sust_pct=100 * i_sust / rating_a,
        gens_mw=gens_mw,
        aux_mw=aux_mw,
        cluster_mw=cluster_mw,
        idle_mw=idle_mw,
        before_mw=before_mw,
        before_pct=100 * before_mw / gens_mw,
        step_mw=step_mw,
        step_pct=100 * step_mw / gens_mw,
        after_mw=after_mw,
        after_pct=100 * after_mw / gens_mw,
    )


def main():
    d = density_progression()
    print("== 1. Rack and accelerator power density progression")
    print(f"  Uptime 2020 survey mean: {d['uptime_mean']} kW/rack")
    print(
        f"  DGX H100: {d['h100_sys']} kW x 4 = {d['h100_rack']:.1f} kW/rack "
        f"({d['h100_over_mean']:.1f}x 2020 mean); 8-rack SU = {d['h100_su']:.1f} kW"
    )
    print(
        f"  GB200 NVL72: {d['gb200_rack']:.0f} kW/rack ({d['gb200_over_mean']:.1f}x 2020 mean, "
        f"{d['gb200_over_h100']:.2f}x DGX H100); shelf 6 x 5.5 = {d['shelf_kw']:.0f} kW; "
        f"8 shelves = {d['installed_kw']:.0f} kW installed; N+N side = {d['usable_nn_kw']:.0f} kW "
        f"({d['nn_margin']:.2f}x 120 kW)"
    )
    print(
        f"  GB300 NVL72: up to {d['gb300_rack']:.0f} kW/rack ({d['gb300_over_mean']:.1f}x 2020 mean)"
    )
    print(
        f"  Microsoft Fairwater: {d['fair_rack']:.0f} kW/rack, {d['fair_row']:,.0f} kW/row "
        f"({d['fair_equiv_racks']:.1f} full-density racks equivalent)"
    )
    print(
        f"  Vera Rubin RA shelves: 4 x 110 kW = {d['ra_installed']:.0f} kW installed (WP 213 threshold ~400 kW)"
    )
    print(
        "  GPU TDP (WP 110): "
        + ", ".join(f"{n} {w} W" for n, w in d["tdp"])
        + f" (B300/V100 = {d['tdp_ratio']:.2f}x)"
    )

    print(
        "\n== 2. Current for a 120 kW rack across distribution voltages (AC PF = 0.95)"
    )
    for label, amps in voltage_current_comparison(120.0):
        print(f"  {label:16s}: {amps:7,.1f} A")
    b = busbar_and_orv3_limits()
    print(
        f"  1,400 A busbar: {b['bb_50']:.1f} kW at 50 V, {b['bb_51']:.1f} kW at 51 V, {b['bb_54']:.1f} kW at 54 V"
    )
    print(
        f"  ORv3 100 A IT connector: {b['conn_51']:.1f} kW at 51 V, {b['conn_54']:.1f} kW at 54 V"
    )
    print(
        f"  ORv3 HPR V2 shelf: {b['hpr_installed']} kW installed (6 x 12 kW), {b['hpr_n1']} kW N+1"
    )

    print("\n== 3. Branch circuits and rPDU sizing (WP 126 & DGX H100)")
    r = branch_and_rpdu_sizing()
    print(
        f"  120/208 V 60 A (80%): {r['c208_kw']:.2f} kW (17.3 kW); 80 kW rack -> "
        f"{r['c208_1n']} circuits (1N), {r['c208_2n']} circuits (2N) vs max 6 rPDUs"
    )
    print(
        "  WP 126 Non-IEC 240/415 V (80%): "
        + ", ".join(f"{a} A={kw:.1f} kW" for a, kw in r["non_iec"])
    )
    print(
        "  WP 126 IEC 230/400 V (100%):    "
        + ", ".join(f"{a} A={kw:.1f} kW" for a, kw in r["iec"])
    )
    print(
        f"  2-rPDU limit (liquid manifold): 2x60 A non-IEC = {r['two_60_non_iec']:.1f} kW, "
        f"2x63 A IEC = {r['two_63_iec']:.1f} kW, 2x125 A non-IEC = {r['two_125_non_iec']:.1f} kW; "
        f"3x100 A non-IEC = {r['three_100a']:.1f} kW"
    )
    print(
        f"  DGX H100 3-circuit N+1 ({r['h100_rack']:.1f} kW): normal {r['h100_normal']:.1f} kW/circuit, "
        f"1-lost {r['h100_failover']:.1f} kW/circuit; 400 V 32 A = {r['h100_400_32']:.2f} kW (Table 7: 21 kW), "
        f"415 V 32 A = {r['h100_415_32']:.2f} kW (Table 7: 21.8 kW, stranded 1.4 kW), "
        f"415 V 60 A (80%) = {r['h100_415_60']:.2f} kW (Table 7: 32.7 kW)"
    )

    print("\n== 4. Row feeders and PDU/RPP power blocks")
    f = row_feeders_and_blocks()
    print(
        f"  8 x 120 kW = {f['row_kw']:.0f} kW row (PF 0.95): {f['i400']:,.0f} A at 400 V, "
        f"{f['i415']:,.0f} A at 415 V, {f['i480']:,.0f} A at 480 V"
    )
    print(
        f"  Fairwater 1,360 kW row (PF 0.95): {f['fair_i415']:,.0f} A at 415 V, "
        f"{f['fair_i480']:,.0f} A at 480 V"
    )
    print(
        f"  Legacy 300 kW PDU/RPP block = {f['racks_per_300']:.1f} racks of 120 kW; "
        f"RD 108 800 A at 415 V = {f['rd108_kva']:.1f} kVA (575 kW) = {f['racks_per_575']:.1f} racks "
        f"({f['rd108_kw_pf95']:.1f} kW at PF 0.95)"
    )

    print("\n== 5. Air limit and 85:15 hybrid row cooling")
    c = cooling_boundaries()
    print(
        f"  157 CFM/kW = {c['m3h_per_kw']:.1f} m3/h per kW -> implied air dT = {c['implied_dt']:.1f} C"
    )
    for kw, cfm, m3h in c["rack_air"]:
        print(f"  {kw:5.1f} kW rack all-air: {cfm:6,.0f} CFM ({m3h:6,.0f} m3/h)")
    print(
        f"  WP 110 42U rack: 4x10U air = {c['gpus_air']} GPUs vs 21x2U liquid = {c['gpus_liq']} GPUs "
        f"({c['gpu_ratio']:.2f}x)"
    )
    print(
        f"  8 x 120 kW = {c['row_kw']:.0f} kW row (85:15): liquid {c['liq_kw']:.0f} kW, "
        f"residual air {c['air_kw']:.0f} kW"
    )
    print(
        f"    dT = 10 C: water {c['w_dt10']:,.1f} L/min ({c['w_dt10_rack']:.1f}/rack), "
        f"PG25 {c['pg_dt10']:,.1f} L/min ({c['pg_dt10_rack']:.1f}/rack)"
    )
    print(
        f"    dT = 15 C: water {c['w_dt15']:,.1f} L/min ({c['w_dt15_rack']:.1f}/rack), "
        f"PG25 {c['pg_dt15']:,.1f} L/min ({c['pg_dt15_rack']:.1f}/rack)"
    )
    print(
        f"    residual {c['air_kw']:.0f} kW air: at dT=15 C -> {c['res_air_dt15_m3h']:,.0f} m3/h "
        f"({c['res_air_dt15_cfm']:,.0f} CFM); at 157 CFM/kW -> {c['res_air_157_cfm']:,.0f} CFM "
        f"({c['res_air_157_m3h']:,.0f} m3/h) vs all-air row {c['all_air_row_cfm']:,.0f} CFM "
        f"({c['all_air_row_m3h']:,.0f} m3/h)"
    )

    print("\n== 6. Synchronous swings, cyclic RMS heating, and GB300 65 J/GPU storage")
    s = swings_heating_and_storage()
    print("  t (s):   " + " ".join(f"{x:5.2f}" for x in s["xs"]))
    print("  sync %:  " + " ".join(f"{v:5.1f}" for v in s["sync"]))
    print("  async %: " + " ".join(f"{v:5.1f}" for v in s["asyn"]))
    print(
        f"  200-rack async range over 0-4 s: {s['asyn_min']:.1f}% to {s['asyn_max']:.1f}% "
        f"(mean {100 * s['mean']:.1f}%)"
    )
    print(
        f"  100 racks x 120 kW = {s['cluster_100_mw']:.1f} MW; 40%->100% sync step = "
        f"{s['cluster_100_swing']:.1f} MW"
    )
    print(
        f"  40%<->100% 50%-duty square wave: mean = {s['mean']:.3f}, RMS = {s['rms']:.3f} -> "
        f"I^2R heating +{100 * s['extra_i2r']:.1f}% above steady load at 70% mean"
    )
    print(
        f"  Choukse et al. GB200 dynamic range: >= {100 * s['dyn_range']:.0f}% TDP -> "
        f"{s['job100_swing_mw']:.0f} MW on 100 MW job (vs 10 MW utility spec)"
    )
    print(
        f"  GB300 65 J x 72 = {s['e_rack_j']:,} J/rack; swing {s['dp_kw']:.0f} kW "
        f"(half {s['half_kw']:.0f} kW) -> covers {s['cover_ms']:.0f} ms, full smoothing >= {s['f_min']:.2f} Hz"
    )
    print(
        f"  Half-cycle energy needed: 3 Hz = {s['need_3hz_kj']:.1f} kJ, 1 Hz = {s['need_1hz_kj']:.1f} kJ, "
        f"0.2 Hz = {s['need_02hz_kj']:.1f} kJ ({s['ratio_02hz']:.1f}x rack store)"
    )

    print("\n== 7. Chapter 5 illustrative cases (Sections 5.3 and 5.4)")
    c5 = chapter5_illustrative_cases()
    print(
        f"  5.3 1,250 A 415 V busway ({c5['cap_kw']:.1f} kW): 15-min mean 8 x {c5['mean_rack_kw']:.0f} = "
        f"{c5['mean_row_kw']:.0f} kW ({c5['i_mean']:,.0f} A, {c5['mean_pct']:.1f}% rating); "
        f"48<->144 kW square wave RMS = {c5['rms_rack_kw']:.1f} kW/rack, {c5['rms_row_kw']:.1f} kW row "
        f"({c5['i_rms']:,.0f} A, {c5['rms_pct']:.1f}% rating, +{c5['extra_heat']:.1f}% I^2R); "
        f"sustained 8 x 120 = {c5['sust_row_kw']:.0f} kW -> {c5['i_sust']:,.0f} A ({c5['sust_pct']:.1f}%)"
    )
    print(
        f"  5.4 4 x 2.5 MW = {c5['gens_mw']:.1f} MW gensets: {c5['aux_mw']:.1f} MW aux + "
        f"{c5['idle_mw']:.1f} MW idle cluster = {c5['before_mw']:.1f} MW ({c5['before_pct']:.1f}%); "
        f"checkpoint resume +{c5['step_mw']:.1f} MW step ({c5['step_pct']:.1f}% of rating) -> "
        f"{c5['after_mw']:.1f} MW ({c5['after_pct']:.1f}%)"
    )


if __name__ == "__main__":
    main()
