#!/usr/bin/env python3
"""FAC-09 火灾与灭火：可复算算例（只用标准库）.

运行：python3 calc/09.py
每个函数对应正文或配图里的一组数字，docstring 写明公式与出处。
标注「示意」的输入参数是按机制构造的算例，不是任何具体机房的实测值。
"""

from __future__ import annotations

import math

# UNEP HTOC Technical Note #1 Rev.3, Table 1-3 / Table 1-8：比容 s = k1 + k2 * t (m^3/kg)
K = {
    "FK-5-1-12": (0.0664, 0.000274),
    "HFC-227ea": (0.1269, 0.00052),
    "IG-541": (0.65799, 0.00239),
}
# FM Global DS 5-32 Table D-2：带电 Class C（≤480 V）设计浓度 (vol %)
DESIGN_C_ENERGIZED = {"FK-5-1-12": 4.7, "HFC-227ea": 7.0, "IG-541": 38.5}
O2_AMBIENT = 20.95  # 干空气氧体积分数 (%)


def bbu_rack_energy_kwh(
    cell_v: float, cell_ah: float, cells_per_module: int, modules: int
) -> float:
    """FM DS 5-32 §3.2.6：单电芯 kWh = Ah × V / 1000，再乘每模组电芯数、每柜模组数.

    示意参数：3.6 V / 2.5 Ah 电芯，每模组 300 颗，每柜 6 个模组。
    FM 以 20 kWh/柜为界，超过即按储能系统（DS 5-33）处理。
    """
    return cell_ah * cell_v / 1000.0 * cells_per_module * modules


def sealed_room_vent_gas(
    energy_kwh: float, room_m3: float, racks: int, l_per_wh: float = 2.0
) -> dict:
    """热失控产气在密闭房间内的体积分数（完全混合、无排风、不燃烧时的上界）.

    产气量上界 2 L/Wh、混合气可燃下限 LFL 取 6%、排风控制线 25% LFL = 1.5%，
    均出自 Sandia SAND2023-00556R §3.1。
    C = Vg / (Vroom + Vg)；保持 C ≤ Climit 需 Vroom ≥ Vg × (1 − Climit) / Climit。
    """
    vg = energy_kwh * l_per_wh * racks  # kWh × L/Wh = m^3
    conc = 100.0 * vg / (room_m3 + vg)
    need_15 = vg * (1 - 0.015) / 0.015
    need_60 = vg * (1 - 0.06) / 0.06
    return {
        "vg_m3": vg,
        "conc_pct": conc,
        "room_for_25lfl_m3": need_15,
        "room_for_lfl_m3": need_60,
    }


def halocarbon_mass_kg(
    agent: str, volume_m3: float, conc_pct: float, t_c: float = 20.0
) -> float:
    """NFPA 2001 卤代烃全淹没：W = (V / s) × C / (100 − C)，s 取最低设计温度下的比容."""
    k1, k2 = K[agent]
    s = k1 + k2 * t_c
    return volume_m3 / s * conc_pct / (100.0 - conc_pct)


def inert_gas_volume_m3(volume_m3: float, conc_pct: float) -> float:
    """NFPA 2001 惰性气体自由排气淹没：X = (s_ref / s) × ln[100 / (100 − C)].

    参考温度与最低设计温度都取 20 ℃ 时 s_ref / s = 1，返回 20 ℃ 常压下的气体体积 (m^3)。
    """
    return volume_m3 * math.log(100.0 / (100.0 - conc_pct))


def residual_o2_pct(agent_conc_pct: float) -> float:
    """惰性气体等压稀释后的残余氧：O2 = 20.95 × (1 − C / 100)."""
    return O2_AMBIENT * (1.0 - agent_conc_pct / 100.0)


def storage_litres_per_1000m3() -> dict:
    """UNEP TN#1 Table 1-6 / 1-9：Class A 设计浓度下每 m^3 防护容积所需储瓶容积.

    哈龙 1301 为 0.0003059 m^3/m^3；FK-5-1-12 为其 1.52 倍，HFC-227ea 为 1.78 倍；
    IG-541 表中直接给出 3.04 L/m^3（按最低储瓶压力估算）。
    """
    halon = 0.0003059 * 1000.0 * 1000.0  # L per 1,000 m^3
    return {
        "Halon 1301": halon,
        "FK-5-1-12": halon * 1.52,
        "HFC-227ea": halon * 1.78,
        "IG-541": 3.04 * 1000.0,
    }


