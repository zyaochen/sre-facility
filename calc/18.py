#!/usr/bin/env python3
"""FAC-18 reproducible arithmetic: GPU fleet hardware failure statistics & topology-constrained spares.

Covers:
1. Meta Llama 3 405B (arXiv:2407.21783 Table 5) full 18-row audit, subsystem aggregation,
   printed-vs-exact percentage reconciliation, and normalized node/GPU failure rates.
2. Cross-fleet empirical normalization: Meta RSC-1 & RSC-2 (arXiv:2410.21680), Shanghai AI Lab
   Acme Seren/Kalos (NSDI 2024), DeepSeek Fire-Flyer 2 (SC24, arXiv:2408.14158), Alibaba HPN
   optical links (SIGCOMM 2024), OLCF Titan (SC20), Summit (SC21 / IPDPS-W 2023), and Frontier
   (SC24-W / OLCF 2024 OAR).
3. Series-system job-level MTBF M(N) = 24 / (N_node * r_f / 1000) across 64 to 131,072 GPUs,
   24-hour uninterrupted survival probability, Weibull infant-mortality hazard amplification
   (beta < 1), and two-population lemon-node mixture amplification.
4. GPU spare-pool sizing under topological constraints (core increment over FAC-15):
   - Global unconstrained pool vs repair turnaround T_repair (2, 7, 14, 30 days)
   - Rail-optimized 16-Segment (128 nodes/seg, Alibaba HPN scale) and 64-SU (32 nodes/SU,
     DGX SuperPOD scale) stranded spares and joint full-job availability [P(D <= s)]^K
   - GB200 NVL72 72-GPU copper-backplane rack domain: 9x blast-radius inflation vs 4-hour
     blind-mate compute-tray pit-stop swap.
5. Case-study arithmetic (OLCF Titan silver-sulfide batch replacement, Imbue 4,088-GPU H100
   bring-up, and illustrative stranded-spare exhaustion).

Every number printed here matches book/18-gpu-fleet-hardware-failures.md and its figures.
Pure Python standard library only.

  python3 calc/18.py
"""

from math import exp, log

DAYS_PER_YEAR = 365.0
HOURS_PER_YEAR = 8760.0


# ---------------------------------------------------------------- 0. Poisson & probability helpers
def poisson_pmf(i, lam):
    """Exact Poisson PMF P(D = i) = e^-lam * lam^i / i! computed in log space."""
    if i < 0:
        return 0.0
    if lam == 0.0:
        return 1.0 if i == 0 else 0.0
    log_p = -lam + i * log(lam) - sum(log(k) for k in range(1, i + 1))
    return exp(log_p)


def poisson_cdf(k, lam):
    """Exact Poisson CDF P(D <= k) for D ~ Poisson(lam)."""
    if k < 0:
        return 0.0
    if lam == 0.0:
        return 1.0
    log_term = -lam
    total = exp(log_term)
    for i in range(1, k + 1):
        log_term += log(lam) - log(i)
        total += exp(log_term)
    return min(total, 1.0)


def spares_for(lam, target=0.99):
    """Smallest integer S such that P(D <= S) >= target for D ~ Poisson(lam)."""
    s = 0
    while poisson_cdf(s, lam) < target:
        s += 1
    return s


def expected_unused_spares(s, lam):
    """Expected unused spares E[max(s - D, 0)] = sum_{i=0}^{s} (s - i) P(D = i)."""
    return sum((s - i) * poisson_pmf(i, lam) for i in range(s + 1))


