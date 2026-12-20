#!/usr/bin/env python3
"""Reproducible arithmetic for FAC-23: Large-Scale 400G/800G Optical Transceivers,
DOM Telemetry Prediction & Silent Link Flap Governance.

Models included (pure Python standard library):
  1. fleet_optical_scale_and_mtbi()           -- 16,384-GPU & 65,536-GPU 3-tier Clos optical
                                                 module counts, DSP vs LPO power/thermal load,
                                                 and fleet MTBI across empirical AFR regimes.
  2. dom_thermal_arrhenius_and_link_budget()  -- NIST Arrhenius laser wearout acceleration vs
                                                 case temperature (45-80 C; Ea=0.7 eV empirical /
                                                 0.5 eV conservative), Telcordia GR-468 Tx bias
                                                 EOL drift (+50%), and IEEE 802.3bs/df 3.0 dB
                                                 400G/800G-DR channel insertion loss budget.
  3. rs_fec_cliff_and_allreduce_straggler()   -- Exact KP4 RS(544, 514, t=15) uncorrectable
                                                 codeword probability across Pre-FEC BER,
                                                 400G line-rate UCW/s cliff, and 16,384-GPU
                                                 synchronous AllReduce straggler & flap loss.
  4. predictive_replacement_spares_and_tco()  -- Poisson spare-pool sizing (unified vs 4-SKU
                                                 segmented vs 3x batch surge) and DOM/FEC
                                                 predictive replacement Precision/Recall TCO
                                                 & break-even analysis (AI training vs web).

Every number printed here matches book/23-optical-transceivers-link-flap.md and its figures.
"""

import argparse
import json
import math
import sys

DAYS_PER_YEAR = 365.0
HOURS_PER_YEAR = 8760.0
BOLTZMANN_INV_EV_K = (
    11605.0  # 1 / k_B in K/eV (NIST 8.1.5.1, consistent with tools/arith.py)
)


def arrhenius_af(t_base_c, t_stress_c, ea_ev):
    """Arrhenius thermal acceleration factor (NIST 8.1.5.1)."""
    return math.exp(
        ea_ev
        * BOLTZMANN_INV_EV_K
        * (1.0 / (t_base_c + 273.16) - 1.0 / (t_stress_c + 273.16))
    )


def poisson_cdf(k, lam):
    """Exact Poisson CDF P(D <= k) for D ~ Poisson(lam)."""
    if k < 0:
        return 0.0
    if lam <= 0.0:
        return 1.0
    log_term = -lam
    total = math.exp(log_term)
    for i in range(1, k + 1):
        log_term += math.log(lam) - math.log(i)
        total += math.exp(log_term)
    return min(total, 1.0)


def spares_for(lam, target=0.99):
    """Smallest integer S with P(Poisson(lam) <= S) >= target."""
    s = 0
    while poisson_cdf(s, lam) < target:
        s += 1
    return s


def rs544_514_ucw_prob(pre_fec_ber):
    """Exact uncorrectable codeword probability P(X >= 16) for KP4 RS(544, 514, t=15).

    Each symbol is 10 bits; under independent bit errors, symbol error prob is:
      p_s = 1 - (1 - p_b)^10
    Codeword fails when strictly more than t=15 symbols out of n=544 are corrupted.
    Computed in log-space via complementary sum for numerical stability.
    """
    n, t = 544, 15
    p_s = 1.0 - (1.0 - pre_fec_ber) ** 10
    if p_s <= 0.0:
        return 0.0
    if p_s >= 1.0:
        return 1.0
    # Compute P(X >= 16) directly by summing upper tail in log-space
    log_p = math.log(p_s)
    log_q = math.log(1.0 - p_s)
    log_n_fact = math.lgamma(n + 1)
    total = 0.0
    for k in range(t + 1, n + 1):
        log_pmf = (
            log_n_fact
            - math.lgamma(k + 1)
            - math.lgamma(n - k + 1)
            + k * log_p
            + (n - k) * log_q
        )
        if log_pmf > -740.0:
            term = math.exp(log_pmf)
            total += term
            # Early stop once tail terms become negligible compared to accumulated sum
            if total > 0.0 and term < total * 1e-16 and k > n * p_s:
                break
    return min(total, 1.0)


# ---------------------------------------------------------------------------
# Model 1: Fleet Optical Scale, Power/Thermal Load & MTBI
# ---------------------------------------------------------------------------


