#!/usr/bin/env python3
"""FAC-08 reproducible arithmetic: thermal time constants, TES volume, and staged load shedding.

Every calculated number in book/08-thermal-ride-through.md and its figures comes from this script.
Standard library only. Values marked "illustrative" are assumed parameters, not site measurements.

  python3 calc/08.py
"""

# Air properties at ~22 C, 1 atm (dry air):
RHO_AIR_KG_M3 = 1.196
CP_AIR_KJ_KG_C = 1.005

# Chilled water properties at ~10-15 C:
RHO_WATER_KG_M3 = 999.0
CP_WATER_KJ_KG_C = 4.186

# Reference 100-rack data hall geometry anchored to Schneider Electric WP 179 Example 1:
# 30 m x 24 m = 720 m^2 floor, 4.0 m room height + 0.6 m raised-floor plenum = 3,312 m^3 gross,
# minus 100 racks x (0.6 m x 1.1 m x 2.0 m) = 132 m^3 -> 3,180 m^3 net air volume (illustrative).
HALL_RACKS = 100
HALL_NET_AIR_M3 = 3180.0

# Per-rack solid mass anchored to WP 179 Example 1 (545 kg/rack total):
# 125 kg steel rack/floor share @ 0.50 kJ/(kg*C) + 420 kg 2U servers @ 0.60 kJ/(kg*C) (illustrative split).
STEEL_MASS_KG = 125.0
STEEL_CP_KJ_KG_C = 0.50
SERVER_MASS_KG = 420.0
SERVER_CP_KJ_KG_C = 0.60

# Pardey & VanGilder (IEEE ITherm 2014) measured server thermal effectiveness in [0.85, 1.0];
# we use 0.85 for server internal mass and 0.35 (illustrative) for passive rack/floor steel over minutes.
SERVER_EFFECTIVENESS = 0.85
STEEL_SHORT_TERM_FACTOR = 0.35


def per_rack_heat_capacities():
    """Return per-rack heat capacities (kJ/C): (c_air, c_solid_nom, c_fast_init, c_eff_coupled)."""
    c_air = (HALL_NET_AIR_M3 / HALL_RACKS) * RHO_AIR_KG_M3 * CP_AIR_KJ_KG_C
    c_steel = STEEL_MASS_KG * STEEL_CP_KJ_KG_C
    c_srv = SERVER_MASS_KG * SERVER_CP_KJ_KG_C
    c_solid_nom = c_steel + c_srv
    # Fast initial ~30-60 s window when CRAH fans stop: air + 20% internal server fin/PCB skin (illustrative)
    c_fast_init = c_air + 0.20 * c_srv
    # Multi-minute ride-through with active airflow coupling:
    c_eff = c_air + SERVER_EFFECTIVENESS * c_srv + STEEL_SHORT_TERM_FACTOR * c_steel
    return c_air, c_solid_nom, c_fast_init, c_eff


def rise_rate_c_per_min(power_kw, c_kj_per_c):
    """Adiabatic temperature rise rate dT/dt = P / C, in C/min (power_kw in kJ/s)."""
    return (power_kw / c_kj_per_c) * 60.0


def minutes_to_threshold(power_kw, c_kj_per_c, t_start_c, t_limit_c):
    """Minutes to heat from t_start_c to t_limit_c at constant power_kw."""
    delta_t = t_limit_c - t_start_c
    return (delta_t * c_kj_per_c / power_kw) / 60.0


def tes_volume_m3(cooling_kw, ride_min, delta_t_c, fom):
    """Stratified chilled-water TES volume (m^3) for constant cooling_kw over ride_min.

    V = (P_cool * t) / (rho_w * cp_w * delta_T * FOM).
    CED M04-028 / PG&E TES guide: well-designed stratified tanks achieve FOM = 0.85-0.95.
    """
    energy_kj = cooling_kw * (ride_min * 60.0)
    volumetric_kj_per_m3 = RHO_WATER_KG_M3 * CP_WATER_KJ_KG_C * delta_t_c * fom
    return energy_kj / volumetric_kj_per_m3