# ---------------------------------------------------------------- 1. Llama 3 405B Table 5 audit
def llama3_table5_audit():
    """Meta Llama 3 Herd of Models (arXiv:2407.21783, Section 3.3.4, Table 5, p. 13).

    54-day snapshot on 16,384 H100 GPUs (2,048 8-GPU Grand Teton servers):
    466 total interruptions = 47 planned maintenance + 419 unexpected interruptions.
    Returns all 18 rows (component, category, count, printed_pct) plus aggregated metrics.
    """
    rows = [
        ("Faulty GPU", "GPU", 148, 30.1),
        ("GPU HBM3 Memory", "GPU", 72, 17.2),
        ("Software Bug", "Dependency", 54, 12.9),
        ("Network Switch/Cable", "Network", 35, 8.4),
        ("Host Maintenance", "Unplanned Maintenance", 32, 7.6),
        ("GPU SRAM Memory", "GPU", 19, 4.5),
        ("GPU System Processor", "GPU", 17, 4.1),
        ("NIC", "Host", 7, 1.7),
        ("NCCL Watchdog Timeouts", "Unknown", 7, 1.7),
        ("Silent Data Corruption", "GPU", 6, 1.4),
        ("GPU Thermal Interface + Sensor", "GPU", 6, 1.4),
        ("SSD", "Host", 3, 0.7),
        ("Power Supply", "Host", 3, 0.7),
        ("Server Chassis", "Host", 2, 0.5),
        ("IO Expansion Board", "Host", 2, 0.5),
        ("Dependency", "Dependency", 2, 0.5),
        ("CPU", "Host", 2, 0.5),
        ("System Memory", "Host", 2, 0.5),
    ]
    total_all = 466
    planned = 47
    unexpected = sum(r[2] for r in rows)  # 419
    printed_sum = sum(
        r[3] for r in rows
    )  # 94.9% due to row 1 printing 30.1% instead of 35.3%

    gpu_count = sum(r[2] for r in rows if r[1] == "GPU")  # 268
    gpu_printed = sum(r[3] for r in rows if r[1] == "GPU")  # 58.7%
    net_nic_count = 35 + 7  # Network Switch/Cable + Host NIC = 42
    host_non_nic_count = sum(
        r[2] for r in rows if r[1] == "Host" and r[0] != "NIC"
    )  # 14
    unplanned_maint = 32
    sw_dep_count = sum(r[2] for r in rows if r[1] == "Dependency")  # 56
    unknown_count = 7

    # Confirmed hardware (GPU + Network + Host) = 268 + 35 + 21 = 324 (77.33%)
    # Including Unplanned Host Maintenance (32): 356 (84.96%); paper states "Approximately 78%"
    confirmed_hw = gpu_count + 35 + 7 + host_non_nic_count  # 324
    hw_plus_maint = confirmed_hw + unplanned_maint  # 356

    days = 54.0
    gpus = 16_384
    nodes = 2_048
    mtti_all_h = (days * 24.0) / total_all
    mttf_unexp_h = (days * 24.0) / unexpected
    mttf_hw_h = (days * 24.0) / confirmed_hw

    # Per 1,000 node-days rates
    rf_unexp = unexpected / (nodes * days / 1000.0)
    rf_hw_strict = confirmed_hw / (nodes * days / 1000.0)
    rf_hw_maint = hw_plus_maint / (nodes * days / 1000.0)
    gpu_annual_rate = (gpu_count / days) * DAYS_PER_YEAR / gpus

    return {
        "rows": rows,
        "total_all": total_all,
        "planned": planned,
        "unexpected": unexpected,
        "printed_sum": printed_sum,
        "gpu_count": gpu_count,
        "gpu_exact_pct": gpu_count / unexpected * 100.0,
        "gpu_printed_pct": gpu_printed,
        "net_nic_count": net_nic_count,
        "host_non_nic_count": host_non_nic_count,
        "unplanned_maint": unplanned_maint,
        "sw_dep_count": sw_dep_count,
        "unknown_count": unknown_count,
        "confirmed_hw": confirmed_hw,
        "hw_plus_maint": hw_plus_maint,
        "mtti_all_h": mtti_all_h,
        "mttf_unexp_h": mttf_unexp_h,
        "mttf_hw_h": mttf_hw_h,
        "rf_unexp": rf_unexp,
        "rf_hw_strict": rf_hw_strict,
        "rf_hw_maint": rf_hw_maint,
        "gpu_annual_rate": gpu_annual_rate,
    }


