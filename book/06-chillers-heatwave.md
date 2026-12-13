# FAC-06｜制冷｜冷机、冷却塔与热浪：制冷链冗余、设计湿球温度与极端高温下的制冷失效

> **一句话**：机房内气流组织只能搬运热量而无法消灭热量；冷源能否把兆瓦级废热持续排进大气，取决于风冷冷机相对室外干球的冷凝高压裕度、水冷冷却塔相对室外湿球的蒸发补水连续性，以及电网闪断后冷机赶在回水过热闭锁前的重启速度。
>
> 🎯 **这篇文档解决什么问题**：把室外冷源与排热链路拆成可复算的热力学与水力算式——对比风冷直排与水冷离心加冷却塔的温差锚点，算清冷冻水流量平衡、低 $`\Delta T`$ 综合征混水、水侧自然冷却切入湿球、浓缩倍数（COC）补水排污与高温降额丧失 `N+1` 冗余的边界，并复盘 2022 年伦敦热浪与 2023 年悉尼电压暂降三起云厂商失温事故。
>
> 使用方式：评审冷站架构、核对气象分位值或规划入夏演练按第 1–4 章复算；复盘云可用区热故障看第 5 章；值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **水冷锚定湿球，风冷直面干球，热浪裕度相差逾 10 K**：开式冷却塔靠水膜蒸发把出水压到距室外湿球 `2.2–2.8 ℃` 逼近温差内 [[6]](https://handbook.ashrae.org/Handbooks/S16/IP/s16_ch40/s16_ch40_ip.aspx)，风冷冷凝盘管靠空气显热对流需 `11.1–12.0 ℃` 逼近温差并锚定干球。2022-07-19 伦敦希思罗干球达 `40.2 ℃`，超出 ASHRAE `0.4%` 设计干球（`28.0 ℃`）`12.2 K`，而低湿使湿球未破 `21.0 ℃` 设计值 [[10]](https://www.ncei.noaa.gov/pub/access/cebrequests/engineeringwx/ICAO_EGLL_EWD_SI.pdf) [[11]](https://www.metoffice.gov.uk/binaries/content/assets/metofficegovuk/pdf/weather/learn-about/uk-past-events/interesting/2022/2022_03_july_heatwave_v1.pdf) [[12]](https://journal.uptimeinstitute.com/extreme-heat-stress-tests-european-data-centers-again/)。
- **高温降额会静默吃掉冷站 `N+1` 冗余**：按 YORK `YCAL0046EE`（出水 `7.0 ℃`）样本，进风从 `35 ℃` 升至 `50 ℃` 时单机冷量剩 `80.8%`、压缩机功率升至 `138.4%`、整机 COP 从 `3.9`（`25 ℃`）及 `3.0`（`35 ℃`）跌至 `1.8` [[14]](https://ecochillers.net/wp-content/uploads/2023/07/ycal_chiller_specs.pdf)。按 `35 ℃` 选型的 `5+1` 冷站带 `4,600 kW` 负载时，进风达 `45 ℃` 后坏 1 台即令剩余 `5` 台负载率升至 `104.9%`。
- **水冷站的刚性边界在水源与水处理**：承载 `10,000 kW` IT 负载的水冷站（`COP = 5.5`）每小时刚性蒸发 `14.65 m³/h` 纯水；`COC` 从 `3.0` 提到 `6.0` 使总补水从 `21.97 m³/h` 降至 `17.58 m³/h`（省 `20.0%`）[[7]](https://www.energy.gov/cmei/femp/best-management-practice-10-cooling-tower-management)，再推高易致钙镁逆溶解度结垢 [[8]](https://www.epa.gov/system/files/documents/2023-05/ws-commercial-watersense-at-work_Section_6.3_Cooling_Towers.pdf)；Uptime Tier 第 2.8 节要求现场备足 `12` 小时补水（`COC = 3.0` 约 `263.6 m³`）[[9]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。
- **冷机不接双变换 UPS，闪断后的重启竞速决定生死**：冷机与水泵可在柴发承担的关键负载之上再叠加 `40%` 以上 [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)，持续数周波的电压暂降即可使接触器失磁释放、控制电源掉电，令电机类负载停机 [[15]](https://restservice.epri.com/publicdownload/000000000001017104/0/Product)。快速重启可把恢复 `80%` 冷量压到 `223 s` [[16]](https://elibrary.tranetechnologies.com/public/trane-history-b/Literature/Sales/CTV-SLB033-EN_07172020.pdf)；若冷机迟迟起不来，停机期回路水温升高会触发高温进水重启闭锁——2023 年 Azure `Australia East` 有 `13` 台冷机因冷机管理系统的时序缺陷未能自动重启，人工按相邻顺序逐组复位，最后 `5` 台因回水过热被闭锁，两个数据大厅被迫关停，最后一个 SQL Database 租户环疏散完毕已是闪断后 `107 h 19 min` [[21]](https://status.azure.com/en-us/status/history/?trackingId=VVTQ-J98)。

放在全书四条主线里看，本篇处在`热余量`与`电力连续性`、`物理故障域`、`硬件可靠性`的交汇口。[FAC-05](./05-air-cooling-airflow.md) 讨论室内风环如何把芯片热量搬到精密空调（CRAH）盘管，[FAC-07](./07-liquid-cooling.md) 讨论冷板与浸没液冷，[FAC-08](./08-thermal-ride-through.md) 专门计算失冷后的机房升温速率与蓄冷罐时长。本篇聚焦室外冷源与排热厂房：热量进入冷冻水后如何跨过水泵、板式换热器、冷机与冷却塔排入大气，以及热浪、断水与电压暂降如何将单栋冷源故障放大为云可用区级中断。

![机房废热要跨过四级温差才能排进大气](assets/06-chillers-heatwave/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
| --- | --- | --- | --- |
| 第 1 章 | 风冷冷机与水冷加冷却塔差在哪里？为什么水泵全开供水温度反而升高？ | 四级温差梯级、冷冻水热平衡、低 $`\Delta T`$ 解耦倒流、板换自然冷却 | `calc/06.py`、BACnet 流量与温差点位 |
| 第 2 章 | 气象站 `0.4%` 设计温度够用吗？为什么伦敦 `40.2 ℃` 击穿风冷而湿球未超限？ | 干球 vs 湿球、ASHRAE 超限小时数、Uptime `n=20` 年重现期、屋顶微气候 | NOAA NCEI 气象表、屋顶进风温度计 |
| 第 3 章 | 高温下 `N+1` 冷站何时失去冗余？冷却塔浓缩倍数调高能省多少水？ | 冷凝高压卸载曲线、存活冷机负载率、`COC` 排污补水质量守恒与结垢 | OEM SI 降额表、电导率仪与补水液位计 |
| 第 4 章 | 电网闪断几百毫秒，为什么冷机重启要几分钟甚至被高温进水锁死？ | IEEE 1159 电压暂降、控制电源 UPS、快速重启时序、高温进水闭锁 | 电能质量录波仪、Symbio / BMS 状态字 |
| 第 5 章 | 真实云厂商热浪与闪断失冷事故是怎样一步步升级为数十小时中断的？ | 保护性关电、抢占式实例驱逐、控制面流量误切、人工屋顶巡检次序 | 官方 PIR 时间线对账 |
| 第 6 章 | 入夏前、热浪预警期与冷机跳机当下，值班工程师先查哪几个指标、敲什么命令？ | 冷源健康度探针、动态负载削减、先降热负荷破除进水高温闭锁 | `bacrp`、Redfish `CoolingLoops`、PromQL |

---

## 第 1 章 · 冷源与排热链路：从冷冻水环到室外大气

服务器把近乎 `100%` 的输入电功率转化为热能。稳态下冷站每秒排入大气的热功率等于机房 IT 发热加上风机、水泵与压缩机自身消耗的机械功；LBL 的计量指南也按“IT 负载加风机发热”乘冷站效率来折算冷站电耗 [[5]](https://datacenters.lbl.gov/sites/default/files/DataCenterMeteringandResourceGuide_02072017.pdf)。顺着热量出楼路径，主流冷源分为水冷三环路与风冷双环路，水力输配分为一次—二次泵与一次变流量（VPF），并衍生出板式换热器水侧自然冷却旁路。

### 1.1 四级温差梯级：水冷离心加冷却塔 vs 风冷直排

每经过一级换热器，热侧与冷侧流体之间都要留出逼近温差（Approach Temperature）。如导读图所示，典型水冷冷冻水系统可按换热顺序拆成四级串联环路（Barroso 等把它概括为室内风环、冷冻水环与冷却水环，冷媒压缩环在冷机内部 [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)；下列温度为示例值）：

1. **室内风环**：机柜排出 `32 ℃` 热风经 CRAH 表冷盘管降温至 `20 ℃` 送回冷通道。
2. **冷冻水闭式环**：`12 ℃` 冷冻水在 CRAH 盘管吸热升至 `20 ℃`，回流冷机蒸发器重冷至 `12 ℃`。
3. **冷媒蒸汽压缩环**：冷媒在蒸发器于约 `4 ℃` 沸腾吸热，经压缩机升压后在冷凝器于 `32 ℃` 凝结放热，靠机械功把热量“泵”向高温端。
4. **冷却水开式环**：冷却水在冷凝器从 `24 ℃` 升至 `29.5 ℃`，送至屋顶开式冷却塔喷淋，靠部分水蒸发吸热降回 `24 ℃`（距室外 `21 ℃` 湿球约 `3 K`）。

风冷冷机省去了冷却水环与冷却塔，直接用屋顶大直径轴流风机吹拂冷媒冷凝盘管散热 [[13]](https://www.trane.com/content/dam/Trane/Commercial/global/products-systems/equipment/chillers/air-cooled/ascend/AC-PRC001G-EN_01302022.pdf)，但在热力学边界上付出了两重代价。

![水冷靠蒸发锚定湿球，风冷直面干球与高压](assets/06-chillers-heatwave/fig-02.svg)

第一重代价是环境锚点：冷却塔靠相变蒸发逼近室外湿球温度（WB），风冷盘管靠干空气显热对流锚定室外干球温度（DB），盛夏午后同地湿球常比干球低 `10 ℃` 以上。第二重代价是换热逼近温差：ASHRAE 第 40 章指出开式冷却塔出水可做到仅高于进口湿球 `4–5 °F`（`2.2–2.8 ℃`）[[6]](https://handbook.ashrae.org/Handbooks/S16/IP/s16_ch40/s16_ch40_ip.aspx)，而风冷冷凝盘管饱和冷媒温度通常高于进风干球约 `20 °F`（`11.1–12.0 ℃`）。两项叠加拉大了压缩机温升抬举 $`\Delta T_{\text{lift}} = T_{\text{cond}} - T_{\text{evap}}`$。取蒸发温度 $`T_{\text{evap}} = 4.0\ \text{℃}`$（`277.15 K`）、综合效率因子 $`\eta = 0.62`$，逆卡诺与实际近似 COP 为：

$$\text{COP}_{\text{Carnot}} = \frac{T_{\text{evap}}}{T_{\text{cond}} - T_{\text{evap}}}, \qquad \text{COP}_{\text{real}} = \eta \cdot \frac{T_{\text{evap}}}{T_{\text{cond}} - T_{\text{evap}}}$$

按 NIST SP 811 换算因子 `1 RT = 3.516853 kW` [[4]](https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b9)，`calc/06.py` 复算结果如下：

- **水冷离心冷机（湿球 `21.0 ℃`）**：塔出水 `24.0 ℃`、出冷凝器 `29.5 ℃`、冷媒冷凝 $`T_{\text{cond}} = 32.0\ \text{℃}`$，抬升仅 `28.0 K`；$`\text{COP}_{\text{Carnot}} = 9.90`$，折合实际 `COP ≈ 6.14`（`0.57 kW/RT`，大型离心机常见 `5.5–6.1`）。干热浪下即便干球达 `40.2 ℃`、湿球微升至 `23.0 ℃`（$`T_{\text{cond}} = 34.0\ \text{℃}`$，抬升 `30.0 K`），实际 `COP` 仍有 `5.73`（`0.61 kW/RT`）。
- **风冷螺杆 / 涡旋冷机（干球 `25.0 → 50.0 ℃`）**：按 `12.0 K` 逼近温差计，干球 `25.0 ℃` 时 $`T_{\text{cond}} = 37.0\ \text{℃}`$（抬升 `33.0 K`），卡诺值 `8.40`；名义点 `35.0 ℃`（`95 °F`）时 $`T_{\text{cond}} = 47.0\ \text{℃}`$（抬升 `43.0 K`），压缩机段 `COP` 为 `4.00`，计入冷凝风机后整机 `COP` 约 `3.0`；干球升至 `45.0 ℃`（$`T_{\text{cond}} = 57.0\ \text{℃}`$，抬升 `53.0 K`）与 `50.0 ℃` 时，整机 `COP` 分别跌至 `2.2` 与 `1.8`。

水冷架构以现场蒸发耗水（`COC = 3.0` 时塔侧 WUE 约 `2.20 L/kWh`）换取低冷凝压力与热浪裕度；风冷架构实现现场零耗水（`0 L/kWh`），却将出力与电耗直接暴露在室外干球峰值之下。

### 1.2 冷冻水热平衡、一次—二次泵与低 ΔT 综合征

冷冻水闭式环的输冷功率由质量流量 $`\dot{m}`$（$`\text{kg/s}`$）、定压比热容 $`c_p = 4.184\ \text{kJ/(kg}\cdot\text{K)}`$ 与供回水温差 $`\Delta T_w = T_{\text{CHWR}} - T_{\text{CHWS}}`$ 决定：

$$Q = \dot{m} \cdot c_p \cdot \Delta T_w = \rho \cdot \dot{V} \cdot c_p \cdot \Delta T_w$$

承担 $`Q = 10,000\ \text{kW}`$（`10 MW`，即 `2,843.5 RT`）负荷时，取 $`\rho = 999.7\ \text{kg/m}^3`$，三档温差的水力开销差异显著：

- **传统低温差 `7.0 / 12.0 ℃`（$`\Delta T_w = 5.0\ \text{K}`$）**：流量 `478.0 kg/s`（`1,721.4 m³/h`），记作 `100.0%` 基准流量与 `100.0%` 理想摩擦泵功。
- **现代中温差 `12.0 / 20.0 ℃`（$`\Delta T_w = 8.0\ \text{K}`$）**：流量 `298.8 kg/s`（`1,075.8 m³/h`，`62.5%`）；按水泵相似定律 $`P_{\text{pump}} \propto \dot{V}^3`$，理想摩擦泵功降至 `24.4%`。
- **高温冷冻水 `15.0 / 25.0 ℃`（$`\Delta T_w = 10.0\ \text{K}`$）**：流量 `239.0 kg/s`（`860.7 m³/h`，`50.0%`），理想摩擦泵功仅 `12.5%`。

工程上常用两类水泵拓扑协调蒸发器防冻最小流速与末端变流量需求 [[3]](https://elibrary.tranetechnologies.com/public/commercial-hvac/Literature/Product%20Catalog/APP-PRC006B-EN_02202024.pdf)：

- **一次定频—二次变频（Primary-Secondary）**：每台冷机配定频一次泵保恒流，二次变频泵按机房压差调速，中间用零压降解耦旁通管（Decoupler）隔离。常态下一次流量不小于二次流量，富余冷水正向越桥回流。
- **一次变流量（VPF）**：省去二次泵，由一组变频一次泵直供机房并设最小流量旁通阀。Trane 建议选用冷冻水流量下探比至少 `2:1` 的冷机（最低流量不高于设计值的 `50%`）[[3]](https://elibrary.tranetechnologies.com/public/commercial-hvac/Literature/Product%20Catalog/APP-PRC006B-EN_02202024.pdf)，泵耗更低，但加减机阀门切换过快易触发 `BI 113 Low Evaporator Water Flow` 低流量跳机。

一次—二次泵站最常见的运行退化是低 $`\Delta T`$ 综合征：当机房混风、盘管积灰或二通阀内漏全开时，回水未充分吸热便流回干管。

![低 ΔT 让回水经解耦管倒流，冷机全开仍升温](assets/06-chillers-heatwave/fig-03.svg)

设 `10,000 kW` 冷站配 `5 × 2,500 kW` 冷机（`4+1` 冗余，设计 `12.0 / 20.0 ℃`、$`\Delta T_w = 8.0\ \text{K}`$），单机一次泵定流 `74.69 kg/s`。若末端抢水使回水从 `20.0 ℃` 跌至 `16.4 ℃`（实际温差 `4.4 K`）：

1. **二次环流量超调**：带走 `10,000 kW` 所需二次流量升至 $`10000 / (4.184 \times 4.4) = 543.2\ \text{kg/s}`$。
2. **备机拉起仍水力见顶**：第 `5` 台冗余冷机被迫投运，但 `5` 台一次泵总流上限仅 $`5 \times 74.69 = 373.4\ \text{kg/s}`$；因进水仅 `16.4 ℃`，每台冷机实际热出力仅 $`74.69 \times 4.184 \times 4.4 = 1,375\ \text{kW}`$（热载率 `55.0%`），水泵满额而压缩机半载，`N+1` 冗余归零。
3. **解耦管流量赤字倒流（Deficit Flow）**：`543.2 - 373.4 = 169.7 kg/s` 的流量缺口迫使 `16.4 ℃` 热回水经解耦管反向混入 `12.0 ℃` 一次供水，二次供水干管被抬升至：

$$T_{\text{CHWS,mix}} = \frac{373.4 \times 12.0 + 169.7 \times 16.4}{543.2} = 13.38\ \text{℃}$$

供水升温 `+1.38 K` 后末端 CRAH 进一步开大水阀，陷入正反馈恶化。因此看到冷机全开而供水升温时，需先排查供回水温差与解耦管流向。

### 1.3 板式换热器水侧自然冷却（Waterside Economizer）

水冷站常在冷却塔环与冷冻水环之间加装板式换热器（PFHX），隔离塔侧敞开水体与闭式洁净水，在低温季切入水侧自然冷却 [[2]](https://www.facilitiesnet.com/microsite/energy-efficient-data-center-strategies/pdf/WhitePaper132.pdf)。并联板换只能在严寒季全切，而串联预冷（Integrated Economizer）让机房回水先进板换预冷再进冷机蒸发器补冷，过渡季亦可削减压缩机功。

取冷却塔逼近温差 `2.8 K`、板换逼近温差 `1.5 K`，总换热损耗为 `4.3 K`：完全自然冷却（压缩机全停）要求 $`T_{\text{wb}} \le T_{\text{CHWS}} - 4.3\ \text{K}`$；串联部分预冷要求 $`T_{\text{wb}} < T_{\text{CHWR}} - 4.3\ \text{K}`$。按 `calc/06.py` 复算，传统 `7.0 / 12.0 ℃` 下湿球需低至 `2.7 ℃` 才能全停冷机、低于 `7.7 ℃` 才能预冷；`10.0 / 18.0 ℃` 放宽至 `5.7 ℃` 与 `13.7 ℃`；若提升至 `15.0 / 23.0 ℃`（图 `03` 左上角），湿球低于 `18.7 ℃` 即可开启串联预冷，不高于 `10.7 ℃` 即可全停压缩机。供水温度每抬高 `1 K`，自然冷却湿球窗口同步拓宽 `1 K`。

---

## 第 2 章 · 设计干球温度与设计湿球温度：冷源按什么天气选型

冷站铭牌制冷量只在选型环境温度下成立。弄清干球、湿球、年超限百分位与重现期极值，是评估数据中心热浪韧性的起点。

### 2.1 干球、湿球与伴随湿球（MCWB）的物理含义

- **干球温度（DB）**：百叶箱测得的空气温度，决定风冷冷机盘管、干冷器与室外柴发散热水箱的进风边界。
- **湿球温度（WB）**：湿纱布在绝热通风下因水蒸发吸热与显热传入平衡测得的温度。空气越干燥，湿球低于干球的幅度越大；开式冷却塔、蒸发冷与绝热喷雾预冷的冷却极限均锚定湿球温度。

工程气象表（如 NOAA NCEI 数据集 [[10]](https://www.ncei.noaa.gov/pub/access/cebrequests/engineeringwx/ICAO_EGLL_EWD_SI.pdf)）区分两种湿球口径：平均伴随湿球（MCWB）是干球处于某高温分位时同步观测的湿球均值；独立设计湿球（Design WB）则是把全年 `8,760` 小时湿球单独排序截取的分位值。许多地区极值干球日伴随晴空低湿，MCWB 偏低，而闷热雷雨前湿球更高。因此风冷选型查独立干球，水冷塔校核查独立设计湿球。

### 2.2 ASHRAE 0.4% / 1.0% 分位值与 Uptime `n=20` 年极值标准

商业建筑常按 ASHRAE 年累积超限分位值选型。按全年 `8,760` 小时计：`2.0%`、`1.0%` 与 `0.4%` 设计温度分别容忍全年平均 `175.2 h`、`87.6 h` 与 `35.0 h` 超温。

Uptime Institute 在《Tier Standard: Topology》第 3.2 节指出，商业分位值不适合 `24 × 365` 数据中心 [[9]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)：按 `2%` 分位，这 `175.2 h` 可能落在 `1–2` 个月里每天午后的几个小时；即便是偏保守的 `0.4%`，每年也有约 `35.0 h` 出力不足，且许多厂商默认样本按 `35 ℃`（`95 °F`）标定出力。为此，Uptime 第 2.6.1 节要求所有大气排热设备按最新版 ASHRAE 手册中站点 `n = 20` 年重现期极值干球与手册所列极值最大湿球（Extreme Max WB）核定有效容量（并校核 `n = 20` 年极值最低温防冻启动）。

### 2.3 历史分位值撞上非平稳气候：2022 伦敦热浪的气象对账

2022 年 7 月 18–19 日伦敦热浪直观展示了历史分位值在非平稳气候下的失效。

![伦敦热浪干球超设计值 12.2 K，湿球未破界](assets/06-chillers-heatwave/fig-04.svg)

对照伦敦希思罗站（`ICAO_EGLL`，`1988–2017`）工程气象表 [[10]](https://www.ncei.noaa.gov/pub/access/cebrequests/engineeringwx/ICAO_EGLL_EWD_SI.pdf) 与英国气象局报告 [[11]](https://www.metoffice.gov.uk/binaries/content/assets/metofficegovuk/pdf/weather/learn-about/uk-past-events/interesting/2022/2022_03_july_heatwave_v1.pdf)：

- **历史干球温和**：`2.0%`、`1.0%`、`0.4%` 设计干球仅 `24.0 ℃`（MCWB `17.0 ℃`）、`26.0 ℃`（`18.0 ℃`）、`28.0 ℃`（`18.0 ℃`），年极值中位数为 `31.0 ℃`。
- **实测干球破界**：2022-07-19 英国首破 `40 ℃`，Coningsby 达 `40.3 ℃`，希思罗达 `40.2 ℃`——高出 `0.4%`、`1.0%`、`2.0%` 设计干球达 `12.2 K`、`14.2 K`、`16.2 K`，高出年极值中位数 `9.2 K`。Uptime 指出多数数据中心建于 2019 年前，这次热浪逼近或超过了其环境设计规格 [[12]](https://journal.uptimeinstitute.com/extreme-heat-stress-tests-european-data-centers-again/)；标准环温上限 `40.6 ℃`（`105 °F`）的风冷与 DX 机组已贴近上限。
- **湿球未破界**：希思罗独立 `0.4%` 设计湿球为 `21.0 ℃`（`1.0%` 为 `20.0 ℃`）。如 Uptime 复盘所指出，该次干热浪未伴随高湿，湿球全程未超设计值 [[12]](https://journal.uptimeinstitute.com/extreme-heat-stress-tests-european-data-centers-again/)，水冷蒸发系统保持高效，风冷与 DX 系统则集中承压。

此外，深色防水屋面暴晒、百叶围挡内热风回流（Hot-Air Recirculation）与翅片积灰，都会让屋顶冷机的实际进风温度高于气象百叶箱读数；偏高多少因场地而异，本篇没有找到公开的实测统计。下文用 `45 ℃` 作屋顶微气候的示意工况，不是对伦敦当天的推算。

## 第 3 章 · 极端高温下的冷源失效算术：高压降额、冗余归零与冷却塔断水

### 3.1 冷凝高压限制与风冷降额曲线：冷量缩水与电耗反升

蒸汽压缩冷机受限于冷凝最高工作压力（如 BACnet `BI 92 High Condenser Pressure`）与电机最大电流（% RLA）。冷媒饱和压力随冷凝温度非线性陡升，进风干球每升高 `1 K` 会带来三重后果：膨胀阀前液态冷媒焓值升高使单位质量有效潜热减少；压比增大推高压缩机轴功率；逼近高压阈值时微处理器主动关停部分压缩机头或关小滑阀（分级卸载 Stage Unloading），若仍超压则直接高压跳机并锁死。标准型风冷冷机环温上限多为 `40.6 ℃`（`105 °F`）[[13]](https://www.trane.com/content/dam/Trane/Commercial/global/products-systems/equipment/chillers/air-cooled/ascend/AC-PRC001G-EN_01302022.pdf) 或 `46.1 ℃`（`115 °F`），超限运行需选配高温套件（High Ambient Kit，上限延至 `52 ℃`）[[14]](https://ecochillers.net/wp-content/uploads/2023/07/ycal_chiller_specs.pdf)。

YORK `YCAL0046EE` 风冷涡旋冷机 SI 样本表（出水 `LCWT = 7.0 ℃`）给出了额定性能随环温的退化轨迹 [[14]](https://ecochillers.net/wp-content/uploads/2023/07/ycal_chiller_specs.pdf)：

- **进风 `25 ℃` 与 `30 ℃`**：制冷量 `154.5 kW`（`35 ℃` 基准的 `110.3%`）与 `147.7 kW`（`105.4%`），压缩机功率 `33.6 kW`（`81.8%`）与 `37.1 kW`（`90.3%`），整机 `COP` 为 `3.9` 与 `3.5`。
- **进风 `35 ℃`（名义点 `95 °F`）**：制冷量 `140.1 kW`（`100.0%`），压缩机功率 `41.1 kW`（`100.0%`），整机 `COP = 3.0`。
- **进风 `40 ℃` 与 `45 ℃`**：制冷量降至 `131.9 kW`（`94.1%`）与 `122.9 kW`（`87.7%`），压缩机功率升至 `45.7 kW`（`111.2%`）与 `51.0 kW`（`124.1%`），整机 `COP` 跌至 `2.6` 与 `2.2`。
- **进风 `50 ℃`（超 `46.1 ℃`，需高温套件）**：制冷量仅 `113.2 kW`（`80.8%`），压缩机功率涨至 `56.9 kW`（`138.4%`），整机 `COP = 1.8`。

同表 `LCWT = 9.0 ℃` 一栏还记录了分级卸载断崖：`35 ℃` 出力 `149.1 kW`、`45 ℃` 为 `131.3 kW`，到 `50 ℃` 时冷量跌至 `91.7 kW`（仅 `35 ℃` 的 `61.5%`，`5 K` 内阶跃下降 `30.2%`）。样本表没有注明这一跳的原因；该栏压缩机输入功率在 `50 ℃` 为 `40.6 kW`，比 `35 ℃` 的 `41.6 kW` 还略低（约 `97.6%`），冷量与功率同时下降，形态上像控制器卸掉了一级压缩机。作为对照，`LCWT = 7.0 ℃` 一栏没有断崖，`50 ℃` 时压缩机功率升至 `35 ℃` 的 `138.4%`（`56.9 / 41.1 kW`）。

### 3.2 N+1 冗余在热浪中静默归零：从单机降额到连环跳机

![环温达 50 ℃ 时风冷冷量剩 80.8%](assets/06-chillers-heatwave/fig-05.svg)

按上述曲线构造一座 `35 ℃` 额定选型的 `5+1` 风冷冷站算例（`6 × 1,000 kW` 共 `6,000 kW`，承担热负荷 `4,600 kW`，占 `N = 5` 名义容量的 `92.0%`、总装机的 `76.7%`，见 `calc/06.py` 第 5 节）：

- **`25 ℃`、`30 ℃` 至 `35 ℃`**：坏 `1` 台后剩余 `5` 台负载率为 `83.4%`、`87.3%` 与 `92.0%`（`5,000 kW` 带 `4,600 kW`），满足 `N+1` 要求。
- **`40 ℃`（单机 `941.5 kW`）**：`6` 台全开 `5,649 kW`（负载率 `81.4%`）；坏 `1` 台后剩 `4,708 kW`，负载率 `97.7%`，仅余约 `108 kW` 缓冲。
- **`45 ℃` 屋顶微气候（单机 `877.2 kW`）**：`6` 台全开 `5,263 kW`（负载率 `87.4%`），表面水温正常，实则冗余已失——任一机组因翅片脏堵高压跳机，剩余 `5` 台仅 `4,386 kW`，负载率升至 `104.9%`。
- **`50 ℃` 或卸载工况**：配高温套件时（单机 `808.0 kW`），`6` 台负载率 `94.9%`，跳 `1` 台（`4,040 kW`）负载率 `113.9%`，连跳 `2` 台（`3,232 kW`）达 `142.3%`；若发生 `61.5%` 分级卸载（单机 `615.0 kW`），`6` 台全开仅 `3,690 kW`（过载 `124.7%`）。

### 3.3 冷却塔蒸发、浓缩倍数（COC）与水处理结垢

对承担 `10,000 kW` IT 负荷、冷机 `COP = 5.5` 的水冷站，冷却塔总排热功率为：

$$Q_{\text{cond}} = Q_{\text{IT}} \left(1 + \frac{1}{\text{COP}}\right) = 10,000 \times \left(1 + \frac{1}{5.5}\right) = 11,818.2\ \text{kW}$$

纯潜热上限对应蒸发率 `17.51 m³/h`；按 ASHRAE 第 40 章每降温 `12.5 °F`（`6.94 K`）蒸发 `1%` 循环水核算 [[6]](https://handbook.ashrae.org/Handbooks/S16/IP/s16_ch40/s16_ch40_ip.aspx)，刚性纯水蒸发量为 $`E = 4.067\ \text{kg/s} = 14.65\ \text{m}^3/\text{h}`$。蒸发带走纯水而留下钙镁盐分，需注入补水 $`M`$ 并排放浓缩污水 $`B`$（收水器飘水忽略）。定义浓缩倍数 $`\text{COC} = C_B / C_M`$，由水量与盐量守恒得：

$$\text{COC} = \frac{M}{B} \implies B = \frac{E}{\text{COC} - 1}, \qquad M = E + B = E \cdot \frac{\text{COC}}{\text{COC} - 1}$$

![COC 从 3 升至 6 时补水量下降 20%](assets/06-chillers-heatwave/fig-06.svg)

代入 $`E = 14.65\ \text{m}^3/\text{h}`$：`COC = 2.0` 时补水 `29.29 m³/h`、排污 `14.65 m³/h`（补水折合 `703.1 m³/d`，塔侧 `WUE = 2.93 L/kWh`）；`COC = 3.0` 时补水 `21.97 m³/h`、排污 `7.32 m³/h`（补水折合 `527.3 m³/d`，`2.20 L/kWh`）；`COC = 4.0` 与 `5.0` 时补水 `19.53` 与 `18.31 m³/h`（排污 `4.88` 与 `3.66 m³/h`）；`COC = 6.0` 时补水降至 `17.58 m³/h`（较 `COC = 3.0` 省 `20.0%`，`421.8 m³/d`，`1.76 L/kWh`）、排污降至 `2.93 m³/h`（精确守恒降 `60.0%`，DOE FEMP BMP #10 近似表述为排污降 `50%`、补水降 `20%` [[7]](https://www.energy.gov/cmei/femp/best-management-practice-10-cooling-tower-management)）；`COC = 8.0` 时补水 `16.74 m³/h`、排污 `2.09 m³/h`（仅比 `COC = 6.0` 再省 `4.8%`，受制于 `14.65 m³/h` 蒸发底线）。

由此衍生两类水务故障：一是市政断水耗尽备水——Uptime 第 2.8 节要求蒸发冷却站点现场备足 `12` 小时补水（`COC = 3.0` 需 `263.6 m³`，`COC = 6.0` 需 `210.9 m³`），断流将致冷却水泵抽空与冷机高压全跳；二是碳酸钙与镁盐的逆溶解度结垢 [[8]](https://www.epa.gov/system/files/documents/2023-05/ws-commercial-watersense-at-work_Section_6.3_Cooling_Towers.pdf)——水温越高溶解度越低，水垢易先沉积在最热的冷凝器铜管内壁，抬高冷凝趋近温差（例如从 `1–2 K` 升到 `5 K` 以上，为示意值）并可能诱发高压跳机。

---

## 第 4 章 · 电网电压暂降与冷机重启死锁：几百毫秒闪断怎样演化成机房过热

### 4.1 为什么冷机不挂双变换 UPS，以及电压暂降如何击穿冷机

冷机与水泵通常在 IT 关键负载之上叠加 `40%` 以上的柴发负载 [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)，且电机感性起动冲击与变频谐波大；若全挂双变换 UPS，初投资高昂且常态 `3%–5%` 变换损耗全年额外发热。因此工程上通常只给末端 CRAH 风机、二次泵与冷机控制板配小型 UPS，冷机主压缩机直连市电/柴发低压母线。

直连母线使冷机暴露于远端雷击引起的电压暂降（Voltage Sag）。按 IEEE Std 1159 定义，电压暂降指工频有效值电压跌至 `0.1–0.9 p.u.`、持续 `0.5` 周波（`10 ms`）至 `1 min` 的事件 [[15]](https://restservice.epri.com/publicdownload/000000000001017104/0/Product)。即便电网在 `100–300 ms` 内恢复且未触发柴发起动，冷机三道环节仍易脱扣：交流接触器在深度电压暂降下可能失磁释放（具体的电压与持续时间门限因产品而异，以所用接触器的规格书为准）；变频器（AFD）直流母线欠压（`BI 6 AFD Mains Failure`）或来电瞬间充电浪涌触发 IGBT 过流锁死；无油冷机磁悬浮轴承控制器欠压（`BI 131 MBC Under Voltage`）或无 UPS 主控板掉电重检。

### 4.2 常规重启 vs 快速重启：从 900 秒缩短到 223 秒与 160 秒

电压恢复后 IT 发热未停，但常规离心机需等叶轮停转、建油压、导叶归零及控制器自检。

![快速重启把冷机恢复时间压进 4 分钟内](assets/06-chillers-heatwave/fig-07.svg)

对照 Trane 水冷离心机（`CTV-SLB033-EN`）[[16]](https://elibrary.tranetechnologies.com/public/trane-history-b/Literature/Sales/CTV-SLB033-EN_07172020.pdf) 与风冷机（`AC-SLB003-EN`）[[17]](https://elibrary.tranetechnologies.com/public/commercial-hvac/Literature/Sales/AC-SLB003-EN_08252025.pdf) 的厂商数据（离心机到 `80%` 冷量的时间是按理想前提计算的估算值）：

- **常规离心机**：Trane 称其他厂商的冷机来电后重启最快也要 `4–6 min`（`240–360 s`），最慢可达 `15 min`（`900 s`）。
- **水冷离心快速重启**：无控制 UPS 时 `93 s` 起机、`278 s` 达 `80%` 冷量；加装控制面板 UPS 保住控制器不断电后，`43 s` 起机、`223 s` 恢复 `80%` 冷量（压进 `240 s` 即 `4 min` 常见蓄冷桥接线内）。
- **风冷快速重启**：来电后 `64 s` 全部压缩机同时收到启动命令，`160 s` 恢复超 `80%` 冷量，`250 s` 恢复满载。

重启耗时直接决定蓄冷桥接需求（失冷升温时间常数与蓄冷罐容积算术见 [FAC-08](./08-thermal-ride-through.md)）。Uptime Tier IV 第 2.4.1d 节“连续制冷”要求关键空间温度变化保持在 ASHRAE 规定的 IT 设备最大温变率之内，并持续到机械制冷在极端环境下恢复额定冷量为止。

### 4.3 蒸发器高温进水重启闭锁（Restart Inhibit）：热失控的死锁机制

若冷机因群控时序漏洞或本地锁死未能在数分钟内自启，现场极易陷入热力学亚稳态死锁（机制类比见 [CTL-03 亚稳态故障](https://zyaochen.github.io/sre-control/03-metastable-failures/)）：蒸发器高温进水重启闭锁。

冷机静置耐温上限虽可达 `52 ℃`，但压缩机起机瞬间若蒸发器进水已被服务器余热烤到 `30–40 ℃` 以上，冷媒剧烈沸腾会使吸气压力与蒸汽密度超限（触发 `BI 93` 与 `BI 94 High Evaporator Water Temperature`），强行起动将导致电机瞬间过载或损坏压缩机。控制器因此内置高温进水自保护闭锁：水温超限即拒绝起机。死锁由此闭合——冷机不起则水温不降，水温不降则冷机拒起；无低温蓄冷旁路注入时，只能先关停部分 IT 负载切断热源，待水温回落解锁后再拉起冷机。

---

## 第 5 章 · 典型故障与公开事故：热浪破界、电压暂降与断水失冷

### 5.1 【公开事故】2022-07-19 伦敦热浪：Google Cloud europe-west2-a 与 Oracle Cloud UK South 同日失温

2022 年 7 月 19 日伦敦希思罗气温达 `40.2 ℃`（全英峰值 Coningsby `40.3 ℃`），Google Cloud 与 Oracle Cloud 同日因冷源失效执行保护性关电。

![关电 4 小时后制冷修复，长尾恢复拖到 35 小时](assets/06-chillers-heatwave/fig-08.svg)

按 Google Cloud 事件报告 `fmEL9i2fArADKawkZAa2`（美西时间 PDT = `UTC-7`，加 `8 h` 为伦敦 BST）[[18]](https://status.cloud.google.com/incidents/fmEL9i2fArADKawkZAa2)：

- **`06:33 PDT`（`14:33 BST`）**：承载 `europe-west2-a` 部分算力的单栋建筑在高温下发生多套冗余冷却系统同时失效（初步通报提及两台冷机故障），`07:02` 工程师介入。
- **`07:18–08:54 PDT`（`96 min`）**：因旧版放置算法使该楼波及 `3` 个 Colossus 存储集群，GCS 区域 `ReadObject` 可用率跌至约 `86%`。
- **`08:06 PDT`（`93 min` 后）**：GCE 终止全 `europe-west2` 区域 `42%` 抢占式 VM，以降低受损楼宇发热并在其余两可用区腾挪容量。
- **`10:05 PDT`（`3 h 32 min` 后）**：为防更长中断与硬件损坏，主动关停受影响机房服务器，终止该可用区约 `35%` VM（VPC 侧 `3,509` 台 VM 中 `1,275` 台失联）；此前 `09:13` 起该可用区约 `38%` 持久化磁盘卷已不可用。事件一开始内部服务流量就被误改为避开全部三个可用区（而非仅 `europe-west2-a`），直到 `12:35 PDT` 才修正；同时主库位于 `europe-west2-a` 的高可用 Cloud SQL 实例有 `31%` 主从切换失败。
- **`14:13 PDT` 至次日 `21:20 PDT`**：`14:13`（距关电 `4 h 08 min`）制冷修复并复电；GCE 按顺序逐步拉起底层服务，多数 VM 自 `20:18` 起恢复，核心云服务至 `07-20 04:28 PDT`（距关电 `18 h 23 min`）恢复；约 `0.6%` VM 因控制面状态冲突需人工对账，事件于 `07-20 21:20 PDT`（距关电 `35 h 15 min`，全程 `38 h 47 min`）结案（GCE 长尾对账延续到 `07-21 02:32`）。

同日 Oracle `UK South (London)` 也因冷却故障下电：官方状态页记录事件起于 `13:10 UTC`（`14:10 BST`），`15:41 UTC` 起通报因反常高温部分冷却设施出现问题、已关停部分服务基础设施以防硬件失控损坏，`16:38 UTC` 的通报被媒体转引 [[19]](https://www.theregister.com/off-prem/2022/07/19/google-oracle-cloud-servers-suffer-outage-in-uk-heatwave/847223)；`07-20 00:20 UTC` 受影响冷却设施全部恢复运行，`03:57 UTC` 未自愈的虚机已由工程师人工拉起、但部分 Oracle Integration Cloud 资源仍受影响，`11:00 UTC` 结案（距起始约 `21 h 50 min`）。结案摘要指出两台冷却机组在被迫超出设计极限运行时失效，机房升温使部分计算设施进入保护性关机 [[20]](https://ocistatus.oraclecloud.com/api/v2/incidents/ocid1.oraclecloudincident.oc1.phx.amaaaaaavwew44aa7zoskanlspjh4ll6wxhwxrbkbed4d4cnupxexzqzvlyq.json)。

### 5.2 【公开事故】2023-08-30 悉尼电压暂降：Microsoft Azure Australia East 冷机高温进水闭锁（VVTQ-J98）

2023 年 8 月 30 日（南半球冬末）Azure `Australia East` 官方复盘 `VVTQ-J98` 完整记录了电压暂降如何演变为高温进水闭锁 [[21]](https://status.azure.com/en-us/status/history/?trackingId=VVTQ-J98)：

![闪断 64 分钟后才到最后 5 台冷机，触发高温进水闭锁](assets/06-chillers-heatwave/fig-09.svg)

- **`08:41–08:43 UTC`**：约 `18` 英里外雷击引发电网电压暂降，致单一可用区多栋建筑冷机跳机；`08:43` 确认 `13` 台冷机因群控系统控制时序缺陷未能自动重启，需上屋顶人工复位。
- **`08:51–09:45 UTC`（距闪断 `10–64 min`）**：`08:51` 开始远程复位；现场团队上屋顶按相邻顺序逐组人工复位（`09:09`、`09:18`、`09:42` 先后抵达三组），`09:45`（闪断后 `64 min`）抵达最后一组 `5` 台冷机时，冷冻水回路水温已过高，冷机自保护重启闭锁（restart inhibit）使其无法起机。这 `5` 台冷机为两个相邻数据大厅供冷；两厅至少需 `4` 台冷机运行，闪断前配置为 `7` 台（`5` 台运行、`2` 台备用）。
- **`10:30–12:12 UTC`**：`10:30`（`109 min`）网络、计算与存储开始超温自动关机，波及 `7` 套存储扩展单元（`5` 标准 + `2` 高级）；`11:34` 团队主动远程关停两座大厅剩余设备切断热源，关停使冷冻水回路降回安全温度，`12:12`（距闪断 `3 h 31 min`，关停开始后 `38 min`）手动重启 `5` 台冷机。
- **`13:30 UTC` 至 `09-03 20:00 UTC`**：`13:30` 室温复常，`15:10`（`6 h 29 min`）硬件全复电；`08-31 05:00`（`20 h 19 min`）`100%` VM 恢复，`09-01 06:40`（`45 h 59 min`）标准存储全恢复，至 `09-03 20:00`（距闪断 `107 h 19 min`，距客户受损 `105 h 30 min`）最后一个 SQL Database 租户环疏散完毕。微软事后将人工复位规程改为按机房热负载排序（先为每厅点亮部分冷机延缓升温），复盘分析认为，若当时按这种“按负载”顺序复位，现有值班人力本可避免客户受损。

### 5.3 【示意】市政断水叠加排污阀卡开：12 小时备水提前见底与冷凝器结垢跳机

以下为按机制构造的示意场景，数字为算例。

某 `10,000 kW` 水冷中心按 `COC = 3.0` 运行（蒸发 `14.65 m³/h`、正常排污 `7.32 m³/h`、补水 `21.97 m³/h`），配 `12` 小时净有效备水池 `263.6 m³`。清晨 `06:00` 市政停水切入备水池后，因电动排污阀被异物卡在大开度（实际排污 `18.31 m³/h`）且支管无流量计，水池总耗水升至 `32.96 m³/h`，原本 `12.00 h` 的储水在 `14:00`（仅 `8.00 h`）提前抽空。紧急关死排污手阀保水后，又因阻垢剂泵气缚停投，高浓缩塔水在冷凝器铜管析出碳酸钙薄垢，冷凝趋近温差从 `1.4 K` 升至 `5.2 K` 触及高压限载，迫使集群削减 `30%` 批处理负载等待送水罐车。

---

## 第 6 章 · Runbook：冷源巡检、热浪预警与失冷应急排障

以下清单分入夏常态核查、热浪/断水预警期与跳机/闭锁现场应急三阶段。命令采用 BACnet 工具 `bacrp <dev_id> <obj_type> <inst> 85`（`0=AI`、`3=BI`、`19=MV`，点位参照 Trane Symbio 800 `BAS-PTS028A` [[23]](https://easybacnet.com/bacnet-points-lists/trane/symbio-800-hdwa-uc800)）、Redfish `CoolingLoops` 资源 [[22]](https://redfish.dmtf.org/schemas/v1/DSP2046_2025.3.pdf) 与 PromQL。

### 6.1 入夏前与常态冷源基线核查

- [ ] **核查实际气象极值下的 `N+1` 降额存活负载率**：读取屋顶实测进风温度（`AI 51`）对应的厂商降额出力表，在 Prometheus 执行 `facility:cooling_load_kw:sum / ((count(bacnet_chiller_available == 1) - 1) * facility:chiller_derated_cap_kw:min)`；若按近 5 年屋顶最高实测进风折算后该比值 `> 0.95`，在入夏前清洗风冷翅片、校验高温套件风扇满频电流，或冻结该可用区新算力上架。
- [ ] **排查冷冻水环低 $`\Delta T`$ 综合征与解耦管倒流**：通过 Redfish 设施网关执行 `curl -sk https://bms-gw.dc.local/redfish/v1/ThermalEquipment/CoolingLoops/CHW-Loop-1/PrimaryCoolantConnectors/<ConnectorId> | jq '{sup: .SupplyTemperatureCelsius.Reading, ret: .ReturnTemperatureCelsius.Reading, flow: .FlowLitersPerMinute.Reading}'` [[22]](https://redfish.dmtf.org/schemas/v1/DSP2046_2025.3.pdf)；若供回水温差 `< 5.5 K`（设计 `8.0 K`）且解耦旁通管双向流量计出现回水向供水倒流，定位二通阀开度 `> 90%` 但出风偏冷的异常 CRAH 单元，校准压差设定值与坏损阀芯 [[3]](https://elibrary.tranetechnologies.com/public/commercial-hvac/Literature/Product%20Catalog/APP-PRC006B-EN_02202024.pdf)。
- [ ] **检测水冷冷凝器结垢趋近温差（Condenser Approach）**：对每台在运离心冷机执行 `bacrp 101 0 30 85`（`Condenser Saturated Rfgt Temp`）与 `bacrp 101 0 28 85`（`Condenser Leaving Water Temp`）求差 [[23]](https://easybacnet.com/bacnet-points-lists/trane/symbio-800-hdwa-uc800)；满载工况下若差值 `> 2.5 K`（清洁铜管基线约 `1.0–1.8 K`），安排在线胶球清洗或离线通炮除垢，并复核阻垢剂投加量 [[8]](https://www.epa.gov/system/files/documents/2023-05/ws-commercial-watersense-at-work_Section_6.3_Cooling_Towers.pdf)。
- [ ] **审计冷机本地接管标志与快速重启控制 UPS**：批量轮询 `bacrp 101 3 105 85`（`Local Setpoint Control`）与 `bacrp 101 3 145 85`（`UPS Fault`）[[23]](https://easybacnet.com/bacnet-points-lists/trane/symbio-800-hdwa-uc800)；任何返回 `1` 的机组说明正使用面板本地设定值而非 BAS 设定值、或控制电源小型 UPS 电池失效，立即切回远程 `Auto`（检查 `MV 1 == 2`）并更换控制 UPS 电池，防止晃电后控制器重启拖慢冷机恢复（同一离心机无控制 UPS 时 `93 s` 起机、`278 s` 达 `80%` 冷量，有 UPS 时为 `43 s` 与 `223 s`）[[16]](https://elibrary.tranetechnologies.com/public/trane-history-b/Literature/Sales/CTV-SLB033-EN_07172020.pdf)。
- [ ] **校核人工屋顶复位路线按机房热负载排序**：演练冷机自动重启失效 EOP，核对屋顶人工巡检表顺序是否已从“物理就近逐栋”改为“按各机房大厅热时间常数与最低运行台数 `N` 轮流点亮首台冷机” [[21]](https://status.azure.com/en-us/status/history/?trackingId=VVTQ-J98)，现场实测抵达最后一座机房首台冷机的步行加复位耗时 `< 20 min`。

### 6.2 热浪与市政断水预警期预处置

- [ ] **气象预报超 `0.4%` 设计干球前拉起备用冷机预冷管网**：当未来 24 小时预报干球超出站点 `0.4%` 设计点 `3 K` 以上时，提前通过群控将备机并网分担负荷，检查屋顶进风温度 `bacrp 101 0 51 85` 与气象百叶箱温差；若局部热回流温差 `> 4.0 K`，临时开启屋顶绝热雾化喷淋（注意用软化水防翅片结垢）[[12]](https://journal.uptimeinstitute.com/extreme-heat-stress-tests-european-data-centers-again/)。
- [ ] **适度上调冷冻水与冷通道送风设定值换取高压裕度**：在与 IT 硬件团队确认服务器进风仍有余量（ASHRAE 推荐上限 `27 ℃`、A1 允许上限 `32 ℃`，见 [FAC-05](./05-air-cooling-airflow.md)）的前提下，将冷通道设定值从 `20–21 ℃` 缓步上调 `2–3 K` 至 `23–24 ℃`，同步上调 `AV 2`（`BAS Chilled Water Setpoint`）[[12]](https://journal.uptimeinstitute.com/extreme-heat-stress-tests-european-data-centers-again/) [[23]](https://easybacnet.com/bacnet-points-lists/trane/symbio-800-hdwa-uc800)，降低冷机压比与压缩机电流百分比（`AI 5 % RLA`）。
- [ ] **监控冷却塔补水储罐真实续航小时数与 COC 对账**：在 Prometheus 查询 `facility_makeup_tank_volume_m3 / clamp_min(rate(facility_makeup_water_m3_total[15m]) * 3600, 0.1)`；市政停水期间若预计续航跌破 `10 h`（低于 Uptime `12 h` 基线 [[9]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)），立即核查 `facility_makeup_flow_m3h / facility_blowdown_flow_m3h` 实测 `COC` 是否异常跌破 `2.5`，现场排查排污电动阀卡涩内漏并呼叫应急补水槽车。

### 6.3 冷机跳机与高温进水闭锁现场应急

- [ ] **区分高压脱扣、电网晃电与高温进水闭锁三类故障码**：冷机群跳机后 2 分钟内并行读取关键诊断位：`bacrp <id> 3 6 85`（`AFD Mains Failure`，电网电压暂降）、`bacrp <id> 3 92 85`（`High Condenser Pressure`，散热超限或断冷却水）、`bacrp <id> 3 94 85`（`High Evaporator Water Temperature`，高温进水闭锁）及 `bacrp <id> 0 33 85`（蒸发器实时进水温度）[[23]](https://easybacnet.com/bacnet-points-lists/trane/symbio-800-hdwa-uc800)。
- [ ] **第一时间驱逐低优与抢占式算力削减机房热源**：一旦确认在线冷机总出力低于当前热负荷（供水干管温度以 `> 0.5 ℃/min` 持续爬升），不等机房进风越过 `32 ℃`，立即执行跨可用区无状态流量切走（核对路由配置仅摘除故障可用区，严防误摘全 Region [[18]](https://status.cloud.google.com/incidents/fmEL9i2fArADKawkZAa2)），并批量驱逐批处理与抢占式负载（如 `kubectl drain <node> --pod-selector='priorityClassName=preemptible' --ignore-daemonsets --delete-emptydir-data`）或下发集群级 GPU/CPU 功耗封顶（见 [CTL-17 功率封顶控制](https://zyaochen.github.io/sre-control/17-power-capping-control/)）。
- [ ] **遭遇蒸发器高温进水闭锁时先降热或限流破锁**：若 `BI 94 == 1` 或 `AI 33` 蒸发器进水温度已高于机型起机上限导致复位无效，切勿反复强行拍复位耗费时间；若管网配有低温蓄冷罐旁通则立即切入置换降温，若无蓄冷罐则果断按 [FAC-08](./08-thermal-ride-through.md) 规程分批有序下电计算节点（Azure `Australia East` 当时是远程关停两个数据大厅剩余的网络、计算与存储设备后，回水才降到可重启温度 [[21]](https://status.azure.com/en-us/status/history/?trackingId=VVTQ-J98)），待 `AI 33` 回落至允许起机温度以下后写 `BV 2 = 1`（`BAS Diagnostic Reset`）分批拉起冷机。
- [ ] **冷源恢复后按热稳态与存储健康度分批上电**：待机房冷通道温度回落并稳定在 `< 25 ℃`、冷站重新具备至少 `N` 台稳定冷量后，先通过带外管理核查存储与数据库宿主机状态（`ipmitool -I lanplus -H <bmc_ip> -U <user> -P <pass> sdr type Temperature`），按“网络 → 存储集群（等待副本仲裁与盘阵自检完备）→ 数据库与控制面 → 普通计算节点”顺序阶梯式加电，并对账虚拟化控制面宿主机状态表以清理僵尸实例记录 [[18]](https://status.cloud.google.com/incidents/fmEL9i2fArADKawkZAa2) [[21]](https://status.azure.com/en-us/status/history/?trackingId=VVTQ-J98)。

---

## 延伸阅读

- 📎 [FAC-01｜供电｜供电链路全景：从中压进线到芯片 VRM](./01-power-chain.md)：理解市电、开关柜与双变换 UPS 的拓扑边界，对照为什么冷机主动力通常不挂在线双变换 UPS。
- 📎 [FAC-05｜制冷｜风冷与气流组织：冷热通道封闭、ASHRAE 温度区间、旁通与回流、PUE 口径](./05-air-cooling-airflow.md)：机房内风环是冷冻水盘管的上游，机房混风旁通是诱发冷站低 $`\Delta T`$ 综合征的常见源头。
- 📎 [FAC-07｜制冷｜液冷：冷板与浸没、CDU 与二次侧回路、漏液检测与流量故障](./07-liquid-cooling.md)：当芯片采用 `30–45 ℃` 温水液冷时，冷源侧更容易跨过压缩机直接用冷却塔或干冷器全年自然冷却。
- 📎 [FAC-08｜制冷｜制冷中断后的热时间常数：升温速率、蓄冷、温度告警阈值与有序关机次序](./08-thermal-ride-through.md)：承接本篇冷机跳机后的 `223–900 s` 重启窗口，定量计算失去制冷后机房几分钟超温以及蓄冷罐要修多大。
- 📎 [CTL-03｜亚稳态故障：触发器、维持环与恢复死锁](https://zyaochen.github.io/sre-control/03-metastable-failures/)：从控制论视角剖析与“高温进水重启闭锁”同构的正反馈维持环与卸载破锁准则。
- 📎 [CTL-17｜功率封顶控制：机架、行级与园区级电热协同削峰](https://zyaochen.github.io/sre-control/17-power-capping-control/)：当热浪侵蚀冷站 `N+1` 裕度时，如何通过软件侧动态 DVFS 与作业限流压住机房发热功率。
- 📎 [RUN-03｜故障域与爆炸半径：可用区、Region 与控制面耦合](https://zyaochen.github.io/sre-runbook/03-failure-domains/)：结合伦敦 `europe-west2-a` 事故，审视单栋机房冷源失效为何会穿透成区域级对象存储与数据库故障。
- 📎 [RUN-22｜云也会挂：公有云底层物理设施故障模式与多云容灾](https://zyaochen.github.io/sre-runbook/22-cloud-also-fails/)：从租户架构师视角总结应对公有云热浪关电与长尾存储恢复的跨区容灾设计。

---

## 参考文献

[1] Barroso, L. A., Hölzle, U., & Ranganathan, P. *The Datacenter as a Computer: Designing Warehouse-Scale Machines*, 3rd ed., Chapter 4: Datacenter Basics: Building, Power, Cooling (2019) [https://doi.org/10.1007/978-3-031-01761-2_4](https://doi.org/10.1007/978-3-031-01761-2_4)

[2] Niemann, J., Bean, J., & Avelar, V. *Economizer Modes of Data Center Cooling Systems*, Schneider Electric White Paper 132, Revision 0 (2011) [https://www.facilitiesnet.com/microsite/energy-efficient-data-center-strategies/pdf/WhitePaper132.pdf](https://www.facilitiesnet.com/microsite/energy-efficient-data-center-strategies/pdf/WhitePaper132.pdf)

[3] Trane Technologies. *Comprehensive Chilled-Water System Design*, System Catalog `APP-PRC006B-EN` (2024) [https://elibrary.tranetechnologies.com/public/commercial-hvac/Literature/Product%20Catalog/APP-PRC006B-EN_02202024.pdf](https://elibrary.tranetechnologies.com/public/commercial-hvac/Literature/Product%20Catalog/APP-PRC006B-EN_02202024.pdf)

[4] National Institute of Standards and Technology (NIST). *NIST Special Publication 811, Appendix B.9: Factors for Units Listed by Kind of Quantity or Field of Science* (2008, updated 2023) [https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b9](https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b9)

[5] U.S. Department of Energy Better Buildings / Lawrence Berkeley National Laboratory. *Data Center Metering and Resource Guide* (2017) [https://datacenters.lbl.gov/sites/default/files/DataCenterMeteringandResourceGuide_02072017.pdf](https://datacenters.lbl.gov/sites/default/files/DataCenterMeteringandResourceGuide_02072017.pdf)

[6] ASHRAE. *2016 ASHRAE Handbook — HVAC Systems and Equipment, Chapter 40: Cooling Towers* (2016) [https://handbook.ashrae.org/Handbooks/S16/IP/s16_ch40/s16_ch40_ip.aspx](https://handbook.ashrae.org/Handbooks/S16/IP/s16_ch40/s16_ch40_ip.aspx)

[7] U.S. Department of Energy, Federal Energy Management Program (FEMP). *Best Management Practice #10: Cooling Tower Management* (2024) [https://www.energy.gov/cmei/femp/best-management-practice-10-cooling-tower-management](https://www.energy.gov/cmei/femp/best-management-practice-10-cooling-tower-management)

[8] U.S. Environmental Protection Agency (EPA) WaterSense. *WaterSense at Work: Best Management Practices for Commercial and Institutional Facilities, Section 6.3: Cooling Towers* (2023) [https://www.epa.gov/system/files/documents/2023-05/ws-commercial-watersense-at-work_Section_6.3_Cooling_Towers.pdf](https://www.epa.gov/system/files/documents/2023-05/ws-commercial-watersense-at-work_Section_6.3_Cooling_Towers.pdf)

[9] Uptime Institute. *Data Center Site Infrastructure Tier Standard: Topology* (`00001 D`) (2018) [https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)

[10] NOAA National Centers for Environmental Information (NCEI). *Engineering Weather Data (1988–2017): London Heathrow, United Kingdom (`ICAO_EGLL`)* (2020) [https://www.ncei.noaa.gov/pub/access/cebrequests/engineeringwx/ICAO_EGLL_EWD_SI.pdf](https://www.ncei.noaa.gov/pub/access/cebrequests/engineeringwx/ICAO_EGLL_EWD_SI.pdf)

[11] UK Met Office. *Unprecedented extreme heatwave, July 2022* (2022) [https://www.metoffice.gov.uk/binaries/content/assets/metofficegovuk/pdf/weather/learn-about/uk-past-events/interesting/2022/2022_03_july_heatwave_v1.pdf](https://www.metoffice.gov.uk/binaries/content/assets/metofficegovuk/pdf/weather/learn-about/uk-past-events/interesting/2022/2022_03_july_heatwave_v1.pdf)

[12] Bizo, D. *Extreme heat stress-tests European data centers — again*, Uptime Institute Blog (2022) [https://journal.uptimeinstitute.com/extreme-heat-stress-tests-european-data-centers-again/](https://journal.uptimeinstitute.com/extreme-heat-stress-tests-european-data-centers-again/)

[13] Trane Technologies. *Ascend Air-Cooled Chiller Model ACR, 150 to 550 Nominal Tons*, Product Catalog `AC-PRC001G-EN` (2022) [https://www.trane.com/content/dam/Trane/Commercial/global/products-systems/equipment/chillers/air-cooled/ascend/AC-PRC001G-EN_01302022.pdf](https://www.trane.com/content/dam/Trane/Commercial/global/products-systems/equipment/chillers/air-cooled/ascend/AC-PRC001G-EN_01302022.pdf)

[14] Johnson Controls (YORK). *Model YCAL Air-Cooled Scroll Chillers with Brazed Plate Heat Exchangers, 15–65 Ton (53–218 kW), 60 Hz*, Form `150.67-EG1 (915)` (2015) [https://ecochillers.net/wp-content/uploads/2023/07/ycal_chiller_specs.pdf](https://ecochillers.net/wp-content/uploads/2023/07/ycal_chiller_specs.pdf)

[15] Keebler, P. *Voltage Sags Encyclopedia, Chapter 4: Understanding Voltage Sags*, EPRI Solutions Power Quality Encyclopedia (2005) [https://restservice.epri.com/publicdownload/000000000001017104/0/Product](https://restservice.epri.com/publicdownload/000000000001017104/0/Product)

[16] Trane Technologies. *Rapid Restart on CenTraVac Chillers*, Sales Bulletin `CTV-SLB033-EN` (2020) [https://elibrary.tranetechnologies.com/public/trane-history-b/Literature/Sales/CTV-SLB033-EN_07172020.pdf](https://elibrary.tranetechnologies.com/public/trane-history-b/Literature/Sales/CTV-SLB033-EN_07172020.pdf)

[17] Trane Technologies. *Rapid Restart for Data Center Air-Cooled Chillers*, Sales Bulletin `AC-SLB003-EN` (2025) [https://elibrary.tranetechnologies.com/public/commercial-hvac/Literature/Sales/AC-SLB003-EN_08252025.pdf](https://elibrary.tranetechnologies.com/public/commercial-hvac/Literature/Sales/AC-SLB003-EN_08252025.pdf)

[18] Google Cloud. *Google Cloud Service Health Incident `fmEL9i2fArADKawkZAa2`: Multiple Cloud products experiencing elevated error rates, latencies or service unavailability in europe-west2* (2022) [https://status.cloud.google.com/incidents/fmEL9i2fArADKawkZAa2](https://status.cloud.google.com/incidents/fmEL9i2fArADKawkZAa2)

[19] Quach, K. *Google, Oracle cloud servers wilt in UK heatwave, take down websites*, The Register (2022) [https://www.theregister.com/off-prem/2022/07/19/google-oracle-cloud-servers-suffer-outage-in-uk-heatwave/847223](https://www.theregister.com/off-prem/2022/07/19/google-oracle-cloud-servers-suffer-outage-in-uk-heatwave/847223)

[20] Oracle Cloud Infrastructure. *Multiple Services | UK South (London) | CN-764094*, OCI Status incident record (2022) [https://ocistatus.oraclecloud.com/api/v2/incidents/ocid1.oraclecloudincident.oc1.phx.amaaaaaavwew44aa7zoskanlspjh4ll6wxhwxrbkbed4d4cnupxexzqzvlyq.json](https://ocistatus.oraclecloud.com/api/v2/incidents/ocid1.oraclecloudincident.oc1.phx.amaaaaaavwew44aa7zoskanlspjh4ll6wxhwxrbkbed4d4cnupxexzqzvlyq.json)

[21] Microsoft Azure. *Post Incident Review (PIR) - Services impacted after power/cooling issue - Australia East* (`Tracking ID: VVTQ-J98`) (2023) [https://status.azure.com/en-us/status/history/?trackingId=VVTQ-J98](https://status.azure.com/en-us/status/history/?trackingId=VVTQ-J98)

[22] Distributed Management Task Force (DMTF). *Redfish Resource and Schema Guide (`DSP2046` v2025.3): CoolingLoop and CoolingUnit* (2025) [https://redfish.dmtf.org/schemas/v1/DSP2046_2025.3.pdf](https://redfish.dmtf.org/schemas/v1/DSP2046_2025.3.pdf)

[23] EasyBACnet / Trane Technologies. *Trane Symbio 800 HDWA (UC800) BACnet Points List (`BAS-PTS028A-EN`)* (2024) [https://easybacnet.com/bacnet-points-lists/trane/symbio-800-hdwa-uc800](https://easybacnet.com/bacnet-points-lists/trane/symbio-800-hdwa-uc800)

---

上一篇：[FAC-05｜制冷｜风冷与气流组织：冷热通道封闭、ASHRAE 温度区间、旁通与回流、PUE 口径](./05-air-cooling-airflow.md) · [目录](./README.md) · 下一篇：[FAC-07｜制冷｜液冷：冷板与浸没、CDU 与二次侧回路、漏液检测与流量故障](./07-liquid-cooling.md)