def fleet_optical_scale_and_mtbi():
    """Quantify 400G/800G transceiver scale, DSP vs LPO power, and fleet MTBI (illustrative)."""
    # 3-tier Clos with 1:1 Host-Leaf, 1:1 Leaf-Spine, 1:2 Spine-Core -> 2.5 links/GPU -> 5.0 module ends/GPU
    # Alternative 2x400G breakout on switch side for 400G-per-GPU fabric -> 3.0 physical modules/GPU
    # (1.0 host 400G + 0.5 leaf-down 800G + 1.0 leaf-spine 800G + 0.5 spine-core 800G = 3.0)
    gpu_16k = 16_384
    links_16k_3tier = int(gpu_16k * 2.5)  # 40,960 optical links
    modules_16k_breakout = (
        gpu_16k * 3
    )  # 49,152 physical modules (16,384 400G + 32,768 800G)
    modules_16k_800g = (
        links_16k_3tier * 2
    )  # 81,920 800G OSFP modules (800G/GPU full fabric)
    modules_64k_800g = modules_16k_800g * 4  # 327,680 800G OSFP modules (65,536 GPUs)

    # Power & thermal on a 64-port 51.2 Tbps (64 x 800G) switch & 16,384-GPU fleet
    pue = 1.25
    power_specs = {
        "400g_dr4_dsp": {"unit_w": 10.0, "ports_per_sw": 64},
        "800g_dr8_dsp": {"unit_w": 15.0, "ports_per_sw": 64},
        "800g_lro_half_dsp": {"unit_w": 10.0, "ports_per_sw": 64},
        "800g_lpo_linear": {"unit_w": 6.0, "ports_per_sw": 64},
    }
    power_comparison = {}
    for key, spec in power_specs.items():
        sw_w = spec["unit_w"] * spec["ports_per_sw"]
        fleet_it_kw = modules_16k_800g * spec["unit_w"] / 1000.0
        fleet_fac_kw = fleet_it_kw * pue
        power_comparison[key] = {
            "unit_w": spec["unit_w"],
            "switch_64port_optical_w": round(sw_w, 1),
            "fleet_81920_it_kw": round(fleet_it_kw, 2),
            "fleet_81920_facility_kw_at_pue_1_25": round(fleet_fac_kw, 2),
        }

    # Empirical benchmarks (published)
    alibaba_hpn_monthly_link_fail = 0.00057  # 0.057% / month (SIGCOMM 2024)
    alibaba_hpn_annual_link_fail = alibaba_hpn_monthly_link_fail * 12.0  # 0.684%
    alibaba_hpn_fit = alibaba_hpn_annual_link_fail * 1e9 / HOURS_PER_YEAR  # ~780.8 FIT

    llama3_net_interruptions = (
        35  # Network Switch/Cable in 54 days (arXiv:2407.21783 Table 5)
    )
    llama3_days = 54.0
    llama3_net_mtbi_h = (llama3_days * 24.0) / llama3_net_interruptions  # 37.03 h

    # Fleet MTBI matrix across module counts and AFR regimes (illustrative)
    afr_regimes = [
        ("mature_400g_0.5pct", 0.005),
        ("nominal_800g_1.5pct", 0.015),
        ("stressed_800g_3.0pct", 0.030),
    ]
    fleet_sizes = [
        ("16k_gpu_breakout_49152", modules_16k_breakout),
        ("16k_gpu_800g_81920", modules_16k_800g),
        ("64k_gpu_800g_327680", modules_64k_800g),
    ]
    mtbi_rows = []
    for fleet_name, n_mod in fleet_sizes:
        for regime_name, afr_val in afr_regimes:
            annual_fails = n_mod * afr_val
            daily_fails = annual_fails / DAYS_PER_YEAR
            mtbi_h = HOURS_PER_YEAR / annual_fails
            fit = afr_val * 1e9 / HOURS_PER_YEAR
            mtbi_rows.append(
                {
                    "fleet": fleet_name,
                    "modules": n_mod,
                    "regime": regime_name,
                    "afr_pct": round(afr_val * 100.0, 2),
                    "fit": round(fit, 1),
                    "annual_failures": round(annual_fails, 1),
                    "daily_failures": round(daily_fails, 2),
                    "fleet_mtbi_hours": round(mtbi_h, 2),
                }
            )

    dsp_to_lpo_it_saving_kw = (
        power_comparison["800g_dr8_dsp"]["fleet_81920_it_kw"]
        - power_comparison["800g_lpo_linear"]["fleet_81920_it_kw"]
    )
    dsp_to_lpo_fac_saving_kw = dsp_to_lpo_it_saving_kw * pue

    return {
        "topology_16k_gpu": {
            "gpus": gpu_16k,
            "links_3tier_1to2_top": links_16k_3tier,
            "modules_breakout_400g_800g": modules_16k_breakout,
            "modules_full_800g": modules_16k_800g,
            "modules_64k_gpu_full_800g": modules_64k_800g,
        },
        "published_benchmarks": {
            "alibaba_hpn_monthly_link_fail_pct": round(
                alibaba_hpn_monthly_link_fail * 100.0, 3
            ),
            "alibaba_hpn_annual_link_fail_pct": round(
                alibaba_hpn_annual_link_fail * 100.0, 3
            ),
            "alibaba_hpn_link_fit": round(alibaba_hpn_fit, 1),
            "llama3_54d_net_switch_cable_count": llama3_net_interruptions,
            "llama3_net_mtbi_hours": round(llama3_net_mtbi_h, 2),
        },
        "power_comparison": power_comparison,
        "dsp_to_lpo_savings_16k_gpu": {
            "it_kw": round(dsp_to_lpo_it_saving_kw, 2),
            "facility_kw_at_pue_1_25": round(dsp_to_lpo_fac_saving_kw, 2),
            "reduction_pct": 60.0,
        },
        "mtbi_matrix": mtbi_rows,
    }