# ---------------------------------------------------------------- 2. Cross-fleet empirical audit
def cross_fleet_audit():
    """Empirical metrics from Meta RSC-1/2, Acme Seren/Kalos, Fire-Flyer 2, Alibaba HPN, and OLCF."""
    # Meta RSC-1 (2,000 nodes = 16,000 A100) and RSC-2 (1,000 nodes = 8,000 A100), arXiv:2410.21680
    rsc1_rf = 6.50  # failures per 1,000 node-days
    rsc2_rf = 2.34  # failures per 1,000 node-days

    # Verify analytical projection in Kokolis et al. Section III-B:
    # MTTF_hours(nodes) = 24 / (nodes * r_f / 1000)
    rsc1_mttf_16k_h = 24.0 / (
        2048 * rsc1_rf / 1000.0
    )  # 1.80 h (paper prints 1.8 hours)
    rsc1_mttf_131k_h = 24.0 / (
        16384 * rsc1_rf / 1000.0
    )  # 0.23 h (paper prints 0.23 hours)
    rsc2_mttf_16k_h = 24.0 / (2048 * rsc2_rf / 1000.0)  # 5.01 h

    # Fire-Flyer 2 (arXiv:2408.14158 Table VI & VII): 10,000 PCIe A100 GPUs
    ff2_total_xid = 12_970
    ff2_xid74 = 5_521
    ff2_sw_xids = 4_342 + 2_487 + 240 + 45  # xid 43, 31, 45, 13 = 7,114
    ff2_xid63 = 245
    ff2_xid64 = 2
    ff2_remap_success = ff2_xid63 / (ff2_xid63 + ff2_xid64)  # 99.19%
    # Table VII (Oct 2023 - Mar 2024, excluding xid_74): 292 hardware events
    ff2_6m = {
        "main_memory": 54,
        "ib_network": 89,
        "xid_63": 120,
        "xid_64": 1,
        "xid_79": 15,
        "xid_94": 7,
        "xid_95": 6,
    }
    ff2_6m_total = sum(ff2_6m.values())  # 292

    # Alibaba HPN (SIGCOMM 2024, Section 2.3): 0.057% NIC-ToR link failure/month, 0.051% ToR crash/month
    hpn_link_monthly = 0.00057
    hpn_tor_monthly = 0.00051
    hpn_link_afr = 1.0 - (1.0 - hpn_link_monthly) ** 12  # 0.682%
    hpn_tor_afr = 1.0 - (1.0 - hpn_tor_monthly) ** 12  # 0.610%
    hpn_link_fit = (
        hpn_link_monthly / (30.4375 * 24.0)
    ) * 1e9  # ~780 FIT per NIC-ToR link
    # Expected monthly hard network failures in a 16,384-GPU single-ToR cluster (16,384 links, 512 ToRs)
    links_16k = 16_384
    tors_16k = 512
    link_fails_per_month_16k = links_16k * hpn_link_monthly  # 9.34 / month
    tor_fails_per_month_16k = tors_16k * hpn_tor_monthly  # 0.26 / month

    # Acme Seren & Kalos (NSDI 2024 Table 3): Infrastructure GPU-time shares
    acme_infra_pct = (
        30.25 + 15.77 + 14.30 + 11.00 + 4.53 + 3.44 + 2.12 + 0.50 + 0.15
    )  # 82.06%
    acme_infra_num = 54 + 21 + 16 + 12 + 12 + 147 + 10 + 6 + 3  # 281

    # OLCF Summit (SC21 Table 4): 251,859 XIDs in 2020
    summit_total = 251_859
    summit_app = 186_496 + 32_339 + 22_649  # 241,484 (95.88% top 3 app errors)
    summit_nvlink_super_node_share = 8_462 / 8_736  # 96.86%
    summit_prf_top_node_share = 89 / 210  # 42.38%

    return {
        "rsc1_rf": rsc1_rf,
        "rsc2_rf": rsc2_rf,
        "rsc_ratio": rsc1_rf / rsc2_rf,
        "rsc1_mttf_16k_h": rsc1_mttf_16k_h,
        "rsc1_mttf_131k_h": rsc1_mttf_131k_h,
        "rsc2_mttf_16k_h": rsc2_mttf_16k_h,
        "ff2_total_xid": ff2_total_xid,
        "ff2_xid74_pct": ff2_xid74 / ff2_total_xid * 100.0,
        "ff2_sw_pct": ff2_sw_xids / ff2_total_xid * 100.0,
        "ff2_remap_success": ff2_remap_success * 100.0,
        "ff2_6m_total": ff2_6m_total,
        "ff2_ib_share": ff2_6m["ib_network"] / ff2_6m_total * 100.0,
        "hpn_link_afr": hpn_link_afr * 100.0,
        "hpn_tor_afr": hpn_tor_afr * 100.0,
        "hpn_link_fit": hpn_link_fit,
        "link_fails_per_month_16k": link_fails_per_month_16k,
        "tor_fails_per_month_16k": tor_fails_per_month_16k,
        "acme_infra_pct": acme_infra_pct,
        "acme_infra_num": acme_infra_num,
        "summit_app_pct": summit_app / summit_total * 100.0,
        "summit_nvlink_super_node_share": summit_nvlink_super_node_share * 100.0,
        "summit_prf_top_node_share": summit_prf_top_node_share * 100.0,
    }


