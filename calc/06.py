"""Reproducible engineering calculations for FAC-06 (Chillers, Cooling Towers & Heatwaves).

Standard library only. Every derived number cited in book/06-chillers-heatwave.md and
figures/06-chillers-heatwave/*.json is computed and printed by this script.

Primary sources & formulas:
  1. Chilled-water heat balance: Q = m_dot * c_p * delta_T_w
     c_p = 4.184 kJ/(kg*K), 1 RT = 3.516853 kW (NIST SP 811 Appendix B.9).
     Deficit flow mixing in primary-secondary loops: Trane APP-PRC006B-EN (2024).
  2. Waterside economizer (PFHX) wet-bulb thresholds:
     Schneider Electric White Paper 132 (2012) & ASHRAE Handbook HVAC Systems Ch. 40 (2016).
  3. Cooling tower evaporation, blowdown, and makeup water vs Cycles of Concentration (COC):
     ASHRAE Ch. 40 (1% evaporation per 12.5 F = 6.944 K range) & U.S. DOE FEMP BMP #10:
     COC = Makeup / Blowdown (neglecting drift), Blowdown = E / (COC - 1), Makeup = E + B.
     Uptime Institute Tier Standard: Topology §2.8 (12-hour on-site makeup water storage).
  4. Carnot & real chiller COP vs condensing lift, plus verified OEM SI derating curve:
     YORK YCAL0046EE (Form 150.67-EG1, 2015, 60 Hz, SI table at LCWT = 7.0 C and 9.0 C).
  5. N+1 chiller redundancy erosion under high ambient temperatures:
     Uptime Institute Tier Standard §2.6 / §3.2 & Daniel Bizo (2022).
  6. Weather exceedance hours & public incident timelines:
     NOAA NCEI EGLL (1988-2017), UK Met Office (2022), Google Cloud fmEL9i2fArADKawkZAa2,
     Oracle UK South (2022-07-19/20), Microsoft Azure VVTQ-J98 (2023-08-30).
"""

from __future__ import annotations

from datetime import datetime, timedelta

CP_WATER_KJ_PER_KG_K = 4.184  # NIST SP 811 thermochemical calorie definition
RHO_WATER_KG_PER_M3 = 999.7  # Water density near 10 C (kg/m^3)
KW_PER_TON_REFRIG = 3.516853  # NIST SP 811 Appendix B.9: 1 RT = 3,516.853 W
HOURS_PER_YEAR = 8760.0


def chilled_water_heat_balance() -> None:
    """Compute chilled-water flow, pump affinity scaling, and low-Delta-T deficit mixing."""
    print("=== 1. Chilled-Water Flow & Heat Balance (Q = m_dot * c_p * dT_w) ===")
    q_kw = 10_000.0  # 10 MW cooling load (illustrative plant scale)
    q_rt = q_kw / KW_PER_TON_REFRIG
    print(f"Plant load: {q_kw:,.0f} kW = {q_rt:,.1f} RT")

    regimes = [
        ("Legacy 7/12 C", 7.0, 12.0),
        ("Modern 12/20 C", 12.0, 20.0),
        ("Warm-water 15/25 C", 15.0, 25.0),
    ]
    base_mdot = q_kw / (CP_WATER_KJ_PER_KG_K * (12.0 - 7.0))
    for label, t_sup, t_ret in regimes:
        dt = t_ret - t_sup
        mdot_kg_s = q_kw / (CP_WATER_KJ_PER_KG_K * dt)
        vol_m3_h = (mdot_kg_s * 3600.0) / RHO_WATER_KG_PER_M3
        flow_ratio = mdot_kg_s / base_mdot
        pump_power_ratio = flow_ratio**3  # Affinity law P ~ Q^3 on identical piping
        print(
            f"  {label:20s}: dT={dt:4.1f} K | m_dot={mdot_kg_s:6.1f} kg/s | "
            f"V_dot={vol_m3_h:7.1f} m^3/h | flow={flow_ratio * 100:5.1f}% | "
            f"ideal pump P={pump_power_ratio * 100:5.1f}%"
        )

    # Low-Delta-T syndrome in a 5-chiller (4+1, 2,500 kW each at dT=8 K) primary-secondary plant
    n_chillers_total = 5
    q_chiller_nom_kw = 2500.0
    dt_design = 8.0
    t_chws_design = 12.0
    mdot_chiller_design = q_chiller_nom_kw / (CP_WATER_KJ_PER_KG_K * dt_design)

    dt_degraded = (
        4.4  # Return drops from 20.0 C to 16.4 C due to fouled coils / wide-open valves
    )
    t_chwr_degraded = t_chws_design + dt_degraded
    mdot_sec_degraded = q_kw / (CP_WATER_KJ_PER_KG_K * dt_degraded)
    mdot_pri_all5 = n_chillers_total * mdot_chiller_design
    mdot_bypass_deficit = mdot_sec_degraded - mdot_pri_all5
    t_sec_supply_mixed = (
        mdot_pri_all5 * t_chws_design + mdot_bypass_deficit * t_chwr_degraded
    ) / mdot_sec_degraded
    q_per_chiller_actual = mdot_chiller_design * CP_WATER_KJ_PER_KG_K * dt_degraded
    chiller_thermal_load_pct = (q_per_chiller_actual / q_chiller_nom_kw) * 100.0

    print(
        "  Low-Delta-T syndrome (5 x 2,500 kW primary-secondary plant, dT design 8.0 K -> 4.4 K):"
    )
    print(
        f"    Design per-chiller flow = {mdot_chiller_design:.2f} kg/s; "
        f"all 5 primary pumps = {mdot_pri_all5:.1f} kg/s"
    )
    print(
        f"    Secondary demand at dT=4.4 K = {mdot_sec_degraded:.1f} kg/s -> "
        f"decoupler deficit reverse flow = {mdot_bypass_deficit:.1f} kg/s"
    )
    print(
        f"    Mixed secondary supply = {t_sec_supply_mixed:.2f} C (+{t_sec_supply_mixed - t_chws_design:.2f} K); "
        f"each chiller thermal load = {q_per_chiller_actual:.0f} kW ({chiller_thermal_load_pct:.1f}%)"
    )


