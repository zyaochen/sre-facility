#!/usr/bin/env python3
"""FAC-05 reproducible arithmetic: sensible heat airflow, bypass & recirculation,
server fan cubic affinity penalty, PUE categories & part-load sensitivity, incident timelines.

Every calculated number used in book/05-air-cooling-airflow.md or its figures is printed here.
Standard library only. Values marked "illustrative" are assumed parameters, not measurements.

  python3 calc/05.py
"""

import math
from datetime import datetime

RHO_SEA_LEVEL = 1.20  # kg/m^3, dry air near 20-24 C at sea level (101.325 kPa)
CP_AIR = 1.005  # kJ/(kg*K), specific heat of dry air at constant pressure
M3S_TO_M3H = 3600.0
M3S_TO_CFM = 2118.880003


def airflow_for_heat_load(power_kw, delta_t_c, rho=RHO_SEA_LEVEL, cp=CP_AIR):
    """Volumetric airflow Q required to remove sensible heat P at temperature rise delta_t_c.

    Formula: Q = P / (rho * cp * delta_T), with P in kW, rho in kg/m^3, cp in kJ/(kg*K),
    giving Q in m^3/s. Returns (m^3/s, m^3/h, CFM).
    Source: fundamental sensible heat balance; cf. ASHRAE TC 9.9 & Schneider WP 156.
    """
    q_m3s = power_kw / (rho * cp * delta_t_c)
    return q_m3s, q_m3s * M3S_TO_M3H, q_m3s * M3S_TO_CFM


def air_density_at_altitude(altitude_m, rho0=RHO_SEA_LEVEL):
    """Barometric approximation of air density vs elevation (standard atmosphere).

    Formula: rho(h) = rho0 * (1 - 2.25577e-5 * h) ** 4.25588.
    Explains ASHRAE TC 9.9 Note e altitude derating above 900 m.
    """
    return rho0 * ((1.0 - 2.25577e-5 * altitude_m) ** 4.25588)


def ashrae_derated_max_temp(class_name, altitude_m):
    """Maximum allowable dry-bulb temperature (C) at elevation per ASHRAE TC 9.9 (2021) Notes.

    Table 2.1 Note e & Table 2.2 Note e: above 900 m, derate max allowable dry-bulb by
    1 C/300 m (A1, A2), 1 C/175 m (A3), 1 C/125 m (A4), 1 C/500 m (H1).
    """
    specs = {
        "A1": (32.0, 300.0),
        "A2": (35.0, 300.0),
        "A3": (40.0, 175.0),
        "A4": (45.0, 125.0),
        "H1": (25.0, 500.0),
    }
    base_max, meters_per_c = specs[class_name]
    if altitude_m <= 900.0:
        return base_max
    return base_max - (altitude_m - 900.0) / meters_per_c


def bypass_amplification(q_it_m3h, beta, t_sup_c, delta_t_it_c):
    """Effect of bypass fraction beta = Q_bypass / Q_supply on required supply flow and return T.

    Only (1 - beta) * Q_supply passes through IT equipment (zero recirculation case):
      Q_supply = Q_IT / (1 - beta), amplification = 1 / (1 - beta)
      RTI = delta_T_AHU / delta_T_IT = 1 - beta
      T_return = T_sup + (1 - beta) * delta_T_IT
      Fan shaft power multiplier (fixed resistance curve, P ~ Q^3) = 1 / (1 - beta)^3
    Sources: Herrlin 2010 (LBNL-3994E, RTI & Bypass Ratio); Schneider WP 135.
    """
    amp = 1.0 / (1.0 - beta)
    q_sup = q_it_m3h * amp
    rti = (1.0 - beta) * 100.0
    t_ret = t_sup_c + (1.0 - beta) * delta_t_it_c
    fan_mult = amp**3
    return q_sup, amp, rti, t_ret, fan_mult


def inlet_temp_from_shi(t_sup_c, delta_t_srv_c, shi):
    """Steady-state rack/server inlet temperature under Supply Heat Index (SHI).

    Definition (Sharma et al. 2002; Herrlin 2010):
      SHI = (T_in - T_sup) / (T_out - T_sup), with T_out = T_in + delta_T_srv.
    Rearranging gives:
      T_in = T_sup + (SHI / (1 - SHI)) * delta_T_srv.
    Equivalently, if local exhaust recirculation fraction is r = Q_recirc / Q_intake, r = SHI.
    """
    return t_sup_c + (shi / (1.0 - shi)) * delta_t_srv_c