def simulate_staged_shedding(c_hall_kj_per_c, t_init_c=22.0):
    """Piecewise time integration of a 1,000 kW hall with 4-stage load shedding vs constant load.

    Stages (illustrative runbook anchored below Dell iDRAC 42/47 C hardware limits):
      T1 = 28 C: stateless traffic shift + power cap -> 750 kW after 15 s execution delay
      T2 = 31 C: training/batch SIGUSR1 async checkpoint + stop -> 400 kW after 45 s flush delay
      T3 = 34 C: cache & read-replica drain -> 220 kW after 20 s drain delay
      T4 = 37 C: storage freeze (noout) + fsfreeze/OSD stop -> 70 kW after 60 s sync delay
      T5 = 40 C: final control-plane & OOB clean shutdown before 42 C/47 C BMC limits
    Returns list of (event_label, time_sec, temp_c, next_power_kw).
    """
    t_sec = 0.0
    temp = t_init_c
    p_kw = 1000.0
    trace = [("cooling_lost", t_sec, temp, p_kw)]

    stages = [
        ("T1_stateless_shift_trigger", 28.0, 15.0, "T1_complete_750kW", 750.0),
        ("T2_training_ckpt_trigger", 31.0, 45.0, "T2_complete_400kW", 400.0),
        ("T3_cache_drain_trigger", 34.0, 20.0, "T3_complete_220kW", 220.0),
        ("T4_storage_freeze_trigger", 37.0, 60.0, "T4_complete_70kW", 70.0),
    ]

    for trig_name, trig_temp, delay_s, done_name, next_p in stages:
        dt_to_trig = (trig_temp - temp) * c_hall_kj_per_c / p_kw
        t_sec += dt_to_trig
        temp = trig_temp
        trace.append((trig_name, t_sec, temp, p_kw))

        # During action execution delay, hall continues heating at current p_kw:
        temp += (p_kw * delay_s) / c_hall_kj_per_c
        t_sec += delay_s
        p_kw = next_p
        trace.append((done_name, t_sec, temp, p_kw))

    dt_to_t5 = (40.0 - temp) * c_hall_kj_per_c / p_kw
    t_sec += dt_to_t5
    temp = 40.0
    trace.append(("T5_control_plane_shutdown", t_sec, temp, 0.0))
    return trace


def sample_curve(trace, sample_minutes):
    """Interpolate piecewise-linear temperature curve (t_sec, temp_c) at given minute marks."""
    pts = [(row[1] / 60.0, row[2]) for row in trace]
    out = []
    for m in sample_minutes:
        if m <= pts[0][0]:
            out.append((m, pts[0][1]))
            continue
        if m >= pts[-1][0]:
            out.append((m, pts[-1][1]))
            continue
        for (m1, y1), (m2, y2) in zip(pts, pts[1:]):
            if m1 <= m <= m2:
                frac = 0.0 if m2 == m1 else (m - m1) / (m2 - m1)
                out.append((m, y1 + frac * (y2 - y1)))
                break
    return out


def minutes_between(d1, h1, m1, d2, h2, m2):
    """Difference in minutes between (day1, h1, m1) and (day2, h2, m2)."""
    return ((d2 - d1) * 1440) + (h2 * 60 + m2) - (h1 * 60 + m1)