def waterside_economizer_thresholds() -> None:
    """Compute wet-bulb switchover points for PFHX waterside economizer."""
    print("\n=== 2. Waterside Economizer (PFHX) Wet-Bulb Thresholds ===")
    ct_approach_k = (
        2.8  # ASHRAE Ch. 40: 4-5 F (2.2-2.8 K) typical cooling tower approach
    )
    pfhx_approach_k = 1.5  # Plate-and-frame HX approach temperature difference
    total_approach_k = ct_approach_k + pfhx_approach_k

    for label, t_sup, t_ret in [
        ("Legacy 7/12 C", 7.0, 12.0),
        ("Standard 10/18 C", 10.0, 18.0),
        ("Elevated 15/23 C", 15.0, 23.0),
    ]:
        wb_full = t_sup - total_approach_k
        wb_partial = t_ret - total_approach_k
        print(
            f"  {label:18s}: total approach={total_approach_k:.1f} K | "
            f"100% free cooling T_wb <= {wb_full:4.1f} C | "
            f"partial pre-cooling T_wb < {wb_partial:4.1f} C"
        )


def cooling_tower_water_balance() -> None:
    """Compute evaporation, blowdown, makeup water, and 12h storage across COC values."""
    print("\n=== 3. Cooling Tower Evaporation, COC, Blowdown & Makeup Water ===")
    q_it_kw = 10_000.0
    cop_wc = 5.5
    q_cond_kw = q_it_kw * (1.0 + 1.0 / cop_wc)

    # ASHRAE Ch. 40 rule of thumb: 1% of condenser water flow evaporates per 12.5 F (6.9444 K) range
    range_1pct_k = 12.5 * 5.0 / 9.0  # 6.9444 K
    evap_kg_s = 0.01 * (q_cond_kw / (CP_WATER_KJ_PER_KG_K * range_1pct_k))
    evap_m3_h = (evap_kg_s * 3600.0) / RHO_WATER_KG_PER_M3
    # Pure latent upper bound at h_fg = 2,430 kJ/kg (~30 C)
    evap_latent_max_m3_h = (q_cond_kw / 2430.0) * 3600.0 / RHO_WATER_KG_PER_M3

    print(
        f"IT load = {q_it_kw:,.0f} kW, COP = {cop_wc:.1f} -> Q_cond = {q_cond_kw:,.1f} kW\n"
        f"Evaporation rate (ASHRAE 1% per 6.94 K) = {evap_kg_s:.3f} kg/s = {evap_m3_h:.2f} m^3/h "
        f"(100% latent bound = {evap_latent_max_m3_h:.2f} m^3/h)"
    )

    cocs = [2.0, 3.0, 4.0, 5.0, 6.0, 8.0]
    m_coc3 = evap_m3_h * 3.0 / (3.0 - 1.0)
    b_coc3 = evap_m3_h / (3.0 - 1.0)
    for coc in cocs:
        blowdown_m3_h = evap_m3_h / (coc - 1.0)
        makeup_m3_h = evap_m3_h + blowdown_m3_h
        makeup_m3_day = makeup_m3_h * 24.0
        storage_12h_m3 = makeup_m3_h * 12.0
        wue_l_per_kwh = (makeup_m3_h * 1000.0) / q_it_kw
        dm_vs_3 = (makeup_m3_h - m_coc3) / m_coc3 * 100.0
        db_vs_3 = (blowdown_m3_h - b_coc3) / b_coc3 * 100.0
        print(
            f"  COC={coc:3.1f}: Blowdown={blowdown_m3_h:5.2f} m^3/h ({db_vs_3:+6.1f}% vs COC=3) | "
            f"Makeup={makeup_m3_h:5.2f} m^3/h ({dm_vs_3:+5.1f}% vs COC=3, {makeup_m3_day:5.1f} m^3/d) | "
            f"12h tank={storage_12h_m3:5.1f} m^3 | tower WUE={wue_l_per_kwh:.2f} L/kWh"
        )
    tank_coc3_m3 = m_coc3 * 12.0
    stuck_blowdown_m3_h = 18.31
    total_loss_m3_h = evap_m3_h + stuck_blowdown_m3_h
    drain_hours = tank_coc3_m3 / total_loss_m3_h
    print(
        f"  Illustrative stuck blowdown ({stuck_blowdown_m3_h:.2f} m^3/h) + evap ({evap_m3_h:.2f} m^3/h) = "
        f"{total_loss_m3_h:.2f} m^3/h -> drains {tank_coc3_m3:.1f} m^3 tank in {drain_hours:.2f} h"
    )