def rci_hi(intakes_c, t_max_rec=27.0, t_max_all=32.0):
    """Rack Cooling Index (high end) RCI_HI [%] and over-allowable flag (Herrlin 2005 / 2010).

    Formula:
      RCI_HI = [1 - sum_{T_x > T_max_rec}(T_x - T_max_rec) / (n * (T_max_all - T_max_rec))] * 100%
    Flag '*' is appended when at least one intake exceeds T_max_all.
    """
    n = len(intakes_c)
    over_rec = sum(max(0.0, t - t_max_rec) for t in intakes_c)
    max_over = n * (t_max_all - t_max_rec)
    val = (1.0 - over_rec / max_over) * 100.0
    flagged = any(t > t_max_all for t in intakes_c)
    return val, flagged


def fan_affinity_power_ratio(speed_ratio):
    """Fan affinity law: airflow ~ N, static pressure ~ N^2, shaft power ~ N^3.

    Source: LBNL Best Practices Guide (2025), Section 3.1.
    """
    return speed_ratio, speed_ratio**2, speed_ratio**3


def server_and_facility_power_vs_inlet(
    t_in_c,
    n_servers=1000,
    p_comp_20c_w=480.0,
    leakage_w_per_c=0.9,
    fan_min_pwm=0.40,
    fan_min_power_w=20.0,
    t_knee_c=25.0,
    pwm_slope_per_c=0.05,
    elec_loss_frac=0.10,
):
    """Illustrative server + cooling + electrical model showing the fan cubic penalty & PUE paradox.

    Grounded in qualitative/quantitative findings of Moss & Bean (Dell / Schneider WP 138):
    - Non-fan server power rises by 0.9 W/C from silicon leakage (WP 138 measured <0.9 W/C).
    - Server fan bank stays at 40 % PWM (20 W) up to T_knee = 25 C (WP 138: fans speed up >=25 C),
      then ramps at 5 percentage points of PWM per C up to 100 % PWM (312.5 W via cubic law).
    - Facility cooling COP improves linearly with warmer supply/inlet temperature:
      COP(T_in) = 3.2 + 0.12 * (T_in - 18) (illustrative mechanical cooling plant).
    - Electrical distribution loss = 10 % of total IT input power (illustrative).
    """
    if t_in_c <= t_knee_c:
        pwm = fan_min_pwm
    else:
        pwm = min(1.0, fan_min_pwm + pwm_slope_per_c * (t_in_c - t_knee_c))
    p_fan_w = fan_min_power_w * ((pwm / fan_min_pwm) ** 3)
    p_leak_w = leakage_w_per_c * (t_in_c - 20.0)
    p_srv_w = p_comp_20c_w + p_leak_w + p_fan_w

    p_it_kw = n_servers * p_srv_w / 1000.0
    cop = 3.2 + 0.12 * (t_in_c - 18.0)
    p_cool_kw = p_it_kw / cop
    p_elec_kw = p_it_kw * elec_loss_frac
    p_tot_kw = p_it_kw + p_cool_kw + p_elec_kw
    pue = p_tot_kw / p_it_kw
    return {
        "t_in_c": t_in_c,
        "pwm_pct": pwm * 100.0,
        "p_fan_w": p_fan_w,
        "p_srv_w": p_srv_w,
        "p_it_kw": p_it_kw,
        "cop": cop,
        "p_cool_kw": p_cool_kw,
        "p_elec_kw": p_elec_kw,
        "p_tot_kw": p_tot_kw,
        "pue": pue,
    }