# ---------------------------------------------------------------- 3. Series MTBF, Weibull & Lemon nodes
def series_job_mtbf_table():
    """Series-system job MTBF (hours) and 24-h survival across GPU scales (8 GPUs/node)."""
    gpu_scales = [64, 256, 1_024, 4_096, 16_384, 32_768, 65_536, 131_072]
    regimes = [
        ("RSC-2 mature (r_f=2.34)", 2.34),
        ("Llama-3 unexp (r_f=3.79)", 419.0 / (2048.0 * 54.0 / 1000.0)),
        ("RSC-1 early (r_f=6.50)", 6.50),
        ("RSC-1 wave peak (r_f=17.50)", 17.50),
    ]
    results = []
    for gpus in gpu_scales:
        nodes = gpus // 8
        row = {"gpus": gpus, "nodes": nodes, "mttf_h": {}, "surv_24h": {}}
        for label, rf in regimes:
            mttf_h = 24.0 / (nodes * rf / 1000.0)
            row["mttf_h"][label] = mttf_h
            row["surv_24h"][label] = exp(-24.0 / mttf_h)
        results.append(row)
    return results


def lemon_mixture_model(r0=2.0, p_lemon=0.015, kappas=(1, 10, 20, 35, 50)):
    """Two-population mixture model for lemon nodes (illustrative parameters anchored to RSC-1/2).

    Base healthy fleet (1 - p_lemon = 98.5%) has failure rate r0 = 2.0 / 1,000 node-days.
    Lemon subpopulation (p_lemon = 1.5%, between RSC-1's 1.2% and RSC-2's 1.7%) fails at kappa * r0.
    Evaluated on a 2,048-node (16,384-GPU) synchronous job.
    """
    nodes = 2_048
    out = []
    for k in kappas:
        r_eff = (1.0 - p_lemon) * r0 + p_lemon * (k * r0)
        lemon_share = (p_lemon * k * r0) / r_eff if r_eff > 0 else 0.0
        mttf_16k_h = 24.0 / (nodes * r_eff / 1000.0)
        out.append(
            {
                "kappa": k,
                "r_eff": r_eff,
                "inflation_x": r_eff / r0,
                "lemon_share_pct": lemon_share * 100.0,
                "mttf_16k_h": mttf_16k_h,
                "lemon_nodes_in_2048": round(nodes * p_lemon),
            }
        )
    return out


def weibull_infant_amplification(annual_cum_fail=0.08, beta=0.55):
    """Compare Weibull infant-mortality hazard (beta=0.55) vs constant hazard (beta=1.0)
    calibrated to the same 1-year cumulative failure probability F(365 d) = 8% (illustrative).

    F(t) = 1 - exp(-(t / eta)^beta) => eta = 365 / (-ln(1 - F_365))^(1/beta).
    """
    eta = DAYS_PER_YEAR / ((-log(1.0 - annual_cum_fail)) ** (1.0 / beta))
    lam_const = -log(1.0 - annual_cum_fail) / DAYS_PER_YEAR  # per day

    # Cumulative failure probability in window [0, w] days and average daily rate over window
    windows = [1, 3, 7, 14, 30, 90, 365]
    rows = []
    for w in windows:
        f_weib = 1.0 - exp(-((w / eta) ** beta))
        f_exp = 1.0 - exp(-lam_const * w)
        avg_rate_weib = -log(1.0 - f_weib) / w  # equivalent events / node-day
        # Instantaneous hazard at day w: h(t) = (beta / eta) * (t / eta)^(beta - 1)
        inst_h = (beta / eta) * ((w / eta) ** (beta - 1.0))
        rows.append(
            {
                "days": w,
                "f_weib_pct": f_weib * 100.0,
                "f_exp_pct": f_exp * 100.0,
                "avg_rate_ratio": avg_rate_weib / lam_const,
                "inst_hazard_ratio": inst_h / lam_const,
            }
        )
    return eta, lam_const * 1000.0, rows


# ---------------------------------------------------------------- 4. Topology-constrained spare pools
def topology_spare_comparison():
    """Compare Global Pool vs 16-Segment Pool (128 nodes/seg) vs 64-SU Pool (32 nodes/SU)
    for N = 2,048 active 8-GPU nodes (16,384 GPUs) at 99% joint full-job availability.
    """
    n_total = 2_048
    configs = []
    for rf_label, rf in [("RSC-2 (2.34)", 2.34), ("RSC-1 (6.50)", 6.50)]:
        for t_days in (2, 7, 14, 30):
            lam_glob = n_total * (rf / 1000.0) * t_days
            s_glob = spares_for(lam_glob, 0.99)

            # 16 segments x 128 active nodes (Alibaba HPN 1,024-GPU segment geometry)
            k16 = 16
            lam_16 = (n_total / k16) * (rf / 1000.0) * t_days
            s_seg = spares_for(lam_16, 0.99 ** (1.0 / k16))
            tot_16 = k16 * s_seg

            # 64 SUs x 32 active nodes (DGX SuperPOD 256-GPU SU geometry)
            k64 = 64
            lam_64 = (n_total / k64) * (rf / 1000.0) * t_days
            s_su = spares_for(lam_64, 0.99 ** (1.0 / k64))
            tot_64 = k64 * s_su

            configs.append(
                {
                    "rf_label": rf_label,
                    "rf": rf,
                    "t_days": t_days,
                    "lam_glob": lam_glob,
                    "s_glob": s_glob,
                    "pct_glob": s_glob / n_total * 100.0,
                    "s_seg": s_seg,
                    "tot_16": tot_16,
                    "pct_16": tot_16 / n_total * 100.0,
                    "mult_16": tot_16 / s_glob,
                    "s_su": s_su,
                    "tot_64": tot_64,
                    "pct_64": tot_64 / n_total * 100.0,
                    "mult_64": tot_64 / s_glob,
                }
            )
    return configs