# ---------------------------------------------------------------------------
# Model 2: DOM Thermal Arrhenius Acceleration & Optical Link Power Budget
# ---------------------------------------------------------------------------


def dom_thermal_arrhenius_and_link_budget():
    """Model Arrhenius laser wearout vs case temperature and IEEE 802.3bs/df 3.0 dB loss budget."""
    t_base_c = 45.0
    base_afr_pct = 1.0  # Illustrative 1.0% baseline AFR at 45 C case temperature
    temps = [45, 55, 65, 70, 75, 80]

    thermal_rows = []
    for tc in temps:
        af_05 = arrhenius_af(t_base_c, tc, 0.5)
        af_07 = arrhenius_af(t_base_c, tc, 0.7)
        thermal_rows.append(
            {
                "case_temp_c": tc,
                "af_ea_0_5ev": round(af_05, 2),
                "af_ea_0_7ev": round(af_07, 2),
                "effective_afr_0_7ev_pct": round(base_afr_pct * af_07, 2),
                "relative_life_0_7ev_pct": round(100.0 / af_07, 1),
            }
        )

    # Tx Bias current drift thresholds (Telcordia GR-468 EOL = +50% threshold/bias drift; illustrative nominal 45 mA)
    tx_bias_nominal_ma = 45.0
    tx_bias_thresholds = {
        "nominal_ma": tx_bias_nominal_ma,
        "early_warning_plus_15pct_ma": round(tx_bias_nominal_ma * 1.15, 2),
        "predictive_swap_plus_30pct_ma": round(tx_bias_nominal_ma * 1.30, 2),
        "gr468_eol_plus_50pct_ma": round(tx_bias_nominal_ma * 1.50, 2),
    }

    # IEEE 802.3bs / 802.3df 400GBASE-DR4 / 800GBASE-DR8 (500 m SMF) max channel insertion loss = 3.0 dB
    max_channel_loss_db = 3.0
    fiber_500m_db = 0.5 * 0.40  # 0.20 dB (G.652 SMF @ 1310 nm, 0.40 dB/km)
    connectors_4pair_db = 4 * 0.35  # 1.40 dB (4 mated MPO/LC pairs @ 0.35 dB)
    splice_misc_db = 0.10
    clean_loss_db = fiber_500m_db + connectors_4pair_db + splice_misc_db  # 1.70 dB

    dirty_endface_db = 1.20
    macro_bend_db = 0.80
    tx_aging_penalty_db = 1.00

    budget_scenarios = [
        ("clean_500m_baseline", clean_loss_db),
        ("one_dirty_endface", clean_loss_db + dirty_endface_db),
        (
            "dirty_endface_plus_macro_bend",
            clean_loss_db + dirty_endface_db + macro_bend_db,
        ),
        (
            "dirty_endface_plus_tx_aging_1db",
            clean_loss_db + dirty_endface_db + tx_aging_penalty_db,
        ),
    ]
    budget_rows = []
    for name, loss_db in budget_scenarios:
        margin_db = max_channel_loss_db - loss_db
        budget_rows.append(
            {
                "scenario": name,
                "total_loss_or_penalty_db": round(loss_db, 2),
                "spec_limit_db": max_channel_loss_db,
                "margin_db": round(margin_db, 2),
                "within_spec": margin_db >= 0.0,
            }
        )

    return {
        "arrhenius_base_case_temp_c": t_base_c,
        "commercial_msa_max_temp_c": 70.0,
        "thermal_scaling": thermal_rows,
        "tx_bias_drift_illustrative": tx_bias_thresholds,
        "link_budget_400g_800g_dr_500m": {
            "ieee_max_channel_insertion_loss_db": max_channel_loss_db,
            "fiber_500m_db": round(fiber_500m_db, 2),
            "connectors_4pair_db": round(connectors_4pair_db, 2),
            "splice_misc_db": round(splice_misc_db, 2),
            "scenarios": budget_rows,
        },
    }