def main():
    print(
        "== 1. Per-rack and 100-rack hall thermal capacities (anchored to WP 179 + ITherm 2014)"
    )
    c_air, c_solid_nom, c_fast, c_eff = per_rack_heat_capacities()
    print(
        f"  per-rack net air share ({HALL_NET_AIR_M3 / HALL_RACKS:.1f} m^3): {c_air:.1f} kJ/C"
    )
    print(
        f"  per-rack nominal solid mass (125 kg steel + 420 kg IT = 545 kg): {c_solid_nom:.1f} kJ/C"
        f" ({c_solid_nom / c_air:.1f}x air)"
    )
    print(
        f"  per-rack fast initial capacity (air + 20% server skin): {c_fast:.1f} kJ/C"
    )
    print(
        f"  per-rack effective coupled capacity (eps_srv=0.85, eps_steel=0.35): {c_eff:.1f} kJ/C"
    )
    print(
        f"  100-rack hall effective capacity C_eff: {c_eff * HALL_RACKS:,.0f} kJ/C"
        f" ({c_eff * HALL_RACKS / 1000:.2f} MJ/C)"
    )

    print("\n== 2. Temperature rise rates and ride-through minutes from T0 = 22 C")
    densities = [5, 10, 20, 40, 80]
    for kw in densities:
        r_air = rise_rate_c_per_min(kw, c_air)
        r_fast = rise_rate_c_per_min(kw, c_fast)
        r_eff = rise_rate_c_per_min(kw, c_eff)
        m32 = minutes_to_threshold(kw, c_eff, 22.0, 32.0)
        m35 = minutes_to_threshold(kw, c_eff, 22.0, 35.0)
        m40 = minutes_to_threshold(kw, c_eff, 22.0, 40.0)
        print(
            f"  {kw:>2} kW/rack: pure-air {r_air:5.1f} C/min | fast-init {r_fast:4.1f} C/min | "
            f"coupled {r_eff:4.2f} C/min -> to 32 C (A1): {m32:4.1f} min ({m32 * 60:3.0f} s), "
            f"35 C (A2): {m35:4.1f} min, 40 C (cutoff): {m40:4.1f} min ({m40 * 60:3.0f} s)"
        )

    # Heavy 80 kW GPU rack sensitivity check (illustrative: 1,000 kg total, 200 kg rack + 800 kg IT):
    c_gpu_rack = c_air + 0.85 * (800 * 0.60) + 0.35 * (200 * 0.50)
    print(
        f"  80 kW heavy GPU rack check (1,000 kg total, c_eff={c_gpu_rack:.1f} kJ/C): "
        f"{rise_rate_c_per_min(80, c_gpu_rack):.1f} C/min -> "
        f"to 32 C: {minutes_to_threshold(80, c_gpu_rack, 22.0, 32.0):.1f} min "
        f"({minutes_to_threshold(80, c_gpu_rack, 22.0, 32.0) * 60:.0f} s), "
        f"to 40 C: {minutes_to_threshold(80, c_gpu_rack, 22.0, 40.0):.1f} min "
        f"({minutes_to_threshold(80, c_gpu_rack, 22.0, 40.0) * 60:.0f} s)"
    )

    # Setpoint elevation penalty (20 C -> 25 C supply inlet relative to 32 C A1 limit):
    margin_20 = 32.0 - 20.0
    margin_25 = 32.0 - 25.0
    shrink_pct = (1.0 - margin_25 / margin_20) * 100.0
    print(
        f"  setpoint raised 20 C -> 25 C: margin to 32 C drops {margin_20:.0f} C -> {margin_25:.0f} C "
        f"(-{shrink_pct:.1f}% ride-through window)"
    )

    print(
        "\n== 3. Stratified chilled-water TES volume (m^3) & Class A UPS fan/pump overhead"
    )
    specs = [
        (1000, 15, 6.0, 0.85),
        (2000, 15, 6.0, 0.85),
        (2000, 15, 8.3, 0.90),
        (2000, 15, 10.0, 0.90),
        (2000, 5, 8.3, 0.90),
        (5000, 15, 6.0, 0.85),
        (5000, 15, 10.0, 0.90),
        (5000, 5, 10.0, 0.90),
    ]
    for p_kw, mins, dt_w, fom in specs:
        v = tes_volume_m3(p_kw, mins, dt_w, fom)
        print(
            f"  P={p_kw:>5} kW, t={mins:>2} min, dTw={dt_w:>4.1f} C, FOM={fom:.2f} "
            f"-> V_TES = {v:6.1f} m^3"
        )
    # WP 179 Table 2 comparison at 400 / 800 / 1200 kW (dTw=8.3 C, FOM=0.90, 12 min vs 5 min):
    print(
        "  strict zero-drift TES vs WP 179 Table 2 (which lets room drift up to 32 C):"
    )
    for p_kw, wp_std, wp_qs in ((400, 4.9, 1.3), (800, 14.4, 4.9), (1200, 26.5, 9.5)):
        v12 = tes_volume_m3(p_kw, 12, 8.3, 0.90)
        v5 = tes_volume_m3(p_kw, 5, 8.3, 0.90)
        print(
            f"    {p_kw:>4} kW: zero-drift 12m={v12:4.1f} m^3 (WP179: {wp_std:4.1f} m^3) | "
            f"5m={v5:4.1f} m^3 (WP179: {wp_qs:4.1f} m^3)"
        )

    # Illustrative UPS power overhead for Class A (secondary pumps 2.5% + CRAH EC fans 5.5% = 8.0%):
    it_kw = 2000
    pump_kw, fan_kw = it_kw * 0.025, it_kw * 0.055
    print(
        f"  2,000 kW IT Class A UPS add-on (illustrative): pumps {pump_kw:.0f} kW (2.5%) + "
        f"CRAH fans {fan_kw:.0f} kW (5.5%) = {pump_kw + fan_kw:.0f} kW (8.0%), "
        f"total UPS = {it_kw + pump_kw + fan_kw:,.0f} kW"
    )

    print(
        "\n== 4. Staged load shedding vs constant load (100 racks x 10 kW = 1,000 kW hall)"
    )
    c_hall = c_eff * HALL_RACKS
    for label, lim in (
        ("28 C (T1)", 28.0),
        ("32 C (ASHRAE A1)", 32.0),
        ("35 C (ASHRAE A2)", 35.0),
        ("40 C (T5 cutoff)", 40.0),
        ("42 C (BMC Caution)", 42.0),
        ("47 C (BMC Critical/Fatal)", 47.0),
    ):
        m = minutes_to_threshold(1000.0, c_hall, 22.0, lim)
        print(
            f"  no-shedding constant 1,000 kW -> {label:<26}: {m:5.2f} min ({m * 60:5.1f} s)"
        )

    trace = simulate_staged_shedding(c_hall, 22.0)
    print("  4-stage orderly shedding trace:")
    for name, sec, temp, next_p in trace:
        print(
            f"    t = {sec:6.1f} s ({sec / 60:5.2f} min) | T = {temp:5.2f} C | {name:<28} -> P = {next_p:5.0f} kW"
        )

    base_40 = minutes_to_threshold(1000.0, c_hall, 22.0, 40.0)
    shed_40 = trace[-1][1] / 60.0
    print(
        f"  time to 40 C extended from {base_40:.1f} min to {shed_40:.1f} min ({shed_40 / base_40:.1f}x)"
    )

    sample_mins = [0, 2, 4, 6, 8, 10, 12, 15, 20, 25, 30]
    shed_pts = dict(sample_curve(trace, sample_mins))
    print("  sampled curves (min -> no-shedding C | staged-shedding C):")
    for m in sample_mins:
        t_noshed = min(47.0, 22.0 + (1000.0 * m * 60.0) / c_hall)
        print(
            f"    {m:>2} min: no-shed = {t_noshed:5.1f} C | staged = {shed_pts[m]:5.1f} C"
        )

    print("\n== 5. Re-cooling shock check & public outage timeline durations")
    tui_drop_rate = 13.0 / 4.0
    ashrae_15m_avg_rate = 5.0 / 15.0
    print(
        f"  TUI809 measured re-cool: -13 C in 4 min ({tui_drop_rate:.2f} C/min), "
        f"{13.0 / 5.0:.1f}x ASHRAE 5 C/15-min window ({ashrae_15m_avg_rate:.2f} C/min avg)"
    )

    print("  Google Cloud europe-west4-a (2026-07-15 PST):")
    print(
        f"    16:24 -> 16:32 first NetApp temp/switch alert: {minutes_between(15, 16, 24, 15, 16, 32)} min"
    )
    print(
        f"    16:24 -> 17:05 switch >60 C alert: {minutes_between(15, 16, 24, 15, 17, 5)} min"
    )
    print(
        f"    16:24 -> 17:32 6 NetApp clusters auto-shutdown: {minutes_between(15, 16, 24, 15, 17, 32)} min"
    )
    print(
        f"    16:24 -> 18:29 hall reached 44 C: {minutes_between(15, 16, 24, 15, 18, 29)} min"
    )
    print(
        f"    16:24 -> 19:55 reachable devices shut down: {minutes_between(15, 16, 24, 15, 19, 55)} min"
    )
    print(
        f"    16:24 -> 21:05 cooling restored: {minutes_between(15, 16, 24, 15, 21, 5)} min"
    )
    print(
        f"    21:05 -> 08:42 (+1d) post-cooling BMS recovery: {minutes_between(15, 21, 5, 16, 8, 42)} min"
    )

    print("  AWS ap-northeast-1 (2019-08-23 JST):")
    print(
        f"    12:36 -> 13:21 control-plane/RunInstances impact: {minutes_between(23, 12, 36, 23, 13, 21)} min"
    )
    print(
        f"    12:36 -> 15:21 cooling restored: {minutes_between(23, 12, 36, 23, 15, 21)} min"
    )
    print(
        f"    15:21 -> 18:30 post-cooling majority restore: {minutes_between(23, 15, 21, 23, 18, 30)} min"
    )
    print(
        f"    12:36 -> 18:30 total core impact: {minutes_between(23, 12, 36, 23, 18, 30)} min"
    )

    print("  Azure East US 2 NMB2-ND0 (2022-06-07 UTC):")
    print(
        f"    02:41 -> 14:30 total incident window: {minutes_between(7, 2, 41, 7, 14, 30)} min"
    )


if __name__ == "__main__":
    main()