def stranded_spares_sweep():
    """Joint full-cluster availability P_joint = [P(D_dom <= s)]^K and expected stranded spares
    for N = 2,048 active nodes, r_f = 2.34 / 1,000 node-days, T_repair = 7 days (mean 33.55 out).
    """
    n_total = 2_048
    rf = 2.34
    t_days = 7.0

    # 16 segments of 128 nodes (lam_seg = 2.09664)
    k16 = 16
    lam_seg = 128 * (rf / 1000.0) * t_days
    seg_rows = []
    for s in range(1, 10):
        p_dom = poisson_cdf(s, lam_seg)
        p_joint = p_dom**k16
        unused = k16 * expected_unused_spares(s, lam_seg)
        seg_rows.append(
            {
                "s_per_dom": s,
                "total_spares": k16 * s,
                "spare_pct": (k16 * s) / n_total * 100.0,
                "p_dom_pct": p_dom * 100.0,
                "p_joint_pct": p_joint * 100.0,
                "stockout_pct": (1.0 - p_joint) * 100.0,
                "exp_unused_spares": unused,
            }
        )

    # 64 SUs of 32 nodes (lam_su = 0.52416)
    k64 = 64
    lam_su = 32 * (rf / 1000.0) * t_days
    su_rows = []
    for s in range(1, 7):
        p_dom = poisson_cdf(s, lam_su)
        p_joint = p_dom**k64
        unused = k64 * expected_unused_spares(s, lam_su)
        su_rows.append(
            {
                "s_per_dom": s,
                "total_spares": k64 * s,
                "spare_pct": (k64 * s) / n_total * 100.0,
                "p_dom_pct": p_dom * 100.0,
                "p_joint_pct": p_joint * 100.0,
                "stockout_pct": (1.0 - p_joint) * 100.0,
                "exp_unused_spares": unused,
            }
        )
    return lam_seg, seg_rows, lam_su, su_rows


def nvl72_rack_domain_math():
    """GB200 NVL72 copper-backplane supernode spare sizing (illustrative, anchored to RSC-2 per-GPU rate).

    228 active NVL72 racks = 16,416 GPUs (each rack = 18 x 4-GPU compute trays + 9 NVSwitch trays).
    At RSC-2's per-GPU fault rate (2.34 / 8 = 0.2925 / 1,000 GPU-days), 72 GPUs alone yield
    9 * 2.34 = 21.06 rack events / 1,000 rack-days. Adding 15% rack-shared NVSwitch/manifold/busbar
    contribution gives 24.22 / 1,000 rack-days; we tabulate both pure 9x GPU scaling (21.06) and
    full rack rate (24.22).
    """
    racks = 228
    gpus_per_rack = 72
    total_gpus = racks * gpus_per_rack  # 16,416
    turnarounds = [
        ("4 h on-site blind-mate tray swap", 4.0 / 24.0),
        ("12 h same-day tray swap + burn-in", 0.5),
        ("2 d local spare tray + full screen", 2.0),
        ("7 d weekly vendor dispatch", 7.0),
        ("14 d board/chassis RMA", 14.0),
    ]
    out = []
    for r_label, r_rack in [
        ("GPU-only 9x (21.06/krd)", 21.06),
        ("With switch/manifold +15% (24.22/krd)", 24.219),
    ]:
        for t_label, t_days in turnarounds:
            lam_r = racks * (r_rack / 1000.0) * t_days
            s_racks = spares_for(lam_r, 0.99)
            out.append(
                {
                    "r_label": r_label,
                    "r_rack": r_rack,
                    "t_label": t_label,
                    "t_days": t_days,
                    "lam_racks": lam_r,
                    "s_racks": s_racks,
                    "spare_gpus": s_racks * gpus_per_rack,
                    "stranded_healthy_gpus_per_fault": gpus_per_rack - 1,
                    "spare_pct": s_racks / racks * 100.0,
                }
            )
    # Also compute tray-level on-site spare pool for 228 racks x 18 compute trays = 4,104 trays
    # when broken trays undergo 14-day vendor RMA while racks recover in 4 hours via on-site tray swap!
    trays_total = racks * 18  # 4,104 compute trays
    r_tray = 21.06 / 18.0  # 1.170 / 1,000 tray-days (= 4 * 0.2925)
    lam_tray_14d = trays_total * (r_tray / 1000.0) * 14.0  # 67.22 trays in 14-day RMA
    s_tray_99 = spares_for(
        lam_tray_14d, 0.99
    )  # 87 spare compute trays = 348 GPUs (2.12%!)
    return total_gpus, out, lam_tray_14d, s_tray_99