def sprinkler_demand(
    density_mm_min: float, area_m2: float, minutes: float = 60.0
) -> tuple[float, float]:
    """FM DS 5-32 §2.3.2.7.4/2.3.2.7.5：流量 = 喷水强度 × 作用面积；水量 = 流量 × 60 min."""
    flow_l_min = density_mm_min * area_m2
    return flow_l_min, flow_l_min * minutes / 1000.0


def gpm_ft2_to_mm_min(gpm_ft2: float) -> float:
    """喷水强度换算：1 gpm/ft^2 = 3.785411784 L/min ÷ 0.09290304 m^2 = 40.746 mm/min."""
    return gpm_ft2 * 3.785411784 / 0.09290304


def spl_free_field(lw_db: float, r_m: float) -> float:
    """顶棚喷嘴向下半球辐射的直达声：Lp = Lw − 10·log10(2π r^2)（指向性因子 Q = 2）.

    只算直达声，忽略房间混响；声功率级若是总声级而非单个三分之一倍频程的值，与 110 dB 的逐频带判据相比会偏高，所以不能当作下界。喷嘴声功率级 145 dB 与 138 dB
    出自 Johnson Controls 2018 白皮书；110 dB 为其建议上限，100 dB 为 FM DS 5-32 缺省值。
    """
    return lw_db - 10.0 * math.log10(2.0 * math.pi * r_m * r_m)


def distance_for_spl(lw_db: float, limit_db: float) -> float:
    """由 Lp = Lw − 10·log10(2π r^2) 反解 r = sqrt(10^((Lw − Lp)/10) / (2π))."""
    return math.sqrt(10.0 ** ((lw_db - limit_db) / 10.0) / (2.0 * math.pi))


def max_lw_for_limit(limit_db: float, r_m: float) -> float:
    """在距离 r 处不超过 limit_db 所允许的最大喷嘴声功率级."""
    return limit_db + 10.0 * math.log10(2.0 * math.pi * r_m * r_m)


def minutes_between(h1: int, m1: int, h2: int, m2: int, day_offset: int = 0) -> int:
    """同一时区两个时刻之间的分钟数，day_offset 为跨越的天数."""
    return day_offset * 1440 + (h2 * 60 + m2) - (h1 * 60 + m1)


def ovh_timeline() -> dict:
    """BEA-RI MTE-BEARI-2022-005 §V、§VI：以 00:35 首个火警为 t0 的各节点分钟数."""
    t0 = (0, 35)
    events = {
        "call_sis_0042": (0, 42),
        "cut_order_0058": (0, 58),
        "sis_arrive_0059": (0, 59),
        "sbg2_backup_off_0113": (1, 13),
        "other_backup_off_0128": (1, 28),
        "upstream_cut_0150": (1, 50),
        "sbg2_full_0200": (2, 0),
        "still_live_0214": (2, 14),
        "secured_water_0230": (2, 30),
        "europa_0257": (2, 57),
        "no_current_0328": (3, 28),
        "controlled_0645": (6, 45),
        "extinguished_1002": (10, 2),
    }
    out = {k: minutes_between(*t0, *v) for k, v in events.items()}
    out["order_to_secured"] = minutes_between(0, 58, 2, 30)
    out["upstream_to_secured"] = minutes_between(1, 50, 2, 30)
    out["upstream_to_still_live"] = minutes_between(1, 50, 2, 14)
    return out


def kakao_timeline() -> dict:
    """韩国科学技术信息通信部 2022-12-06 通报：10-15 15:19 起火后的各节点."""
    ext = minutes_between(15, 19, 23, 45)
    power = minutes_between(15, 19, 5, 0, day_offset=4)  # 10-19 05:00
    full = minutes_between(15, 19, 23, 0, day_offset=5)  # 10-20 23:00
    return {
        "extinguished_min": ext,
        "power_restored_min": power,
        "kakao_full_min": full,
    }


def fmt_hm(minutes: int) -> str:
    """分钟数格式化为「约 X.X 小时」；通报时刻都带「左右」，不给到分钟."""
    return f"约 {minutes / 60:.1f} 小时"