# ---------------------------------------------------------------------------
# Model 3: KP4 RS(544, 514) FEC Cliff & Synchronous AllReduce Straggler
# ---------------------------------------------------------------------------


def rs_fec_cliff_and_allreduce_straggler():
    """Model KP4 RS(544, 514, t=15) codeword failure cliff and 16k-GPU AllReduce impact."""
    # 400GBASE-DR4 line rate with RS(544,514) overhead: 400 * (544/514) * (257/256) ≈ 425.0 Gbps
    # Codeword size = 544 * 10 = 5,440 bits -> 425e9 / 5440 = 78,125,000 codewords/s
    line_rate_400g_bps = 425_000_000_000.0
    cw_bits = 5_440.0
    cw_per_sec_400g = line_rate_400g_bps / cw_bits  # 78,125,000.0 cw/s
    cw_per_sec_800g = cw_per_sec_400g * 2.0  # 156,250,000.0 cw/s

    ber_points = [1e-5, 1e-4, 2.4e-4, 5e-4, 7e-4, 1e-3, 1.5e-3, 2e-3]
    fec_rows = []
    for ber in ber_points:
        p_s = 1.0 - (1.0 - ber) ** 10
        mean_sym_err = 544.0 * p_s
        p_ucw = rs544_514_ucw_prob(ber)
        ucw_s_400g = cw_per_sec_400g * p_ucw
        ucw_s_800g = cw_per_sec_800g * p_ucw
        mean_time_between_ucw_s = (1.0 / ucw_s_400g) if ucw_s_400g > 0.0 else None
        fec_rows.append(
            {
                "pre_fec_ber": ber,
                "mean_symbol_errors_per_cw": round(mean_sym_err, 3),
                "p_uncorrectable_cw": p_ucw,
                "ucw_per_sec_400g": ucw_s_400g,
                "ucw_per_sec_800g": ucw_s_800g,
                "mtb_ucw_400g_sec": round(mean_time_between_ucw_s, 3)
                if mean_time_between_ucw_s is not None and mean_time_between_ucw_s < 1e9
                else None,
            }
        )

    # AllReduce straggler amplification on 16,384-GPU synchronous training (illustrative)
    gpus = 16_384
    compute_ms = 400.0
    comm_healthy_ms = 100.0
    step_healthy_ms = compute_ms + comm_healthy_ms  # 500.0 ms

    # One gray link degrades effective rail goodput from 400G to 200G (2x), 100G (4x), or 80G (5x)
    straggler_rows = []
    for label, slow_factor in [
        ("healthy_400g", 1.0),
        ("mild_fec_retransmit_2x", 2.0),
        ("severe_gray_4x", 4.0),
        ("cliff_gbn_collapse_5x", 5.0),
    ]:
        comm_ms = comm_healthy_ms * slow_factor
        step_ms = compute_ms + comm_ms
        step_inflation_pct = (step_ms / step_healthy_ms - 1.0) * 100.0
        goodput_ratio = step_healthy_ms / step_ms
        goodput_loss_pct = (1.0 - goodput_ratio) * 100.0
        wasted_gpu_equiv = gpus * (1.0 - goodput_ratio)
        straggler_rows.append(
            {
                "condition": label,
                "slowdown_factor_x": slow_factor,
                "exposed_comm_ms": round(comm_ms, 1),
                "step_time_ms": round(step_ms, 1),
                "step_inflation_pct": round(step_inflation_pct, 2),
                "cluster_goodput_loss_pct": round(goodput_loss_pct, 2),
                "wasted_gpu_equivalents": round(wasted_gpu_equiv, 0),
            }
        )

    # Hard link-flap rollback cost (illustrative: 15 min checkpoint interval -> 7.5 min avg lost + 5 min detect + 5 min restart = 17.5 min)
    flap_lost_min = 7.5 + 5.0 + 5.0  # 17.5 min
    fleet_daily_flaps_1_5pct = 81_920 * 0.015 / DAYS_PER_YEAR  # 3.3666 / day
    daily_lost_min_fleet = fleet_daily_flaps_1_5pct * flap_lost_min  # 58.92 min / day
    daily_capacity_loss_pct = daily_lost_min_fleet / (24.0 * 60.0) * 100.0  # 4.09%
    lemon_link_6flaps_min = 6 * flap_lost_min  # 105.0 min / day
    lemon_link_6flaps_loss_pct = lemon_link_6flaps_min / (24.0 * 60.0) * 100.0  # 7.29%

    return {
        "kp4_rs544_514": {
            "n_symbols": 544,
            "k_symbols": 514,
            "max_correctable_symbols_t": 15,
            "bits_per_symbol": 10,
            "codewords_per_sec_400g": int(cw_per_sec_400g),
            "codewords_per_sec_800g": int(cw_per_sec_800g),
            "ieee_pre_fec_ber_spec": 2.4e-4,
            "cliff_table": fec_rows,
        },
        "allreduce_straggler_16k_gpu": {
            "gpus": gpus,
            "compute_ms": compute_ms,
            "healthy_comm_ms": comm_healthy_ms,
            "healthy_step_ms": step_healthy_ms,
            "scenarios": straggler_rows,
        },
        "hard_flap_rollback_16k_gpu": {
            "lost_minutes_per_flap": flap_lost_min,
            "fleet_daily_flaps_at_1_5pct_afr": round(fleet_daily_flaps_1_5pct, 2),
            "fleet_daily_lost_minutes": round(daily_lost_min_fleet, 2),
            "fleet_daily_capacity_loss_pct": round(daily_capacity_loss_pct, 2),
            "single_lemon_6flaps_daily_lost_minutes": round(lemon_link_6flaps_min, 1),
            "single_lemon_6flaps_capacity_loss_pct": round(
                lemon_link_6flaps_loss_pct, 2
            ),
        },
    }