# ---------------------------------------------------------------- 5. Case-study numbers
def case_studies():
    """Verify exact ratios for Section 5 cases:
    - 5.1 OLCF Titan (Ostrouchov et al., SC20): 18,688 K20X GPUs, ~11,000 replaced (58.9%),
      2016-Q4 peak 813 GPU failures, MTBF drop >33 h -> 2.7 h, old vs new batch 5,320 vs 127
      DBEs/OTBs, 2018-Q4 old MTBF 7.9 h vs new 96 h (12.2x).
    - 5.2 Imbue 4,088-GPU H100 cluster (2024-06): 511 x 8-GPU H100 hosts, 320 IB switches,
      ~10% DOA at power-on (~51 hosts), ~25% PCIe reseat (~128 hosts), >70 C switch ports,
      ~1,800 high symbol-error / link-flap alerts, 10%-20% spare hosts (51-102 hosts).
    """
    titan_gpus = 18_688
    titan_replaced = 11_000
    titan_replaced_pct = titan_replaced / titan_gpus * 100.0
    titan_mtbf_ratio = 96.0 / 7.9

    imbue_hosts = 511
    imbue_gpus = imbue_hosts * 8  # 4,088
    imbue_doa = round(imbue_hosts * 0.10)  # 51
    imbue_pcie = round(imbue_hosts * 0.25)  # 128

    return {
        "titan_replaced_pct": titan_replaced_pct,
        "titan_mtbf_ratio": titan_mtbf_ratio,
        "imbue_gpus": imbue_gpus,
        "imbue_doa": imbue_doa,
        "imbue_pcie": imbue_pcie,
    }