if __name__ == "__main__":
    print("算例 1  BBU 机柜能量与密闭房间内的热失控产气（示意）")
    e = bbu_rack_energy_kwh(3.6, 2.5, 300, 6)
    print(
        f"  单电芯 {3.6 * 2.5:.1f} Wh，单模组 {3.6 * 2.5 * 300 / 1000:.1f} kWh，单柜 {e:.1f} kWh（FM 门槛 20 kWh）"
    )
    for n in (1, 2, 3):
        g = sealed_room_vent_gas(e, 1000.0, n)
        print(
            f"  {n} 柜全部热失控：产气上界 {g['vg_m3']:.1f} m^3，1,000 m^3 密闭房间体积分数 {g['conc_pct']:.2f}%"
        )
    g1 = sealed_room_vent_gas(e, 1000.0, 1)
    print(
        f"  1 柜产气压在 1.5%（25% LFL）以下需房间 ≥ {g1['room_for_25lfl_m3']:.1f} m^3；压在 6% LFL 以下需 ≥ {g1['room_for_lfl_m3']:.1f} m^3"
    )

    print("\n算例 2  吸气式感烟预警阈值与点式探测器阈值之比（Xtralis 2008 测试设定）")
    print(f"  1.4 / 0.03 = {1.4 / 0.03:.1f} 倍")

    print("\n算例 3  1,000 m^3 机房带电 Class C 设计浓度下的药剂量（20 ℃）")
    for ag in ("FK-5-1-12", "HFC-227ea"):
        w = halocarbon_mass_kg(ag, 1000.0, DESIGN_C_ENERGIZED[ag])
        print(f"  {ag} {DESIGN_C_ENERGIZED[ag]}%：{w:.1f} kg（{w / 1000:.3f} kg/m^3）")
    print("  交叉校验 UNEP Table 1-6（ISO Class A 浓度）：")
    print(
        f"    HFC-227ea 7.9% → {halocarbon_mass_kg('HFC-227ea', 1.0, 7.9):.3f} kg/m^3（表列 0.625）"
    )
    print(
        f"    FK-5-1-12 5.3% → {halocarbon_mass_kg('FK-5-1-12', 1.0, 5.3):.3f} kg/m^3（表列 0.779）"
    )
    x = inert_gas_volume_m3(1000.0, DESIGN_C_ENERGIZED["IG-541"])
    print(f"  IG-541 38.5%：20 ℃ 常压气体 {x:.1f} m^3")
    for c in (38.5, 39.9, 43.0, 52.0):
        print(f"  惰性气体浓度 {c}% → 残余氧 {residual_o2_pct(c):.2f}%")
    for k, v in storage_litres_per_1000m3().items():
        print(f"  储瓶容积（Class A，1,000 m^3）{k}: {v:,.0f} L")

    print("\n算例 4  含锂电 BBU 机房喷淋供水（8 mm/min，60 min）")
    for name, area in (("湿式/单联锁 230 m^2", 230.0), ("双联锁 320 m^2", 320.0)):
        f, v = sprinkler_demand(8.0, area)
        print(f"  {name}：流量 {f:,.0f} L/min，60 min 水量 {v:.1f} m^3")
    print(f"  作用面积增加 {100 * (320 - 230) / 230:.1f}%")
    print(
        f"  UL FSRI Test 3 喷水强度 0.5 gpm/ft^2 = {gpm_ft2_to_mm_min(0.5):.1f} mm/min；FM 0.2 gpm/ft^2 = {gpm_ft2_to_mm_min(0.2):.2f} mm/min"
    )

    print("\n算例 5  喷嘴直达声压级（半球自由场，忽略混响）")
    radii = (1.0, 2.0, 3.0, 5.0, 10.0)
    for lw in (145.0, 138.0):
        row = ", ".join(f"{r:g} m {spl_free_field(lw, r):.1f}" for r in radii)
        print(f"  Lw {lw:.0f} dB：{row}")
        print(
            f"    降到 110 dB 需 {distance_for_spl(lw, 110.0):.1f} m，降到 100 dB 需 {distance_for_spl(lw, 100.0):.1f} m"
        )
    print(
        f"  2 m 处 ≤110 dB 允许 Lw ≤ {max_lw_for_limit(110.0, 2.0):.1f} dB；≤100 dB 允许 Lw ≤ {max_lw_for_limit(100.0, 2.0):.1f} dB"
    )
    print(
        f"  145 dB 喷嘴比 2 m/110 dB 的上限高 {145.0 - max_lw_for_limit(110.0, 2.0):.1f} dB"
    )

    print("\n算例 6  OVH SBG2 时间线（t0 = 00:35）")
    tl = ovh_timeline()
    for k, v in tl.items():
        print(f"  {k}: t+{v} min")
    print(
        f"  扑灭距首警 {tl['extinguished_1002'] // 60} 小时 {tl['extinguished_1002'] % 60} 分；SBG1 损毁房间占比 {100 * 4 / 12:.1f}%"
    )

    print("\n算例 7  SK C&C 板桥 / Kakao 时间线（10-15 15:19 起火）")
    for k, v in kakao_timeline().items():
        print(f"  {k}: {v} min = {fmt_hm(v)}")
    print(f"  ING 布加勒斯特 13:00–23:00：{minutes_between(13, 0, 23, 0) // 60} 小时")