# ---------------------------------------------------------------------------
# Model 4: Spare-Pool Sizing & Predictive Replacement TCO / Precision Trade-off
# ---------------------------------------------------------------------------


def predictive_replacement_spares_and_tco():
    """Model optical spare-pool sizing (Poisson) and DOM/FEC predictive replacement TCO."""
    n_fleet = 81_920
    afr_nom = 0.015
    target = 0.99

    # Spare pool scenarios
    lam_14d = n_fleet * afr_nom * 14.0 / DAYS_PER_YEAR
    s_14d = spares_for(lam_14d, target)

    lam_30d = n_fleet * afr_nom * 30.0 / DAYS_PER_YEAR
    s_30d = spares_for(lam_30d, target)

    # 4 isolated SKU / building pools (each 20,480 modules, 30 d lead time, joint 99%)
    k_pools = 4
    per_pool_target = target ** (1.0 / k_pools)
    lam_seg_30d = (n_fleet / k_pools) * afr_nom * 30.0 / DAYS_PER_YEAR
    s_seg_each = spares_for(lam_seg_30d, per_pool_target)
    s_seg_total = s_seg_each * k_pools

    # 3x batch-failure / thermal surge (4.5% AFR, 30 d lead time, unified)
    lam_surge_30d = n_fleet * (afr_nom * 3.0) * 30.0 / DAYS_PER_YEAR
    s_surge_30d = spares_for(lam_surge_30d, target)

    spare_scenarios = {
        "unified_14d_1_5pct": {
            "mean_demand": round(lam_14d, 2),
            "spares": s_14d,
            "pct_of_fleet": round(s_14d / n_fleet * 100.0, 3),
        },
        "unified_30d_1_5pct": {
            "mean_demand": round(lam_30d, 2),
            "spares": s_30d,
            "pct_of_fleet": round(s_30d / n_fleet * 100.0, 3),
        },
        "segmented_4sku_30d_joint99": {
            "pools": k_pools,
            "mean_demand_per_pool": round(lam_seg_30d, 2),
            "spares_per_pool": s_seg_each,
            "total_spares": s_seg_total,
            "pct_of_fleet": round(s_seg_total / n_fleet * 100.0, 3),
            "extra_vs_unified_30d": s_seg_total - s_30d,
        },
        "batch_surge_3x_30d_4_5pct": {
            "mean_demand": round(lam_surge_30d, 2),
            "spares": s_surge_30d,
            "pct_of_fleet": round(s_surge_30d / n_fleet * 100.0, 3),
        },
    }

    # Predictive replacement TCO on 16,384-GPU synchronous training cluster (illustrative)
    true_failures_yr = round(n_fleet * afr_nom)  # 1,229 failures/year
    unit_module_usd = 800.0
    prev_labor_usd = 40.0
    emerg_labor_usd = 120.0
    c_prev = unit_module_usd + prev_labor_usd  # $840

    gpu_count = 16_384
    gpu_hour_usd = 2.0
    lost_hours_per_interruption = 17.5 / 60.0  # 0.29167 h
    job_rollback_usd = (
        gpu_count * gpu_hour_usd * lost_hours_per_interruption
    )  # $9,557.33
    c_unplanned_ai = unit_module_usd + emerg_labor_usd + job_rollback_usd  # $10,477.33

    # Contrast with stateless ECMP web fabric (no job rollback, $220 emergency swap)
    c_unplanned_web = unit_module_usd + 220.0  # $1,020.00

    breakeven_precision_ai_pct = (c_prev / c_unplanned_ai) * 100.0  # 8.02%
    breakeven_precision_web_pct = (c_prev / c_unplanned_web) * 100.0  # 82.35%

    policies = [
        ("reactive_only", 0.0, None),
        ("conservative_msa_alarm", 0.45, 0.80),
        ("balanced_dom_plus_fec", 0.80, 0.60),
        ("aggressive_static_threshold", 0.90, 0.15),
    ]
    reactive_cost = true_failures_yr * c_unplanned_ai
    policy_rows = []
    for name, recall, precision in policies:
        tp = round(true_failures_yr * recall)
        fn = true_failures_yr - tp
        if precision is None or tp == 0:
            fp = 0
        else:
            fp = round(tp * (1.0 - precision) / precision)
        preventive_swaps = tp + fp
        prev_cost = preventive_swaps * c_prev
        unplanned_cost = fn * c_unplanned_ai
        total_cost = prev_cost + unplanned_cost
        savings = reactive_cost - total_cost
        savings_pct = (savings / reactive_cost) * 100.0
        swaps_per_day = (preventive_swaps + fn) / DAYS_PER_YEAR
        policy_rows.append(
            {
                "policy": name,
                "recall_pct": round(recall * 100.0, 1),
                "precision_pct": round(precision * 100.0, 1)
                if precision is not None
                else None,
                "true_positives": tp,
                "false_positives": fp,
                "missed_unplanned_fn": fn,
                "total_preventive_swaps": preventive_swaps,
                "daily_total_swaps": round(swaps_per_day, 2),
                "preventive_cost_musd": round(prev_cost / 1e6, 2),
                "unplanned_cost_musd": round(unplanned_cost / 1e6, 2),
                "total_annual_cost_musd": round(total_cost / 1e6, 2),
                "savings_vs_reactive_musd": round(savings / 1e6, 2),
                "savings_vs_reactive_pct": round(savings_pct, 2),
            }
        )

    return {
        "fleet_modules": n_fleet,
        "nominal_afr_pct": round(afr_nom * 100.0, 2),
        "true_failures_per_year": true_failures_yr,
        "spare_pools": spare_scenarios,
        "unit_economics_illustrative": {
            "c_preventive_usd": round(c_prev, 2),
            "job_rollback_loss_usd": round(job_rollback_usd, 2),
            "c_unplanned_ai_usd": round(c_unplanned_ai, 2),
            "cost_asymmetry_ai_x": round(c_unplanned_ai / c_prev, 2),
            "breakeven_precision_ai_pct": round(breakeven_precision_ai_pct, 2),
            "c_unplanned_web_usd": round(c_unplanned_web, 2),
            "breakeven_precision_web_pct": round(breakeven_precision_web_pct, 2),
        },
        "replacement_policies": policy_rows,
    }