def main():
    print(
        "== 1. Meta Llama 3 405B Table 5 Full Audit (54 days, 16,384 H100 GPUs / 2,048 nodes) =="
    )
    l3 = llama3_table5_audit()
    for comp, cat, cnt, pr_pct in l3["rows"]:
        ex_pct = cnt / l3["unexpected"] * 100.0
        print(
            f"  {comp:32s} | {cat:21s} | {cnt:3d} | printed {pr_pct:5.1f}% | exact {ex_pct:5.1f}%"
        )
    print(
        f"  Total interruptions: {l3['total_all']} = {l3['planned']} planned + {l3['unexpected']} unexpected"
    )
    print(
        f"  Printed % sum: {l3['printed_sum']:.1f}% (Faulty GPU printed 30.1% vs 148/419 = 35.3%)"
    )
    print(
        f"  GPU category sum: {l3['gpu_count']} ({l3['gpu_exact_pct']:.1f}% exact vs {l3['gpu_printed_pct']:.1f}% printed)"
    )
    print(
        f"  Network+NIC: {l3['net_nic_count']} ({l3['net_nic_count'] / 419 * 100:.1f}%) | "
        f"Host other: {l3['host_non_nic_count']} ({l3['host_non_nic_count'] / 419 * 100:.1f}%) | "
        f"Unplanned Maint: {l3['unplanned_maint']} ({l3['unplanned_maint'] / 419 * 100:.1f}%)"
    )
    print(
        f"  Confirmed HW (excl. maint/sw/unknown): {l3['confirmed_hw']}/419 = {l3['confirmed_hw'] / 419 * 100:.1f}% "
        f"(incl. Unplanned Host Maint: {l3['hw_plus_maint']}/419 = {l3['hw_plus_maint'] / 419 * 100:.1f}%)"
    )
    print(
        f"  Job MTTI (all 466): {l3['mtti_all_h']:.2f} h | Unexpected MTTF (419): {l3['mttf_unexp_h']:.2f} h | "
        f"Confirmed HW MTTF (324): {l3['mttf_hw_h']:.2f} h"
    )
    print(
        f"  Rates per 1,000 node-days: unexp={l3['rf_unexp']:.2f}, confirmed_hw={l3['rf_hw_strict']:.2f}, "
        f"hw+maint={l3['rf_hw_maint']:.2f}; GPU annualized interruption rate={l3['gpu_annual_rate'] * 100:.2f}%/yr"
    )

    print("\n== 2. Cross-Fleet Empirical Normalization ==")
    cf = cross_fleet_audit()
    print(
        f"  Meta RSC-1 r_f={cf['rsc1_rf']:.2f} vs RSC-2 r_f={cf['rsc2_rf']:.2f} / 1k node-days ({cf['rsc_ratio']:.2f}x)"
    )
    print(
        f"  Meta 16,384-GPU MTTF: RSC-1={cf['rsc1_mttf_16k_h']:.2f} h, RSC-2={cf['rsc2_mttf_16k_h']:.2f} h; "
        f"RSC-1 131,072-GPU={cf['rsc1_mttf_131k_h']:.2f} h"
    )
    print(
        f"  Fire-Flyer 2 (10k A100): {cf['ff2_total_xid']} Xids -> xid_74={cf['ff2_xid74_pct']:.2f}%, "
        f"SW Xids={cf['ff2_sw_pct']:.2f}%, Row-Remap success 245/247={cf['ff2_remap_success']:.2f}%"
    )
    print(
        f"  Fire-Flyer 2 6-month HW events (n={cf['ff2_6m_total']}): IB flash cuts = 89 ({cf['ff2_ib_share']:.1f}%)"
    )
    print(
        f"  Alibaba HPN: NIC-ToR link 0.057%/mo = {cf['hpn_link_afr']:.2f}%/yr (~{cf['hpn_link_fit']:.0f} FIT), "
        f"ToR crash 0.051%/mo = {cf['hpn_tor_afr']:.2f}%/yr; 16k-GPU links fail {cf['link_fails_per_month_16k']:.2f}/mo"
    )
    print(
        f"  Acme Seren/Kalos: Infra failures = {cf['acme_infra_num']} events, {cf['acme_infra_pct']:.2f}% of failed GPU-time"
    )
    print(
        f"  OLCF Summit 2020: top-3 user-app XIDs = {cf['summit_app_pct']:.2f}%, "
        f"1 node = {cf['summit_nvlink_super_node_share']:.1f}% of NVLink errors, "
        f"1 node = {cf['summit_prf_top_node_share']:.1f}% of page-retirement failures"
    )

    print("\n== 3A. Series Job-Level MTBF (hours) & 24h Uninterrupted Survival ==")
    for row in series_job_mtbf_table():
        g, nd = row["gpus"], row["nodes"]
        m_r2 = row["mttf_h"]["RSC-2 mature (r_f=2.34)"]
        m_l3 = row["mttf_h"]["Llama-3 unexp (r_f=3.79)"]
        m_r1 = row["mttf_h"]["RSC-1 early (r_f=6.50)"]
        m_pk = row["mttf_h"]["RSC-1 wave peak (r_f=17.50)"]
        s_r2 = row["surv_24h"]["RSC-2 mature (r_f=2.34)"] * 100.0
        s_l3 = row["surv_24h"]["Llama-3 unexp (r_f=3.79)"] * 100.0
        s_r1 = row["surv_24h"]["RSC-1 early (r_f=6.50)"] * 100.0
        print(
            f"  {g:7,d} GPUs ({nd:5,d} nodes): RSC-2={m_r2:7.2f}h (24h {s_r2:5.1f}%) | "
            f"Llama3={m_l3:7.2f}h (24h {s_l3:5.1f}%) | RSC-1={m_r1:7.2f}h (24h {s_r1:5.1f}%) | Peak={m_pk:6.2f}h"
        )

    print(
        "\n== 3B. Lemon-Node Two-Population Mixture (p_lemon=1.5%, r0=2.0/knd, 2,048 nodes) =="
    )
    for r in lemon_mixture_model():
        infl_pct = (r["inflation_x"] - 1.0) * 100.0
        print(
            f"  kappa={r['kappa']:2d}x: r_eff={r['r_eff']:.2f}/knd (+{infl_pct:4.1f}%), "
            f"31 lemon nodes cause {r['lemon_share_pct']:5.1f}% of faults, 16k-GPU MTBF={r['mttf_16k_h']:.2f} h"
        )

    print(
        "\n== 3C. Weibull Infant-Mortality Hazard Amplification (beta=0.55, 1-yr F=8%) =="
    )
    eta, lam_c_knd, w_rows = weibull_infant_amplification()
    print(
        f"  Calibrated eta={eta:.1f} days, constant-rate baseline={lam_c_knd:.3f}/1,000 node-days"
    )
    for wr in w_rows:
        print(
            f"  Window {wr['days']:3d} d: Weibull cum={wr['f_weib_pct']:5.2f}% vs Exp={wr['f_exp_pct']:5.2f}% | "
            f"window avg rate {wr['avg_rate_ratio']:5.2f}x | day-{wr['days']} hazard {wr['inst_hazard_ratio']:5.2f}x"
        )

    print(
        "\n== 4A. Global vs Rail-Pod (16x128) vs SuperPOD-SU (64x32) Spares for 2,048 Nodes (99% Joint) =="
    )
    for c in topology_spare_comparison():
        print(
            f"  {c['rf_label']} T={c['t_days']:2d}d: Global lam={c['lam_glob']:6.2f} -> S={c['s_glob']:3d} ({c['pct_glob']:5.2f}%) | "
            f"16-Seg: {c['s_seg']:2d}/seg={c['tot_16']:3d} ({c['pct_16']:5.2f}%, {c['mult_16']:.2f}x) | "
            f"64-SU: {c['s_su']:2d}/SU={c['tot_64']:4d} ({c['pct_64']:5.2f}%, {c['mult_64']:.2f}x)"
        )

    print("\n== 4B. Stranded Spares Sweep (N=2,048, r_f=2.34, T=7d, mean 33.55 out) ==")
    lam_seg, seg_rows, lam_su, su_rows = stranded_spares_sweep()
    print(f"  [16 Segments x 128 nodes, lam_seg = {lam_seg:.2f}]")
    for sr in seg_rows:
        print(
            f"    s={sr['s_per_dom']}/seg (total {sr['total_spares']:3d}, {sr['spare_pct']:5.2f}%): "
            f"P_seg={sr['p_dom_pct']:6.2f}%, P_joint16={sr['p_joint_pct']:6.2f}%, "
            f"stockout={sr['stockout_pct']:6.2f}%, E[unused spares]={sr['exp_unused_spares']:5.1f}"
        )
    print(f"  [64 SUs x 32 nodes, lam_su = {lam_su:.3f}]")
    for sr in su_rows:
        print(
            f"    s={sr['s_per_dom']}/SU  (total {sr['total_spares']:3d}, {sr['spare_pct']:5.2f}%): "
            f"P_su ={sr['p_dom_pct']:6.2f}%, P_joint64={sr['p_joint_pct']:6.2f}%, "
            f"stockout={sr['stockout_pct']:6.2f}%, E[unused spares]={sr['exp_unused_spares']:5.1f}"
        )

    print(
        "\n== 4C. GB200 NVL72 Copper-Backplane Supernode (228 Racks = 16,416 GPUs) =="
    )
    tot_g, nvl_rows, lam_tray, s_tray = nvl72_rack_domain_math()
    for nr in nvl_rows:
        print(
            f"  {nr['r_label']} | {nr['t_label']:34s}: lam={nr['lam_racks']:5.2f} racks -> "
            f"S_99={nr['s_racks']:2d} racks ({nr['spare_gpus']:4d} GPUs, {nr['spare_pct']:5.2f}%)"
        )
    print(
        f"  Decoupled two-tier strategy (4h tray swap + 14d tray RMA across 4,104 trays): "
        f"lam_tray={lam_tray:.2f} -> S_tray_99={s_tray} trays ({s_tray * 4} GPUs = {s_tray * 4 / tot_g * 100:.2f}%) "
        f"+ 3 spare racks (216 GPUs = 1.32%) => total {s_tray * 4 + 216} GPUs ({(s_tray * 4 + 216) / tot_g * 100:.2f}% vs 38.16%!)"
    )

    print("\n== 5. Case-Study Verification ==")
    cs = case_studies()
    print(
        f"  OLCF Titan: 11,000 / 18,688 = {cs['titan_replaced_pct']:.1f}% GPUs replaced; "
        f"new vs old batch MTBF 96 h / 7.9 h = {cs['titan_mtbf_ratio']:.1f}x"
    )
    print(
        f"  Imbue H100: 511 hosts = {cs['imbue_gpus']} GPUs; ~10% DOA = ~{cs['imbue_doa']} hosts; "
        f"~1/4 PCIe reseat = ~{cs['imbue_pcie']} hosts"
    )


if __name__ == "__main__":
    main()
