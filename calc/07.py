#!/usr/bin/env python3
"""FAC-07 reproducible reference calculations (pure Python stdlib).

Covers:
1. Volumetric heat capacity & specific flow rate comparison: air vs pure water vs PG25.
2. High-density rack flow arithmetic (100 kW & 120 kW racks, liquid:air heat capture splits,
   and residual air CFM / m3/h demand).
3. CDU plate heat exchanger approach temperature differential (ATD), ASHRAE W-class / S-class
   mapping, and dew-point anti-condensation floor.
4. Loss-of-flow transient thermal time constant: Alkharabsheh et al. (2018) experimental
   benchmark + 700 W / 1,000 W GPU cold-plate adiabatic ramp model (illustrative parameters).
5. Filtration beta ratio, UQD coupling force under pressure, fast-valve water-hammer Joukowsky
   surge (illustrative), and public incident timelines (OVH P19 2017, ORNL Frontier).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class FluidProps:
    name: str
    temp_c: float
    density_kg_m3: float
    cp_kj_kg_k: float
    viscosity_mpas: float
    k_w_mk: float

    @property
    def vol_heat_cap_kj_m3_k(self) -> float:
        return self.density_kg_m3 * self.cp_kj_kg_k

    @property
    def vol_heat_cap_kj_l_k(self) -> float:
        return self.vol_heat_cap_kj_m3_k / 1000.0


# Standard reference fluids
AIR_0C = FluidProps("Air (0 C, 1 atm, WP265 Table A1)", 0.0, 1.29, 1.004, 0.017, 0.026)
WATER_4C = FluidProps("Water (4 C, WP265 Table A1)", 4.0, 1000.0, 4.200, 1.57, 0.6089)

AIR_25C = FluidProps("Dry Air (25 C, 1 atm)", 25.0, 1.184, 1.006, 0.0185, 0.0262)
WATER_25C = FluidProps("Pure Water (25 C)", 25.0, 997.0, 4.181, 0.890, 0.607)
WATER_40C = FluidProps("Pure Water (40 C)", 40.0, 992.2, 4.179, 0.653, 0.631)
PG25_40C = FluidProps(
    "Inhibited PG25 (25 wt% PG, 40 C)", 40.0, 1012.0, 3.940, 1.450, 0.485
)
PG25_20C = FluidProps(
    "Inhibited PG25 (25 wt% PG, 20 C)", 20.0, 1023.0, 3.900, 2.860, 0.468
)
SP_OIL_40C = FluidProps(
    "Single-Phase Synthetic Hydrocarbon (40 C)", 40.0, 790.0, 2.220, 4.200, 0.138
)


def flow_lpm_for_kw(heat_kw: float, fluid: FluidProps, delta_t_k: float) -> float:
    """Volumetric flow rate in L/min to remove heat_kw at temperature rise delta_t_k."""
    if delta_t_k <= 0:
        raise ValueError("delta_t_k must be positive")
    # Power [kW = kJ/s] * 60 [s/min] / (vol_heat_cap [kJ/(L*K)] * delta_t [K])
    return (heat_kw * 60.0) / (fluid.vol_heat_cap_kj_l_k * delta_t_k)


def airflow_for_kw(
    heat_kw: float, air: FluidProps, delta_t_k: float
) -> tuple[float, float]:
    """Return (m3/h, CFM) of air required to remove heat_kw at delta_t_k."""
    m3_per_s = heat_kw / (air.vol_heat_cap_kj_m3_k * delta_t_k)
    m3_per_h = m3_per_s * 3600.0
    cfm = m3_per_s * 2118.88
    return m3_per_h, cfm


def fws_max_inlet_temp(tcs_supply_c: float, cdu_approach_k: float) -> float:
    """Maximum primary FWS inlet temperature given secondary TCS supply target and CDU ATD."""
    return tcs_supply_c - cdu_approach_k


def ashrae_w_class(fws_inlet_c: float) -> str:
    """Map required maximum FWS supply temperature to ASHRAE 2021 W-class."""
    for limit, name in [
        (17.0, "W17 (legacy W1)"),
        (27.0, "W27 (legacy W2)"),
        (32.0, "W32 (legacy W3)"),
        (40.0, "W40"),
        (45.0, "W45 (legacy W4)"),
    ]:
        if fws_inlet_c <= limit:
            return name
    return "W+ (legacy W5)"


def adiabatic_rise_trajectory(
    power_w: float,
    c_th_j_per_k: float,
    t_init_c: float,
    t_throttle_c: float,
    throttled_net_heating_w: float,
    times_s: list[int],
) -> tuple[float, float, list[float]]:
    """Piecewise adiabatic trajectory before and after hardware thermal throttling."""
    rate_c_per_s = power_w / c_th_j_per_k
    time_to_throttle_s = (t_throttle_c - t_init_c) / rate_c_per_s
    post_rate = throttled_net_heating_w / c_th_j_per_k
    temps: list[float] = []
    for t in times_s:
        if t <= time_to_throttle_s:
            temps.append(round(t_init_c + rate_c_per_s * t, 1))
        else:
            temps.append(round(t_throttle_c + post_rate * (t - time_to_throttle_s), 1))
    return rate_c_per_s, time_to_throttle_s, temps


def filter_efficiency_pct(beta_ratio: float) -> float:
    """ISO 16889 filtration capture efficiency (%) from Beta ratio."""
    return (1.0 - 1.0 / beta_ratio) * 100.0


def uqd_connect_force_n(
    f0_n: float, scale_n_per_bar: float, pressure_bar: float
) -> float:
    """OCP UQD v2.0.0 coupling force at line pressure: F = F0 + k * P."""
    return f0_n + scale_n_per_bar * pressure_bar


def joukowsky_surge_bar(
    density_kg_m3: float, wave_speed_m_s: float, delta_v_m_s: float
) -> float:
    """Joukowsky water-hammer pressure spike in bar for instantaneous valve closure."""
    delta_pa = density_kg_m3 * wave_speed_m_s * delta_v_m_s
    return delta_pa / 1e5


def main() -> None:
    print("=== 1. Volumetric Heat Capacity & Specific Flow Rate ===")
    ratio_wp265 = WATER_4C.vol_heat_cap_kj_m3_k / AIR_0C.vol_heat_cap_kj_m3_k
    ratio_25c = WATER_25C.vol_heat_cap_kj_m3_k / AIR_25C.vol_heat_cap_kj_m3_k
    k_ratio = WATER_4C.k_w_mk / AIR_0C.k_w_mk
    print(
        f"WP265 benchmark (4 C water vs 0 C air): "
        f"{WATER_4C.vol_heat_cap_kj_m3_k:.1f} vs {AIR_0C.vol_heat_cap_kj_m3_k:.3f} kJ/(m3*K) "
        f"-> {ratio_wp265:.0f}x; k ratio = {k_ratio:.1f}x"
    )
    print(
        f"Room condition (25 C water vs 25 C dry air): "
        f"{WATER_25C.vol_heat_cap_kj_m3_k:.1f} vs {AIR_25C.vol_heat_cap_kj_m3_k:.3f} kJ/(m3*K) "
        f"-> {ratio_25c:.0f}x"
    )
    print(
        f"40 C coolants: Water={WATER_40C.vol_heat_cap_kj_l_k:.3f} kJ/(L*K) (mu={WATER_40C.viscosity_mpas:.2f} mPa*s), "
        f"PG25={PG25_40C.vol_heat_cap_kj_l_k:.3f} kJ/(L*K) (mu={PG25_40C.viscosity_mpas:.2f} mPa*s; "
        f"20 C mu={PG25_20C.viscosity_mpas:.2f} mPa*s), "
        f"Hydrocarbon oil={SP_OIL_40C.vol_heat_cap_kj_l_k:.3f} kJ/(L*K)"
    )
    for dt in (10.0, 15.0):
        q_w = flow_lpm_for_kw(1.0, WATER_40C, dt)
        q_pg = flow_lpm_for_kw(1.0, PG25_40C, dt)
        q_oil = flow_lpm_for_kw(1.0, SP_OIL_40C, dt)
        m3h_air, cfm_air = airflow_for_kw(1.0, AIR_25C, dt)
        print(
            f"  dT={dt:.0f} C per 1 kW: Water={q_w:.2f} L/min, PG25={q_pg:.2f} L/min "
            f"(+{((q_pg / q_w) - 1) * 100:.1f}%), Oil={q_oil:.2f} L/min | "
            f"Air={m3h_air:.1f} m3/h ({cfm_air:.1f} CFM)"
        )

    print("\n=== 2. High-Density Rack Flow & Residual Air Arithmetic ===")
    scenarios = [
        ("100 kW rack (80:20 liquid:air)", 100.0, 0.80),
        ("120 kW rack (85:15 liquid:air)", 120.0, 0.85),
        ("120 kW rack (100% TCS envelope)", 120.0, 1.00),
    ]
    for label, rack_kw, liq_frac in scenarios:
        liq_kw = rack_kw * liq_frac
        air_kw = rack_kw - liq_kw
        w10 = flow_lpm_for_kw(liq_kw, WATER_40C, 10.0)
        pg10 = flow_lpm_for_kw(liq_kw, PG25_40C, 10.0)
        w15 = flow_lpm_for_kw(liq_kw, WATER_40C, 15.0)
        pg15 = flow_lpm_for_kw(liq_kw, PG25_40C, 15.0)
        m3h, cfm = airflow_for_kw(air_kw, AIR_25C, 15.0)
        print(
            f"  {label}: P_liq={liq_kw:.0f} kW, P_air={air_kw:.0f} kW | "
            f"dT=10 C -> Water {w10:.1f} L/min, PG25 {pg10:.1f} L/min | "
            f"dT=15 C -> Water {w15:.1f} L/min, PG25 {pg15:.1f} L/min | "
            f"Residual air (dT_air=15 C): {m3h:.0f} m3/h ({cfm:.0f} CFM)"
        )

    print("\n=== 3. CDU Approach Temperature (ATD) & ASHRAE W-Class / Dew Point ===")
    for s_class, t_tcs in [("S30", 30.0), ("S35", 35.0), ("S40", 40.0), ("S45", 45.0)]:
        for atd in (4.0, 7.0):
            t_fws = fws_max_inlet_temp(t_tcs, atd)
            print(
                f"  {s_class} (TCS={t_tcs:.0f} C), ATD={atd:.0f} C "
                f"-> max FWS inlet={t_fws:.0f} C -> {ashrae_w_class(t_fws)}"
            )
    for zone, dp_c in [
        ("ASHRAE Recommended max DP", 15.0),
        ("Class A1 max DP", 17.0),
        ("Class A2 max DP", 21.0),
    ]:
        print(
            f"  {zone} ({dp_c:.0f} C) + 2 C margin -> min TCS supply >= {dp_c + 2.0:.0f} C"
        )

    print("\n=== 4. Loss-of-Flow Thermal Time Constant ===")
    # Alkharabsheh et al. (2018) experimental reference: 160 W TDP CPU, Tj0=61.1 C (at 45 C SPT), T_throt=87.0 C
    exp_margin_45 = 87.0 - 61.1
    exp_rate_45 = exp_margin_45 / 23.0
    print(
        f"  Experimental 160 W CPU (Alkharabsheh 2018): 45 C SPT -> 61.1 C to 87.0 C in 23.0 s "
        f"(avg {exp_rate_45:.2f} C/s); 20 C SPT -> 34.0 s (+{(34.0 / 23.0 - 1) * 100:.0f}%)"
    )

    # Illustrative lumped thermal capacitance of 1 accelerator site:
    # 15 g Si+HBM (10.7 J/K) + 250 g Cu cold-plate base (96.3 J/K) + 12 mL stagnant PG25 (47.8 J/K) = 154.8 J/K
    c_si = 15.0 * 0.71
    c_cu = 250.0 * 0.385
    c_liq = 0.012 * PG25_40C.vol_heat_cap_kj_l_k * 1000.0
    c_total = c_si + c_cu + c_liq
    print(
        f"  Illustrative GPU+cold-plate local C_th = {c_si:.1f} (Si/HBM) + {c_cu:.1f} (Cu) "
        f"+ {c_liq:.1f} (12 mL PG25) = {c_total:.1f} J/K"
    )
    grid_t = [0, 2, 4, 6, 10, 15, 23, 34]
    for label, p_w, c_th, t0, t_throt, p_post in [
        ("1000 W GPU (illustrative)", 1000.0, c_total, 65.0, 85.0, 25.0),
        ("700 W GPU (illustrative)", 700.0, c_total, 65.0, 85.0, 20.0),
    ]:
        rate, t_hit, traj = adiabatic_rise_trajectory(
            p_w, c_th, t0, t_throt, p_post, grid_t
        )
        t_trip_95 = (95.0 - t0) / rate
        print(
            f"  {label}: dT/dt={rate:.2f} C/s, 65->85 C throttle in {t_hit:.1f} s "
            f"(unthrottled 65->95 C trip in {t_trip_95:.1f} s) | grid={dict(zip(grid_t, traj))}"
        )

    print("\n=== 5. Filtration, UQD Force, Water Hammer & Incident Timelines ===")
    for beta in (2, 20, 75, 200, 1000):
        print(
            f"  Filter Beta={beta} -> capture efficiency={filter_efficiency_pct(beta):.2f}%"
        )
    for p_bar in (0.0, 2.76, 6.89):
        f_06 = uqd_connect_force_n(90.0, 16.06, p_bar)
        f_08 = uqd_connect_force_n(135.0, 24.00, p_bar)
        print(
            f"  Line pressure {p_bar:.2f} bar -> UQD06 connect force={f_06:.1f} N, UQD08={f_08:.1f} N"
        )
    surge_bar = joukowsky_surge_bar(PG25_40C.density_kg_m3, 1200.0, 2.0)
    print(
        f"  Illustrative Joukowsky slam (rho=1012 kg/m3, a=1200 m/s, dv=2.0 m/s): "
        f"dP={surge_bar:.1f} bar (vs UQD max op 6.89 bar, min burst 20.68 bar)"
    )

    t0_ovh = datetime(2017, 6, 29, 18, 48)
    for name, ts in [
        ("Technician arrival (MARCEL voice bug)", datetime(2017, 6, 29, 18, 59)),
        ("Roubaix spare chassis disk swap", datetime(2017, 6, 29, 22, 45)),
        ("Scripted backup restore start", datetime(2017, 6, 30, 3, 0)),
        ("Storage R/W restored", datetime(2017, 6, 30, 15, 0)),
        ("99th database VM restored", datetime(2017, 6, 30, 23, 40)),
    ]:
        mins = int((ts - t0_ovh).total_seconds() // 60)
        print(f"  OVH P19 +{mins:4d} min ({mins // 60}h {mins % 60:02d}m): {name}")

    frontier_rated_mw = 74 * 0.4
    frontier_cdu_mw = 25 * 1.6
    print(
        f"  ORNL Frontier: 74 x 0.4 MW = {frontier_rated_mw:.1f} MW compute, "
        f"25 x 1.6 MW = {frontier_cdu_mw:.1f} MW CDU capacity, >18 MW swings ({18.0 / frontier_rated_mw * 100:.0f}%)"
    )


if __name__ == "__main__":
    main()