def compressor_cop_and_oem_derating() -> None:
    """Compute Carnot/real COP vs condensing lift and verify YORK YCAL0046EE SI table."""
    print("\n=== 4. Chiller COP vs Condensing Lift & Verified OEM SI Derating ===")
    t_evap_c = 4.0
    t_evap_k = t_evap_c + 273.15
    eta_mech = (
        0.62  # Illustrative Carnot efficiency factor for centrifugal/screw comparison
    )

    cases = [
        ("Water-cooled @ T_wb=21 C (T_cond=32 C)", 32.0),
        ("Water-cooled @ T_wb=23 C (T_cond=34 C)", 34.0),
        ("Air-cooled @ T_db=25 C (T_cond=37 C)", 37.0),
        ("Air-cooled @ T_db=35 C (T_cond=47 C)", 47.0),
        ("Air-cooled @ T_db=45 C (T_cond=57 C)", 57.0),
    ]
    for label, t_cond_c in cases:
        lift_k = t_cond_c - t_evap_c
        cop_carnot = t_evap_k / lift_k
        cop_est = eta_mech * cop_carnot
        kw_per_rt = KW_PER_TON_REFRIG / cop_est
        print(
            f"  {label:40s}: lift={lift_k:4.1f} K | Carnot={cop_carnot:4.2f} | "
            f"eta*Carnot={cop_est:4.2f} ({kw_per_rt:.2f} kW/RT)"
        )

    # Verified YORK YCAL0046EE SI catalog values (Form 150.67-EG1, 2015)
    ycal_lcwt7 = [
        (25, 154.5, 33.6, 3.9),
        (30, 147.7, 37.1, 3.5),
        (35, 140.1, 41.1, 3.0),
        (40, 131.9, 45.7, 2.6),
        (45, 122.9, 51.0, 2.2),
        (50, 113.2, 56.9, 1.8),
    ]
    q35 = 140.1
    p35 = 41.1
    print("  YORK YCAL0046EE SI Ratings (LCWT = 7.0 C):")
    for t_amb, q_cap, p_comp, unit_cop in ycal_lcwt7:
        q_pct = q_cap / q35 * 100.0
        p_pct = p_comp / p35 * 100.0
        print(
            f"    Ambient {t_amb:2d} C: Q={q_cap:5.1f} kW ({q_pct:5.1f}% of 35 C) | "
            f"P_comp={p_comp:4.1f} kW ({p_pct:5.1f}% of 35 C) | Unit COP={unit_cop:.1f}"
        )
    # Stage-unloading cliff at LCWT = 9.0 C in YCAL0046EE SI table:
    # 35 C -> 149.1 kW, 45 C -> 131.3 kW, 50 C -> 91.7 kW
    print(
        f"  YCAL0046EE stage-unloading at LCWT=9.0 C: 35 C=149.1 kW, 45 C=131.3 kW, "
        f"50 C=91.7 kW ({91.7 / 149.1 * 100:.1f}% of 35 C, {91.7 / 131.3 * 100 - 100:.1f}% step vs 45 C)"
    )