def pue_categories_comparison(
    it_input_kw=1000.0,
    rack_ancillary_and_branch_loss_kw=20.0,
    pdu_xfmr_sts_loss_kw=31.5,
    ups_and_mv_loss_kw=69.3,
    crah_fan_kw=45.0,
    central_chiller_plant_kw=215.0,
    lighting_bms_kw=19.2,
    summer_extra_chiller_kw=140.0,
    winter_saved_chiller_kw=140.0,
):
    """Compare PUE Category 0, 1, 2, 3 and room-only pPUE on the exact same facility (illustrative).

    Category definitions from Data Center Metrics Task Force (2011) & The Green Grid WP#49 (2012):
    - Category 3: 12-month kWh, IT measured at IT equipment input (1,000.0 kW).
    - Category 2: 12-month kWh, IT measured at floor PDU output (1,020.0 kW).
    - Category 1: 12-month kWh, IT measured at UPS output (1,051.5 kW).
    - Category 0: Peak kW demand reading, IT at UPS output vs peak total facility kW.
    - Hall pPUE: Partial boundary around IT hall + PDU + CRAH fans (omitting central plant & UPS/MV).
    """
    pdu_out_kw = it_input_kw + rack_ancillary_and_branch_loss_kw
    ups_out_kw = pdu_out_kw + pdu_xfmr_sts_loss_kw
    total_annual_avg_kw = (
        ups_out_kw
        + ups_and_mv_loss_kw
        + crah_fan_kw
        + central_chiller_plant_kw
        + lighting_bms_kw
    )
    total_summer_peak_kw = total_annual_avg_kw + summer_extra_chiller_kw
    total_winter_snap_kw = total_annual_avg_kw - winter_saved_chiller_kw
    hall_zone_kw = ups_out_kw + crah_fan_kw

    return {
        "it_cat3_kw": it_input_kw,
        "it_cat2_kw": pdu_out_kw,
        "it_cat1_kw": ups_out_kw,
        "elec_loss_total_kw": rack_ancillary_and_branch_loss_kw
        + pdu_xfmr_sts_loss_kw
        + ups_and_mv_loss_kw,
        "cooling_total_kw": crah_fan_kw + central_chiller_plant_kw,
        "total_annual_avg_kw": total_annual_avg_kw,
        "pue_cat3": total_annual_avg_kw / it_input_kw,
        "pue_cat2": total_annual_avg_kw / pdu_out_kw,
        "pue_cat1": total_annual_avg_kw / ups_out_kw,
        "pue_cat0_summer": total_summer_peak_kw / ups_out_kw,
        "pue_winter_snap": total_winter_snap_kw / ups_out_kw,
        "ppue_hall": hall_zone_kw / it_input_kw,
    }


def part_load_pue(it_load_kw, fixed_overhead_kw=150.0, prop_overhead_ratio=0.25):
    """PUE as a function of IT load when facility has fixed no-load losses (illustrative).

    Formula: PUE(P_IT) = 1 + prop_overhead_ratio + fixed_overhead_kw / P_IT.
    Source of fixed vs proportional loss decomposition: Schneider WP 135 & Green Grid WP#49.
    """
    total_kw = it_load_kw * (1.0 + prop_overhead_ratio) + fixed_overhead_kw
    return total_kw, total_kw / it_load_kw


def dew_point_magnus(temp_c, rh_pct):
    """Magnus-Tetens approximation of dew-point temperature (C) from dry-bulb T (C) and RH (%)."""
    a, b = 17.625, 243.04
    gamma = math.log(rh_pct / 100.0) + (a * temp_c) / (b + temp_c)
    return (b * gamma) / (a - gamma)


def minutes_between(t0, t1):
    """Minutes between two 'YYYY-MM-DD HH:MM' timestamps in the same time zone."""
    fmt = "%Y-%m-%d %H:%M"
    return (
        datetime.strptime(t1, fmt) - datetime.strptime(t0, fmt)
    ).total_seconds() / 60.0


