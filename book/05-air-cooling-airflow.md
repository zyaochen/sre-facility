# FAC-05｜制冷｜风冷与气流组织：冷热通道封闭、ASHRAE 温度区间、旁通与回流、PUE 口径

> **一句话**：风冷机房的制冷瓶颈往往不在总冷量不够，而在冷风没进服务器就走旁通回了空调、热排风又从空 U 位和通道尾端回流到机柜顶部；这两条短路叠加服务器风扇的三次方功耗曲线，既让局部进风越过 ASHRAE 允许上限触发降频或关机，又让盲目调高送风温度反过来推高整座机房的总电耗。
>
> 🎯 **这篇文档解决什么问题**：线上与设施交界处有四类反直觉现象：机房总冷量充裕、空调回风只有 24 ℃，机柜顶部服务器却报进风 33 ℃ 过热降频；做了冷通道封闭，却因迁就通道外 24 ℃ 巡检室温压低送风，全年 PUE 从 1.84 恶化到 1.98；把冷通道从 25 ℃ 提到 32 ℃，PUE 数字往下降，电费账单上的总输入功率却多出上百千瓦；两座硬件相近的机房分别报 PUE 1.10 与 1.40，拆开电表才发现前者只圈了机房白空间。
>
> 使用方式：第 1 章拆解 CRAC/CRAH 风路、冷热通道封闭与气流指标；第 2 章核对 ASHRAE TC 9.9 第 5 版（2021）温湿度包络、海拔降额与 BMC 遥测；第 3 章给出显热风量、旁通放大、回流温升与风扇三次方定律算术；第 4 章拆解 PUE 的 Category 0–3 口径、pPUE 边界与轻载失真；第 5 章复盘 Prineville、AWS 东京、Azure East US 2 三起公开事故与高密混插示意场景。值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **冷量够不够看冷机，热点出不出看气流短路**：未封闭架空地板常漏掉 25%–50% 冷风（旁通），封闭系统可压到 3%–10% [[6]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7EDLE8_EN)。空 U 位不装盲板会让热排风翻回进风侧（回流）：APC 实测装上盲板后，最热服务器进风从 35 ℃ 降到 23 ℃（降幅 12 ℃），混布机房降幅也在 2.8–8.3 ℃ [[5]](https://download.se.com/files?p_Doc_Ref=SPD_SADE-5TPLKQ_EN)。
- **冷通道封闭与热通道封闭的差距出在未封闭工作区**：不限室温时两者能效相同；一旦把人员常驻的未封闭区限在 24 ℃，Schneider WP 135 的 700 kW 算例显示冷通道封闭被迫把送风压到 10 ℃、自然冷却归 0 小时、PUE 升至 1.98，而热通道封闭维持 24 ℃ 送风、拿到 5,319 小时自然冷却、PUE 降至 1.69，省下 43% 年度制冷电费 [[6]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7EDLE8_EN)。
- **ASHRAE 推荐区间管长期可靠，允许区间只管短期能跑**：2021 第 5 版将 A1–A4 推荐进风统一设为 18–27 ℃（露点 -9–15 ℃，相对湿度上限 70% 或 50%），允许区间依次为 15–32 ℃、10–35 ℃、5–40 ℃、5–45 ℃；高密风冷 H1 推荐收窄到 18–22 ℃、允许 15–25 ℃。允许区间仅验证功能，设备在其间可能主动降频 [[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)。
- **进风超过约 25 ℃ 后，服务器风扇按三次方增功，可能吃掉冷机节电**：风扇提速 30% 时功耗升至 2.197 倍 [[9]](https://datacenters.lbl.gov/sites/default/files/2025-07/best-practice-guide-data-center-design.pdf)（LBNL 同时指出多数情况下制冷节电仍远大于风扇增功），Schneider 与 Dell 实测的 IT 加制冷总电耗甜点落在 24–27 ℃ [[10]](https://on365.co.uk/wp-content/uploads/2026/03/WP138-Energy-Impact-of-Increased-Server-Inlet-Temperature.pdf) [[11]](https://i.dell.com/sites/content/business/solutions/whitepapers/en/Documents/data-center-operating-temperature-white-paper.pdf)。因服务器风扇计入 PUE 分母，本篇 1,000 台服务器算例从 25 ℃ 升到 32 ℃ 时总输入功率从 679.8 kW 涨到 812.5 kW（多耗 132.7 kW），PUE 却从 1.348 降到 1.305。
- **PUE 不报测量类别与边界就无法横向比较**：联合工作组区分峰值功率 Category 0 与 12 个月电量 Category 1–3 [[13]](https://www.energystar.gov/sites/default/files/Data_Center_Metrics_Task_Force_Recommendations_V2.pdf)，ISO/IEC 30134-2:2026 进一步规范混用建筑与未计量能源 [[14]](https://www.iso.org/standard/30134-2)。同一座年均总输入 1,400.0 kW、IT 净载 1,000.0 kW 的机房按不同点位可测出 1.10–1.46。Uptime 2026 全球均值 1.52 [[15]](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/UptimeInstitute.GlobalDataCenterSurvey.2026.pdf)，Google 2025 大型机群滚动 12 个月 PUE 为 1.09 [[16]](https://datacenters.google/efficiency/)。

本篇是热余量维度的第一篇，聚焦芯片热量离开机箱后的室内空气回路、进风包络与 PUE 口径。室外冷机、冷却塔与热浪留给 [FAC-06](./06-chillers-heatwave.md)，液冷留给 [FAC-07](./07-liquid-cooling.md)，断冷后的升温时间常数与蓄冷留给 [FAC-08](./08-thermal-ride-through.md)，碳强度与需求响应留给 [FAC-20](./20-efficiency-sustainability.md)。其余三根主线在此交汇：配电振荡打停空调风机连向供电链（[FAC-01](./01-power-chain.md)、[FAC-02](./02-ups-generator.md)），共用风道与空调 PLC 构成物理故障域（[FAC-11](./11-physical-fault-domains.md)），高温与结露折损电源寿命连向硬件可靠性（[FAC-13](./13-hardware-failure-rates.md)、[FAC-16](./16-firmware-bmc-fleet.md)）。

![旁通空耗冷风，回流把热排风喂回进风口](assets/05-air-cooling-airflow/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · 风路与通道封闭 | 冷机未满载，机柜顶部为何出现局部热点 | CRAC/CRAH、旁通与回流、CACS/HACS、RCI/SHI/RTI | 盲板巡检、压差计 |
| 第 2 章 · ASHRAE 温湿度区间 | 进风 28 ℃ 或 33 ℃ 算告警还是正常 | 推荐与允许区间、A1–A4 与 H1、露点与海拔降额 | Redfish `ThermalMetrics` |
| 第 3 章 · 风量与风扇算术 | 10 kW 机柜要多少风，提温为何反而费电 | $`Q = P/(\rho c_p \Delta T)`$、旁通放大、SHI 回流、三次方定律 | `calc/05.py`、`Fan.SpeedPercent` |
| 第 4 章 · PUE 口径与失真 | 两座机房的 PUE 为何不能直接比大小 | Category 0–3 点位、pPUE 边界、固定损耗轻载效应 | 电表拓扑核对 |
| 第 5 章 · 典型故障与公开事故 | 风阀、PLC 和供电振荡怎样让风冷失效 | 新风阀全关结露、AHU PLC 失联、UPS 振荡停风机 | 官方复盘原文 |
| 第 6 章 · Runbook | 过热告警、提温变更与审 PUE 时查什么 | 12 条量化检查项与处置阈值 | BMC 批量采集 |

## 第 1 章 · 机房风路解剖：CRAC 与 CRAH、冷热通道封闭、旁通与回流

服务器消耗的电功率几乎全部转化为显热排进空气。风冷系统的任务是以尽可能小的风机功耗和掺混损失，把冷送风喂进每台服务器前门，再把升温排风完整收走。

### 1.1 末端空调设备：CRAC 与 CRAH，房间级与列间级

机房末端空气处理设备按冷媒形态分为两类 [[3]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-5UDTU5_EN&p_enDocType=White+Paper)：

- **CRAC（机房精密空调）**：采用直接膨胀（DX）制冷循环，蒸发器盘管在室内柜内，室内外走制冷剂铜管。造价低、维护简单，但冷媒管路受距离和高差限制，多见于约 7–200 kW 的中小型机房。
- **CRAH（机房空气处理机组）**：由室外集中冷机生产约 8–15 ℃ 冷冻水泵送到室内盘管，柜内主要是风机、水盘管与调节阀。单机排热大、水路可长距离服务整栋楼，常见于 200 kW 以上大型数据中心；小于 100 kW 时初投资偏高。超大规模机房还常配屋顶新风空气处理机组（AHU），引入过滤新风或配合蒸发喷淋散热（如第 5.1 节 Prineville 机房）。

按送风几何位置又分房间级与列间级。房间级下送风把 CRAH 摆在四周，冷风压入架空地板下静压箱，从机柜前方穿孔砖吹出。Schneider WP 156 指出，未做封闭的周边下送风在单柜超过约 7 kW 后，就越来越难稳定冷却房间内的全部机柜；列间级空调嵌进机柜列就近送回风，但单柜到 30 kW 及以上时会出现明显的列间空调成本代价 [[4]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8B3VJQ_EN)。

### 1.2 两类气流短路：旁通与回流

把机柜面对面、背靠背排成冷热通道后，只要未封闭或留有缝隙，空气就会沿压差形成两条方向相反的短路 [[6]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7EDLE8_EN)：

第一条是旁通（bypass air，冷风泄漏）：冷风没进服务器，就从放错位置的穿孔砖、机柜底线缆孔或楼层 PDU 下方缝隙漏出，直接流回空调。未封闭架空地板的泄漏率常达 25%–50%，良好封闭系统可压到 3%–10% [[6]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7EDLE8_EN)。旁通既空耗风机与水泵电功，又掺冷回风拉低盘管传热温差、削减 CRAH 出力；若空调按回风温度控制 [[11]](https://i.dell.com/sites/content/business/solutions/whitepapers/en/Documents/data-center-operating-temperature-white-paper.pdf)，偏低的回风读数还会骗空调关小水阀或降速，加剧远端机柜缺风。

第二条是回流（recirculation air，热风泄漏）：局部供风量小于服务器风扇总抽风量时，服务器会直接把后方热排风从空置 U 位、机柜侧隙、柜顶上方或通道尾端抽回前门。空 U 位的柜内回流连通道封闭也挡不住：APC WP 44 在模拟长排高密机柜的单柜实验中（30 台 1U 服务器模拟器共 4.5 kW，柜中留出 11U 空位）不装盲板时，空位上方最热服务器进风达 35 ℃（柜底 21 ℃）；装上盲板后同一台机器进风降到 23 ℃，消除 12 ℃ 温升；混布机房实测装盲板也能降温 2.8–8.3 ℃ [[5]](https://download.se.com/files?p_Doc_Ref=SPD_SADE-5TPLKQ_EN)。传统未封闭机房常被迫把送风压到约 13 ℃，靠全厅过冷去填补局部回流热点 [[10]](https://on365.co.uk/wp-content/uploads/2026/03/WP138-Energy-Impact-of-Increased-Server-Inlet-Temperature.pdf)。

### 1.3 冷通道封闭（CACS）与热通道封闭（HACS）

冷通道封闭（CACS）用顶板和端门封住冷通道，外部大厅整体充当热风回流箱，存量架空地板机房无需改风管即可低成本加装；热通道封闭（HACS）反过来封住热通道，经排风烟囱或吊顶风管把热风直接引回空调，外部大厅保持低温冷风环境 [[7]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8K6P9G_EN)。

两者的分水岭在于「未封闭大厅限制在多少度」。Schneider WP 135 对芝加哥一座 700 kW 负载（100 柜 × 7 kW、温升 13.9 ℃）的模型机房对比了三种约束，基线为含 40% 地板旁通与 20% 回流的未封闭机房（送风 13 ℃、房间 24 ℃、全年自然冷却 2,814 小时、PUE 1.84）[[6]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7EDLE8_EN)：

- **场景 1（不限大厅温度，IT 进风设为 27 ℃）**：CACS 与 HACS 均获 6,218 小时自然冷却，PUE 同为 1.65；但 CACS 大厅升至 41 ℃（WBGT 28 ℃，逼近 OSHA 连续作业上限 30 ℃），大厅内独立存储与人员难以承受。
- **场景 2（未封闭区限温 27 ℃）**：HACS 维持 27 ℃ 送风、PUE 1.65；CACS 为把排入大厅的热风压回 27 ℃，被迫把送风降到 13 ℃，自然冷却缩至 2,075 小时，PUE 升至 1.86。
- **场景 3（未封闭区维持 24 ℃ 标准舒适室温）**：CACS 被迫把送风压到 10 ℃、冷冻水压到 2.4 ℃，自然冷却跌至 0 小时，PUE 恶化到 1.98（比未封闭基线多耗 8% 电）；HACS 维持 24 ℃ 送风与大厅温度（热通道内 38 ℃ 偶入检修符合 OSHA 轮休限值），获 5,319 小时自然冷却，PUE 降至 1.69，比 CACS 省下 43% 年度制冷电费、降低 15% 年化 PUE。

![工作区限温 24 ℃ 时，热通道封闭省制冷电费 43%](assets/05-air-cooling-airflow/fig-02.svg)

此外 CACS 冷风还要多承受外圈地板与楼层 PDU 开孔泄漏，冷风漏率比 HACS 高约 50% [[6]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7EDLE8_EN)。因此新建机房优先选 HACS；既有架空地板机房选 CACS 时不能再按 24 ℃ 大厅室温倒逼低温送风，并需校核封闭顶板与喷淋灭火联动（见 [FAC-09](./09-fire-suppression.md)）。

### 1.4 量化气流质量的三个无量纲指标：RCI、SHI 与 RTI

Magnus Herrlin 在 PG&E 2010 年的研究报告中整理了气流管理的常用指标，下面三个中 RCI 与 RTI 是美国能源部 Air Management Tool 采用的两个高层指标，SHI 出自 Sharma 等 2002 年 [[8]](https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf)：

1. **机柜冷却指数（$`\text{RCI}_{\text{HI}}`$ 与 $`\text{RCI}_{\text{LO}}`$）**：汇总全部 $`n`$ 个进风测点 $`T_x`$ 对推荐与允许区间的偏离，高温端为

$$\text{RCI}_{\text{HI}} = \left[1 - \frac{\sum_{T_x > T_{\text{max-rec}}} (T_x - T_{\text{max-rec}})}{n \cdot (T_{\text{max-all}} - T_{\text{max-rec}})}\right] \times 100\%$$

100% 代表无测点越过推荐上限 $`T_{\text{max-rec}}`$；≥95% 为良好，<90% 为不良；任一测点越过允许上限 $`T_{\text{max-all}}`$ 时加标 `*`（如 `83.0%*`）。

2. **供给热指数（SHI，2002）**：衡量机柜进风被热回流污染的比例，定义为

$$\text{SHI} = \frac{T_{\text{in}} - T_{\text{sup}}}{T_{\text{out}} - T_{\text{sup}}}$$

0 代表零回流，常规机房一般低于 0.40。

3. **回风温度指数（RTI）**：比较空调侧温差与 IT 侧温升（等效于 IT 总风量除以空调总送风量）：

$$\text{RTI} = \frac{\Delta T_{\text{AHU}}}{\Delta T_{\text{IT}}} \times 100\% = \frac{Q_{\text{IT}}}{Q_{\text{supply}}} \times 100\%$$

$`\text{RTI} < 100\%`$ 表示净旁通，$`\text{RTI} > 100\%`$ 表示送风不足净回流。PG&E 激励项目中 7 座机房改造前实测平均过量送风比 $`100/\text{RTI}`$ 达 2.72，PG&E 算法估计采用最佳气流管理加变频后可压到 1.20（估计值，非改造后实测）；另一份 PG&E 2007 报告实测冷通道封闭加变频使空调风机节电 75%、CRAH 冷量提升 30%–49% [[8]](https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf)。

## 第 2 章 · ASHRAE 温度与湿度区间：推荐包络、A1–A4 与 H1 允许包络

### 2.1 进风口口径与推荐、允许两层包络

Quirk、Davidson 与 Schmidt 在《ASHRAE Journal》2022 年 5 月的专栏中提醒：热指南列出的温湿度范围全部指 IT 设备进风口条件（ITE inlet conditions），不能与房间空间温度、空调出风或回风温度混用 [[2]](https://www.dlbassociates.com/publications/2022-05-thermal-guidelines-air-cooled-evolution-66522e915707.pdf)。测点离开实际进风开孔几英寸，读数就可能因冷热掺混出现偏差 [[8]](https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf)。

ASHRAE TC 9.9 第 5 版（2021）将风冷环境拆成两层包络 [[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)：

- **推荐区间（Recommended）**：日常设计与全年主力运行目标，兼顾长期可靠性与能效。
- **允许区间（Allowable）**：厂商测试验证设备「仍能维持功能」的边界，不构成长期可靠性承诺；在允许区间内运行时，设备可能主动触发功耗封顶与降频以防芯片结温越限。

表 2.1 与表 2.2 汇总了海平面下 A1–A4 与新增高密风冷等级 H1 的包络参数 [[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)：

![推荐进风统一为 18–27 ℃，高密 H1 收窄到 22 ℃](assets/05-air-cooling-airflow/fig-03.svg)

三个常被误读的边界都在原表附注里 [[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)：

1. **A1–A4 的差别只在允许区间**：四类设备推荐进风干球温度统一为 18–27 ℃，允许干球温度依次放宽为 15–32 ℃（A1）、10–35 ℃（A2）、5–40 ℃（A3）、5–45 ℃（A4）。
2. **高密风冷 H1 把上限往回收了 5–7 ℃**：面向高功耗 CPU/GPU 的风冷机型归入 H1，推荐进风收窄至 18–22 ℃，允许进风收窄至 15–25 ℃ [[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)。把 H1 节点混插进 26 ℃ 供风的 A2 冷通道，虽未超 A2 推荐上限，却已越过 H1 允许上限。
3. **温度变化幅度（5/20 规则）**：除磁带设备限 5 ℃/h 外，IT 设备要求任意 1 小时最高与最低进风温差不超过 20 ℃，且任意 15 分钟窗口内温差幅度不超过 5 ℃（3 分钟跳变 6 ℃ 即违规）。

### 2.2 湿度、露点、静电与腐蚀边界

下限防静电（ESD）：A1–A4 与 H1 允许区间最低湿度取「-12 ℃ 露点」与「8% 相对湿度」中含湿量较高者，推荐露点下限为 -9 ℃；为支撑这一低湿下限，ASHRAE 列出最低要求：可移动家具与设备采用导电或静电耗散材料并接地，维护硬件时佩戴接地腕带；地面与鞋不防静电的机房可能需要提高湿度 [[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)。

上限防结露与腐蚀：推荐区间上限同时受「15 ℃ 露点」与「相对湿度上限（铜银片腐蚀达标时 70%，气态污染偏高时收紧至 50%）」约束 [[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf) [[9]](https://datacenters.lbl.gov/sites/default/files/2025-07/best-practice-guide-data-center-design.pdf)；允许区间最高露点在 A1/H1 为 17 ℃、A2 为 21 ℃、A3/A4 为 24 ℃，相对湿度上限依次为 80%、80%、85%、90%（均要求不结露）。高湿热风一旦遇到长期被冷风吹透的楼板或冷态电容，表面低于露点就会析出水珠。

### 2.3 海拔降额：稀薄空气削弱质量流量

带走热量靠的是空气质量流量，而定速风扇推动的是体积流量。海拔超过 900 m（上限 3,050 m）后，ASHRAE 对最大允许干球温度做线性降额：A1/A2 每升高 300 m 下调 1 ℃，A3 每 175 m 下调 1 ℃，A4 每 125 m 下调 1 ℃，H1 每 500 m 下调 1 ℃ [[1]](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)。按 `calc/05.py` 复算，10 kW 机柜（温升 12 ℃）在海平面需 2,488 m³/h（1,464 CFM）；到海拔 1,500 m 空气密度降至 1.036 kg/m³，需风量 2,880 m³/h，A1、A3、H1 允许上限分别降为 30.0 ℃、36.6 ℃、23.8 ℃；到 2,400 m 需 3,152 m³/h，A1 允许上限正好降到 27.0 ℃，H1 降到 22.0 ℃。

### 2.4 从服务器侧直接读进风与转速：Redfish 与 IPMI

每台服务器前面板后方都带有进风传感器，按机柜与 1U–42U 高度汇总即可得到 U 位级热力图。DMTF Redfish 在 `ThermalSubsystem` 下定义了 `ThermalMetrics`（v1.3.2）[[17]](https://redfish.dmtf.org/schemas/v1/ThermalMetrics.v1_3_2.yaml) 与 `Fan`（v1.6.0）[[18]](https://redfish.dmtf.org/schemas/v1/Fan.v1_6_0.yaml)，分别暴露 `Intake`、`Exhaust` 温度以及风扇转速百分比 `SpeedPercent.Reading`：

```bash
# query Redfish ThermalMetrics (intake/exhaust C) and Fan SpeedPercent
curl -sk -u "$BMC_USER:$BMC_PASS" \
  "https://$BMC/redfish/v1/Chassis/$CHASSIS/ThermalSubsystem/ThermalMetrics" \
  | jq -c '{
      intake_c: .TemperatureSummaryCelsius.Intake.ReadingCelsius,
      exhaust_c: .TemperatureSummaryCelsius.Exhaust.ReadingCelsius,
      thermal_w: .PowerWatts.Reading
    }'

curl -sk -u "$BMC_USER:$BMC_PASS" \
  "https://$BMC/redfish/v1/Chassis/$CHASSIS/ThermalSubsystem/Fans" \
  | jq -r '.Members[]."@odata.id"' \
  | while read -r fan; do
      curl -sk -u "$BMC_USER:$BMC_PASS" "https://$BMC$fan" \
        | jq -c '{id: .Id, health: .Status.Health, pwm_pct: .SpeedPercent.Reading}'
    done
```

存量机型可回退到旧版 `/redfish/v1/Chassis/{ChassisId}/Thermal` 或 IPMI：

```bash
ipmitool -I lanplus -H "$BMC" -U "$BMC_USER" -P "$BMC_PASS" sdr type Temperature
ipmitool -I lanplus -H "$BMC" -U "$BMC_USER" -P "$BMC_PASS" sdr type Fan
```

同一机柜从 1U 到 42U 进风若逐级抬升超过 5 ℃，说明冷风未送达顶部、存在跨顶或空 U 位回流；用 `(intake_c - T_sup) / (exhaust_c - T_sup)` 即可算出该 U 位的实测 `SHI`。机群 BMC 管理见 [FAC-16](./16-firmware-bmc-fleet.md)，硬件遥测采集见 [OBS-18](https://zyaochen.github.io/sre-observability/18-gpu-rdma-hardware-telemetry/)。

## 第 3 章 · 风冷算术：显热风量方程、旁通放大、回流温升与风扇三次方惩罚

本章算例均由 `calc/05.py` 生成，运行 `python3 calc/05.py` 可复现；未引自实测文献的参数标明「示意」。

### 3.1 显热风量方程：10 kW 机柜要抽走多少立方米空气

无相变时服务器功率 $`P`$ 全由空气显热温升 $`\Delta T`$ 带走，体积风量 $`Q`$ 为：

$$Q = \frac{P}{\rho \cdot c_p \cdot \Delta T}$$

海平面干空气取 $`\rho = 1.20\ \text{kg/m}^3`$、$`c_p = 1.005\ \text{kJ/(kg}\cdot\text{K)}`$，则 $`\rho c_p = 1.206\ \text{kJ/(m}^3\cdot\text{K)}`$。$`P`$ 取 kW、$`\Delta T`$ 取 ℃ 时，$`Q`$ 为 $`\text{m}^3/\text{s}`$（乘 3,600 得 $`\text{m}^3/\text{h}`$，乘 2,118.88 得 CFM）。例如 $`\Delta T = 14\ \text{℃}`$ 时约需 125.5 CFM/kW，与 Schneider WP 156 采用的 125 CFM/kW 一致 [[4]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8B3VJQ_EN)（注：WP 156 脚注 3 误把摄氏换算印成 `0.176 * ΔT(C) * CFM`，量纲复算应为 `0.569 * ΔT(C) * CFM`）。

```text
== 1. Sensible heat airflow equation Q = P / (rho * cp * delta_T)
  sea-level constants: rho = 1.20 kg/m^3, cp = 1.005 kJ/(kg*K), rho*cp = 1.206 kJ/(m^3*K)
  P =  5 kW, dT = 12 C -> 0.345 m^3/s = 1244 m^3/h = 732 CFM (146.4 CFM/kW)
  P = 10 kW, dT = 10 C -> 0.829 m^3/s = 2985 m^3/h = 1757 CFM (175.7 CFM/kW)
  P = 10 kW, dT = 12 C -> 0.691 m^3/s = 2488 m^3/h = 1464 CFM (146.4 CFM/kW)
  P = 10 kW, dT = 15 C -> 0.553 m^3/s = 1990 m^3/h = 1171 CFM (117.1 CFM/kW)
  P = 20 kW, dT = 12 C -> 1.382 m^3/s = 4975 m^3/h = 2928 CFM (146.4 CFM/kW)
  P = 40 kW, dT = 15 C -> 2.211 m^3/s = 7960 m^3/h = 4685 CFM (117.1 CFM/kW)
```

10 kW 机柜在 $`\Delta T = 12\ \text{℃}`$ 下每小时需 2,488 m³（1,464 CFM）冷风；若服务器风扇策略把温升压到 10 ℃，风量即增至 2,985 m³/h。单柜升至 40 kW 时，即便按 15 ℃ 温差也需 7,960 m³/h（4,685 CFM），远超机柜前方一两块 600×600 mm 穿孔砖（单砖约 1,000–1,500 m³/h）的几何供风能力，因此 30 kW 以上高密机柜普遍转向液冷（[FAC-07](./07-liquid-cooling.md)、[FAC-17](./17-gpu-rack-power-density.md)）。

### 3.2 旁通气流放大算术：漏掉一半风，风机多花 8 倍功

设旁通占比为 $`\beta = Q_{\text{bypass}} / Q_{\text{supply}}`$。为保证穿过服务器的净风量不低于 $`Q_{\text{IT}}`$，空调总送风量、回风温度（零回流下）与固定阻力风道的送风机轴功率分别为 [[8]](https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf)：

$$Q_{\text{supply}} = \frac{Q_{\text{IT}}}{1 - \beta}, \qquad T_{\text{ret}} = T_{\text{sup}} + (1 - \beta)\,\Delta T_{\text{IT}}, \qquad \frac{P_{\text{CRAH\_fan}}}{P_{\text{CRAH\_fan},0}} = \frac{1}{(1 - \beta)^3}$$

以 10 kW 机柜（$`\Delta T_{\text{IT}} = 12\ \text{℃}`$、$`Q_{\text{IT}} = 2{,}488\ \text{m}^3/\text{h}`$、$`T_{\text{sup}} = 20\ \text{℃}`$，示意）复算：

```text
== 3. Bypass fraction beta amplification (illustrative: 10 kW rack @ dT=12 C, T_sup=20 C)
  beta =  0.0%: Q_sup =   2488 m^3/h (1.00x), RTI = 100.0%, T_ret = 32.0 C, CRAH fan power ~  1.00x
  beta =  5.0%: Q_sup =   2618 m^3/h (1.05x), RTI = 95.0%, T_ret = 31.4 C, CRAH fan power ~  1.17x
  beta = 25.0%: Q_sup =   3317 m^3/h (1.33x), RTI = 75.0%, T_ret = 29.0 C, CRAH fan power ~  2.37x
  beta = 40.0%: Q_sup =   4146 m^3/h (1.67x), RTI = 60.0%, T_ret = 27.2 C, CRAH fan power ~  4.63x
  beta = 50.0%: Q_sup =   4975 m^3/h (2.00x), RTI = 50.0%, T_ret = 26.0 C, CRAH fan power ~  8.00x
  beta = 63.2%: Q_sup =   6760 m^3/h (2.72x), RTI = 36.8%, T_ret = 24.4 C, CRAH fan power ~ 20.07x
```

![旁通占一半时送风翻倍，空调风机功耗升至 8 倍](assets/05-air-cooling-airflow/fig-04.svg)

严密封闭（$`\beta = 5\%`$）只需 1.05× 风量（2,618 m³/h）、风机功 1.17×；未封闭 40% 旁通（WP 135 基线）需 1.67× 风量（4,146 m³/h）、风机功 4.63×；漏掉一半风（50%）需 2.00× 风量（4,975 m³/h）、风机功达 8.00×；PG&E 改造前均值 2.72×（$`\beta \approx 63.2\%`$，约 6,766 m³/h）理论风机倍率约 20.1×，压回 1.20× 后风量削减 55.9%，按三次方定律风机功可降约 91%（1.20 是 PG&E 算法估计的可达值；PG&E 2007 报告实测的 75% 风机节电对应约 37% 的风量削减，两者不是同一组数据） [[8]](https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf)。

### 3.3 回流温升算术：为什么提温 4 ℃ 就让机柜顶部越过 32 ℃

设进风中有占比 $`\text{SHI}`$ 的空气来自本区域排风 $`T_{\text{out}} = T_{\text{in}} + \Delta T_{\text{srv}}`$，由稳态混合方程 $`T_{\text{in}} = (1-\text{SHI})\,T_{\text{sup}} + \text{SHI}\cdot T_{\text{out}}`$ 解得：

$$T_{\text{in}} = T_{\text{sup}} + \frac{\text{SHI}}{1 - \text{SHI}}\,\Delta T_{\text{srv}}$$

分母 $`1 - \text{SHI}`$ 体现了局部回流的自举放大。取 $`\Delta T_{\text{srv}} = 14\ \text{℃}`$（示意），对比送风 20 ℃ 与提温至 24 ℃：

```text
== 4. Hot-air recirculation temperature rise vs SHI (dT_srv = 14 C, illustrative)
  Supply T_sup = 20 C:
    SHI = 0.00 -> T_in = 20.0 C  |  SHI = 0.15 -> T_in = 22.5 C  |  SHI = 0.20 -> T_in = 23.5 C
    SHI = 0.30 -> T_in = 26.0 C  |  SHI = 0.35 -> T_in = 27.5 C  |  SHI = 0.40 -> T_in = 29.3 C
    SHI = 0.47 -> T_in = 32.4 C  |  SHI = 0.52 -> T_in = 35.2 C
  Supply T_sup = 24 C:
    SHI = 0.00 -> T_in = 24.0 C  |  SHI = 0.15 -> T_in = 26.5 C  |  SHI = 0.20 -> T_in = 27.5 C
    SHI = 0.30 -> T_in = 30.0 C  |  SHI = 0.35 -> T_in = 31.5 C  |  SHI = 0.40 -> T_in = 33.3 C
    SHI = 0.47 -> T_in = 36.4 C  |  SHI = 0.52 -> T_in = 39.2 C
```

![送风提至 24 ℃ 让回流区提前越过 32 ℃ 上限](assets/05-air-cooling-airflow/fig-05.svg)

$`T_{\text{sup}} = 20\ \text{℃}`$ 时，顶部即便因漏装盲板出现 $`\text{SHI} = 0.30`$ 回流，进风 26.0 ℃ 仍在推荐区间（18–27 ℃）内，到 $`\text{SHI} = 0.47`$ 才越过 A1 允许上限 32 ℃（32.4 ℃）。不封盲板直接提温至 24 ℃ 后，$`\text{SHI} = 0.20`$ 即超 27 ℃（27.5 ℃），$`\text{SHI} = 0.40`$（常规机房上限 [[8]](https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf)）已达 33.3 ℃ 越过 A1 允许上限，$`\text{SHI} = 0.52`$ 推高到 39.2 ℃。在 `calc/05.py` 第 5 节的 20 测点机柜列算例中，送风从 20 ℃ 提到 24 ℃ 后全列平均进风仅从 22.15 ℃ 升至 26.15 ℃（看似仍在推荐区间），最高点却从 29.5 ℃ 冲到 33.5 ℃，$`\text{RCI}_{\text{HI}}`$ 从 `96.5%` 跌至 `83.0%*`。

### 3.4 服务器风扇三次方定律与「PUE 下降、总电耗反升」悖论

即便彻底消除回流（$`\text{SHI} = 0`$），把送风推过 25–27 ℃ 也会撞上机箱内部风扇的相似定律 [[9]](https://datacenters.lbl.gov/sites/default/files/2025-07/best-practice-guide-data-center-design.pdf)：

$$\frac{Q_2}{Q_1} = \frac{N_2}{N_1}, \qquad \frac{\Delta P_2}{\Delta P_1} = \left(\frac{N_2}{N_1}\right)^{2}, \qquad \frac{P_{\text{fan},2}}{P_{\text{fan},1}} = \left(\frac{N_2}{N_1}\right)^{3}$$

进风从 25 ℃ 升至约 32.8 ℃ 使风扇提速 30%（$`1.30\times`$）时，风扇功耗增至 $`1.30^3 = 2.197`$ 倍（+119.7%）[[9]](https://datacenters.lbl.gov/sites/default/files/2025-07/best-practice-guide-data-center-design.pdf)。Moss 与 Bean 在 WP 138 中实测主流重负载机型从 17 ℃ 升至 35 ℃ 整机功耗增加超 80 W，而锁死风扇转速时测得的整机功耗温漂不到 0.9 W/℃（原文推测来自半导体漏电）；联测表明 IT 加制冷的总电耗最低点落在 24–27 ℃，超过 29 ℃ 后未封闭列间系统的制冷电耗本身也因大风量而反转上升 [[10]](https://on365.co.uk/wp-content/uploads/2026/03/WP138-Energy-Impact-of-Increased-Server-Inlet-Temperature.pdf)。Dell 白皮书同样确认服务器风扇在约 24 ℃ 触及最低转速平台 [[11]](https://i.dell.com/sites/content/business/solutions/whitepapers/en/Documents/data-center-operating-temperature-white-paper.pdf)。

`calc/05.py` 第 6 节对 1,000 台 2U 服务器（20 ℃ 非风扇负载 480.0 W、漏电 0.9 W/℃；≤25 ℃ 风扇 40% 占空比耗电 20.0 W，>25 ℃ 每度 +5% 占空比按三次方计功；制冷 $`\text{COP} = 3.2 + 0.12\,(T_{\text{in}} - 18)`$；配电损耗 10%，示意）复算如下：

```text
== 6. Fan affinity laws and 1,000-server facility trade-off (illustrative)
  T_in = 18 C: fan =  20.0 W, IT = 498.2 kW, COP = 3.20, cool = 155.7 kW, total = 703.7 kW, PUE = 1.413
  T_in = 20 C: fan =  20.0 W, IT = 500.0 kW, COP = 3.44, cool = 145.3 kW, total = 695.3 kW, PUE = 1.391
  T_in = 22 C: fan =  20.0 W, IT = 501.8 kW, COP = 3.68, cool = 136.4 kW, total = 688.3 kW, PUE = 1.372
  T_in = 24 C: fan =  20.0 W, IT = 503.6 kW, COP = 3.92, cool = 128.5 kW, total = 682.4 kW, PUE = 1.355
  T_in = 25 C: fan =  20.0 W, IT = 504.5 kW, COP = 4.04, cool = 124.9 kW, total = 679.8 kW, PUE = 1.348
  T_in = 27 C: fan =  39.1 W, IT = 525.4 kW, COP = 4.28, cool = 122.7 kW, total = 700.6 kW, PUE = 1.334
  T_in = 30 C: fan =  85.8 W, IT = 574.8 kW, COP = 4.64, cool = 123.9 kW, total = 756.2 kW, PUE = 1.316
  T_in = 32 C: fan = 131.8 W, IT = 622.6 kW, COP = 4.88, cool = 127.6 kW, total = 812.5 kW, PUE = 1.305
  T_in = 35 C: fan = 227.8 W, IT = 721.3 kW, COP = 5.24, cool = 137.7 kW, total = 931.1 kW, PUE = 1.291
```

![进风超 25 ℃ 后机房总功耗反弹，PUE 却还在降](assets/05-air-cooling-airflow/fig-06.svg)

18–25 ℃ 区间内园区总输入功率从 703.7 kW 降到最低点 679.8 kW；越过 25 ℃ 升到 32 ℃ 时，单机风扇涨到 131.8 W，IT 电表涨到 622.6 kW，连制冷功率也反弹到 127.6 kW，园区总输入升至 812.5 kW（比 25 ℃ 多耗 132.7 kW）；35 ℃ 更升至 931.1 kW。然而 PUE 却从 25 ℃ 的 1.348 一路「改善」到 32 ℃ 的 1.305、35 ℃ 的 1.291——因为服务器风扇算在 PUE 分母 $`E_{\text{IT}}`$ 里。检验提温是否真省电，只能看同业务吞吐下的园区总输入功率。

## 第 4 章 · PUE 的定义、测量口径（Category 0–3）与常见失真

PUE（Power Usage Effectiveness）由 The Green Grid 于 2007 年提出、WP#49 汇总完整规范 [[12]](https://www.thegreengrid.org/system/files/store/WP49-PUE%20A%20Comprehensive%20Examination%20of%20the%20Metric_v6.pdf)，并于 2026 年 1 月发布国际标准第二版 ISO/IEC 30134-2:2026 [[14]](https://www.iso.org/standard/30134-2)。

### 4.1 标准定义、物理下限与行业真实水位

PUE 定义为数据中心总设施能耗与 IT 设备能耗之比 [[12]](https://www.thegreengrid.org/system/files/store/WP49-PUE%20A%20Comprehensive%20Examination%20of%20the%20Metric_v6.pdf)：

$$\text{PUE} = \frac{E_{\text{total}}}{E_{\text{IT}}} = 1 + \frac{E_{\text{cooling}} + E_{\text{power\_loss}} + E_{\text{misc}}}{E_{\text{IT}}}$$

分子包含 IT 用电之外的全部冷站、末端风机、变压器与 UPS/PDU 损耗、照明安防与 BMS。由于配电与制冷损耗恒正，PUE 理论下限为 1.0（向 The Green Grid 正式报告时小于 1.0 的申报会被自动驳回）[[12]](https://www.thegreengrid.org/system/files/store/WP49-PUE%20A%20Comprehensive%20Examination%20of%20the%20Metric_v6.pdf)；余热回收外供另走 ERE 指标 [[12]](https://www.thegreengrid.org/system/files/store/WP49-PUE%20A%20Comprehensive%20Examination%20of%20the%20Metric_v6.pdf)，厂区自发可再生能源与市电同取源权重 1.0，均不得扣减分子；混用天然气或区域冷源时按源能源权重折算（美国口径：电力 1.0、天然气 0.31、燃油 0.30、区域冷冻水 0.31、蒸汽 0.43；跨地区比较用全球协调口径，天然气与燃油 0.35、区域冷冻水与蒸汽 0.4）[[13]](https://www.energystar.gov/sites/default/files/Data_Center_Metrics_Task_Force_Recommendations_V2.pdf) [[12]](https://www.thegreengrid.org/system/files/store/WP49-PUE%20A%20Comprehensive%20Examination%20of%20the%20Metric_v6.pdf)。

行业水位可对照两条公开基线：
- **全球广泛样本**：Uptime Institute 2026 年调查（$`n = 644`$）行业平均年化 PUE 为 1.52（2007 年 2.50 → 2014 年 1.65 → 2020 年后停滞在 1.52–1.59，27% 受访者仍在运维超 15 年老机房；大型旗舰中心均值 1.45）[[15]](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/UptimeInstitute.GlobalDataCenterSurvey.2026.pdf)。
- **超大规模自建机群**：Google 2025 年全球大型数据中心滚动 12 个月综合 PUE 为 1.09，非 IT 额外开销（0.09 对 Uptime 2025 年均值 1.54 的 0.54）低约 83% [[16]](https://datacenters.google/efficiency/)。

### 4.2 四个测量等级（Category 0–3）：电表装在哪一级

联合工作组 V2 报告定义了四个标准测量类别 [[13]](https://www.energystar.gov/sites/default/files/Data_Center_Metrics_Task_Force_Recommendations_V2.pdf)，对应 WP#49 的 L1–L3 分级 [[12]](https://www.thegreengrid.org/system/files/store/WP49-PUE%20A%20Comprehensive%20Examination%20of%20the%20Metric_v6.pdf)：

| 测量类别 | 分母（IT）计量位置 | 物理量与周期 | 口径局限与要求 |
|---|---|---|---|
| Category 0 | UPS 输出端总和 | 12 个月内峰值功率（kW） | 仅限纯电驱动机房；漏掉昼夜与季节波动 |
| Category 1（L1） | UPS 输出端总和 | 连续 12 个月电量（kWh） | 楼层 PDU 变压器、STS 与支路损耗混入分母，压低 PUE |
| Category 2（L2） | 楼层 PDU 输出端 | 连续 12 个月电量（kWh） | 剥离 PDU 损耗，机柜支路损耗与外挂风扇仍在分母 |
| Category 3（L3） | IT 设备电源插座入口 | 连续 12 个月电量（kWh） | 精度最高，彻底剥离全部配电损耗与非 IT 附属设备 |

若 UPS 或楼层 PDU 下游混挂了列间空调或 CRAH 风机，Category 1/2 要求单独装表从输出读数中扣除该非 IT 电量 [[13]](https://www.energystar.gov/sites/default/files/Data_Center_Metrics_Task_Force_Recommendations_V2.pdf)。

### 4.3 局部 pPUE 边界与轻载固定损耗

另一类常见失真是把只圈住模块化箱体或机房白空间的局部 PUE（`pPUE`）当全站 PUE 报出，漏掉室外冷站与中压配电损耗 [[12]](https://www.thegreengrid.org/system/files/store/WP49-PUE%20A%20Comprehensive%20Examination%20of%20the%20Metric_v6.pdf)；ISO/IEC 30134-2:2026 对此及混用建筑 `mPUE` 做了严格界定 [[14]](https://www.iso.org/standard/30134-2)。用 `calc/05.py` 第 7 节对同一座示意机房（IT 入口年均 1,000.0 kW；支路损耗 20.0 kW 使 PDU 输出为 1,020.0 kW；PDU 损耗 31.5 kW 使 UPS 输出为 1,051.5 kW；UPS 与中压损耗 69.3 kW；末端风机 45.0 kW + 集中冷站 215.0 kW = 260.0 kW；照明 BMS 19.2 kW；年均总表 1,400.0 kW，夏季峰值总表 1,540.0 kW）对账：

```text
== 7. PUE measurement categories & part-load curve (illustrative 1,000 kW IT facility)
  Category 3 (IT input 1000.0 kW, 12-mo kWh): PUE = 1.40  |  Category 2 (PDU 1020.0 kW): PUE = 1.37
  Category 1 (UPS output 1051.5 kW, 12-mo kWh): PUE = 1.33  |  Category 0 (summer peak 1540.0 kW): PUE = 1.46
  Winter single snapshot at UPS output: PUE = 1.20  |  Hall-only pPUE (1096.5 kW / 1000.0 kW): pPUE = 1.10
```

![同一座机房按四个口径测，PUE 从 1.10 跨到 1.46](assets/05-air-cooling-airflow/fig-07.svg)

同一座机房按 Category 3 为 1.40，Category 2 为 1.37，Category 1 为 1.33，夏季峰值 Category 0 为 1.46，冬季单次快照为 1.20，只圈白空间（1,096.5 kW）的 `pPUE` 则只有 1.10。

此外，定频风机、UPS 空载铁损与照明属于固定损耗 $`P_{\text{fixed}}`$，令 $`\text{PUE}(P_{\text{IT}}) = 1 + \alpha + P_{\text{fixed}}/P_{\text{IT}}`$。在 $`P_{\text{fixed}} = 150\ \text{kW}`$、$`\alpha = 0.25`$ 下，满载 PUE 为 1.40，75% 负载为 1.45，半载为 1.55，25% 轻载时升至 1.85。

## 第 5 章 · 典型故障与公开事故：风阀内循环、PLC 失联与 UPS 振荡停风机

室外冷机与热浪事故归入 [FAC-06](./06-chillers-heatwave.md)。本章聚焦风阀控制、AHU 的 PLC 控制面及配电与风机的跨系统耦合。

### 5.1 【公开事故】Facebook Prineville 数据中心，2011 年夏（2011-11-17 披露）：新风阀误关至 0% 引发高湿内循环结露

OCP 官方复盘记录了 Prineville 数据中心投运初期的两起风路故障（该设施顶层采用无冷机 100% 新风加直接蒸发喷淋，日常 PUE 1.06–1.1）[[19]](https://www.opencompute.org/news/learning-lessons-at-the-prineville-data-center/)。其一是昼夜温湿度剧变时相邻 AHU 列控制打架：一列新风阀开在 70%，邻列关到 20%–30%，引起送风冷热分层。其二发生在 6 月下旬：室外气象突变时，运行控制序列中的逻辑错误把新风需求置为 0，室外新风阀全关（0%），单程直排风道变成闭式回流循环；热排风被抽回前端触发蒸发喷淋 100% 满开，冷通道温度越过 80 °F（26.7 ℃）、相对湿度越过 95%（按 26.7 ℃、95% RH 推算露点约 25.8 ℃），导致多台服务器重启、少量服务器因 PSU 损坏自动关机。

![新风阀误关把单程风道变成热湿内循环，电源很可能被吹湿致停机](assets/05-air-cooling-airflow/fig-08.svg)

实验舱复现（97% RH 下 10 分钟从 15 ℃ 升至 30 ℃，升温速率 1.5 ℃/min）显示：发热的主板与 PSU 电路板始终高于露点、没有结露，结露出现在机箱以及 PSU 内电容、电感等未发热元件表面；现场还观察到冷态混凝土楼板结露、AC/DC 线缆与接头上挂有水珠。复盘据此推断，PSU 失效很可能是运维人员为缓解问题加大风量时，把水滴吹进了 PSU 电路板。团队随后修正控制序列、设死最小新风下限禁止风阀全关，并在 PSU 关键区域涂覆三防漆 [[19]](https://www.opencompute.org/news/learning-lessons-at-the-prineville-data-center/)。

### 5.2 【公开事故】AWS 东京区域（AP-NORTHEAST-1），2019-08-23：控制系统故障叠加 AHU PLC 无响应，过热 165 分钟

2019 年 8 月 23 日 AWS 东京区域一个可用区局部过热，部分 EC2 宿主机过热断电，从 12:36 JST 部分宿主机开始过热断电，到 15:21 JST 现场重置 PLC 恢复制冷，历时 165 分钟 [[20]](https://aws.amazon.com/message/56489/)。完整时间线与对可用区控制面的影响见 [FAC-08](./08-thermal-ride-through.md) 第 5.2 节；这里只看风路控制链为什么三道防线一起失效。

![控制系统与 PLC 双重无响应，东京机房过热 165 分钟](assets/05-air-cooling-airflow/fig-09.svg)

三道防线先后失效，后两道都卡在同一批无响应的 AHU PLC 上 [[20]](https://aws.amazon.com/message/56489/)：
1. **控制主机切换触发通信风暴**：高可用控制主机故障切换同步状态时，第三方通信代码缺陷引发过度交互，拖垮整套控制系统。
2. **默认最大制冷局部失效**：上层失联时绝大部分区域自动切入最大制冷模式，唯独受影响区域未能切入反而停机。
3. **人工排风（purge）被卡死的 PLC 拦住**：现场尝试绕过上层直接切 `purge` 排风也失败；逐台排查发现直接控制那批 AHU 的嵌入式 PLC 同样无响应，同时阻断了默认最大制冷与人工 `purge`。AWS 在复盘中表示已临时停用触发缺陷的控制主机切换模式，并正在改造受影响 AHU 的控制方式，使 `purge` 模式能完全绕过 PLC 控制器（最新机房设计已开始采用）（反馈护栏独立性另见 [CTL-01](https://zyaochen.github.io/sre-control/01-feedback-loop-anatomy/)）。

### 5.3 【公开事故】Microsoft Azure East US 2，2022-06-07：UPS 增益振荡触发末端 AHU 自保护停机

Azure 复盘（`NMB2-ND0`）记录，2022 年 6 月 7 日 East US 2 一座数据中心的冗余 UPS 模块控制环路增益随负载升高产生功率振荡，IT 设备没有掉电，末端 AHU 却检测到潜在故障后自行停机并等待人工复位；按 SOP 在市电下复位不成功，切到现场发电机后才复位成功 [[21]](https://azure.status.microsoft/en-us/status/history/?trackingId=NMB2-ND0)。对风冷设计的意义在于：空调末端的自保护逻辑本身就是一个控制器，供电侧的扰动可以绕过 IT 侧的冗余直接停掉制冷。存储单元热关机、虚拟机级联与恢复次序见 [FAC-08](./08-thermal-ride-through.md) 第 5.3 节。

### 5.4 【示意】在 A2 冷通道混插 H1 节点并漏装盲板，触发局部热降频

以下为按机制构造的示意场景，数字为算例。

某冷通道封闭机房送风 $`T_{\text{sup}} = 23\ \text{℃}`$，原装 A2 通用服务器。扩容时拆走 20U–28U 旧机未补 9U 盲板，在 29U–40U 上架 3 台 ASHRAE H1（允许上限 25 ℃）风冷 GPU 节点。高峰期 3 台节点延迟翻倍、GPU 降频 25%，BMS 冷通道均值 23.4 ℃ 却无告警。Redfish 采集显示 9U 敞口造成后方约 41.7 ℃ 热风倒灌，29U–40U 处 $`\text{SHI} = 0.25`$，按 $`\Delta T_{\text{srv}} = 14\ \text{℃}`$ 算得进风达 $`23 + (0.25/0.75)\times 14 = 27.7\ \text{℃}`$，越过 H1 允许上限 2.7 ℃ 触发热降频（见 [CTL-18](https://zyaochen.github.io/sre-control/18-gpu-power-thermal-throttling/)）。补齐 9U 盲板将 `SHI` 压回 0.05 并把送风调至 20.5 ℃ 后，进风回到 18–22 ℃ 推荐区间。

## 第 6 章 · Runbook：风冷热点排障、提温变更与 PUE 口径核查

制冷中断后的蓄冷时长与分级关机次序归入 [FAC-08](./08-thermal-ride-through.md)。

- [ ] **空 U 位盲板与地板开孔巡检**：每季度或下架后核查机柜前门，连续空缺 ≥1U 均补齐盲板；架空地板同步封堵线缆穿孔毛刷与冷通道外误铺的穿孔砖。
- [ ] **设备热等级清单与混插核查**：在资产库记录每台设备的 ASHRAE 等级（A1–A4 或 H1）与海拔降额；混插 H1 节点时整列进风按 H1（推荐 18–22 ℃、允许 15–25 ℃）卡控。
- [ ] **Redfish 进风温度全量采集与 RCI 计算**：定时拉取 `ThermalMetrics` 的 `Intake` 温度，按推荐区间计算 $`\text{RCI}_{\text{HI}}`$；低于 96% 列入整改，带 `*`（越过允许上限）当日现场排查。
- [ ] **局部回流 SHI 与总送风 RTI 对账**：高温机柜 $`\text{SHI} > 0.20`$ 时排查盲板、侧隙与端门；整厅 $`\text{RTI} < 85\%`$（净旁通）或 $`> 115\%`$（欠风回流）时联调 CRAH 转速。
- [ ] **封闭通道压差与风量匹配**：CACS 维持相对大厅微正压防倒灌，避免过度超送推高三次方风机功耗；HACS 维持热通道微负压并保障外部工作区 ≤24 ℃。
- [ ] **上调送风设定点前的三项准入**：确认全厅 $`\text{RCI}_{\text{HI}} \ge 96\%`$、目标列最大 $`\text{SHI} \le 0.15`$、无 H1 越界风险；单步上调 ≤1 ℃、观察 ≥24 h，温变幅度严守 5 ℃/15 min 与 20 ℃/h。
- [ ] **提温试验以园区总输入功率为判据**：同步对比 `Fan.SpeedPercent`、IT 总功率与园区总进线功率；一旦进风 ≥25 ℃ 后风扇提速 ≥15% 或总进线功率反弹，立即回退设定点。
- [ ] **露点与湿度双指标监控**：同时配置相对湿度与露点告警（推荐露点 -9–15 ℃，RH 上限 70% 或 50%）；新风或蒸发冷却机房在露点 >18 ℃ 或 RH >80% 时提前预警防结露。
- [ ] **新风经济器最小开度与防打架联锁**：核查控制序列与机械限位，禁止带载期间室外新风阀全关（0%）形成高湿内循环；相邻 AHU 共享统一温湿度基准防反向打架。
- [ ] **结露风险下的应急风量禁忌**：高湿热风倒灌或冷通道 RH 接近 90% 时，先停加湿喷淋并干风置换，未确认冷表面干燥前避免拉满风量把水滴吹进 PSU。
- [ ] **AHU 紧急排风旁路与 UPS 振荡核查**：确认 BMS 失联默认最大制冷与人工 `purge` 开关具备绕过嵌入式 PLC 的硬线回路并按季实测；UPS 负载跨档后复核功率振荡风险与跨专业复位流程。
- [ ] **PUE 报表四要素审计**：逐项核对测量类别（优先 Category 2/3 连续 12 个月 kWh）、UPS/PDU 下游非 IT 风机电量扣除、全站还是白空间 `pPUE` 边界，以及当前负载率。

## 延伸阅读

- 📎 [FAC-06｜制冷｜冷机、冷却塔与热浪：制冷链冗余、设计湿球温度与极端高温下的制冷失效](./06-chillers-heatwave.md)：本篇 CRAH 盘管上游的冷冻水系统、湿球温度边界，以及 2022 年伦敦热浪与冷机掉电重启事故。
- 📎 [FAC-07｜制冷｜液冷：冷板与浸没、CDU 与二次侧回路、漏液检测与流量故障](./07-liquid-cooling.md)：当单柜功率越过第 3.1 节 20–30 kW 风冷经济边界后，冷板与浸没液冷怎样接管芯片散热。
- 📎 [FAC-08｜制冷｜制冷中断后的热时间常数：升温速率、蓄冷、温度告警阈值与有序关机次序](./08-thermal-ride-through.md)：第 5.2、5.3 节 AHU 全部停机后，机房升温有多快、蓄冷罐能撑几分钟、该按什么顺序关机。
- 📎 [FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障](./11-physical-fault-domains.md)：第 5.2 节共用 AHU PLC 与第 5.3 节供电振荡传导到制冷，在可用区故障域建模里怎样刻画。
- 📎 [FAC-16｜硬件机群｜固件与 BMC 机群管理：Redfish 与 IPMI、固件分批升级、固件缺陷与带外管理安全](./16-firmware-bmc-fleet.md)：第 2.4 节 Redfish 温度与风扇遥测在大规模机群中的采集架构、BMC 固件调速曲线缺陷与升级管控。
- 📎 [FAC-17｜AI 设施｜GPU 机柜功率密度：从十几 kW 到 100 kW 以上的供配电与制冷改造](./17-gpu-rack-power-density.md)：AI 训练与推理机柜怎样重塑风液混合散热比例与机房改造边界。
- 📎 [FAC-20｜AI 设施｜能效与可持续：PUE、WUE、碳强度口径与需求响应](./20-efficiency-sustainability.md)：第 4 章 PUE 之外的水耗指标 WUE（蒸发冷却的节电与耗水权衡）、范围二碳核算与电网需求响应。
- 📎 [CTL-01｜控制论底座｜反馈回路解剖：传感、控制器与执行器，时延、增益、死区与迟滞](https://zyaochen.github.io/sre-control/01-feedback-loop-anatomy/)：第 5.1 节相邻 AHU 风阀打架与第 5.3 节 UPS 高增益振荡背后的反馈控制原理。
- 📎 [CTL-18｜算力与流量护栏｜GPU 功耗墙与热降频：功率上限、时钟调节与同步训练中的慢节点放大](https://zyaochen.github.io/sre-control/18-gpu-power-thermal-throttling/)：第 5.4 节局部热点触发单机热降频后，在同步分布式训练中怎样拖慢整个作业。
- 📎 [OBS-18｜AI 遥测与成本｜万卡硬件与通信遥测：DCGM SM 有效利用率、毫秒级功率/PFC 微突发高频采样与训练慢节点（Straggler）定位](https://zyaochen.github.io/sre-observability/18-gpu-rdma-hardware-telemetry/)：如何把机柜进风温度、风扇占空比与 GPU 降频原因码关联起来定位慢节点。
- 📎 [SRE-03｜地基｜可用性的乘法、冗余的加法：故障域、相关故障与爆炸半径](https://zyaochen.github.io/sre-runbook/03-failure-domains/)：电源瞬态打停制冷、PLC 卡死阻断人工排风这类跨系统共因失效的分析方法。

## 参考文献

[1] ASHRAE TC 9.9. 2021 Equipment Thermal Guidelines for Data Processing Environments, Reference Card (Fifth Edition, Revised and Expanded) (ASHRAE, 2021) [https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Supplemental%20Files/Therm-Gdlns-5th-R-E-RefCard.pdf)

[2] David Quirk, Tom Davidson, Roger Schmidt. ASHRAE's Data Center Thermal Guidelines—Air-Cooled Evolution (ASHRAE Journal, 2022) [https://www.dlbassociates.com/publications/2022-05-thermal-guidelines-air-cooled-evolution-66522e915707.pdf](https://www.dlbassociates.com/publications/2022-05-thermal-guidelines-air-cooled-evolution-66522e915707.pdf)

[3] Tony Evans. The Different Technologies for Cooling Data Centers, White Paper 59 Rev 2 (Schneider Electric, 2012) [https://download.se.com/files?p_Doc_Ref=SPD_VAVR-5UDTU5_EN&p_enDocType=White+Paper](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-5UDTU5_EN&p_enDocType=White+Paper)

[4] Kevin Brown, Wendy Torell, Victor Avelar. Choosing the Optimal Data Center Power Density, White Paper 156 Rev 0 (Schneider Electric, 2014) [https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8B3VJQ_EN](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8B3VJQ_EN)

[5] Neil Rasmussen. Improving Rack Cooling Performance Using Airflow Management Blanking Panels, White Paper 44 Rev 4 (Schneider Electric, 2011) [https://download.se.com/files?p_Doc_Ref=SPD_SADE-5TPLKQ_EN](https://download.se.com/files?p_Doc_Ref=SPD_SADE-5TPLKQ_EN)

[6] John Niemann, Kevin Brown, Victor Avelar. Impact of Hot and Cold Aisle Containment on Data Center Temperature and Efficiency, White Paper 135 Rev 5 (Schneider Electric, 2017) [https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7EDLE8_EN](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7EDLE8_EN)

[7] Paul Lin, Victor Avelar, John Niemann. Implementing Hot and Cold Air Containment in Existing Data Centers, White Paper 153 Rev 0 (Schneider Electric, 2013) [https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8K6P9G_EN](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8K6P9G_EN)

[8] Magnus K. Herrlin. Data Center Air Management Research (PG&E Emerging Technologies Program, Application Assessment Report #0912, 2010) [https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf](https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf)

[9] Lawrence Berkeley National Laboratory & U.S. DOE FEMP. Best Practices Guide for Energy-Efficient Data Center Design, Revised July 2024 (2024) [https://datacenters.lbl.gov/sites/default/files/2025-07/best-practice-guide-data-center-design.pdf](https://datacenters.lbl.gov/sites/default/files/2025-07/best-practice-guide-data-center-design.pdf)

[10] David Moss, John H. Bean, Jr. Energy Impact of Increased Server Inlet Temperature, White Paper 138 Rev 1 (Dell & Schneider Electric, 2009) [https://on365.co.uk/wp-content/uploads/2026/03/WP138-Energy-Impact-of-Increased-Server-Inlet-Temperature.pdf](https://on365.co.uk/wp-content/uploads/2026/03/WP138-Energy-Impact-of-Increased-Server-Inlet-Temperature.pdf)

[11] Dell Inc. Data Center Operating Temperature: The Sweet Spot (2011) [https://i.dell.com/sites/content/business/solutions/whitepapers/en/Documents/data-center-operating-temperature-white-paper.pdf](https://i.dell.com/sites/content/business/solutions/whitepapers/en/Documents/data-center-operating-temperature-white-paper.pdf)

[12] Victor Avelar, Dan Azevedo, Alan French (Eds.). PUE: A Comprehensive Examination of the Metric, White Paper #49 (The Green Grid, 2012) [https://www.thegreengrid.org/system/files/store/WP49-PUE%20A%20Comprehensive%20Examination%20of%20the%20Metric_v6.pdf](https://www.thegreengrid.org/system/files/store/WP49-PUE%20A%20Comprehensive%20Examination%20of%20the%20Metric_v6.pdf)

[13] Data Center Metrics Task Force (7x24 Exchange, ASHRAE, The Green Grid, U.S. DOE, U.S. EPA ENERGY STAR, USGBC, Uptime Institute). Recommendations for Measuring and Reporting Overall Data Center Efficiency, Version 2 – Measuring PUE for Data Centers (2011) [https://www.energystar.gov/sites/default/files/Data_Center_Metrics_Task_Force_Recommendations_V2.pdf](https://www.energystar.gov/sites/default/files/Data_Center_Metrics_Task_Force_Recommendations_V2.pdf)

[14] ISO/IEC. ISO/IEC 30134-2:2026 Information technology — Data centres key performance indicators — Part 2: Power usage effectiveness (PUE), Edition 2 (2026) [https://www.iso.org/standard/30134-2](https://www.iso.org/standard/30134-2)

[15] Uptime Institute. Uptime Institute Global Data Center Survey 2026 (2026) [https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/UptimeInstitute.GlobalDataCenterSurvey.2026.pdf](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/UptimeInstitute.GlobalDataCenterSurvey.2026.pdf)

[16] Google. Power usage effectiveness – Google Data Centers (2026) [https://datacenters.google/efficiency/](https://datacenters.google/efficiency/)

[17] DMTF. Redfish ThermalMetrics schema v1.3.2 (2023) [https://redfish.dmtf.org/schemas/v1/ThermalMetrics.v1_3_2.yaml](https://redfish.dmtf.org/schemas/v1/ThermalMetrics.v1_3_2.yaml)

[18] DMTF. Redfish Fan schema v1.6.0 (2025) [https://redfish.dmtf.org/schemas/v1/Fan.v1_6_0.yaml](https://redfish.dmtf.org/schemas/v1/Fan.v1_6_0.yaml)

[19] Veerendra Mulay. Learning Lessons at the Prineville Data Center (Open Compute Project, 2011) [https://www.opencompute.org/news/learning-lessons-at-the-prineville-data-center/](https://www.opencompute.org/news/learning-lessons-at-the-prineville-data-center/)

[20] Amazon Web Services. Summary of the Amazon EC2 and Amazon EBS Service Event in the Tokyo (AP-NORTHEAST-1) Region (2019) [https://aws.amazon.com/message/56489/](https://aws.amazon.com/message/56489/)

[21] Microsoft Azure. Post Incident Review (PIR) - Datacenter cooling event - East US 2, Tracking ID: NMB2-ND0 (2022) [https://azure.status.microsoft/en-us/status/history/?trackingId=NMB2-ND0](https://azure.status.microsoft/en-us/status/history/?trackingId=NMB2-ND0)

---

上一篇：[FAC-04｜供电｜设施等级与可用性算术：Tier I–IV、并行维护与容错、单路径负载与组合可用性](./04-tier-availability-math.md) · [目录](./README.md) · 下一篇：[FAC-06｜制冷｜冷机、冷却塔与热浪：制冷链冗余、设计湿球温度与极端高温下的制冷失效](./06-chillers-heatwave.md)