def n_plus_1_derating_redundancy_loss() -> None:
    """Compute N+1 redundancy margin and surviving load ratio under high-ambient derating."""
    print(
        "\n=== 5. N+1 Chiller Redundancy Erosion Under Extreme Heat (Illustrative 5+1 Plant) ==="
    )
    n_total = 6  # 5 + 1 air-cooled chillers, each 1,000 kW nominal at 35 C
    q_unit_35 = 1000.0
    q_load = (
        4600.0  # 92.0% of N=5 nominal capacity (5,000 kW), 76.7% of 6,000 kW installed
    )

    # Retention ratios mapped from YCAL0046EE LCWT=7 C (35->50 C) + stage-unload case (61.5%)
    scenarios = [
        ("25 C mild", 154.5 / 140.1),
        ("30 C warm", 147.7 / 140.1),
        ("35 C nominal (95 F)", 1.000),
        ("40 C heatwave", 131.9 / 140.1),
        ("45 C roof microclimate", 122.9 / 140.1),
        ("50 C w/ High Ambient Kit", 113.2 / 140.1),
        ("50 C stage-unloaded", 91.7 / 149.1),
    ]
    for label, ratio in scenarios:
        q_unit = round(q_unit_35 * ratio, 1)
        cap_6 = n_total * q_unit
        cap_5 = (n_total - 1) * q_unit
        cap_4 = (n_total - 2) * q_unit
        load_6_pct = q_load / cap_6 * 100.0
        load_5_pct = q_load / cap_5 * 100.0
        load_4_pct = q_load / cap_4 * 100.0
        print(
            f"  {label:26s}: unit={q_unit:6.1f} kW | 6-unit={cap_6:6.0f} kW (load {load_6_pct:5.1f}%) | "
            f"5-unit (1 trip)={cap_5:6.0f} kW (load {load_5_pct:5.1f}%) | "
            f"4-unit (2 trip)={cap_4:6.0f} kW (load {load_4_pct:5.1f}%)"
        )