def main():
    print("== 1. Sensible heat airflow equation Q = P / (rho * cp * delta_T)")
    print(
        f"  sea-level constants: rho = {RHO_SEA_LEVEL:.2f} kg/m^3, cp = {CP_AIR:.3f} kJ/(kg*K), rho*cp = {RHO_SEA_LEVEL * CP_AIR:.3f} kJ/(m^3*K)"
    )
    for p_kw, dt_c in [(5, 12), (10, 10), (10, 12), (10, 15), (20, 12), (40, 15)]:
        q_s, q_h, q_cfm = airflow_for_heat_load(p_kw, dt_c)
        print(
            f"  P = {p_kw:2d} kW, dT = {dt_c:2d} C -> "
            f"{q_s:.3f} m^3/s = {q_h:.0f} m^3/h = {q_cfm:.0f} CFM ({q_cfm / p_kw:.1f} CFM/kW)"
        )

    print("== 2. Altitude effect on air density and ASHRAE allowable dry-bulb derating")
    for alt in [0, 900, 1500, 1800, 2400]:
        rho_h = air_density_at_altitude(alt)
        _, q_h, q_cfm = airflow_for_heat_load(10, 12, rho=rho_h)
        a1_max = ashrae_derated_max_temp("A1", alt)
        a3_max = ashrae_derated_max_temp("A3", alt)
        h1_max = ashrae_derated_max_temp("H1", alt)
        print(
            f"  {alt:4d} m: rho = {rho_h:.3f} kg/m^3, 10 kW @ 12 C needs {q_h:.0f} m^3/h ({q_cfm:.0f} CFM), "
            f"max allowable A1={a1_max:.1f} C, A3={a3_max:.1f} C, H1={h1_max:.1f} C"
        )

    print(
        "== 3. Bypass fraction beta amplification (illustrative: 10 kW rack @ dT=12 C, T_sup=20 C)"
    )
    _, q_it_10kw, _ = airflow_for_heat_load(10, 12)
    for beta in [0.0, 0.05, 0.25, 0.40, 0.50, 0.632]:
        q_sup, amp, rti, t_ret, fan_mult = bypass_amplification(
            q_it_10kw, beta, 20.0, 12.0
        )
        print(
            f"  beta = {beta:5.1%}: Q_sup = {q_sup:6.0f} m^3/h ({amp:.2f}x), "
            f"RTI = {rti:4.1f}%, T_ret = {t_ret:4.1f} C, CRAH fan power ~ {fan_mult:5.2f}x"
        )
    pge_flow_drop = 1.0 - (1.20 / 2.72)
    pge_fan_drop = 1.0 - (1.20 / 2.72) ** 3
    print(
        f"  PG&E Herrlin 2010 100/RTI 2.72 -> 1.20: flow reduced {pge_flow_drop:.1%}, cubic fan law {pge_fan_drop:.1%}"
    )

    print(
        "== 4. Hot-air recirculation temperature rise vs SHI (dT_srv = 14 C, illustrative)"
    )
    for t_sup in [20.0, 24.0]:
        print(f"  Supply T_sup = {t_sup:.0f} C:")
        for shi in [0.0, 0.15, 0.20, 0.30, 0.35, 0.40, 0.47, 0.52]:
            t_in = inlet_temp_from_shi(t_sup, 14.0, shi)
            tag = "OK (<=27 C)"
            if t_in > 32.0:
                tag = ">32 C (exceeds A1 allowable)"
            elif t_in > 27.0:
                tag = ">27 C (exceeds recommended)"
            print(f"    SHI = {shi:.2f} -> T_in = {t_in:4.1f} C  [{tag}]")

    print(
        "== 5. RCI_HI example on a 20-intake row (ASHRAE A1: rec 27 C, all 32 C, illustrative)"
    )
    row_t20 = [20.5] * 12 + [22.0] * 4 + [25.0, 26.5, 28.0, 29.5]
    row_t24 = [t + 4.0 for t in row_t20]
    for label, arr in [
        ("T_sup = 20 C unblanked top", row_t20),
        ("T_sup = 24 C unblanked top", row_t24),
    ]:
        val, flag = rci_hi(arr)
        star = "*" if flag else ""
        print(
            f"  {label}: mean = {sum(arr) / len(arr):.2f} C, max = {max(arr):.1f} C, "
            f"RCI_HI = {val:.1f}%{star}"
        )

    print("== 6. Fan affinity laws and 1,000-server facility trade-off (illustrative)")
    _, dp_r, p_r = fan_affinity_power_ratio(1.30)
    print(
        f"  LBNL 30% fan speed increase (1.30x): dP = {dp_r:.2f}x, fan power = {p_r:.3f}x (+{(p_r - 1) * 100:.1f}%)"
    )
    for t_in in [18, 20, 22, 24, 25, 26, 27, 29, 30, 32, 35]:
        r = server_and_facility_power_vs_inlet(float(t_in))
        print(
            f"  T_in = {t_in:2d} C: PWM = {r['pwm_pct']:5.1f}%, fan = {r['p_fan_w']:5.1f} W, "
            f"srv = {r['p_srv_w']:5.1f} W, IT = {r['p_it_kw']:5.1f} kW, COP = {r['cop']:.2f}, "
            f"cool = {r['p_cool_kw']:5.1f} kW, total = {r['p_tot_kw']:5.1f} kW, PUE = {r['pue']:.3f}"
        )
    r25 = server_and_facility_power_vs_inlet(25.0)
    r32 = server_and_facility_power_vs_inlet(32.0)
    print(
        f"  25 C -> 32 C paradox: IT +{r32['p_it_kw'] - r25['p_it_kw']:.1f} kW, "
        f"total +{r32['p_tot_kw'] - r25['p_tot_kw']:.1f} kW, "
        f"yet PUE {r25['pue']:.3f} -> {r32['pue']:.3f}"
    )

    print(
        "== 7. PUE measurement categories & part-load curve (illustrative 1,000 kW IT facility)"
    )
    c = pue_categories_comparison()
    print(
        f"  Annual avg utility = {c['total_annual_avg_kw']:.1f} kW "
        f"(IT input {c['it_cat3_kw']:.1f} + elec loss {c['elec_loss_total_kw']:.1f} "
        f"+ cooling {c['cooling_total_kw']:.1f} + lighting/BMS 19.2)"
    )
    print(
        f"  Category 3 (IT input {c['it_cat3_kw']:.1f} kW, 12-mo kWh): PUE = {c['pue_cat3']:.2f} ({c['pue_cat3']:.3f})"
    )
    print(
        f"  Category 2 (PDU output {c['it_cat2_kw']:.1f} kW, 12-mo kWh): PUE = {c['pue_cat2']:.2f} ({c['pue_cat2']:.3f})"
    )
    print(
        f"  Category 1 (UPS output {c['it_cat1_kw']:.1f} kW, 12-mo kWh): PUE = {c['pue_cat1']:.2f} ({c['pue_cat1']:.3f})"
    )
    print(
        f"  Category 0 (summer peak kW at UPS output): PUE = {c['pue_cat0_summer']:.2f} ({c['pue_cat0_summer']:.3f})"
    )
    print(
        f"  Winter single snapshot at UPS output: PUE = {c['pue_winter_snap']:.2f} ({c['pue_winter_snap']:.3f})"
    )
    print(
        f"  Hall-only pPUE (omitting chiller plant & UPS/MV): pPUE = {c['ppue_hall']:.2f} ({c['ppue_hall']:.3f})"
    )

    print("  Part-load PUE (fixed overhead 150 kW + 0.25 * P_IT):")
    for frac in [0.25, 0.50, 0.75, 1.00]:
        it_kw = 1000.0 * frac
        tot_kw, pue_val = part_load_pue(it_kw)
        print(
            f"    load {frac:4.0%} ({it_kw:6.0f} kW IT) -> total {tot_kw:6.1f} kW, PUE = {pue_val:.2f}"
        )

    print("== 8. Public incident timelines & psychrometric checks")
    print(
        f"  Google 2025 PUE 1.09 vs Uptime 2025 avg 1.54 overhead savings: {(1 - 0.09 / 0.54):.1%}"
    )
    print(
        f"  Prineville 80 F = {(80 - 32) * 5 / 9:.1f} C; chamber 30 C @ 95% RH dew point = {dew_point_magnus(30.0, 95.0):.1f} C"
    )
    print(
        f"  Prineville chamber 30 C @ 97% RH dew point = {dew_point_magnus(30.0, 97.0):.1f} C (15->30 C in 10 min = 1.5 C/min)"
    )
    print(
        f"  AWS Tokyo 2019-08-23 overheating 12:36 -> cooling back 15:21 JST: {minutes_between('2019-08-23 12:36', '2019-08-23 15:21'):.0f} min"
    )
    print(
        f"  AWS Tokyo 2019-08-23 12:36 -> majority recovered 18:30 JST: {minutes_between('2019-08-23 12:36', '2019-08-23 18:30'):.0f} min"
    )
    print(
        f"  AWS Tokyo RunInstances token errors 13:21 -> 14:51 JST: {minutes_between('2019-08-23 13:21', '2019-08-23 14:51'):.0f} min"
    )
    az_m = minutes_between("2022-06-07 02:41", "2022-06-07 14:30")
    print(
        f"  Azure East US 2 2022-06-07 02:41 -> 14:30 UTC: {az_m:.0f} min = {int(az_m // 60)} h {int(az_m % 60)} min"
    )


if __name__ == "__main__":
    main()
