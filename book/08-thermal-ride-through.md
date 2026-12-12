# FAC-08｜制冷｜制冷中断后的热时间常数：升温速率、蓄冷、温度告警阈值与有序关机次序

> **一句话**：市电切换柴发或毫秒级晃电时，挂在双变换 UPS 后的 IT 设备零中断满载发热，而接在柴发母线上的冷机重启带载需 4–15 分钟；单柜功率从 5 kW 升至 40 kW 时，机房从 22 ℃ 升到 32 ℃ 的缓冲时间从 9.1 分钟缩至 1.1 分钟，若无蓄冷罐与分阶段主动卸载，硬件会在冷源恢复前无序断电，把业务恢复拖长到十几个小时。
>
> 🎯 **这篇文档解决什么问题**：制冷中断现场常出现四类误判：以为柴发 60 秒合闸就等于恢复制冷，忽略了冷机控制器断电超过 4–5 ms 就会触发 10–15 分钟的重启周期；只按空气体积算温升，或反过来高估机架钢铁在最初几十秒的吸热能力；依赖 BMC 出厂告警阈值（如 Dell 手册示例中的 42 ℃ 告警、47 ℃ 严重告警）兜底，导致交换机与存储先于计算掉电、带外控制台失联；冷源恢复后猛开冷机，4 分钟降温 13 ℃，远超 ASHRAE 任意 15 分钟 5 ℃ 的温变上限。本篇拆解冷热时间常数错配、气固耦合热容、连续制冷与分层蓄冷罐算术、五层温度阈值与有序卸载次序，并用公开复盘逐项验证。
>
> 使用方式：第 1 章建立瞬态热模型，拆解空气与服务器固体热容；第 2 章讲 Uptime 连续制冷分级、水泵风机进 UPS 与分层蓄冷罐；第 3 章对齐五层热阈值、分批卸载与逆序复电；第 4 章给出可复算算例；第 5 章复盘 Google Cloud 荷兰 2026、AWS 东京 2019 与 Azure 美东 2022 三起事故并附推演；值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **UPS 保住了满载发热，冷源却留下 4–15 分钟产冷空窗**：Schneider Electric WP 179（Rev 1）指出，市电中断时 IT 负载由 UPS 持续供电排热，而冷机控制器只能耐受不到 1/4 工频周期（50 Hz 为 5 ms，60 Hz 为 4 ms）的断电；哪怕柴发 60 秒合闸，标准冷机自检建压并恢复产冷仍需 10–15 分钟，快启冷机也需 4–5 分钟 [[1]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf)。IT 设备靠备用电源继续运行、冷却设备要等柴发供电后才能重启，这段少冷或无冷的时段是机房升温的起点 [[9]](https://doi.org/10.1109/ITHERM.2018.8419583)。
- **撑住分钟级窗口的是气流耦合的服务器金属热容，但高密机柜把窗口压进读秒级**：按第 4 章 100 柜机房算例，单柜净空气热容仅 38.2 kJ/℃，而 545 kg 钢架与服务器的名义固体热容达 314.5 kJ/℃（空气的 8.2 倍）。Pardey 与 VanGilder 实测 2U 服务器瞬态换热有效度在 0.85–1 之间 [[8]](https://doi.org/10.1109/ITHERM.2014.6892433)。按单柜有效耦合热容 274.3 kJ/℃ 从 22 ℃ 起算，5 kW/柜升至 32 ℃（A1）和 40 ℃（关机线）分别有 9.1 分钟和 16.5 分钟；40 kW/柜则缩至 1.1 分钟（69 秒）和 2.1 分钟（123 秒）。
- **Uptime 三类连续制冷中仅 Class A 消除断电温升，蓄冷容积取决于温差与分层效率**：TUI809 将连续制冷分为无 UPS 的 Class C、仅风机进 UPS 的 Class B，以及风机与二次泵进 UPS 配蓄冷罐的 Class A [[2]](http://wilsonengineered.com/Tech/TUI809ContinuousCooling_WP.pdf)；仅 Tier IV 强制要求连续制冷 [[3]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf) [[4]](https://journal.uptimeinstitute.com/myths-and-misconceptions-regarding-the-uptime-institutes-tier-certification-system/)。立式分层蓄冷罐分层效率因子（FOM）通常为 85%–95% [[10]](https://www.cedengineering.ca/userfiles/M04-028%20-%20Air%20Conditioning%20with%20Thermal%20Energy%20Storage.pdf)；2,000 kW 冷负荷下将温差从 6.0 ℃ 拉大到 8.3 ℃（FOM 按 0.85→0.90）并配 5 分钟快启冷机，储水体积可从 84.4 m³ 压至 19.2 m³。
- **编排层需在 28–40 ℃ 主动分级卸载，把控制面与带外留到最后**：Dell iDRAC9 RACADM 手册示例输出中进风告警线为 42 ℃、严重告警线为 47 ℃ [[13]](https://www.dell.com/support/manuals/en-us/poweredge-r7615/idrac9_7.xx_racadm_pub/getsensorinfo?guid=guid-a0d65099-56ce-460b-baef-18ff746ffd02&lang=en-us)，等到硬件自保会引发脏页丢失、存储重平衡风暴与控制台失联。1,000 kW 混合机房按 28 ℃ 切无状态、31 ℃ 训练异步存盘停机 [[18]](https://pytorch.org/blog/reducing-checkpointing-times/)、34 ℃ 停缓存、37 ℃ 冻结刷盘停存储 [[19]](https://docs.ceph.com/en/latest/rados/operations/health-checks/)、40 ℃ 停控制面执行降载，触及 40 ℃ 的时间从 8.2 分钟拉长至 30.7 分钟（3.7 倍）。
- **修冷源往往只需几小时，存储校验与逆序拉起却耗时十余小时**：2026 年 7 月 Google Cloud 荷兰 `europe-west4-a` 因 3 ms 电压暂降停掉水泵，大厅升至 44 ℃，6 组 NetApp 存储集群先于裸金属服务器高温关机；281 分钟后制冷恢复，网络、存储与裸金属服务器的恢复又持续到次日 08:42，客户影响窗口共 14 小时 55 分钟 [[21]](https://status.cloud.google.com/incidents/3BvH3LVGcupoYqV6F4Nw)。回冷速率还受 ASHRAE 任意 15 分钟温变 ≤5 ℃ 限制 [[5]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)，超温运行曾使某站点随后 6 周硬件故障率升至常态 4 倍以上 [[2]](http://wilsonengineered.com/Tech/TUI809ContinuousCooling_WP.pdf)。

本篇处在散热连续性维度的瞬态收口处：FAC-05 讲稳态风冷气流组织，FAC-06 讲一次侧冷机与热浪出力退化，FAC-07 讲液冷二次侧回路，本篇回答制冷中断后几分钟内怎样升温、蓄冷与有序退场。它与另外三个维度直接咬合：UPS 与柴发接力（[FAC-02](./02-ups-generator.md)）制造了「IT 不断电而空调断电」的前提；单区关机后区域控制面是否存活取决于物理故障域隔离（[FAC-11](./11-physical-fault-domains.md)）；高密 GPU 机柜则把设施热缓冲与软件功率封顶绑成同一个控制环（[FAC-17](./17-gpu-rack-power-density.md)）。

![UPS 保住了满载发热，冷机重启却留下 11 分钟空窗](assets/08-thermal-ride-through/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · 绝热升温机制 | 柴发 1 分钟合闸，为何机房仍在第 5–10 分钟超温 | 冷机 4–5 ms 复位、气固热容耦合、高密与封闭通道效应 | WP 179 模型、ITherm 换热有效度 |
| 第 2 章 · 设施侧续命 | 蓄冷罐建多大，水泵风机怎样进 UPS 不跳闸 | Uptime Class A/B/C、斜温层 FOM、复产旁路、防回冷冲击 | Tier IV 标准、分层蓄冷算术 |
| 第 3 章 · 阈值与有序关机 | 进风几度开始卸载，先停谁、后停谁、复电先起谁 | ASHRAE 5/20 限值、五层热阈值对齐、保控制面卸载 | Redfish、K8s 优雅关机、Slurm、Ceph |
| 第 4 章 · 可复算算例 | 怎样算出升温分钟数、水罐体积和降载积分收益 | 有效热容公式、零温漂蓄冷公式、含延迟分段积分 | `calc/08.py` |
| 第 5 章 · 公开事故与推演 | 真实云机房失冷谁先死、为何恢复要十几个小时 | 3 ms 暂降停泵、PLC 失去响应、UPS 振荡停空调、存储超时 | 官方事故复盘 |
| 第 6 章 · Runbook | 日常核查哪些配置，失冷告警后每分钟做什么 | 12 项量化检查与分级处置 | `ipmitool`、Redfish、`nvidia-smi`、`ceph` |

## 第 1 章 · 绝热升温机制：UPS 保住了发热，冷源却掉了链子

根据能量守恒，服务器从 PDU 取用的电功率最终几乎 100% 转化为排向空气或冷却液的热功率 $`P_{\text{IT}}`$。稳态下 $`P_{\text{IT}}`$ 与制冷功率 $`P_{\text{cool}}`$ 平衡；一旦供电扰动或控制故障打破平衡，机房即转入非稳态升温。

### 1.1 供电连续性与制冷连续性的时间常数错配

在多数 Tier II 与 Tier III 机房中，IT 与制冷配电路径是分叉的：服务器、存储与网络挂在双变换 UPS 后实现 0 ms 不断电（见 [FAC-02](./02-ups-generator.md)），而冷机、水泵、冷却塔与精密空调（CRAC/CRAH）因电机堵转启动电流达额定 5–8 倍且功耗占全站 15%–30%，通常只接柴发机械母线而不进 IT UPS。WP 179 拆解了由此产生的三段无冷空窗 [[1]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf)：

- **4–5 ms 的控制掉线门槛**：冷机微处理器控制板通常只能撑过不到 1/4 工频周期（50 Hz 为 5 ms，60 Hz 为 4 ms）的断电。一次电网雷击电压暂降，或供电恢复后 ATS 从柴发回切市电时的 100 ms–1 s 开路间隙，都会让冷机控制器复位并进入停机重启序列。
- **0–1 分钟第一温升峰（无风无水）**：市电断开到柴发合上机械母线约需 30–60 秒（WP 179 Example 1 取 60 秒）。若 CRAH 风机未接 UPS，送风停滞，服务器风扇强抽冷通道残气并将热风排入热通道，经顶部或盲板缝隙短路回流，形成第一轮陡峭温升峰。
- **1–11 分钟第二温升峰（有风无冷）**：第 60 秒柴发带起风机与水泵，管网残余冷水短暂压缓温升；但冷机仍需完成油压建立、导叶归零、压差平衡与压缩机分级加载。标准离心冷机从通电到额定产冷需 10–15 分钟（算例第 11 分钟产冷），带变频与控制保电的快启（quick-start）冷机也需 4–5 分钟。管网存水在 1–2 分钟热透后，机房进入整体绝热升温的第二温升峰。

### 1.2 空气热容与金属固体热容：紧凑瞬态服务器模型

混凝土外墙虽厚，但表面自然对流换热极慢，在 5–15 分钟尺度内几乎不参与吸热。将机房视为绝热控制体，瞬态能量方程为：

$$C_{\text{eff}} \frac{dT}{dt} = P_{\text{IT}} - P_{\text{cool}}(t)$$

当 $`P_{\text{cool}}(t) = 0`$ 时，升温斜率 $`dT/dt = P_{\text{IT}} / C_{\text{eff}}`$。只算空气会严重低估缓冲时间，把全部钢铁质量算满又会高估初态吸热。取 WP 179 Example 1 的几何与质量基准：面积 $`30\text{ m} \times 24\text{ m} = 720\text{ m}^2`$、净高 $`4.0\text{ m}`$ 加 $`0.6\text{ m}`$ 架空地板的 100 柜大厅，扣除柜体后净空气体积约 $`3,180\text{ m}^3`$（单柜 $`31.8\text{ m}^3`$）。22 ℃ 下干空气密度 $`\rho_{\text{air}} = 1.196\text{ kg/m}^3`$、比热容 $`c_{p,\text{air}} = 1.005\text{ kJ/(kg·℃)}`$，单柜空气热容仅为：

$$c_{\text{air,rack}} = 31.8 \times 1.196 \times 1.005 \approx 38.2\text{ kJ/℃}$$

而 WP 179 算例中单柜连同设备总重 $`545\text{ kg}`$，本篇按示意比例拆分为 $`125\text{ kg}`$ 钢架与地板（比热容 $`0.50\text{ kJ/(kg·℃)}`$，热容 $`62.5\text{ kJ/℃}`$）及 $`420\text{ kg}`$ 2U 服务器群（综合比热容 $`0.60\text{ kJ/(kg·℃)}`$，热容 $`252.0\text{ kJ/℃}`$），单柜名义固体热容达 $`314.5\text{ kJ/℃}`$，是空气的 8.2 倍。

固体热容能否及时吸热取决于气固换热。VanGilder 等人在 ASME InterPACK 2013 回顾了紧凑瞬态服务器热模型，其中无量纲「服务器换热有效度」$`\varepsilon \in [0, 1]`$ 表征服务器与过流空气的换热能力，并建立了测量 ε 的实验方法 [[7]](https://doi.org/10.1115/IPACK2013-73155)；Pardey 与 VanGilder 随后用改进的实验装置实测三种 2U 服务器配置，测得 $`\varepsilon`$ 为 0.85–1，内部板卡、电源与硬盘装填越密越接近 1 [[8]](https://doi.org/10.1109/ITHERM.2014.6892433)。这解释了失冷后的两段斜率：

1. **最初 30–60 秒快变斜率**：刚停风或热风短路回流时，机架和厚外壳尚未来得及建立温差，本篇假设仅空气与约 20% 的服务器热容（散热片表层）参与吸热（单柜快变热容约 $`88.6\text{ kJ/℃}`$），10 kW/柜下初始斜率达 $`6.8\text{ ℃/min}`$，符合 WP 179「无制冷时最大升温速率易达 5 ℃/min 以上」的观察。
2. **分钟级循环耦合斜率**：气流持续冲刷服务器腔体后，本篇把服务器热容按 $`\varepsilon_{\text{srv}} = 0.85`$ 折算参与、被动钢架短时按 $`0.35`$ 参与（简化假设：在 VanGilder 与 Pardey 的紧凑模型里，热容与换热有效度是两个独立参数，有效度描述气流与服务器之间的换热能力，不是热容的参与比例），单柜有效耦合热容升至 $`c_{\text{eff}} = 38.2 + 0.85 \times 252.0 + 0.35 \times 62.5 = 274.3\text{ kJ/℃}`$（百柜全厅 $`27.43\text{ MJ/℃}`$），10 kW/柜斜率回落至 $`2.19\text{ ℃/min}`$。

### 1.3 压缩热时间常数的四个现代工程趋势

从初温 $`T_0`$ 升至上限 $`T_{\lim}`$ 的可用窗口为 $`\tau_{\text{th}} = C_{\text{eff}} (T_{\lim} - T_0) / P_{\text{IT}}`$。现代机房的四项演进都在单向压缩它：

- **功率密度十倍跃升而金属质量饱和**：单柜功率从 5 kW 推至 40–80 kW，柜体承重却限制质量仅增约 1.5–2 倍。按 $`c_{\text{eff}} = 274.3\text{ kJ/℃}`$ 从 22 ℃ 起算，5 kW/柜到 32 ℃（A1）和 40 ℃ 有 9.1 分钟和 16.5 分钟；40 kW/柜缩至 1.1 分钟（69 秒）和 2.1 分钟（123 秒）；80 kW/柜仅 0.6 分钟（34 秒）和 1.0 分钟（62 秒），即便按 1,000 kg 重柜（$`481.2\text{ kJ/℃}`$）校验也只有 1.0 分钟（60 秒）和 1.8 分钟（108 秒）。液冷冷板断流后的热时间常数更短：FAC-07 引用的实测中 160 W CPU 在 45 ℃ 供液下双泵全停 23 s 即升至 87 ℃ 降频，按其算例 700–1,000 W 芯片从 65 ℃ 冲到 85 ℃ 降频线只需 3–4 s（见 [FAC-07](./07-liquid-cooling.md)）。
- **冷热通道封闭在停风时变成集热笼**：稳态下封闭通道隔绝掺混（见 [FAC-05](./05-air-cooling-airflow.md)），但若采用行级空调且末端风机不进 UPS，断电时狭窄通道空气量极小，高温排风无法向大厅顶部扩散，从门缝与盲板缺口高浓度倒灌，局部温升比开放机房更快；WP 179 同时指出，周边空调配吊顶回风或开孔地板送风的封闭通道，失冷初期反而因冷侧热容隔离而延缓升温 [[1]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf)。
- **抬高送风与水温设定点削薄温差余量**：冷冻水每提温 1 ℃ 约省 3.5% 冷机功耗，但把常态进风从 20 ℃ 提到 25 ℃ 后，距 32 ℃ A1 线的余量从 12 ℃ 减为 7 ℃，缓冲时间原地缩水 41.7%。
- **按需紧配冷量（right-sizing）丧失拉回裕度**：若可用冷量刚好等于 $`P_{\text{IT}}`$，冷机重启后 $`P_{\text{cool}} \approx P_{\text{IT}}`$ 使 $`dT/dt \approx 0`$，只能止住升温却无力把超温机房拉回 22 ℃，除非主动削减 IT 负载。

![单柜功率从 5 kW 升到 40 kW，升温缓冲缩至八分之一](assets/08-thermal-ride-through/fig-02.svg)

## 第 2 章 · 设施侧续命：连续制冷分级、风机水泵进 UPS 与蓄冷罐

要在硬件拓扑上填平 4–15 分钟的产冷鸿沟，核心做法是把冷量输配动力挂上 UPS，并用预存冷冻水顶替冷机重启期的冷量缺口。

### 2.1 Uptime 连续制冷 Class A/B/C 与 Tier IV 硬约束

Uptime Institute 在 TUI809 白皮书中定义了三级连续制冷，并在 $`2,800\text{ m}^2`$ 机房做了假负载断电实测 [[2]](http://wilsonengineered.com/Tech/TUI809ContinuousCooling_WP.pdf)：

- **Class C（可中断制冷）**：无任何制冷设备进 UPS。实测在 $`215\text{ W/m}^2`$（0.6 kW/柜）下断电 14 分钟升温 9 ℃ 至 30.8 ℃、湿度跌至 25%；翻倍至 $`431\text{ W/m}^2`$（1.2 kW/柜）时，10 分钟即升温 14 ℃ 达 35.5 ℃、湿度跌至 19%。
- **Class B（连续送风循环）**：仅空调风机挂 UPS，水泵不挂。持续循环的气流把热量传给机房内预冷的围护表面（TUI809 称 cold soaked skin of the room），同场地实测 14 分钟仅升温 2.2 ℃（4 °F），TUI809 建议 Class B 用于中、高密度区（0.6–3.3 kW/柜），超过 4 kW/柜的超高密度区要求 Class A。
- **Class A（不间断制冷）**：CRAH 风机、二次冷冻水泵及切换阀控全部常态挂在 UPS 上，并配冷冻水蓄冷罐（TES），支撑时长覆盖机械制冷恢复额定出力全过程（且不短于 UPS 电池时长），断电期间温湿度保持稳态。

Uptime《Tier Standard: Topology》中，Tier I–III 均不强制要求连续制冷，唯有 Tier IV 在 §2.4.1(d) 将其列为硬指标，要求机械系统重启期间关键空间温变满足 ASHRAE 15 分钟限值 [[3]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf) [[4]](https://journal.uptimeinstitute.com/myths-and-misconceptions-regarding-the-uptime-institutes-tier-certification-system/)。按整站最短板原则，Tier IV 的 UPS 配置配上 Tier II 的冷冻水系统，整站只能评为 Tier II [[3]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。

![Uptime 三类连续制冷中仅 Class A 消除断电温升](assets/08-thermal-ride-through/fig-03.svg)

### 2.2 水泵、风机与控制器进 UPS 的电气边界

落地 Class A 有三条电气硬边界：第一，二次泵与风机要常态挂在（机械专用）UPS 后，搭配变频器（VFD）或 EC 电机运行，切忌平时接市电、断电再用 ATS 切入 UPS——TUI809 指出这种断电后才把机械负载切到 UPS 的设计风险很高，需防止级联故障，进 UPS 的风机水泵平时就应由该电源供电 [[2]](http://wilsonengineered.com/Tech/TUI809ContinuousCooling_WP.pdf)。按示意配比（本篇假设），二次水泵约占 IT 功率 2.5%，CRAH 的 EC 风机约占 5.5%，合计增配约 8.0% UPS 容量（2,000 kW IT 增配 160 kW）。第二，冷机、水泵与电动阀的 PLC 控制电源同样要进 UPS，避免毫秒级闪断导致控制板掉线停泵。第三，UPS 配电室与电池间空调也要纳入连续制冷，防止逆变器满载放电损耗（4%–6%）先让配电室过温保护。

### 2.3 分层冷冻水蓄冷罐：斜温层、分层系数 FOM 与容积公式

相比储冷密度更高但充放冷设备更复杂的冰蓄冷，冷冻水蓄冷设备最简单；冷冻水蓄冷中自然分层已成为首选做法 [[10]](https://www.cedengineering.ca/userfiles/M04-028%20-%20Air%20Conditioning%20with%20Thermal%20Energy%20Storage.pdf) [[11]](https://web.archive.org/web/20170829084611/http://pge.com/includes/docs/pdfs/about/edusafety/training/pec/inforesource/thrmstor.pdf)。它利用水密度差将冷水沉底、温回水浮顶（两份资料给出的常规值为蓄冷 39–42 °F 即约 4–6 ℃、回水 58–60 °F 即约 14–16 ℃ 或更高），靠上下低速多孔布水器抑制湍流掺混，在交界面维持一层厚约 0.23–0.38 m（9–15 英寸）的斜温层（thermocline）。放冷时冷水从罐底抽出、温回水从罐顶注入，斜温层像活塞一样下移。

扣除斜温层混合带与死水区后的有效容积占比称为分层效率因子（FOM），设计良好的立式分层罐 FOM 在 85%–95% 之间（保守取 0.85–0.90）[[10]](https://www.cedengineering.ca/userfiles/M04-028%20-%20Air%20Conditioning%20with%20Thermal%20Energy%20Storage.pdf)。给定冷负荷 $`P_{\text{cool}}`$（kW）、支撑时长 $`t_{\text{ride}}`$（min）、供回水温差 $`\Delta T_w`$（℃）与 $`\text{FOM}`$，零温漂储水体积为：

$$V_{\text{TES}} = \frac{60 \cdot P_{\text{cool}} \cdot t_{\text{ride}}}{\rho_w \cdot c_{p,w} \cdot \Delta T_w \cdot \text{FOM}}$$

其中 $`\rho_w = 999\text{ kg/m}^3`$，$`c_{p,w} = 4.186\text{ kJ/(kg·℃)}`$。拉大供回水温差 $`\Delta T_w`$ 与选用快启冷机压缩 $`t_{\text{ride}}`$，是缩减罐体占地最直接的两个杠杆。

### 2.4 复产旁路阀与回冷阶段的热冲击约束

管路与恢复操作有两个易错点：一是蓄冷罐需并联电动复产旁路阀——若断电超期已把储罐灌满温水，冷机恢复后先切旁路将新产冷水 100% 直供机房，待机房稳态后再微开支路回充储罐，平时则靠罐壁每隔约 0.6 m（2 ft）的温度计阵列监测斜温层展宽。

![蓄冷罐靠斜温层隔离冷热水，冷机复产后旁路直供](assets/08-thermal-ride-through/fig-04.svg)

二是防范回冷热冲击。ASHRAE TC 9.9 第五版附注 f 限定：磁带设备温变 ≤5 ℃/h；其余 IT 设备 ≤20 ℃/h，且任意 15 分钟滑动窗口内最大进风温差不超过 5 ℃（指窗口内最高减最低值）[[5]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)。TUI809 实测恢复制冷后 4 分钟内冷热通道平均室温急降 13 ℃（3.25 ℃/min），达 15 分钟 5 ℃ 上限的 2.6 倍；热胀冷缩与局部结露会造成焊点与磁盘隐性损伤，某财富 100 强站点局部超 35 ℃ 硬撑后，随后 6 周硬件故障率升至常态基线的 4 倍以上 [[2]](http://wilsonengineered.com/Tech/TUI809ContinuousCooling_WP.pdf)。因此复冷时需梯度调节混水阀与风速，把降温速率压在 5 ℃ / 15 分钟以内。

## 第 3 章 · 温度阈值与有序关机：在硬件无序自保前夺回控制权

无蓄冷罐或蓄冷已耗尽时，软件编排层唯一的筹码是实时削减发热项 $`P_{\text{IT}}`$，抢在硬件硬断电前完成有状态刷盘与控制面撤离。

### 3.1 从机柜进风到芯片硅片的五层异步热阈值

ASHRAE TC 9.9 以「IT 设备进风口」干球温度作为唯一环境合规基准点 [[6]](https://ecoinfo.cnrs.fr/wp-content/uploads/2016/08/ashrae_2011_thermal_guidelines_data_center.pdf)。2021 年第五版参考卡中，A1–A4 推荐运行带均为 18–27 ℃，允许运行上限依次为 A1 32 ℃（15–32 ℃）、A2 35 ℃（10–35 ℃）、A3 40 ℃（5–40 ℃）、A4 45 ℃（5–45 ℃）；高密服务器 H1 类推荐带收紧为 18–22 ℃、允许上限 25 ℃ [[5]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)。海拔超过 900 m 后还需按空气密度折减最高允许温度（A1/A2 每 300 m 降 1 ℃，A3 每 175 m 降 1 ℃，A4 每 125 m 降 1 ℃）。

但服务器 BMC、内核与芯片并不会在 32 ℃ 通知集群迁移，而是各守一套偏高的本地自保阈值：

- **带外 BMC 进风层**：DMTF Redfish `Sensor` 模型（v1.1.0）定义 `UpperCaution`、`UpperCritical` 与致命级 `UpperFatal` 三级上限及 `DwellTime` 防抖 [[12]](https://redfish.dmtf.org/schemas/v1/Sensor.v1_1_0.yaml)。以 Dell iDRAC9 RACADM 手册 `getsensorinfo` 的示例输出为例（阈值标为可写，手册没有说明这是出厂默认值），主板进风告警线（upper non-critical，对应 Redfish `UpperCaution`）为 42 ℃、严重线（upper critical，对应 `UpperCritical`）为 47 ℃（出风为 70/75 ℃）[[13]](https://www.dell.com/support/manuals/en-us/poweredge-r7615/idrac9_7.xx_racadm_pub/getsensorinfo?guid=guid-a0d65099-56ce-460b-baef-18ff746ffd02&lang=en-us)。若靠默认 BMC 告警才发现失冷，进风已达 42 ℃，按 10 kW/柜算例距 47 ℃ 严重告警线仅剩约 2 分钟；手册没有说明越过该线后 BMC 是否自动断电。
- **Linux 内核热管理层**：`/sys/class/thermal/thermal_zone*/` 暴露 `active`、`passive`、`hot` 与 `critical` 触发点；跨过 `critical` 时内核直接发起 `power-off` 并在超时后强制断电，不等待分布式状态收敛 [[15]](https://docs.kernel.org/driver-api/thermal/sysfs-api.html)。
- **CPU/GPU 硅片硬件层**：NVIDIA `nvidia-smi` 定义 `GPU Max Operating Temp`、`GPU Slowdown Temp`（硬件降频节流，见 [CTL-18](https://zyaochen.github.io/sre-control/18-gpu-power-thermal-throttling/)）与 `GPU Shutdown Temp`（硬件直接断电），并给出距最高工作温度（Max Operating Temp）的余量 `T.Limit Temp` [[14]](https://docs.nvidia.com/deploy/nvidia-smi/)。进风越过 35–40 ℃ 时，满载 GPU 常先于 BMC 42 ℃ 线触发降频或掉卡，导致训练集合通信（NCCL）超时挂死。

![等到 BMC 42 ℃ 告警才动作，早已错过有序卸载窗口](assets/08-thermal-ride-through/fig-06.svg)

### 3.2 任由硬件自保断电的三重次生灾害

放任设备各自撞上硬件热保护，会引发三重次生事故：

第一，交换机与带外控制台先死，机房变盲区。机柜顶置（ToR）交换机多装在排风热通道侧，比冷通道高 15–25 ℃，光模块和芯片最先突破 60–70 ℃ 关机；一旦管理网或串口控制台（console server）掉电，远端连 `ssh` 与 `ipmitool` 关机指令都发不进去。

第二，容器编排陷入僵尸卷死锁。Kubernetes `GracefulNodeShutdown` 靠 `systemd` inhibitor lock 申请关机宽限期，但 `shutdownGracePeriod` 与 `shutdownGracePeriodCriticalPods` 默认均为 `0`（未激活）[[16]](https://kubernetes.io/docs/concepts/cluster-administration/node-shutdown/)；且 BMC 硬掐电源不走 ACPI，StatefulSet Pod 会卡在 `Terminating`，`VolumeAttachment` 默认卡 6 分钟甚至需人工确认断电并打上 `node.kubernetes.io/out-of-service` 污点后才能重挂（见 [SYS-15](https://zyaochen.github.io/sre-system/15-kubelet-qos-eviction/)）。

第三，分布式存储先掉局部节点引爆全网重平衡风暴。热死角存储柜比其他机柜早 1–3 分钟热关机，若未提前冻结集群，存活节点会拉起高带宽副本回填（backfill），推高磁盘功耗加速升温，并在数据搬运半途集体掉电。

### 3.3 五级进风温度阈值与分批卸载次序

有序卸载遵循两条准则：先砍状态迁移成本最低的发热大户以拉平温升斜率；把存储、核心网络、共识控制面与带外管理留到最后。以稳态进风 22 ℃ 的混合机房为例（取同通道至少 3 柜 BMC 进风中位数并设 15 s 防抖）：

- **T1 = 28 ℃（越过 27 ℃ 推荐带）：切走无状态流量并限频封顶**。通过 GSLB/网关将无状态服务切往异地可用区（见 [SRE-13](https://zyaochen.github.io/sre-runbook/13-traffic-failover/)、[CTL-06](https://zyaochen.github.io/sre-control/06-load-shedding/)），并下发 CPU/GPU 功率封顶（见 [CTL-17](https://zyaochen.github.io/sre-control/17-power-capping-control/)），约 15 秒削减 25% 发热。跨区切流的前提是对端留够冗余：据 CNN 获得的 Twitter 工程副总裁内部备忘录，2022 年 9 月 5 日 Twitter 因极端天气失去萨克拉门托（`SMF`）数据中心区域，`SMF` 物理设备全部关停；亚特兰大与波特兰数据中心仍在运行，但整体处于「非冗余状态」，再失去其中一个就可能无法为全部用户提供服务 [[24]](https://www.cnn.com/2022/09/12/tech/twitter-data-center-california-heat-wave)。这是媒体转述的内部备忘录，不是 Twitter 的公开复盘；Twitter 发言人对 CNN 表示当时用户访问未受影响。
- **T2 = 31 ℃（逼近 A1 上限 32 ℃）：训练与批处理抢存检查点并关机**。Slurm 默认 `scancel -s` 只把非 `SIGKILL` 信号发给作业步、不发给批处理脚本；由批处理脚本 trap 信号触发抢存时用 `scancel -b -s SIGUSR1 <job_id>`（只通知批处理 shell，不通知其子进程），需要连同子进程一起通知时改用 `-f/--full` [[17]](https://slurm.schedmd.com/scancel.html)（见 [CTL-19](https://zyaochen.github.io/sre-control/19-training-job-control/)）。PyTorch 报告指出，传统 `torch.save()` 存单个 11B 模型最长可达 30 分钟（PyTorch 1.13），分布式同步检查点存 7B 模型需 148.8 秒，而分布式异步检查点（`async_save`）分两步：先花 6–14 秒（7B 实测 6.3 秒）把权重从 GPU 拷至 CPU 内存，再由 CPU 异步落盘 [[18]](https://pytorch.org/blog/reducing-checkpointing-times/)（见 [SYS-19](https://zyaochen.github.io/sre-system/19-ai-storage-checkpoint/)）。失冷关机前需等第二步持久落盘完成（本篇按共约 30–45 秒估算，博客未给出落盘耗时）再关停 GPU 节点，一次砍去近半发热。
- **T3 = 34 ℃（逼近 A2 上限 35 ℃）：排空缓存与只读副本**。旁路缓存集群，停止缓存与数据库非仲裁只读节点，K8s 节点按优先级驱逐普通 Pod，总功率降至满载约五分之一。
- **T4 = 37 ℃：冻结存储重平衡、刷盘并停存储数据面**。以 Ceph 为例，确认客户端停写后，逐条设置冻结标志（`ceph osd set noout`，再依次设 `norecover`、`norebalance`、`nobackfill`、`nodown`、`pause`；已发布版本的 `osd set` 每次只接受一个标志，单条命令设多个标志的写法 2026-11 才合入 Ceph main 分支） [[19]](https://docs.ceph.com/en/latest/rados/operations/health-checks/)，执行 `sync` 后逐台 `systemctl stop ceph-osd.target` 并下电 [[20]](https://docs.redhat.com/en/documentation/red_hat_ceph_storage/4/html/administration_guide/understanding-process-management-for-ceph)，仅留不到 10% 的网络、控制面与带外功率。
- **T5 = 40 ℃（A3 上限，抢在 BMC 42/47 ℃ 前）：停共识控制面**。最后依次关停 `ceph-mon.target`、`etcd` 仲裁节点（见 [DATA-08](https://zyaochen.github.io/sre-data/08-etcd-zk-controlplane/)）与业务交换机，仅留低功耗带外与串口探针监测回冷。

![分批卸载先砍发热大户，把控制面与带外留到最后](assets/08-thermal-ride-through/fig-07.svg)

### 3.4 制冷恢复后的逆序拉起纪律

回冷至 27 ℃ 以下（降温斜率 ≤5 ℃ / 15 分钟）后，严格按关机镜像逆序复产：先恢复带外控制台与核心叶脊网络；再拉起 `etcd` 与 `ceph-mon` 恢复仲裁；接着分批拉起 `ceph-osd` 或 SAN 阵列，校验全部归置组 `active+clean` 后再 `unset` 冻结标志（避免计算节点先起导致根盘挂载超时锁死）；最后恢复数据库与缓存，按每批不超过 PDU 容量 20% 的步长唤醒计算与 GPU 节点（防冷启动冲击打跳断路器，见 [FAC-03](./03-rack-power-budget.md)）并切回流量。

## 第 4 章 · 可复算算例：升温速率、可用分钟数、蓄冷容积与降载积分

本章所有算式均在纯标准库脚本 `spec/calc/08.py` 中实现，可替换机房参数直接复算。

### 4.1 算例一：100 柜机房的气固热容拆解与功率密度缩放

取第 1.2 节锚定 WP 179 的 100 柜大厅（净空气 $`3,180\text{ m}^3`$，单柜 $`545\text{ kg}`$，$`c_{\text{air}} = 38.2\text{ kJ/℃}`$、快变热容 $`88.6\text{ kJ/℃}`$、有效耦合热容 $`c_{\text{eff}} = 274.3\text{ kJ/℃}`$，全厅 $`27,430\text{ kJ/℃} = 27.43\text{ MJ/℃}`$）。从初温 $`T_0 = 22\text{ ℃}`$ 完全失冷起算：

| 单柜功率 | 纯空气极限斜率 | 初始快变斜率 | 气固耦合斜率 | 升至 32 ℃（A1） | 升至 35 ℃（A2） | 升至 40 ℃（关机线） |
|---|---|---|---|---|---|---|
| 5 kW/柜 | 7.8 ℃/min | 3.4 ℃/min | 1.09 ℃/min | 9.1 min（549 s） | 11.9 min | 16.5 min（987 s） |
| 10 kW/柜 | 15.7 ℃/min | 6.8 ℃/min | 2.19 ℃/min | 4.6 min（274 s） | 5.9 min | 8.2 min（494 s） |
| 20 kW/柜 | 31.4 ℃/min | 13.5 ℃/min | 4.37 ℃/min | 2.3 min（137 s） | 3.0 min | 4.1 min（247 s） |
| 40 kW/柜 | 62.8 ℃/min | 27.1 ℃/min | 8.75 ℃/min | 1.1 min（69 s） | 1.5 min | 2.1 min（123 s） |
| 80 kW/柜（同热容） | 125.6 ℃/min | 54.2 ℃/min | 17.50 ℃/min | 0.6 min（34 s） | 0.7 min | 1.0 min（62 s） |
| 80 kW/柜（1 吨重柜校验） | 125.6 ℃/min | 35.8 ℃/min | 9.97 ℃/min | 1.0 min（60 s） | 1.3 min | 1.8 min（108 s） |

末行校验了总重 1,000 kg（200 kg 机架 + 800 kg 服务器，$`c_{\text{eff}} = 481.2\text{ kJ/℃}`$）的重型 80 kW AI 机柜，耦合斜率仍达 $`10.0\text{ ℃/min}`$，到 32 ℃ 仅 60 秒、到 40 ℃ 仅 108 秒（1.8 分钟）。跨过 20 kW/柜后，人工电话审批已来不及介入，热卸载只能走自动闭环。

### 4.2 算例二：分层蓄冷罐储水体积与两种设计口径对比

按零温漂公式复算：1,000 kW 冷负荷在 6.0 ℃ 温差、$`\text{FOM} = 0.85`$、15 分钟支撑下需 $`42.2\text{ m}^3`$；2,000 kW 同条件下需 $`84.4\text{ m}^3`$，将温差拉大到 8.3 ℃ 且 $`\text{FOM} = 0.90`$ 降至 $`57.6\text{ m}^3`$（10.0 ℃ 温差降至 $`47.8\text{ m}^3`$），再配 5 分钟快启冷机则压至 $`19.2\text{ m}^3`$（缩减 77%）。5,000 kW 机房从 6.0 ℃、15 分钟的 $`211.0\text{ m}^3`$ 改用 10.0 ℃ 温差（$`\text{FOM} = 0.90`$）降至 $`119.6\text{ m}^3`$，叠加 5 分钟快启冷机后仅需 $`39.9\text{ m}^3`$。

![拉大供回水温差配快启冷机，蓄冷容积可压缩七成](assets/08-thermal-ride-through/fig-05.svg)

对比 WP 179 Table 2 在 8.3 ℃ 温差、12 分钟标准冷机下的推荐值：400、800、1,200 kW 按 $`\text{FOM} = 0.90`$ 算出的零温漂理论体积为 $`9.2`$、$`18.4`$、$`27.7\text{ m}^3`$，而 WP 179 给出 $`4.9`$、$`14.4`$、$`26.5\text{ m}^3`$。低密时 WP 179 小近一半、高密时趋同，原因是 WP 179 允许进风从 20 ℃ 漂移至 32 ℃，低密时室内气固热容分担了近半热量，高密时室内热容占比迅速摊薄。审图时需明确合同按「稳态零温漂」还是「允许漂至 32 ℃」校核。

### 4.3 算例三：含刷盘延迟的四级有序降载分段积分

对 100 柜 × 10 kW = 1,000 kW 混合机房（$`C_{\text{eff}} = 27,430\text{ kJ/℃}`$，初温 22.0 ℃），不降载恒满载将在 2.74 分钟到 28 ℃、4.57 分钟破 32 ℃、8.23 分钟（493.7 秒）破 40 ℃、11.43 分钟越过 BMC 47 ℃ 严重告警线，等不到标准冷机重启。计入真实执行延迟的四级降载轨迹如下：

- 28.0 ℃ 触发 T1（2.74 min）：15 s 切流限频，微升至 28.55 ℃ 后功率落至 750 kW；
- 31.0 ℃ 触发 T2（4.49 min）：45 s 异步检查点拷出并落盘，升至 32.23 ℃ 后停训练节点，功率落至 400 kW；
- 34.0 ℃ 触发 T3（7.26 min）：20 s 排空缓存与只读副本，再降 180 kW，升至 34.29 ℃ 后功率落至 220 kW；
- 37.0 ℃ 触发 T4（13.22 min）：60 s 设 `noout` 刷盘停 OSD，升至 37.48 ℃ 后功率压至 70 kW；
- 剩余 70 kW 从 37.48 ℃ 爬至 40.0 ℃ T5 关机线可再撑 16.45 分钟，至 30.67 分钟（1,840.3 秒）才停控制面。

![四级主动降载把触及 40 ℃ 的抢救时间拉长到 3.7 倍](assets/08-thermal-ride-through/fig-08.svg)

分段降载不仅把到 40 ℃ 的时间从 8.2 分钟拉长至 30.7 分钟（3.7 倍），更让第 11–13 分钟（标准冷机复产时刻）的温度停在 35.9–36.9 ℃，使有状态存储与控制面免于停机冷启。`python3 spec/calc/08.py` 关键输出如下：

```text
$ python3 calc/08.py
== 1. Per-rack and 100-rack hall thermal capacities (anchored to WP 179 + ITherm 2014)
  per-rack net air share (31.8 m^3): 38.2 kJ/C
  per-rack nominal solid mass (125 kg steel + 420 kg IT = 545 kg): 314.5 kJ/C (8.2x air)
  per-rack effective coupled capacity (eps_srv=0.85, eps_steel=0.35): 274.3 kJ/C
  100-rack hall effective capacity C_eff: 27,430 kJ/C (27.43 MJ/C)

== 4. Staged load shedding vs constant load (100 racks x 10 kW = 1,000 kW hall)
  no-shedding constant 1,000 kW -> 40 C (T5 cutoff)          :  8.23 min (493.7 s)
  no-shedding constant 1,000 kW -> 47 C (BMC Critical/Fatal) : 11.43 min (685.7 s)
  4-stage orderly shedding trace:
    t =  164.6 s ( 2.74 min) | T = 28.00 C | T1_stateless_shift_trigger   -> P =  1000 kW
    t =  179.6 s ( 2.99 min) | T = 28.55 C | T1_complete_750kW            -> P =   750 kW
    t =  269.3 s ( 4.49 min) | T = 31.00 C | T2_training_ckpt_trigger     -> P =   750 kW
    t =  314.3 s ( 5.24 min) | T = 32.23 C | T2_complete_400kW            -> P =   400 kW
    t =  435.6 s ( 7.26 min) | T = 34.00 C | T3_cache_drain_trigger       -> P =   400 kW
    t =  455.6 s ( 7.59 min) | T = 34.29 C | T3_complete_220kW            -> P =   220 kW
    t =  793.3 s (13.22 min) | T = 37.00 C | T4_storage_freeze_trigger    -> P =   220 kW
    t =  853.3 s (14.22 min) | T = 37.48 C | T4_complete_70kW             -> P =    70 kW
    t = 1840.3 s (30.67 min) | T = 40.00 C | T5_control_plane_shutdown    -> P =     0 kW
  time to 40 C extended from 8.2 min to 30.7 min (3.7x)
  sampled curves (min -> no-shedding C | staged-shedding C):
     0 min: no-shed =  22.0 C | staged =  22.0 C
     2 min: no-shed =  26.4 C | staged =  26.4 C
     4 min: no-shed =  30.7 C | staged =  30.2 C
     6 min: no-shed =  35.1 C | staged =  32.9 C
     8 min: no-shed =  39.5 C | staged =  34.5 C
    10 min: no-shed =  43.9 C | staged =  35.4 C
    12 min: no-shed =  47.0 C | staged =  36.4 C
    15 min: no-shed =  47.0 C | staged =  37.6 C
    20 min: no-shed =  47.0 C | staged =  38.4 C
    25 min: no-shed =  47.0 C | staged =  39.1 C
    30 min: no-shed =  47.0 C | staged =  39.9 C
```

## 第 5 章 · 典型故障与公开事故：失冷升温、热闭锁与控制面失联

极端高温直接击穿一次侧散热上限导致冷机高压跳闸的案例（如 2022 年 7 月伦敦热浪下 Google Cloud `europe-west2-a` 与 Oracle Cloud 失冷停机），以及 2023 年 8 月 Azure 澳洲东部电压暂降致冷机跳机、高温回水闭锁重启的案例，已在 [FAC-06](./06-chillers-heatwave.md) 完整拆解。本章聚焦常态气温下的瞬态失冷：UPS 保住了 IT 满载排热，而毫秒级闪断、PLC 死锁或配电振荡停掉了水泵或空调，引发跨层无序关机。

### 5.1 【公开事故】Google Cloud 荷兰 `europe-west4-a`（2026-07-15）：3 ms 电压暂降停掉水泵，机房升至 44 ℃，客户影响近 15 小时

2026 年 7 月 15 日，Google Cloud 荷兰 `europe-west4-a` 一座数据中心因失冷导致 GCVE、BMS 与 GCNV 中断 14 小时 55 分钟（895 分钟）[[21]](https://status.cloud.google.com/incidents/3BvH3LVGcupoYqV6F4Nw)。官方时间线（美国太平洋时间）如下：

- **16:24（0 min）：3 ms 闪断保住发热却停掉水泵**。上游电网 3 ms 电压暂降使 A、B 进线断路器跳开、切向 DRUPS；B 路零中断接管，A 路 DRUPS 因电气元件故障未能接管，16:37 第 1、2 列机柜切至 B 路继续运行，第 3 列转换失败、过载保护跳闸断电。冷机主电源虽在，但冷机控制器在暂降中掉线，未能通知冷冻水分配泵重启，水泵停转使冷机 A 停机，冗余冷源恰因施工不可用。
- **16:32–17:05（8–41 min）：高温告警与交换机超 60 ℃**。16:32 收到高温与交换机故障告警；17:05（41 min）GCVE 交换机超 60 ℃ 告警，17:09 客户南北向探针报错。
- **17:32–18:37（68–133 min）：存储先于计算热关机**。17:32（68 min）6 组 NetApp ONTAP 集群高温自动关机；18:29（125 min）大厅升至 44 ℃；18:37（133 min）4 台 BMS SAN 节点过热关机，首批裸金属计算掉电。
- **19:00–19:55（156–211 min）：关停可达设备**。19:00 开始关停服务器与网络设备，19:55 关停全部仍可达设备；控制台服务器需现场恢复，22:40 技师到场，23:10 重启恢复完成。
- **21:05–次日 08:42（281 min 复冷，再花 697 min 恢复）**。水泵由自动切到手动档恢复循环，21:05（281 min）制冷完全恢复；设施方另为冷机控制器部署了临时便携式 UPS。各产品按自己的时间线并行恢复：GCVE 网络 21:56–00:33，6 组 NetApp 集群 22:08–23:55 恢复并校验，BMS 客户服务器 23:23 起分批重启、次日 08:42 全部确认健康。客户影响窗口为 16:39 至次日 07:34，共 14h55m。

![荷兰机房失冷 281 分钟复冷，各产品恢复又耗了近 12 小时](assets/08-thermal-ride-through/fig-09.svg)

复盘列出的整改包括：调查冷冻水泵控制系统的冗余配置、为制冷偏离配置早期告警阈值、GCVE 改进快速热失控下的自动关机触发，以及调查 DRUPS 未接管与第 3 列过载原因；为冷机控制器加装的是设施方处置期间部署的临时便携式 UPS。

### 5.2 【公开事故】AWS 东京 `ap-northeast-1`（2019-08-23）：温控主机切换触发缺陷、控制系统与 PLC 失去响应引发超温掉电及可用区控制面退化

2019 年 8 月 23 日，AWS 东京（`ap-northeast-1`）单可用区局部温控故障导致 EC2 与 EBS 受损近 6 小时 [[22]](https://aws.amazon.com/message/56489/)。环境控制系统主备切换触发第三方逻辑缺陷，过量交互使控制系统失去响应，部分空调机组的 PLC 也失去响应（复盘说缺陷机理仍在与厂商排查）：数据中心一小部分区域既未按失效安全设计转入最大制冷（其余大部分区域已正常切入），也无法手动开启紧急排风（purge），同时失去远程温度可视性（见 [FAC-12](./12-facility-ops-human-error.md)）。

JST 12:36 起底层服务器超温掉电；45 分钟后的 13:21，故障波及该可用区 EC2 控制面，且区域内带幂等令牌（idempotency token）的 `RunInstances` 调用（含依赖它的 Auto Scaling 扩容）也开始报错，持续 90 分钟至 14:51（复盘未说明原因；受影响可用区的新实例启动失败持续到 16:05 EC2 控制面子系统恢复）。现场人工逐台排查、复位受影响设备与无响应的 PLC 后于 15:21（165 分钟）复冷，又经 189 分钟（至 18:30，累计 354 分钟）恢复大部分实例与卷，少数过热宿主机永久损坏退役。

### 5.3 【公开事故】Microsoft Azure 美东 `East US 2`（2022-06-07）：UPS 增益振荡保住 IT 却停掉空调，8 个存储扩展单元受重创并引发 120 秒磁盘超时级联

2022 年 6 月 7 日 02:41–14:30 UTC（709 分钟），Azure `East US 2` 一座数据中心失冷（`NMB2-ND0`）[[23]](https://azure.status.microsoft/en-us/status/history/?trackingId=NMB2-ND0)。一套 UPS 模块控制增益偏高，随负载增加诱发功率振荡：UPS 后的计算、网络与存储毫发无损继续发热，配电母线上的空气处理机组（AHU）却因电气畸变自保停机闭锁。现场直接复位 AHU 因振荡仍在而失败，被迫先将全站进线从市电手切至现场柴发改变供电回路特性、避免振荡（见 [CTL-04](https://zyaochen.github.io/sre-control/04-oscillation-stability/)），再手动复位 AHU。升温期间部分网络、存储与计算设备自动热关机，8 个存储扩展单元因直接热关机或所连网络设备热关机导致的断连而严重受影响；未超温宿主机上的虚拟机也因远端磁盘 I/O 连续 120 秒超时被平台保护性关机，部分交换机回冷后仍需拔电冷启。

### 5.4 【示意】40 kW/柜 AI 训练与存储混合机房：无序热保护与自动分级卸载对照推演

推演 50 柜 40 kW GPU 训练（2,000 kW）与 20 柜 Ceph 存储及控制面（200 kW）同厅部署且无蓄冷罐场景（一次冷机晃电重启需 8 分钟）：

- **无序硬扛路径**：GPU 区 69 秒越过 32 ℃，约 110 秒热通道超 60 ℃ 致光模块闪断、NCCL 挂死空转；130–150 秒部分 GPU 触及 `GPU Shutdown Temp` 掉卡，热端存储柜越过 BMC 47 ℃ 严重告警后陆续热关机（示意），存活节点拉起回填加速升温，随后全厅断电、控制台失联，8 分钟复冷后仍需数小时做存储 Scrub 并丢失数小时训练算力。
- **自动分级卸载路径**：冷通道 BMC 进风中位数第 40 秒破 28 ℃ 自动切走推理流量并限功耗；约第 62 秒破 31 ℃ 向 Slurm 广播 `SIGUSR1`，异步检查点 40 秒内拷出并落盘，约第 102 秒关停 2,000 kW 训练节点。全厅热负荷下降 90% 至 200 kW，升温斜率缩至十分之一；第 8 分钟冷机复产时存储柜进风约 37–40 ℃（已越过 T4 冻结线，仍低于 BMC 42 ℃ 告警线），零脏页、零失联，15 分钟即可重拉作业。

## 第 6 章 · Runbook：制冷中断应急处置与日常热缓冲巡检

下面的 12 条检查项前 6 条用于日常基建与软件编排联调巡检（消除配置盲点），后 6 条按失冷发生后的分钟级时间轴排列。执行带外操作时注意凭证最小权限与分批并发度（见 [FAC-16](./16-firmware-bmc-fleet.md)）。

- [ ] **核查制冷动力与控制器的 UPS 覆盖边界**：逐一核对单线图上二次冷冻水泵、CRAH/行级空调风机、CDU 循环泵、电动旁路切换阀及冷机/水泵 PLC 控制电源是否常态挂在在线式 UPS 后（而非靠断电后再切入的 ATS）。若水泵或冷机控制板未进 UPS，按 Class C/B 风险建档，重算失冷最初 60 秒与冷机重启 10–15 分钟的两峰温升预算。
- [ ] **巡检蓄冷罐斜温层厚度与复产旁路阀联动逻辑**：对配有分层冷冻水蓄冷罐的站点，每周读取罐体高度方向间隔约 0.6 m 的温度传感器阵列，确认冷热交界斜温层厚度稳定在 0.23–0.38 m（9–15 英寸）区间、折算 FOM 不低于 0.85；若斜温层明显展宽，排查隔离阀内漏或布水器破损。每半年演练一次冷机复产后电动旁路阀自动切出蓄冷罐、冷水直供机房的动作时序。
- [ ] **对齐带外 BMC 进风告警线与编排层 T1–T5 阈值**：用 Redfish 或 IPMI 批量读取全机群进风传感器阈值，避免沿用 42 ℃ 告警 / 47 ℃ 严重告警这类远高于 T1–T5 的盲区配置；可将 BMC `UpperCaution` 下调至 33–35 ℃ 作为硬件侧冗余哨兵，同时保持软件编排层在 28 / 31 / 34 / 37 / 40 ℃ 分级接管：
  ```bash
  # 通过 Redfish 读取机柜服务器进风温度与当前各级硬件阈值
  curl -sk -u "$BMC_USER:$BMC_PASS" \
    "https://$BMC_IP/redfish/v1/Chassis/System.Embedded.1/Sensors/SystemBoardInletTemp" \
    | python3 -m json.tool
  # 或使用 ipmitool 核查温度传感器读数及 Upper Non-Critical / Critical 阈值
  ipmitool -I lanplus -H "$BMC_IP" -U "$BMC_USER" -P "$BMC_PASS" sdr type Temperature
  ```
- [ ] **检查 Linux 内核热触发点与 GPU 硬件降频余量**：在宿主机巡检 `/sys/class/thermal/` 下的 `passive` 与 `critical` 触发温度，并在 GPU 节点采集 `T.Limit Temp` 余量；常态满载下 `T.Limit Temp` 低于 8 ℃ 的机柜说明局部气流已存在回流热点，失冷时将在几十秒内率先掉卡，需先回查冷热通道盲板与风量（见 [FAC-05](./05-air-cooling-airflow.md)）：
  ```bash
  # 检查 Linux 内核各热区触发点（单位为毫摄氏度，如 100000 表示 100 ℃）
  for t in /sys/class/thermal/thermal_zone*/trip_point_*_type; do
    printf '%s %s %s\n' "$t" "$(cat "$t")" "$(cat "${t%_type}_temp")"
  done
  # 采集 NVIDIA GPU 当前结温、显存温度、Slowdown/Shutdown 线与 T.Limit 余量
  nvidia-smi -q -d TEMPERATURE | grep -E "GPU Current|GPU Shutdown|GPU Slowdown|GPU Max Operating|Memory Current|T\.Limit"
  ```
- [ ] **显式启用 Kubernetes 节点优雅关机并配置优先级时间窗**：核查所有工作节点 `/var/lib/kubelet/config.yaml`，确认 `shutdownGracePeriod`（例如 `90s`）与 `shutdownGracePeriodCriticalPods`（例如 `30s`）不为默认的 `0`，且 `systemd-logind` 的 `InhibitDelayMaxSec` 大于等于 `shutdownGracePeriod`，保证收到 ACPI 关机信号时先驱逐业务 Pod 再停守护进程。
- [ ] **验证训练作业信号捕获与异步检查点落盘耗时**：在上线大规模训练任务前，实测 `scancel -b -s SIGUSR1 <job_id>` 能否被批处理脚本 trap 并转发给训练主进程（`-b` 不通知批处理脚本的子进程，也可改用 `-f`）并触发分布式异步检查点，记录从发信号到第二阶段持久化存储 `fsync` 完成的真实 p99 秒数（目标控制在 45 秒以内），据此反推 T2 触发温度是否留足余量。
- [ ] **T1（进风中位数 ≥ 28 ℃ 持续 15 s）：切流与硬件功率封顶**：一旦同一冷通道 3 台以上机柜 BMC 进风温度中位数跨过 28 ℃ 且确认冷冻水供水温度异常或流量跌落，立即通过 GSLB/Ingress 切走本可用区无状态流量，同时向计算节点下发 CPU/GPU 功率封顶（例如 `nvidia-smi -pl 250`），确认对端区域容量水位处于安全区间。
- [ ] **T2（≥ 31 ℃）：抢存训练检查点并关停批处理与 GPU 机群**：向全部离线批处理与 AI 训练队列下发保存退出信号，等待最多 45 秒检查点落盘窗口后，通过带外或系统指令批量关停 GPU 计算宿主机电源，释放机房最大一块热源：
  ```bash
  # 向 Slurm 运行中训练作业的批处理脚本发送 SIGUSR1 触发紧急存盘
  scancel -b -s SIGUSR1 --state=RUNNING --partition=gpu-train
  ```
- [ ] **T3（≥ 34 ℃）：排空缓存分片、只读副本与普通容器节点**：摘除本机房缓存集群流量，执行 `kubectl drain --ignore-daemonsets --delete-emptydir-data --timeout=30s` 排空并关停通用无状态与缓存宿主机，核查机房总有功功率是否已降至初始满载的 25% 以下。
- [ ] **T4（≥ 37 ℃）：原子冻结分布式存储重平衡并刷盘关停数据节点**：确认上层计算客户端已停写后，一次性设置存储集群禁止踢出与禁止回填标志，执行文件系统同步后逐台停止存储服务并关机，防止触发副本重建风暴：
  ```bash
  # Ceph 集群逐条设置冻结标志，防止节点关机触发数据重平衡（已发布版本的 osd set 每次只接受一个标志）
  for f in noout norecover norebalance nobackfill nodown pause; do ceph osd set "$f"; done
  # 在各存储节点刷盘并有序停止 OSD 目标单元后关机
  sync && systemctl stop ceph-osd.target && systemctl poweroff
  ```
- [ ] **T5（≥ 40 ℃）：关停共识控制面，保留带外串口监测回冷**：若进风达到 40 ℃ 仍未恢复制冷，按序停止 `ceph-mon.target`、`etcd` 节点及业务叶脊交换机，抢在设备越过 BMC 42/47 ℃ 告警线、各自触发热保护之前完成全部设备受控下电；仅保留低功耗带外管理网与串口控制台持续回传机房温度曲线。
- [ ] **复冷梯度限速与严格逆序拉起**：冷源修复投运后，调节混水阀与风机转速使冷通道降温幅度不超过每 15 分钟 5 ℃（防热冲击与局部结露）；待进风稳定回到 27 ℃ 以下，严格按「带外与核心交换机 → 共识控制面与存储 Monitor → 存储 OSD 上电并校验 `active+clean` 后 `unset` 冻结标志 → 数据库与缓存 → 按每批 ≤20% PDU 容量分批拉起计算与 GPU 节点 → 恢复外部流量」的次序复产；对曾发生硬断电的 K8s 节点，先确认物理断电再清理残留卷挂载。

## 延伸阅读

- 📎 [FAC-02｜供电｜UPS 与柴油发电机：电池放电时长、柴发启动带载、燃料储备与切换失败](./02-ups-generator.md)：解释为什么 IT 侧能做到 0 ms 不断电持续排热，以及柴发自动启动分步加载与手动切柴发的机电约束。
- 📎 [FAC-05｜制冷｜风冷与气流组织：冷热通道封闭、ASHRAE 温度区间、旁通与回流、PUE 口径](./05-air-cooling-airflow.md)：稳态下 ASHRAE 温湿度包络、冷热通道封闭结构与局部热风回流的形成机理。
- 📎 [FAC-06｜制冷｜冷机、冷却塔与热浪：制冷链冗余、设计湿球温度与极端高温下的制冷失效](./06-chillers-heatwave.md)：一次侧冷机工作原理、热浪高压跳机机制，以及 2022 伦敦热浪和 2023 澳洲东部冷源事故的完整复盘。
- 📎 [FAC-07｜制冷｜液冷：冷板与浸没、CDU 与二次侧回路、漏液检测与流量故障](./07-liquid-cooling.md)：液冷机柜断流后秒级热时间常数的来源，以及 CDU 双泵切换与风液混合热管理。
- 📎 [FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障](./11-physical-fault-domains.md)：单可用区失冷关机时，如何避免区域级控制面因与受损可用区共享物理设施而一起失效。
- 📎 [FAC-16｜硬件机群｜固件与 BMC 机群管理：Redfish 与 IPMI、固件分批升级、固件缺陷与带外管理安全](./16-firmware-bmc-fleet.md)：批量读写 Redfish 温度传感器、下发软关机指令与带外独立管理网的高可用设计。
- 📎 [FAC-17｜AI 设施｜GPU 机柜功率密度：从十几 kW 到 100 kW 以上的供配电与制冷改造](./17-gpu-rack-power-density.md)：单柜功率迈向百千瓦级后，供电、蓄冷与液冷架构的系统性重构。
- 📎 [CTL-17｜功率封顶控制环](https://zyaochen.github.io/sre-control/17-power-capping-control/) 与 [CTL-19｜训练作业控制与检查点间隔](https://zyaochen.github.io/sre-control/19-training-job-control/)：T1 硬件功率封顶的闭环稳定性，以及 T2 训练检查点最优频率与抢存算术。
- 📎 [SYS-15｜Kubelet QoS 与节点驱逐](https://zyaochen.github.io/sre-system/15-kubelet-qos-eviction/) 与 [DATA-08｜etcd 与 ZooKeeper 控制面仲裁](https://zyaochen.github.io/sre-data/08-etcd-zk-controlplane/)：节点优雅关机锁、僵尸卷解挂以及共识控制面最后关停与最先拉起的仲裁条件。

## 参考文献

[1] Paul Lin, Simon Zhang, Jim VanGilder. Data Center Temperature Rise During a Cooling System Outage, White Paper 179 Rev 1 (Schneider Electric, 2014) [https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf)

[2] Rob Menuet, W. Pitt Turner IV. Continuous Cooling Is Required for Continuous Availability, White Paper TUI809 (Uptime Institute, 2006) [http://wilsonengineered.com/Tech/TUI809ContinuousCooling_WP.pdf](http://wilsonengineered.com/Tech/TUI809ContinuousCooling_WP.pdf)

[3] Uptime Institute. Data Center Site Infrastructure Tier Standard: Topology (2018) [https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)

[4] Kevin Heslin. Myths and Misconceptions Regarding the Uptime Institute's Tier Certification System (Uptime Institute Journal, 2017) [https://journal.uptimeinstitute.com/myths-and-misconceptions-regarding-the-uptime-institutes-tier-certification-system/](https://journal.uptimeinstitute.com/myths-and-misconceptions-regarding-the-uptime-institutes-tier-certification-system/)

[5] ASHRAE TC 9.9. Thermal Guidelines for Data Processing Environments, Fifth Edition Reference Card (ASHRAE, 2021) [https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)

[6] ASHRAE TC 9.9. 2011 Thermal Guidelines for Data Processing Environments – Expanded Data Center Classes and Usage Guidance (ASHRAE, 2011) [https://ecoinfo.cnrs.fr/wp-content/uploads/2016/08/ashrae_2011_thermal_guidelines_data_center.pdf](https://ecoinfo.cnrs.fr/wp-content/uploads/2016/08/ashrae_2011_thermal_guidelines_data_center.pdf)

[7] James W. VanGilder, Zachary M. Pardey, Xuanhang Zhang, Christopher M. Healey. Experimental Measurement of Server Thermal Effectiveness for Compact Transient Data Center Models (ASME InterPACK, 2013) [https://doi.org/10.1115/IPACK2013-73155](https://doi.org/10.1115/IPACK2013-73155)

[8] Zachary M. Pardey, James W. VanGilder. Further Exploration of a Compact Transient Server Model (IEEE ITherm, 2014) [https://doi.org/10.1109/ITHERM.2014.6892433](https://doi.org/10.1109/ITHERM.2014.6892433)

[9] Christopher M. Healey, James W. VanGilder, Michael Condor, Wei Tian. Transient Data Center Temperatures After a Primary Power Outage (IEEE ITherm, 2018) [https://doi.org/10.1109/ITHERM.2018.8419583](https://doi.org/10.1109/ITHERM.2018.8419583)

[10] A. Bhatia. Air Conditioning with Thermal Energy Storage, Course No. M04-028 (CED Engineering, n.d.) [https://www.cedengineering.ca/userfiles/M04-028%20-%20Air%20Conditioning%20with%20Thermal%20Energy%20Storage.pdf](https://www.cedengineering.ca/userfiles/M04-028%20-%20Air%20Conditioning%20with%20Thermal%20Energy%20Storage.pdf)

[11] Pacific Gas and Electric Company. Thermal Energy Storage Strategies for Commercial HVAC Systems, Application Note (PG&E, 1997) [https://web.archive.org/web/20170829084611/http://pge.com/includes/docs/pdfs/about/edusafety/training/pec/inforesource/thrmstor.pdf](https://web.archive.org/web/20170829084611/http://pge.com/includes/docs/pdfs/about/edusafety/training/pec/inforesource/thrmstor.pdf)

[12] DMTF. Redfish Sensor Schema v1.1.0, DSP8010 (2019) [https://redfish.dmtf.org/schemas/v1/Sensor.v1_1_0.yaml](https://redfish.dmtf.org/schemas/v1/Sensor.v1_1_0.yaml)

[13] Dell Technologies. Integrated Dell Remote Access Controller 9 RACADM CLI Guide – getsensorinfo (2024) [https://www.dell.com/support/manuals/en-us/poweredge-r7615/idrac9_7.xx_racadm_pub/getsensorinfo?guid=guid-a0d65099-56ce-460b-baef-18ff746ffd02&lang=en-us](https://www.dell.com/support/manuals/en-us/poweredge-r7615/idrac9_7.xx_racadm_pub/getsensorinfo?guid=guid-a0d65099-56ce-460b-baef-18ff746ffd02&lang=en-us)

[14] NVIDIA. NVIDIA System Management Interface (nvidia-smi) Documentation (2024) [https://docs.nvidia.com/deploy/nvidia-smi/](https://docs.nvidia.com/deploy/nvidia-smi/)

[15] The Kernel Development Community. Generic Thermal Sysfs Driver How To, Linux Kernel Documentation (n.d.) [https://docs.kernel.org/driver-api/thermal/sysfs-api.html](https://docs.kernel.org/driver-api/thermal/sysfs-api.html)

[16] Kubernetes Authors. Node Shutdowns – Graceful Node Shutdown, Kubernetes Documentation (2026) [https://kubernetes.io/docs/concepts/cluster-administration/node-shutdown/](https://kubernetes.io/docs/concepts/cluster-administration/node-shutdown/)

[17] SchedMD. scancel – Slurm Workload Manager Documentation (2026) [https://slurm.schedmd.com/scancel.html](https://slurm.schedmd.com/scancel.html)

[18] PyTorch Team. Reducing Model Checkpointing Times by Over 10x with PyTorch Distributed Asynchronous Checkpointing (PyTorch Blog, 2024) [https://pytorch.org/blog/reducing-checkpointing-times/](https://pytorch.org/blog/reducing-checkpointing-times/)

[19] Ceph Authors. Health Checks, Ceph Documentation (latest/main development branch, 2026) [https://docs.ceph.com/en/latest/rados/operations/health-checks/](https://docs.ceph.com/en/latest/rados/operations/health-checks/)

[20] Red Hat. Stopping and Rebooting a Ceph Storage Cluster, Red Hat Ceph Storage 4 Administration Guide (2021) [https://docs.redhat.com/en/documentation/red_hat_ceph_storage/4/html/administration_guide/understanding-process-management-for-ceph](https://docs.redhat.com/en/documentation/red_hat_ceph_storage/4/html/administration_guide/understanding-process-management-for-ceph)

[21] Google Cloud. Google Cloud VMware Engine, Google Cloud NetApp Volumes, and Bare Metal Solutions Service Outage in europe-west4-a Due to a Cooling Failure, Incident Report (2026) [https://status.cloud.google.com/incidents/3BvH3LVGcupoYqV6F4Nw](https://status.cloud.google.com/incidents/3BvH3LVGcupoYqV6F4Nw)

[22] Amazon Web Services. Summary of the Amazon EC2 and Amazon EBS Service Event in the Tokyo (AP-NORTHEAST-1) Region (2019) [https://aws.amazon.com/message/56489/](https://aws.amazon.com/message/56489/)

[23] Microsoft Azure. Post Incident Review (PIR) – Datacenter cooling event – East US 2, Tracking ID NMB2-ND0 (2022) [https://azure.status.microsoft/en-us/status/history/?trackingId=NMB2-ND0](https://azure.status.microsoft/en-us/status/history/?trackingId=NMB2-ND0)

[24] Donie O'Sullivan, Brian Fung, Sean Lyngaas. Extreme California Heat Knocks Key Twitter Data Center Offline (CNN Business, 2022) [https://www.cnn.com/2022/09/12/tech/twitter-data-center-california-heat-wave](https://www.cnn.com/2022/09/12/tech/twitter-data-center-california-heat-wave)

---

上一篇：[FAC-07｜制冷｜液冷：冷板与浸没、CDU 与二次侧回路、漏液检测与流量故障](./07-liquid-cooling.md) · [目录](./README.md) · 下一篇：[FAC-09｜灾害与故障域｜火灾与灭火：锂电池热失控、气体与水喷淋、早期烟雾探测与整栋楼损毁](./09-fire-suppression.md)