def weather_and_incident_timelines() -> None:
    """Verify annual exceedance hours and exact timestamps of the three public incidents."""
    print("\n=== 6. ASHRAE Exceedance Hours & Verified Public Incident Durations ===")
    for pct in (0.4, 1.0, 2.0):
        hrs = HOURS_PER_YEAR * (pct / 100.0)
        print(f"  ASHRAE {pct:.1f}% annual exceedance = {hrs:.1f} hours/year")

    # London Heathrow (EGLL) NOAA 1988-2017 vs 2022-07-19 Met Office
    egll_04_db = 28.0
    egll_10_db = 26.0
    egll_20_db = 24.0
    egll_med_ext_db = 31.0
    egll_04_wb = 21.0
    heathrow_2022_db = 40.2
    coningsby_2022_db = 40.3
    print(
        f"  London Heathrow (EGLL): 2.0% DB={egll_20_db:.0f} C, 1.0% DB={egll_10_db:.0f} C, "
        f"0.4% DB={egll_04_db:.0f} C, Median Extreme={egll_med_ext_db:.0f} C, 0.4% WB={egll_04_wb:.0f} C\n"
        f"  2022-07-19 observed: Heathrow={heathrow_2022_db:.1f} C (+{heathrow_2022_db - egll_04_db:.1f} K vs 0.4% DB), "
        f"Coningsby={coningsby_2022_db:.1f} C"
    )

    fmt = "%Y-%m-%d %H:%M"
    # 1) Google Cloud europe-west2-a (all PDT, UTC-7)
    g_start = datetime.strptime("2022-07-19 06:33", fmt)
    g_gcs_s = datetime.strptime("2022-07-19 07:18", fmt)
    g_pvm = datetime.strptime("2022-07-19 08:06", fmt)
    g_gcs_e = datetime.strptime("2022-07-19 08:54", fmt)
    g_off = datetime.strptime("2022-07-19 10:05", fmt)
    g_route_fix = datetime.strptime("2022-07-19 12:35", fmt)
    g_cool_ok = datetime.strptime("2022-07-19 14:13", fmt)
    g_svc_ok = datetime.strptime("2022-07-20 04:28", fmt)
    g_end = datetime.strptime("2022-07-20 21:20", fmt)

    def hm(td: timedelta) -> str:
        total_m = int(td.total_seconds() // 60)
        return f"{total_m} min ({total_m // 60} h {total_m % 60:02d} min)"

    print("  Google Cloud europe-west2-a (2022-07-19 PDT):")
    print(f"    06:33 -> 08:06 PVM 42% shed:       {hm(g_pvm - g_start)}")
    print(f"    07:18 -> 08:54 GCS ~86% ReadObj:   {hm(g_gcs_e - g_gcs_s)}")
    print(f"    06:33 -> 10:05 server power-down:  {hm(g_off - g_start)}")
    print(f"    10:05 -> 12:35 routing fix:        {hm(g_route_fix - g_off)}")
    print(f"    10:05 -> 14:13 cooling & power OK: {hm(g_cool_ok - g_off)}")
    print(f"    10:05 -> 04:28 (+1d) svc restored: {hm(g_svc_ok - g_off)}")
    print(f"    10:05 -> 21:20 (+1d) full close:   {hm(g_end - g_off)}")
    print(f"    06:33 -> 21:20 (+1d) total span:   {hm(g_end - g_start)}")

    # 2) Oracle Cloud UK South (UTC)
    o_start = datetime.strptime("2022-07-19 13:10", fmt)
    o_end = datetime.strptime("2022-07-20 11:00", fmt)
    print(
        f"  Oracle UK South (2022-07-19 UTC): 13:10 -> 11:00 (+1d) = {hm(o_end - o_start)}"
    )

    # 3) Microsoft Azure Australia East (2023-08-30 UTC, Tracking ID VVTQ-J98)
    a_sag = datetime.strptime("2023-08-30 08:41", fmt)
    a_13fail = datetime.strptime("2023-08-30 08:43", fmt)
    a_reset = datetime.strptime("2023-08-30 09:09", fmt)
    a_inhibit = datetime.strptime("2023-08-30 09:45", fmt)
    a_therm = datetime.strptime("2023-08-30 10:30", fmt)
    a_manshut = datetime.strptime("2023-08-30 11:34", fmt)
    a_restart = datetime.strptime("2023-08-30 12:12", fmt)
    a_norm = datetime.strptime("2023-08-30 13:30", fmt)
    a_pwr = datetime.strptime("2023-08-30 15:10", fmt)
    a_vm100 = datetime.strptime("2023-08-31 05:00", fmt)
    a_stg = datetime.strptime("2023-09-01 06:40", fmt)
    a_sql = datetime.strptime("2023-09-03 20:00", fmt)

    print("  Microsoft Azure Australia East (2023-08-30 UTC, VVTQ-J98):")
    print(f"    08:41 -> 08:43 13 chillers no auto-restart: {hm(a_13fail - a_sag)}")
    print(f"    08:41 -> 09:09 manual resets start:  {hm(a_reset - a_sag)}")
    print(f"    08:41 -> 09:45 final 5 chillers inhibited:  {hm(a_inhibit - a_sag)}")
    print(f"    08:41 -> 10:30 IT auto thermal shutdown:    {hm(a_therm - a_sag)}")
    print(f"    08:41 -> 11:34 manual hall shutdown start:  {hm(a_manshut - a_sag)}")
    print(
        f"    11:34 -> 12:12 loop cooled & 5 restarted:   {hm(a_restart - a_manshut)} (from sag: {hm(a_restart - a_sag)})"
    )
    print(f"    12:12 -> 13:30 hall temps normalized:       {hm(a_norm - a_restart)}")
    print(f"    08:41 -> 15:10 all hardware repowered:      {hm(a_pwr - a_sag)}")
    print(f"    08:41 -> 05:00 (+1d) 100% VMs recovered:    {hm(a_vm100 - a_sag)}")
    print(f"    08:41 -> 06:40 (+2d) std storage recovered: {hm(a_stg - a_sag)}")
    print(
        f"    08:41 -> 20:00 (+4d) SQL tenant evacuated:  {hm(a_sql - a_sag)} (from 10:30: {hm(a_sql - a_therm)})"
    )


if __name__ == "__main__":
    chilled_water_heat_balance()
    waterside_economizer_thresholds()
    cooling_tower_water_balance()
    compressor_cop_and_oem_derating()
    n_plus_1_derating_redundancy_loss()
    weather_and_incident_timelines()