def run_all():
    return {
        "model1_fleet_scale_mtbi": fleet_optical_scale_and_mtbi(),
        "model2_dom_thermal_budget": dom_thermal_arrhenius_and_link_budget(),
        "model3_rs_fec_allreduce": rs_fec_cliff_and_allreduce_straggler(),
        "model4_spares_predictive_tco": predictive_replacement_spares_and_tco(),
    }


def selftest():
    data = run_all()

    m1 = data["model1_fleet_scale_mtbi"]
    assert m1["topology_16k_gpu"]["modules_breakout_400g_800g"] == 49_152
    assert m1["topology_16k_gpu"]["modules_full_800g"] == 81_920
    assert m1["topology_16k_gpu"]["modules_64k_gpu_full_800g"] == 327_680
    assert m1["power_comparison"]["800g_dr8_dsp"]["switch_64port_optical_w"] == 960.0
    assert m1["power_comparison"]["800g_dr8_dsp"]["fleet_81920_it_kw"] == 1228.8
    assert m1["power_comparison"]["800g_lpo_linear"]["fleet_81920_it_kw"] == 491.52
    assert m1["dsp_to_lpo_savings_16k_gpu"]["facility_kw_at_pue_1_25"] == 921.6
    assert m1["published_benchmarks"]["alibaba_hpn_annual_link_fail_pct"] == 0.684
    assert m1["published_benchmarks"]["llama3_net_mtbi_hours"] == 37.03
    mtbi = {(r["fleet"], r["regime"]): r for r in m1["mtbi_matrix"]}
    assert (
        mtbi[("16k_gpu_800g_81920", "nominal_800g_1.5pct")]["fleet_mtbi_hours"] == 7.13
    )
    assert (
        mtbi[("16k_gpu_800g_81920", "stressed_800g_3.0pct")]["fleet_mtbi_hours"] == 3.56
    )
    assert (
        mtbi[("64k_gpu_800g_327680", "nominal_800g_1.5pct")]["fleet_mtbi_hours"] == 1.78
    )

    m2 = data["model2_dom_thermal_budget"]
    th = {r["case_temp_c"]: r for r in m2["thermal_scaling"]}
    assert th[45]["af_ea_0_7ev"] == 1.0
    assert th[55]["af_ea_0_7ev"] == 2.18
    assert th[65]["af_ea_0_7ev"] == 4.53
    assert th[70]["af_ea_0_7ev"] == 6.42
    assert th[75]["af_ea_0_7ev"] == 9.03
    assert th[80]["af_ea_0_7ev"] == 12.56
    bd = {r["scenario"]: r for r in m2["link_budget_400g_800g_dr_500m"]["scenarios"]}
    assert bd["clean_500m_baseline"]["margin_db"] == 1.30
    assert bd["one_dirty_endface"]["margin_db"] == 0.10
    assert bd["dirty_endface_plus_macro_bend"]["margin_db"] == -0.70
    assert bd["dirty_endface_plus_tx_aging_1db"]["margin_db"] == -0.90

    m3 = data["model3_rs_fec_allreduce"]
    fec = {r["pre_fec_ber"]: r for r in m3["kp4_rs544_514"]["cliff_table"]}
    assert fec[2.4e-4]["p_uncorrectable_cw"] < 1e-12
    assert 2e-8 < fec[5e-4]["p_uncorrectable_cw"] < 3e-8
    assert 1e-4 < fec[1e-3]["p_uncorrectable_cw"] < 2e-4
    assert fec[2e-3]["p_uncorrectable_cw"] > 0.05
    st = {r["condition"]: r for r in m3["allreduce_straggler_16k_gpu"]["scenarios"]}
    assert st["cliff_gbn_collapse_5x"]["step_time_ms"] == 900.0
    assert st["cliff_gbn_collapse_5x"]["cluster_goodput_loss_pct"] == 44.44
    assert st["cliff_gbn_collapse_5x"]["wasted_gpu_equivalents"] == 7282.0
    assert m3["hard_flap_rollback_16k_gpu"]["fleet_daily_capacity_loss_pct"] == 4.09
    assert (
        m3["hard_flap_rollback_16k_gpu"]["single_lemon_6flaps_capacity_loss_pct"]
        == 7.29
    )

    m4 = data["model4_spares_predictive_tco"]
    sp = m4["spare_pools"]
    assert sp["unified_14d_1_5pct"]["spares"] == 64
    assert sp["unified_30d_1_5pct"]["spares"] == 125
    assert sp["segmented_4sku_30d_joint99"]["spares_per_pool"] == 40
    assert sp["segmented_4sku_30d_joint99"]["total_spares"] == 160
    assert sp["batch_surge_3x_30d_4_5pct"]["spares"] == 344
    ue = m4["unit_economics_illustrative"]
    assert ue["breakeven_precision_ai_pct"] == 8.02
    assert ue["breakeven_precision_web_pct"] == 82.35
    pol = {r["policy"]: r for r in m4["replacement_policies"]}
    assert pol["reactive_only"]["total_annual_cost_musd"] == 12.88
    assert pol["balanced_dom_plus_fec"]["total_annual_cost_musd"] == 3.95
    assert pol["balanced_dom_plus_fec"]["savings_vs_reactive_pct"] == 69.30
    assert pol["aggressive_static_threshold"]["total_annual_cost_musd"] == 7.48

    print("SELFTEST PASS: all 4 FAC-23 models verified.")


def print_text_report(data):
    m1 = data["model1_fleet_scale_mtbi"]
    print("=== MODEL 1: 400G/800G OPTICAL FLEET SCALE, POWER & MTBI ===")
    tp = m1["topology_16k_gpu"]
    print(
        f"16,384 GPUs (3-tier 1:1 / 1:1 / 1:2): {tp['links_3tier_1to2_top']:,} links | "
        f"Breakout={tp['modules_breakout_400g_800g']:,} modules | Full 800G={tp['modules_full_800g']:,} modules"
    )
    for k, v in m1["power_comparison"].items():
        print(
            f"  {k:20s}: {v['unit_w']:4.1f} W/mod | 64-port sw={v['switch_64port_optical_w']:5.1f} W | "
            f"81,920 mod IT={v['fleet_81920_it_kw']:7.2f} kW (Fac@1.25={v['fleet_81920_facility_kw_at_pue_1_25']:7.2f} kW)"
        )
    print("  Fleet MTBI:")
    for r in m1["mtbi_matrix"]:
        print(
            f"    {r['fleet']:24s} {r['regime']:22s}: {r['annual_failures']:6.1f}/yr "
            f"({r['daily_failures']:5.2f}/d) -> MTBI = {r['fleet_mtbi_hours']:5.2f} h"
        )

    m2 = data["model2_dom_thermal_budget"]
    print("\n=== MODEL 2: ARRHENIUS THERMAL WEAROUT & 3.0 dB OPTICAL LINK BUDGET ===")
    for r in m2["thermal_scaling"]:
        print(
            f"  T_case={r['case_temp_c']:2d} C: AF(0.5eV)={r['af_ea_0_5ev']:5.2f}x | "
            f"AF(0.7eV)={r['af_ea_0_7ev']:5.2f}x | Eff AFR={r['effective_afr_0_7ev_pct']:5.2f}% | "
            f"Rel Life={r['relative_life_0_7ev_pct']:5.1f}%"
        )
    for r in m2["link_budget_400g_800g_dr_500m"]["scenarios"]:
        print(
            f"  Budget {r['scenario']:32s}: loss={r['total_loss_or_penalty_db']:4.2f} dB "
            f"vs {r['spec_limit_db']:.1f} dB -> margin={r['margin_db']:+5.2f} dB"
        )

    m3 = data["model3_rs_fec_allreduce"]
    print(
        "\n=== MODEL 3: KP4 RS(544,514) FEC CLIFF & 16,384-GPU ALLREDUCE STRAGGLER ==="
    )
    for r in m3["kp4_rs544_514"]["cliff_table"]:
        print(
            f"  Pre-FEC BER={r['pre_fec_ber']:.1e}: mean_sym={r['mean_symbol_errors_per_cw']:6.3f} | "
            f"P_ucw={r['p_uncorrectable_cw']:.3e} | 400G UCW/s={r['ucw_per_sec_400g']:.3e}"
        )
    for r in m3["allreduce_straggler_16k_gpu"]["scenarios"]:
        print(
            f"  Straggler {r['condition']:24s}: step={r['step_time_ms']:5.1f} ms "
            f"(+{r['step_inflation_pct']:5.2f}%) | goodput loss={r['cluster_goodput_loss_pct']:5.2f}% "
            f"({int(r['wasted_gpu_equivalents']):,} GPU-eq wasted)"
        )
    hf = m3["hard_flap_rollback_16k_gpu"]
    print(
        f"  Hard flap (17.5 min/flap): fleet 1.5% AFR -> {hf['fleet_daily_lost_minutes']} min/d "
        f"({hf['fleet_daily_capacity_loss_pct']}%); 1 lemon 6 flaps/d -> {hf['single_lemon_6flaps_daily_lost_minutes']} min/d "
        f"({hf['single_lemon_6flaps_capacity_loss_pct']}%)"
    )

    m4 = data["model4_spares_predictive_tco"]
    print("\n=== MODEL 4: SPARE POOLS & PREDICTIVE REPLACEMENT TCO ===")
    for k, v in m4["spare_pools"].items():
        print(f"  Spares {k:28s}: {v}")
    ue = m4["unit_economics_illustrative"]
    print(
        f"  Break-even Precision: AI 16k-GPU={ue['breakeven_precision_ai_pct']}% "
        f"(asymmetry {ue['cost_asymmetry_ai_x']}x) vs Web ECMP={ue['breakeven_precision_web_pct']}%"
    )
    for r in m4["replacement_policies"]:
        print(
            f"  Policy {r['policy']:28s}: TP={r['true_positives']:4d}, FP={r['false_positives']:4d}, "
            f"FN={r['missed_unplanned_fn']:4d} | Cost=${r['total_annual_cost_musd']:5.2f}M "
            f"(save {r['savings_vs_reactive_pct']:5.2f}%, {r['daily_total_swaps']:5.2f} swaps/d)"
        )


def main(argv=None):
    parser = argparse.ArgumentParser(description="FAC-23 quantitative models.")
    parser.add_argument(
        "--selftest", action="store_true", help="Run invariant self-tests."
    )
    parser.add_argument(
        "--json", action="store_true", help="Output all model results as JSON."
    )
    args = parser.parse_args(argv)

    if args.selftest:
        selftest()
        return 0
    data = run_all()
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print_text_report(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
