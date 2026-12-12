# FAC-04｜供电｜设施等级与可用性算术：Tier I–IV、并行维护与容错、单路径负载与组合可用性

> **一句话**：Tier I–IV 衡量的是设施在计划维护与单次故障两项检验下会不会中断 IT 负载，不承诺几个九；机房真实停机时间由三项算术决定：单路维护窗口把冗余提前用掉后的暴露时长、共因比例 $`\beta`$ 给并联冗余封顶的 $`1/\beta`$ 上限、以及供电与制冷串联时的最弱子系统短板。
>
> 🎯 **这篇文档解决什么问题**：机房选型与评审有三类常见误读：第一，把「Tier III = 99.982%、Tier IV = 99.995%」甚至「单机房五个九」当成预测承诺，忽略 Uptime 早在 2009 年就把百分比从标准里删掉，且一次 4 小时中断要 45.6 年零停机才补得回 99.999%；第二，以为 2N 全年都有双路兜底，忽略计划检修期间退化为单路 N 后，第二故障与操作失误贡献的期望停机高于正常双路同时故障；第三，按独立假设把 2N 供电算成「六个九」（年停机 0.43 分钟），漏掉 5% 共因比例会把停机放大到 24.03 分钟，再串上单路径冷冻水管网（262.80 分钟）后整站停机有 91.6% 来自冷源。本篇按「等级定义 → 几个九的统计来源 → 维护窗口与红线负载率 → 串并联与 $`\beta`$ 因子模型 → 公开事故与报告拆解」逐层推导，所有数字均可由 `calc/04.py` 复算。
>
> 使用方式：第 1 章讲 Uptime Tier I–IV、三阶段认证以及与 TIA-942 Rated-1–4、ISO/IEC 22237 的差异；第 2 章还原 2001 与 2008 年白皮书的停机统计来源与五个九算术；第 3 章算清 2N 单路检修窗口暴露与 N+1 的 90% 红线负载率；第 4 章推导串并联可用性、NUREG/CR-5485 的 $`\beta`$ 因子模型与供电乘制冷；第 5 章复盘 AWS Sydney 2016 与 Google Cloud 法兰克福 2024 两起公开事故，并拆解一份示意报告。值班与评审可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **Tier I–IV 是拓扑能力检验，不等于可用性百分比**：Uptime《Tier Standard: Topology》（2018）按计划维护与单次故障容错两项结果检验划分四级，不绑定固定架构标签 [[1]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)[[5]](https://uptimeinstitute.com/myths)；TIA-942 自 2014 年起移除 Tier 一词，改用 Rated-1 到 Rated-4 按条款核对，两套体系都取最弱子系统定级 [[6]](https://standards.tiaonline.org/news-media/press-releases/uptime-institute-and-tia-reach-agreement)[[9]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-6PHPBU_EN)。
- **流传的 99.671%–99.995% 来自早期现场停机均值，单机房五个九在算术上不自洽**：Uptime 2008 年白皮书按 16 个机房运行记录与每次中断 4 小时 IT 恢复，给出 Tier I–IV 年均停机 28.8 h、22.0 h、1.6 h（96 分钟）和 0.8 h（48 分钟）[[2]](https://fsta.dk/wp-content/uploads/2023/07/Tier-Classifications-Define-Site-Infrastructure-Performance.pdf)；五个九（99.999%）全年仅允许 5.26 分钟停机 [[11]](https://sre.google/sre-book/availability-table/)，Tier IV 统计停机是它的 9.1 倍，一次 4 小时中断要 45.6 年零故障补回；Uptime 已在 2009 年删除预期停机数字 [[4]](https://journal.uptimeinstitute.com/explaining-uptime-institutes-tier-classification-system/)。
- **并行维护先把冗余占用掉，单路运行窗口是停机主因**：Tier III 与 Tier IV 停下一路检修时都退化为单路 N。在单路年停机 472.91 分钟的示意参数下，正常 2N 双路同时故障仅 0.43 分钟/年，但全年 64 小时单路窗口的第二故障贡献 0.86–3.46 分钟/年，每次窗口 0.5% 误跳闸再加 4.8 分钟/年；N+1 若不守住 90% 红线，一台检修再遇一台故障就会冲到 150.0% 过载。
- **共因失效比例 $`\beta`$ 决定并联天花板，增益上限不超过 $`1/\beta`$**：按 NUREG/CR-5485 的 $`\beta`$ 因子模型，单路故障只要有比例 $`\beta`$ 让多路同倒，并联不可用度就下不去 $`\beta U`$ [[13]](https://nrcoe.inl.gov/publicdocs/CCF/NUREGCR-5485_Guidelines%20on%20Modeling%20Common-Cause%20Failures%20in%20PRA.pdf)。当 $`\beta = 5\%`$ 时，2N 年停机从 0.43 分钟升到 24.03 分钟，加到三路 1oo3 也只降到 23.65 分钟。
- **整站可用性等于各子系统串联相乘，2N 供电会被单路径冷源或电弧拉平**：Uptime 2024 报告引用其 2023 年全球调查：受访者最近一次有影响的事故或中断，首要原因为供电的占 52%、制冷占 19% [[17]](https://uptimeinstitute.com/uptime_assets/2564c126499732e5fb721dd333bc7daade3c4f6dff9875b2763a3051578518bf-GA-2024-03-annual-outage-analysis-2024.pdf)。2N 供电（24.03 分钟）串上单路径冷冻水管网（262.80 分钟）后，整站 286.82 分钟停机有 91.6% 由制冷决定；Google Cloud 2024 年 `europe-west3-c` 事故中，一台 PDU 电弧同时损伤供电与制冷，耗时 459 分钟（7 小时 39 分钟）才结束 [[19]](https://status.cloud.google.com/incidents/e3yQSE1ysCGjCVEn2q1h)。

本篇是供电阶段收束篇，主维度是电力连续性，同时拼合全书四个核心维度的算术接口：FAC-01 拆解供电链元件与拓扑，FAC-02 算清 UPS 与柴发时间接力，FAC-03 给出机柜三相降额与功率封顶；本篇站在整站视角回答设施等级证明了什么、全年停机分钟数怎么算。与此同时，制冷子系统与供电串联相乘，衔接热余量边界（FAC-05 至 FAC-08）；硬件、操作与环境三类耦合因子刻画物理故障域与维护窗口风险（FAC-11、FAC-12）；组件 MTBF 与 MTTR 则来自硬件故障率与备件闭环（FAC-13、FAC-15）。

![Tier 四级的差别在路径条数和两项检验，不在百分比](assets/04-tier-availability-math/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · Tier 与 Rated | 「准 Tier III+」或「Rated-3」到底指什么 | 路径条数、并行维护、容错、最弱子系统法则 | TCDD / TCCF 证书、单线图与冷源图 |
| 第 2 章 · 几个九的来历 | 为什么 Tier IV 机房签不出真实五个九 | 16 座机房停机统计、4 小时 IT 恢复、5.26 分钟预算 | Uptime 2008 表 2、`calc/04.py` |
| 第 3 章 · 维护与红线 | 2N 机房为什么常在计划检修窗口出事 | 单路退化暴露时长、第二故障概率、90% 红线负载率 | 检修排期表、UPS 红线核查 |
| 第 4 章 · 组合与共因 | 纸面六个九为什么线上几年就全断一次 | 串联木桶、NUREG/CR-5485 $`\beta`$ 因子、供电×制冷 | 共因耦合审查表、`calc/04.py` |
| 第 5 章 · 公开事故 | 云厂商可用区断电是怎么跨过 2N 的 | 长电压暂降、隔离断路器迟缓、PDU 电弧拖累制冷 | AWS 2016 与 Google 2024 报告 |
| 第 6 章 · Runbook | 选型、验收与单路检修前逐项核对什么 | 12 项可量化检查与复算阈值 | TCCF 测试记录、BMS / PMS 读数 |

## 第 1 章 · Tier I–IV 与 TIA-942 Rated：拓扑检验、条款分级与最弱子系统法则

评估数据中心时最先拿到的往往是一个等级标签：Tier III、Tier IV、Rated-3，或是宣传册自造的「Tier III+」「Tier 3.5」。这些名称背后的发布机构、判定逻辑与覆盖边界并不相同，算可用性之前先把尺子校对清楚。

### 1.1 Tier I–IV 的四级拓扑与两项检验

Uptime Institute 现行规范《Data Center Site Infrastructure Tier Standard: Topology》（2018 版）表 1 与第 2 节用三个结构量——承担 IT 负载所需的容量组件（记为 N）、电力主干路径和关键配电路径——配合「计划维护」与「单次故障」两项结果检验，把基础设施分成四级 [[1]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)：

- Tier I（基本容量）：容量组件为 N，电力主干 1 路，关键配电 1 路。计划维护需要全站停机，单个组件或路径故障都会影响负载。
- Tier II（冗余组件）：容量组件增至 N+1（如多配 1 台 UPS 模块、冷机或水泵），电力主干与关键配电仍各为 1 路。冗余组件可在线切出保养，路径检修仍要停机；组件故障可能影响负载，路径故障必然影响负载。
- Tier III（并行维护，Concurrently Maintainable）：容量组件至少 N+1，电力主干具备 1 主 1 备（1 Active and 1 Alternate），关键配电为 2 路同时在用（2 Simultaneously Active）送达双电源 IT 设备。任何容量组件或路径元件都可按计划停下检修而不影响负载，但非计划单次故障仍可能影响负载。
- Tier IV（容错，Fault Tolerant）：容量组件满足「故障后仍有 N」（N After any Failure），电力主干与关键配电均为 2 路同时在用。除并行维护外，任何单个组件或路径故障都能自动检测、隔离并保持负载连续运行，无需人工介入。

该标准采取结果导向，不绑定固定电路图。Uptime 在《Tier Myths and Misconceptions》中澄清，单写 `N+1`、`N+2`、`S+S` 或 `2(N+1)` 并不能决定 Tier 等级 [[5]](https://uptimeinstitute.com/myths)：标称 2N 的 UPS 若共用电池室空调、共用主控逻辑或冷源只有单环路，整站仍过不了 Tier IV 乃至 Tier III。标准第 2 节的三条条款与第 3 节评注中的一条说明常被摘要漏掉：

第一，Tier IV 要求物理隔离（Compartmentalization，2.4.1 c 节）：互补的冗余组件与双路配电要置于独立防火与物理分区，防止单处火灾、爆管或电弧同时毁掉两路。第二，连续制冷（Continuous Cooling，2.4.1 d 节）：Tier IV 要求关键空间的温度变化保持在 ASHRAE 规定的最大变化率以内，并持续到机械系统在极端室外条件下恢复额定制冷；市电切柴发期间冷机若断电停转，进风温度可能在冷机重启完成前越界，工程上常用蓄冷罐或 UPS 支撑实现（见 [FAC-08](./08-thermal-ride-through.md)）。第三，现场发电机组才是标准认定的主电源（2.5 与 2.10 节）：只要现场柴发无运行时限（仅受燃料补给约束，见 [FAC-02](./02-ups-generator.md)），市电进线是 1 路还是 2 路不计入 Tier 判定。第四，第 3 节评注（不属于标准正文）3.6 节指出，「Tier 2.5」「Tier III+」这类小数或增量等级说法不恰当且具误导性，加入更高等级的个别属性也不会提高整体等级。

### 1.2 三阶段认证：从设计图纸、建成现场到运维可持续性

看到「Tier III 认证」时还要追问证书处在哪个阶段。Uptime 把认证拆成递进三档 [[4]](https://journal.uptimeinstitute.com/explaining-uptime-institutes-tier-classification-system/)：

1. 设计文档认证（TCDD）：仅审查单线图、管路图与控制原理图在纸面上是否满足目标等级。
2. 建成设施认证（TCCF）：竣工后到现场找出设计图纸与实装设备的差异，观察验证 Tier 合规的测试与演示，最后做一次完整的「拔插头」（pull the plug）测试。
3. 运维可持续性认证（TCOS）：评估人员编制、维护规程、培训与风险控制能否守住硬件拓扑能力。

Uptime 统计多年现场评审发现，在执行 TCCF 实测之前，超过 85% 的数据中心设计在施工阶段存在落地偏差。Cloudflare 2023 年波特兰 PDX-04 机房在动工前拿过 Tier III 设计认证（TCDD），复盘在注明尚未获运营商确认的推测一节（Informed Speculation On What Happened Next）里写道，约 11:40 现场一台变压器的接地故障触发保护动作，把全部 10 台柴发一并关停；按说能撑约 10 分钟的 UPS 电池，从 Cloudflare 自己设备的失效看约 4 分钟后就开始失效 [[23]](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)（细节见 [FAC-01](./01-power-chain.md) 第 5.3 节）。未经建成后带载拉闸验证的纸面证书，不能直接当作线上容灾依据。

### 1.3 TIA-942 Rated-1–4、ISO/IEC 22237 与最弱子系统法则

另一套常见分级来自美国通信工业协会（TIA）下属 TR-42 委员会编写、ANSI 认可的《ANSI/TIA-942》标准 [[8]](https://tiaonline.org/our-work/certifications/tia-942-certification/certifications-and-ratings/)。2005 年初版在资料性附录 G 借用了 Tier 1–4 名称；Schneider Electric 白皮书 WP 122 表 A1 对比指出，附录 G 原注为非强制资料性说明，且在等级 3、4 要求两路市电进线，而 Uptime 不看市电条数 [[9]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-6PHPBU_EN)。

2014 年 3 月 Uptime 与 TIA 联合宣布永久区分各自的基准体系，TIA 将修订标准、移除 Tier 一词 [[6]](https://standards.tiaonline.org/news-media/press-releases/uptime-institute-and-tia-reach-agreement)；现行 TIA-942 使用 Rated-1 到 Rated-4 [[7]](https://tiaonline.org/wp-content/uploads/dlm_uploads/2021/01/TIA-942-Standard_OnePager-230615.pdf)，Uptime 则建议用罗马数字 Tier I–IV 标示其等级 [[5]](https://uptimeinstitute.com/myths)。现行 TIA-942 按建筑、电气、机械、通信、消防与安防条款逐项评审，建成设施证书有效期 3 年，含年度监督审核与第 3 年复审 [[7]](https://tiaonline.org/wp-content/uploads/dlm_uploads/2021/01/TIA-942-Standard_OnePager-230615.pdf)[[8]](https://tiaonline.org/our-work/certifications/tia-942-certification/certifications-and-ratings/)。国际标准《ISO/IEC 22237-1:2021》（源自欧洲 EN 50600）则从业务风险出发，把可用性、物理安全与能效拆成三个独立维度各分 1–4 级 [[10]](https://cdn.standards.iteh.ai/samples/78550/f79955c9aa3f4590a90c8b19ee5d31ce/ISO-IEC-22237-1-2021.pdf)。

![Tier 与 Rated 同为四级，判定口径并不相同](assets/04-tier-availability-math/fig-02.svg)

Uptime 与 TIA-942 在整站定级规则上一致：整站等级受限于影响运行的最弱子系统。Uptime 2008 年白皮书指出，现代机房至少包含 16 个机械、电气、消防、安防等主要子系统 [[2]](https://fsta.dk/wp-content/uploads/2023/07/Tier-Classifications-Define-Site-Infrastructure-Performance.pdf)；白皮书没有逐项列出，电气与暖通侧常见的有配电主干、UPS、电池、柴发、供油管路、冷机、冷却塔、补水、风道、自控阀门与 BMS 供电。哪怕 UPS 建成 2N（Tier IV），只要柴发并机排无法在线分段检修（Tier II），或冷却塔补水管单阀无法不停水更换（Tier I），整站就只能定在最低那一级。

## 第 2 章 · Tier 不等于几个九：现场停机统计、五个九预算与时间口径

许多招标书和宣传材料至今仍把 Tier I–IV 直接写成 99.671%、99.741%（或 99.749%）、99.982%、99.995%，甚至要求单机房交付「五个九（99.999%）」。回到原始白皮书复算一遍，就能看清这组数字只是早期现场停机均值，而非可靠性保证。

### 2.1 99.671% 到 99.995% 的来历：16 座机房运行数据与 4 小时 IT 恢复

2001 年白皮书 TUI705 首次列出 Tier I 99.671%、Tier II 99.741%、Tier III 99.982%、Tier IV 99.995% [[3]](https://critical-eng.com/wp-content/uploads/2020/09/Uptime-Industry-Standard-Tier-Classifications.pdf)。2008 年修订版白皮书 TUI3026F 表 2 公开了背后的统计口径 [[2]](https://fsta.dk/wp-content/uploads/2023/07/Tier-Classifications-Define-Site-Infrastructure-Performance.pdf)：基于 16 个实际运行机房最长 10 年的监测记录，Tier I 与 Tier II 每次典型计划停机按 12 小时计；任何等级只要发生一次影响负载的设施中断（哪怕瞬时断电），IT 重启、存储自检与应用恢复统一按 4 小时计，再按全年 $`365 \times 24 = 8760`$ 小时换算：

$$A = 1 - \frac{D_{\text{hours}}}{8760}$$

逐级核对停机构成：

- Tier I：每年 2 次 12 h 停机检修（24 h）加平均 1.2 次故障（5 年 6 次，每次 4 h IT 恢复，共 4.8 h），年停机 `28.8 h`（`1,728` 分钟，即 `1728` 分钟），$`1 - 28.8 / 8760 = 99.671\%`$；仅算两次计划停机也已降到 `99.73%`。
- Tier II：2 年 3 次 12 h 路径停机检修（年均 18 h）加每年 1 次故障（4 h），年停机 `22.0 h`（`1,320` 分钟，即 `1320` 分钟），对应 `99.749%`（2001 年流传值 `99.741%` 反推为 22.69 h 即 1361.3 分钟）。
- Tier III：每 2.5 年 1 次 4 h 事件，年均 `1.6 h`（`96` 分钟），对应 `99.982%`（按三位小数反推为 1.58 h 即 94.6 分钟）。
- Tier IV：每 5 年 1 次 4 h 事件（如火灾误报警或 EPO 误动作），年均 `0.8 h`（`48` 分钟），复算为 `99.991%`（精确值 `99.9909%`）。2001 年流传的 `99.995%` 仅代表管理排前 10% 的站点，反推每年停机仅 0.44 h（26.3 分钟）；而在发生 4 小时事件的当年，单年可用性只有 $`1 - 4 / 8760 = 99.954\%`$。

运行 `python3 calc/04.py`，第 1、2 节输出如下：

```text
== 1. Uptime 2008 field data rebuilt (hours/yr -> availability)
  Tier I: 28.8 h/yr = 1728 min/yr -> 99.671%
  Tier II: 22.0 h/yr = 1320 min/yr -> 99.749%
  Tier III: 1.6 h/yr = 96 min/yr -> 99.982%
  Tier IV: 0.8 h/yr = 48 min/yr -> 99.991%
  Tier I maintenance alone 2 x 12 h -> 99.73%
== 2. The 2001 percentages turned back into hours/yr
  Tier I: 99.671% -> 28.82 h/yr = 1729.2 min/yr
  Tier II: 99.741% -> 22.69 h/yr = 1361.3 min/yr
  Tier III: 99.982% -> 1.58 h/yr = 94.6 min/yr
  Tier IV: 99.995% -> 0.44 h/yr = 26.3 min/yr
  Tier IV event year, 4 h in 8760 h -> 99.954%
  Tier IV 4 h / 5 yr averaged -> 99.9909%
```

![99.671% 来自 28.8 小时停机统计，不是可靠性预测](assets/04-tier-availability-math/fig-03.svg)

可见 `99.671%` 这类十万分位小数只是 `28.8 / 8760` 除不尽的结果；而决定 Tier III、IV 高低的「4 小时」，主体是来电后 IT 恢复业务的时间，并非断路器断开的时间。

### 2.2 五个九（5.26 分钟/年）为什么在单站点上不自洽

按 Google《Site Reliability Engineering》附录 A 对照表（全年 525,600 分钟），三个九（`99.9%`）年允许停机 `525.60` 分钟（8.76 小时），四个九（`99.99%`）允许 `52.6` 分钟（按 525,600 分钟精确计算为 52.56 分钟），五个九（`99.999%`）仅允许 `5.26` 分钟（精确值 5.256 分钟）[[11]](https://sre.google/sre-book/availability-table/)。

对比现场数据：Tier IV 统计年停机 `48` 分钟，是五个九预算的 `9.1` 倍。Uptime 2008 年白皮书第 9 页进一步指出，单座站点一旦经历 1 次 `4` 小时（240 分钟）中断，靠后续 100% 零故障运行把累计可用性补回 `99.999%` 所需的年限为 [[2]](https://fsta.dk/wp-content/uploads/2023/07/Tier-Classifications-Define-Site-Infrastructure-Performance.pdf)：

$$T_{\text{recover}} = \frac{4 \times 60\text{ min}}{5.26\text{ min/yr}} = 45.6\text{ yr}$$

用未取整的 5.256 分钟/年计算则是 `45.7` 年，比一座机房机电设备的常见更换周期还长（本篇估计，按十几到二十年计）。单座机房只要全寿命期内出过一次全站中断，退役前都不可能回到五个九。

![Tier IV 的统计停机每年 48 分钟，是五个九的 9.1 倍](assets/04-tier-availability-math/fig-04.svg)

Uptime 于 2009 年在使用 Tier 标准时删去了所有「每年预期停机」的表述，现行 Topology 标准不再为各级给出可用性预测；Uptime 给出的原因是行业成熟，以及认识到运维行为对站点可用性的影响可能超过设计与建造水平 [[4]](https://journal.uptimeinstitute.com/explaining-uptime-institutes-tier-classification-system/)。

### 2.3 时间可用性、请求可用性与租赁合同 SLA 的错位

为什么托管合同敢写「100% 供电 SLA」，而分布式业务又能做到五个九？背后有两层口径差。

一是「插座有电」与「业务可用」的边界差。机房租赁 SLA 常以柜顶插座的供电为口径（示意）：双路闪断 15 秒后柴发恢复，按这个口径设施侧只算 15 秒中断；但服务器内存清空、存储校验与控制面冷启动要耗去数小时（见 [SRE-22](https://zyaochen.github.io/sre-runbook/22-cloud-also-fails/)）。二是「单站点时间可用性」与「全局请求成功率（Yield）」的维度差。Google SRE 第 3 章指出，跨地域分布式服务以成功请求占比定义可用性 [[12]](https://sre.google/sre-book/embracing-risk/)（见 [SRE-02](https://zyaochen.github.io/sre-runbook/02-slo-math/)）：单可用区停机 4 小时，只要流量在 1–2 分钟内切往其他可用区，全局只损失切流窗口内的少量请求，前提是多个可用区之间没有共享物理共因。

## 第 3 章 · 维护窗口与单路径负载：并行维护把冗余先用掉

「并行维护」常被误听成「维护期间和正常运行时一样安全」。实际上，不停机维护靠的正是把平时留给故障兜底的那一份冗余提前征用掉。

### 3.1 2N 单路检修时的退化算术：64 小时暴露窗口与第二故障

《Tier Standard: Topology》第 2.3.3 e 节与第 2.4.3 d 节均提示：某一供电路径或组件停机维护期间，若在役路径发生故障，系统面临中断风险升高（定性分析见 [FAC-01](./01-power-chain.md) 第 2.5 节）。在 2N 双总线系统里，正常 `2N` 状态两路各带一半；拉开 B 路检修后退化为单路 `N`，剩余冗余降为 `0`；一旦在役 A 路发生第二故障，负载当场失电，只能紧急撤回 B 路检修合闸回切（设需 `2 h`）或抢修好 A 路（设需 `8 h`）。

![2N 检修一路时，系统退化为 N，再坏一处就掉电](assets/04-tier-availability-math/fig-05.svg)

沿用 [FAC-01](./01-power-chain.md) 第 4.3 节的单条供电路径示意参数（变压器 `0.9999` × UPS `0.9995` × 列头 PDU `0.9999` × 机柜 PDU `0.9998`），单路可用性 $`A_1 = 0.9991002`$，不可用度 $`U_1 = 8.9975 \times 10^{-4}`$，折合年停机 `472.91` 分钟。取平均修复时间 $`\text{MTTR} = 8\text{ h}`$，由 $`U_1 = \text{MTTR} / (\text{MTBF} + \text{MTTR})`$ 解出（示意）：

$$\text{MTBF} + \text{MTTR} = \frac{\text{MTTR}}{U_1} \approx 8891\text{ h}, \qquad \lambda = \frac{8760}{\text{MTBF} + \text{MTTR}} \approx 0.985\text{ 次/年}$$

正常运行时两路独立同时故障的不可用度为 $`U_1^2 = 8.10 \times 10^{-7}`$，年期望停机仅 `0.43` 分钟。再看检修窗口：设每路每年做 `4` 次各 `8 h` 停电维护，两路共 `8` 个窗口、全年 `64 h` 单路运行。单个 $`w = 8\text{ h}`$ 窗口内在役路发生随机故障的概率与 10 年 `80` 个窗口至少撞上一次的概率分别为：

$$p_{\text{win}} = 1 - \exp\!\left(-\lambda \cdot \frac{w}{8760}\right) \approx 0.090\%, \qquad P_{10\text{yr}} = 1 - (1 - p_{\text{win}})^{80} \approx 6.9\%$$

全年 8 个窗口期望发生 `0.0072` 次第二故障：若 `2 h` 内能撤锁回切，期望停机为 `0.86` 分钟/年（正常双路独立故障的 2 倍）；若母排已拆开只能等 `8 h` 修好在役路，期望停机升至 `3.46` 分钟/年（正常的 8 倍）。

```text
== 4. Maintenance exposure on 2N (illustrative: MTTR 8 h, 4 windows x 8 h per path)
  path failure rate = 0.985 /yr (MTBF+MTTR 8,891 h)
  single-path hours/yr = 64; P(second failure in one 8 h window) = 0.090%
  P(at least one in 10 yr = 80 windows) = 6.9%
  restore 2 h: 0.0072 events/yr, 0.86 min/yr
  restore 8 h: 0.0072 events/yr, 3.46 min/yr
  compare 2N both paths down in normal operation: 0.43 min/yr
  maintenance-induced trip 0.5% per window (illustrative): 0.04 events/yr, x 2 h = 4.8 min/yr
```

![检修窗口里的单路运行，贡献的停机多于两路同时故障](assets/04-tier-availability-math/fig-06.svg)

要减少这 `64 h` 中组件级检修造成的单路退化，可采用每路内部仍带冗余的 `2(N+1)` 架构（整条路径的母排或开关柜检修仍会退化为单路），代价是 UPS 模块更多、成本在各架构中最高，且模块长期低负载运行、效率偏低 [[15]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)。

### 3.2 N+1 与分布式冗余的 90% 红线负载率

在 `N+1` 或分布式冗余系统里，维护窗口还会推高在役设备的实时负载率。Uptime 2008 年白皮书指出，为提高稳定性，关键系统的持续合计负载常被限制在不含冗余组件的标称容量的 `90%`，称为红线额定值（Redline rating），其表 2 中 Tier III、IV 的可用临界负载为 `90% N`[[2]](https://fsta.dk/wp-content/uploads/2023/07/Tier-Classifications-Define-Site-Infrastructure-Performance.pdf)。Schneider WP 122 指出，即便是冗余供电架构，也可能因 IT 设备更新换代而从 N+1 降级为 1N；WP 75 则建议为 N+1 系统设置容量触发阈值，负载增长到一定比例时提前订购新的冗余模块 [[9]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-6PHPBU_EN)[[15]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)。

以 `4 × 500 kW` 并机 UPS（`N = 3`）为例，运行 `calc/04.py` 第 5 节对比有无红线：

```text
== 5. Redline and single-path load (illustrative 4 x 500 kW UPS, N = 3, redline 90%)
  usable = 1,350 kW; per module normal 67.5% (337.5 kW), one in maintenance 90.0%, maintenance + one failure 135.0%
  without redline: usable 1,500 kW; normal 75.0%, maintenance 100.0%, maintenance + failure 150.0%
```

守住 `90%` 红线时，可用负载上限为 `1,350 kW`：常态每台带 `337.5 kW`（`67.5%`），切出 1 台检修时其余 3 台刚好到 `90.0%`，检修中再坏 1 台升至 `135.0%`——UPS 逆变器有一段随过载倍数缩短的过载耐受时间（具体数值以所用机型的规格书为准），这段时间就是旁路切换或功率封顶的窗口（见 [FAC-02](./02-ups-generator.md)、[FAC-03](./03-rack-power-budget.md)）。若不留红线放到 `1,500 kW`，常态 `75.0%`、检修即满载 `100.0%`，再坏 1 台瞬间冲到 `150.0%`，过载倍数越高，逆变器留出的耐受时间越短。换算到 2N 双路，常态每路不宜超过单侧降额红线的 `50%`（UPS 标称的 `45%`，北美 NEC 80% 支路的 `40%`）。

### 3.3 检修操作失误与窗口纪律：每次 0.5% 误跳闸的代价

维护窗口里更常见的是检修操作本身误碰在役路。Uptime 2008 白皮书统计人为原因约占站点故障的 `70%`，2024 年度报告汇总 25 年数据给出的区间为三分之二到五分之四 [[17]](https://uptimeinstitute.com/uptime_assets/2564c126499732e5fb721dd333bc7daade3c4f6dff9875b2763a3051578518bf-GA-2024-03-annual-outage-analysis-2024.pdf)（详见 [FAC-12](./12-facility-ops-human-error.md)）。

按图 6 示意参数，设每次单路窗口在倒闸、挂牌上锁（LOTO）或并机恢复时有 `0.5%` 概率误触发在役路跳闸，全年 `8` 个窗口即 `0.04` 次/年，按 `2 h` 恢复折合 `4.8` 分钟/年，是正常双路独立故障（`0.43` 分钟/年）的 11 倍。把正常双路故障（`0.43`）、检修期第二故障（`0.86`–`3.46`）与检修误跳闸（`4.8`）相加，超过九成期望停机都集中在那 `64 h` 计划窗口内。对无老化征兆的固态配电设备，能用红外热像、局放在线监测替代的停电拆检，尽量不进单路窗口。

## 第 4 章 · 组合可用性与共因失效：串联木桶、β 因子天花板与跨子系统耦合

即使不在计划检修窗口内，2N 双路系统也极少跑出纸面上的「六个九、七个九」。差距来自两条算术规律：串联环节把不可用度逐级相加，共因失效（Common-Cause Failure，CCF）把并联环节的指数收益截断成常数级收益。

### 4.1 串并联算术与 β 因子模型：冗余增益为什么停在 1/β

《IEEE Std 3006.7-2013》给出了 7×24 连续供电系统的概率可靠性分析方法 [[16]](https://standards.ieee.org/ieee/3006.7/4446/)（软件侧对应方法见 [SRE-03](https://zyaochen.github.io/sre-runbook/03-failure-domains/)）。对 $`m`$ 个串联环节，记第 $`i`$ 环不可用度 $`U_i = 1 - A_i`$，当 $`U_i \ll 1`$ 时：

$$A_{\text{series}} = \prod_{i=1}^{m} A_i, \qquad U_{\text{series}} = 1 - \prod_{i=1}^{m} (1 - U_i) \approx \sum_{i=1}^{m} U_i$$

对 $`n`$ 条相同路径并联、至少需 $`k`$ 条正常的系统（`2N` 记为 `1oo2`，三路需两路记为 `2oo3`，三路需一路记为 `1oo3`），若各路径故障完全独立：

$$U_{1\text{oo}2,\text{ind}} = U^2, \qquad U_{2\text{oo}3,\text{ind}} = 3U^2(1 - U) + U^3 \approx 3U^2, \qquad U_{1\text{oo}3,\text{ind}} = U^3$$

代入第 3.1 节的单条供电路径 $`U = 8.9975 \times 10^{-4}`$（年停机 `472.91` 分钟），独立假设下 `2N（1oo2）` 可用性达 `0.9999992`、年停机仅 `0.43` 分钟（比单路提升 `1111x`），`三路需两路（2oo3）` 为 `1.28` 分钟，`三路需一路（1oo3）` 更是压到 `0.0004` 分钟（`3.8e-04` 分钟）。

一旦存在让多条路径同倒的共因事件，高阶小量就会被一阶项主导。美国核管会指南《NUREG/CR-5485》附录 A 的 $`\beta`$ 因子模型把单路不可用度 $`U`$ 拆为独立部分 $`(1 - \beta)U`$ 与共因部分 $`\beta U`$ [[13]](https://nrcoe.inl.gov/publicdocs/CCF/NUREGCR-5485_Guidelines%20on%20Modeling%20Common-Cause%20Failures%20in%20PRA.pdf)，共因发生时同组全部通道同时失效：

$$U_{1\text{oo}2}(\beta) = \bigl((1 - \beta)U\bigr)^2 + \beta U, \qquad U_{1\text{oo}3}(\beta) = \bigl((1 - \beta)U\bigr)^3 + \beta U$$

$$U_{2\text{oo}3}(\beta) = 3\bigl((1 - \beta)U\bigr)^2\bigl(1 - (1 - \beta)U\bigr) + \bigl((1 - \beta)U\bigr)^3 + \beta U$$

只要单路 $`U \sim 10^{-3}`$ 而 $`\beta \ge 1\%`$，高次项远小于 $`\beta U`$，冗余增益上限便收敛到 $`1/\beta`$：

$$G_{\max} = \frac{U}{U_{\text{sys}}(\beta)} = \frac{U}{\bigl((1 - \beta)U\bigr)^n + \beta U} \xrightarrow{(1-\beta)^n U^{n-1} \ll \beta} \frac{1}{\beta}$$

功能安全标准 IEC 61508 第 6 部分附录 D6 列出的经验范围是：可编程电子控制设备（如 PLC）$`\beta`$ 取 `0.005`–`0.05`，现场机电设备（如断路器、阀门）取 `0.01`–`0.1` [[14]](https://www.exida.com/blog/the-importance-of-considering-common-cause-with-redundant-systems)。运行 `calc/04.py` 第 3 节，可直接读出 $`\beta`$ 取 `0`、`1%`、`2%`、`5%`、`10%` 时的年停机分钟数：

```text
== 3. Beta-factor model on FAC-01's illustrative path
  single path A = 0.9991002, U = 8.9975e-04, 472.91 min/yr
  1oo2 (2N) min/yr -> b=0%: 0.43, b=1%: 5.15, b=2%: 9.87, b=5%: 24.03, b=10%: 47.64
  2oo3 (3-way DR) min/yr -> b=0%: 1.28, b=1%: 5.98, b=2%: 10.68, b=5%: 24.80, b=10%: 48.32
  1oo3 min/yr -> b=0%: 3.8e-04, b=1%: 4.73, b=2%: 9.46, b=5%: 23.65, b=10%: 47.29
  2N b=1%: A = 99.999021%, gain over one path = 91.9x (ceiling 1/b = 100x), CCF share = 91.9%
  2N b=5%: A = 99.995428%, gain over one path = 19.7x (ceiling 1/b = 20x), CCF share = 98.4%
  2N b=10%: A = 99.990937%, gain over one path = 9.9x (ceiling 1/b = 10x), CCF share = 99.3%
  2N independent gain over one path = 1111x
  NUREG/CR-5485 Table 3-1 screening g, 1-of-2: staggered 5% -> 24.03, non-staggered 10% -> 47.64 min/yr
```

![β 到 5% 以后，再加一路几乎不减少停机](assets/04-tier-availability-math/fig-07.svg)

$`\beta`$ 刚到 `1%`，`2N（1oo2）` 年停机就从 `0.43` 升至 `5.15` 分钟，共因占 `91.9%`，增益掉到 `91.9x`；$`\beta = 2\%`$ 时三者分别为 `9.87`、`10.68`、`9.46` 分钟；当 $`\beta = 5\%`$ 时，`2N` 停机达 `24.03` 分钟（共因占 `98.4%`，增益 `19.7x`），`2oo3` 为 `24.80` 分钟，即便加第三路做成 `1oo3` 也只能降到 `23.65` 分钟；$`\beta = 10\%`$ 时三条曲线更贴在 `47.64`、`48.32`、`47.29` 分钟。撞上 $`1/\beta`$ 天花板后，再堆同构通道已无济于事，唯有回头拆解耦合源以压低 $`\beta`$。

### 4.2 共因从哪来：硬件、操作、环境三类耦合与错开测试

NUREG/CR-5485 第 4.1.2 节把共因耦合因子归为三类，每一类都能在本书收录的公开事故里找到相近的例子（其中 AWS 2012 的同品牌同期安装、Cloudflare 2023 的接地保护，复盘没有确认为根因）：

1. 硬件耦合（设计、制造与安装相同）：Google `2026` 年伦敦事故中，主备 PLC 运行同一程序并共享上游电压采样，双双误判已断开检修的 B 路进线有电而未发出柴发启动信号 [[20]](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj)（见 [FAC-02](./02-ups-generator.md) 第 5.1 节）；AWS `2012` 年美东事故中，故障机房的柴发与电气切换设备同一品牌、均于 2010 年底至 2011 年初安装，每台柴发投入时都未能输出稳定电压；同品牌、同期安装是否就是所有房间同时失败的原因，复盘没有下结论 [[21]](https://aws.amazon.com/message/67457/)（见 [FAC-01](./01-power-chain.md) 第 5.1 节）；AWS `2011` 年都柏林事故中，负责柴发相位同步并网的一台 PLC 未完成部分柴发的并网，AWS 当时判断原因是它检测到了大接地故障 [[22]](https://aws.amazon.com/message/2329B7/)（见 [FAC-01](./01-power-chain.md) 第 5.2 节）；以及下文 AWS `2016` 悉尼事故的同款 DRUPS 与隔离断路器。
2. 操作耦合（维护、测试与人员相同）：Google `2026` 事故前机房先切入了单路维护状态；若同一班组同日动两路设备，漏合采样开关或定值输错会原样复制进 A、B 两侧。
3. 环境耦合（位置与外部条件相同）：AWS `2016` 悉尼多列供电共同承受同一次电压暂降；Google `2024` 法兰克福同一处电弧拖累制冷；Cloudflare `2023` 波特兰据复盘推测，一次接地故障的保护动作同时关停了全部 10 台柴发。

![共因来自三类耦合：硬件相同、操作相同、环境相同](assets/04-tier-availability-math/fig-08.svg)

针对操作耦合，NUREG/CR-5485 表 3-1 给出了 `1-of-2` 系统的通用筛查值：两路紧挨着测（非错开测试）取 `10%`（对应 `47.64` 分钟/年）；若各路按固定间隔逐一测试（错开测试），筛查值为 `5%`（`24.03` 分钟/年）；NUREG 第 4.1.3 节另指出，均匀错开测试与维护能降低人为失误在多路间重复出现的概率，并缩短共因失效的暴露时间。把同样的错开做法用到固件升级、按半个周期 $`T/2`$ 排期，是本篇的建议。表 3-1 是供初筛用的保守值，它说明测试方式会改变共因参数的取值，但不能直接等同于实际共因暴露减半。

### 4.3 站点可用性 = 供电 × 制冷：串联木桶效应的定量拆解

回到整站视角，服务器持续工作要求供电与制冷同时有效。Uptime 2024 报告引用的 2023 年调查中，受访者最近一次有影响的事故或中断，首要原因为供电的占 `52%`、制冷占 `19%`。将两者写为串联模型：

$$A_{\text{site}} = A_{\text{power}} \times A_{\text{cooling}}, \qquad U_{\text{site}} = 1 - (1 - U_{\text{power}})(1 - U_{\text{cooling}}) \approx U_{\text{power}} + U_{\text{cooling}}$$

常见偏科工程是：供电上了 2N（$`\beta = 5\%`$，年停机 `24.03` 分钟），冷冻水分配干管却为省管井与阀门只做单路径（设 $`A_{\text{cooling}} = 0.9995`$，年停机 `262.80` 分钟）。`calc/04.py` 第 6 节复算如下：

```text
== 6. Site = power x cooling (illustrative)
  power 2N b=5%: 24.03 min/yr
  cooling single distribution path A=0.9995: 262.80 min/yr
  site: 286.82 min/yr; cooling share 91.6%
  site with power b=0: 263.23 min/yr
  cooling 2 paths b=5%: 13.26 min/yr; site 37.29 min/yr
```

整站年停机达 `286.82` 分钟（等效 `99.945%`），`91.6%` 由制冷短板决定；哪怕供电做到理想 $`\beta = 0`$（`0.43` 分钟），整站仍要停 `263.23` 分钟。唯有把制冷管网也补成双路（$`\beta = 5\%`$ 下 `13.26` 分钟/年），整站才落回 `37.29` 分钟/年。

## 第 5 章 · 典型故障与公开事故：相关失效、电弧跨界拖累与六个九报告拆解

下面用两起未在前篇展开过的云厂商公开事故印证共因穿透、跨子系统电弧拖累与 IT 恢复长尾，再拆解一份「六个九」示意设计报告。

### 5.1 【公开事故】AWS Sydney（ap-southeast-2），2016-06-04：长电压暂降与隔离断路器迟缓让多套 DRUPS 同时耗尽

2016 年 6 月 4 日晚（美国太平洋夏令时 PDT），恶劣天气导致悉尼一座区域变电站失电，AWS `ap-southeast-2` 区域多座机房失去市电，其中一座机房双路冗余失效，造成单个可用区大量 EC2 实例与 EBS 卷断电下线 [[18]](https://aws.amazon.com/message/4372T8/)。

该机房每台实例原本都接在两条独立的供电列（Independent power delivery line-ups）上，均采用将柴油机与飞轮机械储能合为一体的动态不间断电源 DRUPS（原理见 [FAC-02](./02-ups-generator.md)）：正常由市电带动飞轮高速旋转；市电断电时，市电隔离断路器迅速跳开，飞轮动能支撑机房负载直至一体化柴油机带载。当天变电站故障走出了一段异常漫长的电压暂降（Unusually long voltage sag）而非干脆断电，一组负责把 DRUPS 与市电隔离的断路器未能及时跳开，本该供给机房的飞轮储能迅速倒灌进劣化电网而耗尽。DRUPS 随即停机，已启动的柴发无法接入机房负载，受影响实例的主备供电列同时掉电。

按官方报告时刻经 `calc/04.py` 复算时间差：

- `2016-06-04 22:25` PDT（10:25 PM）：区域变电站失电，引发异常漫长的电压暂降（报告未给出 DRUPS 停机的具体时刻）。
- `23:42` PDT（77 分钟）：控制面完成手动切流，未受影响可用区恢复创建新实例。
- `23:46` PDT（`81` 分钟，即 `1 h 21 min`）：现场人员检查确认非正常急停的 DRUPS 安全后手动重投供电列，机房恢复供电。
- `2016-06-05 01:00` PDT（`155` 分钟，即 `2 h 35 min`）：超过 `80%` 受影响实例与 EBS 卷恢复在线。
- `02:49` PDT（264 分钟）：可用区内部 DNS 扛过重启洪峰，解析错误率恢复。
- `08:00` PDT（`575` 分钟，即 `9 h 35 min`）：因实例管理软件存在潜伏缺陷，剩余不到 20% 的实例经数小时人工介入后基本找回；另有低于 `0.01%` 的 EBS 卷因断电损坏多台存储服务器硬盘、击穿双副本而无法自动恢复（平时 EBS 年化故障率为 `0.1%`–`0.2%`）。

事故同时印证了两件事：同款 DRUPS 及其隔离断路器面对同一次长电压暂降构成典型硬件加环境共因；从市电失电到恢复供电仅 `81` 分钟，内部 DNS 恢复与实例管理软件潜伏缺陷却把实例基本恢复拉长到 `575` 分钟（7.1 倍）。事后 AWS 加装断路器，以便更快断开与劣化市电的连接，并在空闲、长期运行的宿主机上定期测试实例恢复流程。

### 5.2 【公开事故】Google Cloud europe-west3-c，2024-10-23：一台 PDU 电弧同时损伤供电与制冷，持续 7 小时 39 分钟

2024 年 10 月 23 日至 24 日，德国法兰克福 Google Cloud `europe-west3-c` 可用区发生一起单台配电设备跨界拖累制冷的事故（报告 `e3yQSE1ysCGjCVEn2q1h`）[[19]](https://status.cloud.google.com/incidents/e3yQSE1ysCGjCVEn2q1h)。

美国太平洋时间 `2024-10-23 18:22`，`europe-west3-c` 一台 PDU 发生电弧闪络（Electrical arc flash），造成部分失电，并同时波及制冷基础设施导致机房环境温度上升。未失电的设备随之面临升温风险。按报告节点相减复算（括号内为距起弧分钟数）：

- `18:22`（0 分钟）：PDU 电弧造成部分失电、制冷受影响升温。
- `18:39`（`17` 分钟）：收到 VM 故障告警（此外 `19:12`–`23:34` 因访问控制服务配置缺陷，区域级 GCE/PD API 在整个 `europe-west3` 报错）。
- `20:43`（`141` 分钟，即 `2 h 21 min`）：为防高温永久损坏硬件，运维团队主动下电关停受影响区域设备并导离流量。
- `21:44`（`202` 分钟，即 `3 h 22 min`）：将负载转离故障部件后人工恢复供电。
- `2024-10-24 00:30`（`368` 分钟，即 `6 h 8 min`）：云流量开始逐步放回该机房。
- `02:01`（`459` 分钟，即 `7 小时 39 分钟`）：报告顶栏记录事件结束（正文另记 `02:09` 全部云服务恢复完毕），顶栏列出约 10 项受影响的云服务。

![一台 PDU 电弧拖累供电和制冷，7 小时 39 分钟后才结束](assets/04-tier-availability-math/fig-09.svg)

从起弧到恢复供电耗时 `202` 分钟，供电恢复到事件结束又花去 `257` 分钟；且在第 `141` 分钟，为避免制冷受损后升温造成热损伤，部分设备被主动下电。当末端空调、冷冻水泵或自控柜落在同一电弧爆炸半径内时，$`A_{\text{power}}`$ 与 $`A_{\text{cooling}}`$ 会被单点故障同时清零。

### 5.3 【示意】一份「2N 供电 99.9999%」设计报告的三处漏算

【示意】某新建机房供应商提交评估报告称：「双路 2N 供电，单路可用性 `0.9991002`，并联可用性 $`1 - (1 - 0.9991002)^2 = 0.9999992`$（六个九），年停机仅 `0.43` 分钟，远优于五个九（`5.26` 分钟/年）。」对照 `calc/04.py` 第 7、8 节输出逐条补回漏项：

```text
== 7. Illustrative design report: 2N 'six nines' vs beta and IT recovery
  report (independent): A = 0.9999992, 0.43 min/yr
  b=5%: common-cause events 0.049 /yr (one per 20 yr), facility minutes 24.03/yr, plus 4 h IT recovery each -> 11.8 min/yr, total 35.9 min/yr
== 8. Incident timelines (from the public summaries)
  AWS Sydney utility loss -> power restored (PDT): 81 min = 1 h 21 min
  AWS Sydney -> 80% instances back: 155 min = 2 h 35 min
  AWS Sydney -> nearly all instances: 575 min = 9 h 35 min
  GCP europe-west3 arc flash -> alerted: 17 min = 0 h 17 min
  GCP europe-west3 -> precautionary shutdown: 141 min = 2 h 21 min
  GCP europe-west3 -> power manually restored: 202 min = 3 h 22 min
  GCP europe-west3 -> traffic reintroduced: 368 min = 6 h 8 min
  GCP europe-west3 -> incident end: 459 min = 7 h 39 min
```

1. 补回共因 $`\beta = 5\%`$ 与 IT 恢复：两路并机柜跑同一套 PLC 程序，取错开测试筛查值 $`\beta = 5\%`$，共因事件率 `0.049` 次/年（每 `20` 年 1 次），设施停机升至 `24.03` 分钟/年；每次叠加 4 小时 IT 冷启动再增 `11.8` 分钟/年，合计 `35.9` 分钟/年。
2. 补回全年 `64 h` 单路检修暴露：8 个窗口期的第二故障（`0.86`–`3.46` 分钟/年）加每次 `0.5%` 误跳闸（`4.8` 分钟/年），额外增加 `5.66`–`8.26` 分钟/年。
3. 补回单路径冷源串联：暖通图纸里冷冻水分配干管未做双环网阀门隔离（$`A_{\text{cooling}} = 0.9995`$，`262.80` 分钟/年），串上 2N 供电后整站停机升至 `286.82` 分钟/年（`99.945%`）。评审结论随即从「单机房裸跑核心库」改为「补齐冷源环管隔离，并在软件层按单可用区中断数小时设计跨区切流」（RTO/RPO 见 [SRE-11](https://zyaochen.github.io/sre-runbook/11-dr-objectives/)）。

## 第 6 章 · Runbook：设施等级核验、单路维护暴露与组合可用性审查

以下 12 项检查按「选型审图、现场验收、日常监控、维护窗口管控」排列，阈值可用 `python3 calc/04.py` 复算。

- [ ] **核验认证阶段是 TCDD 还是 TCCF**：在 Uptime 或 TIA-942 公示名录核对证书；仅持设计认证（TCDD）或自称「Tier 3.5 / Tier III+」的机房按未验证拓扑对待（超 85% 设计在施工中有偏差），要求提供带假负载的现场拉闸报告。
- [ ] **排查至少 16 类子系统的最弱短板**：逐项核对（含消防与安防）中压、变压器、柴发并机排、供油、UPS、电池、列头柜、rPDU 与冷机、冷却塔、补水、水泵、环管阀门、末端双电源、蓄冷罐、BMS 电源的各自等级，取最低项定级。
- [ ] **把几个九换算成年停机分钟数并叠加 IT 恢复**：区分「插座有电 SLA」与「业务可用性」；容灾评审中对单次全站断电统一叠加 `4`–`8` 小时冷启动与数据校验恢复窗口。
- [ ] **代入非零共因比例 $`\beta`$ 做并联敏感性复算**：拒绝 $`U^2`$、$`U^3`$ 独立算式；错开测试系统按 $`\beta = 5\%`$、未错开或同批切换设备按 $`\beta = 10\%`$ 复算，确认增益封顶在 $`1/\beta`$ 后仍满足预期。
- [ ] **核查 PLC、互感器与解列断路器硬件耦合**：确认主备 PLC 逻辑、上游电压/电流互感器与接地保护物理独立；核对市电隔离断路器在长电压暂降下的欠压脱扣曲线，防止飞轮或电池向劣化外网倒灌。
- [ ] **核查物理隔离与电弧跨界爆炸半径**：现场走线确认 A、B 两路母线、控制桥架与冷冻水干管分处独立防火分区，单台 PDU 电弧不会同时切断同区空调、水泵或自控电源。
- [ ] **校验高密机柜连续制冷能力**：核对市电切柴发期间蓄冷罐容量及水泵、末端风机的 UPS 后备供电，防止电力未断而机柜先超温关机（见 [FAC-08](./08-thermal-ride-through.md)）。
- [ ] **监控 UPS 90% 红线负载率**：将单模块标称容量的 `90%` 设为满载红线，N+1 日常上限锁在 $`\frac{N}{N+1} \times 90\%`$（4 选 3 为 `67.5%`），2N 常态每路不超过单侧降额红线的 `50%`（UPS 标称 `45%`）。
- [ ] **压缩全年单路维护暴露小时数**：统计电气与暖通停电定检排期的单路总时长（如 `64 h/yr`）；可用红外热像、局放与在线内阻替代的项目不进单路倒闸窗口。
- [ ] **强制错开 A/B 两路维护与固件升级**：禁止同班组同日或同周连动 A、B 两路；将定检与固件升级在日历上错开约半个周期 $`T/2`$，首路升级后观察 1–2 周再动对侧，把操作耦合筛查值从 `10%` 压向 `5%`。
- [ ] **单路开工前核对对侧相电流与 2 小时回切预案**：拉开一路前确认对侧接管全部负载后每相电流均低于持续降额值（见 [FAC-03](./03-rack-power-budget.md) 第 6 章），且检修路可在 `2 h` 内撤锁回切；若需拆母排无法快切，提前迁走无状态流量。
- [ ] **常态演练整柜冷启动与单可用区切流**：定期在空闲宿主机演练断电重拉，排查内部 DNS 与区域级控制面潜伏耦合，实测单可用区主动下电导流耗时。

## 延伸阅读

- 📎 [FAC-01｜供电｜数据中心供电链解剖：市电、中压、变压器、ATS、UPS、PDU 与 PSU 的冗余拓扑](./01-power-chain.md)：单条供电链串联元件参数与 N+1、2N、分布式冗余电路结构。
- 📎 [FAC-02｜供电｜UPS 与柴油发电机：电池放电时长、柴发启动带载、燃料储备与切换失败](./02-ups-generator.md)：DRUPS 飞轮与静态 UPS 切换过程，以及 Google 2026 伦敦事故完整复盘。
- 📎 [FAC-03｜供电｜机柜配电与功率预算：三相平衡、断路器跳闸曲线、铭牌功率与超额订阅](./03-rack-power-budget.md)：单路检修时末端机柜按相电流与温度降额核对余量的算法。
- 📎 [FAC-06｜制冷｜冷机、冷却塔与热浪：制冷链冗余、设计湿球温度与极端高温下的制冷失效](./06-chillers-heatwave.md)：制冷子系统可用性 $`A_{\text{cooling}}`$ 背后的冷源拓扑与热浪共因。
- 📎 [FAC-08｜制冷｜制冷中断后的热时间常数：升温速率、蓄冷、温度告警阈值与有序关机次序](./08-thermal-ride-through.md)：连续制冷条款以及从制冷受损到主动下电的热时间常数。
- 📎 [FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障](./11-physical-fault-domains.md)：从机房内 $`\beta`$ 因子扩展到园区与可用区间的共享基础设施相关性。
- 📎 [FAC-12｜灾害与故障域｜设施运维与人为失误：MOP 与 SOP、维护窗口、单路检修期间的风险暴露](./12-facility-ops-human-error.md)：维护误跳闸概率背后的 LOTO、MOP 审查与变更门禁。
- 📎 [SRE-02｜地基｜可靠性从写下目标开始：SLI、SLO 与错误预算的算术](https://zyaochen.github.io/sre-runbook/02-slo-math/)：时间可用性与请求成功率（Yield）定义及错误预算消耗计算。
- 📎 [SRE-03｜地基｜可用性的乘法、冗余的加法：故障域、相关故障与爆炸半径](https://zyaochen.github.io/sre-runbook/03-failure-domains/)：串并联可用性公式在分布式软件故障域中的对应推导。
- 📎 [SRE-11｜韧性｜容灾的目标：RTO/RPO、容灾等级与成本](https://zyaochen.github.io/sre-runbook/11-dr-objectives/)：单机房无法承诺五个九时，跨区架构 RTO 与 RPO 的设定方法。
- 📎 [SRE-22｜云原生｜云也会坏：公有云事故、多区域与多云的取舍、FinOps](https://zyaochen.github.io/sre-runbook/22-cloud-also-fails/)：公有云可用区事故向区域控制面扩散的模式与 SLA 赔付边界。

## 参考文献

[1] Uptime Institute. Data Center Site Infrastructure Tier Standard: Topology (2018) [https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)

[2] W. Pitt Turner IV, John H. Seader, Vince Renaud, Kenneth G. Brill. Tier Classifications Define Site Infrastructure Performance, White Paper TUI3026F (Uptime Institute, 2008) [https://fsta.dk/wp-content/uploads/2023/07/Tier-Classifications-Define-Site-Infrastructure-Performance.pdf](https://fsta.dk/wp-content/uploads/2023/07/Tier-Classifications-Define-Site-Infrastructure-Performance.pdf)

[3] W. Pitt Turner IV, Kenneth G. Brill. Industry Standard Tier Classifications Define Site Infrastructure Performance, White Paper TUI705 (Uptime Institute, 2001) [https://critical-eng.com/wp-content/uploads/2020/09/Uptime-Industry-Standard-Tier-Classifications.pdf](https://critical-eng.com/wp-content/uploads/2020/09/Uptime-Industry-Standard-Tier-Classifications.pdf)

[4] Matt Stansberry. Explaining the Uptime Institute's Tier Classification System, April 2021 Update (Uptime Institute Journal, 2021) [https://journal.uptimeinstitute.com/explaining-uptime-institutes-tier-classification-system/](https://journal.uptimeinstitute.com/explaining-uptime-institutes-tier-classification-system/)

[5] Uptime Institute. Tier Myths and Misconceptions (2010) [https://uptimeinstitute.com/myths](https://uptimeinstitute.com/myths)

[6] Telecommunications Industry Association, Uptime Institute. Uptime Institute and TIA Reach Agreement (2014) [https://standards.tiaonline.org/news-media/press-releases/uptime-institute-and-tia-reach-agreement](https://standards.tiaonline.org/news-media/press-releases/uptime-institute-and-tia-reach-agreement)

[7] Telecommunications Industry Association. ANSI/TIA-942: The Global Data Center Standard (2021) [https://tiaonline.org/wp-content/uploads/dlm_uploads/2021/01/TIA-942-Standard_OnePager-230615.pdf](https://tiaonline.org/wp-content/uploads/dlm_uploads/2021/01/TIA-942-Standard_OnePager-230615.pdf)

[8] Telecommunications Industry Association. TIA-942 Certifications and Ratings (2024) [https://tiaonline.org/our-work/certifications/tia-942-certification/certifications-and-ratings/](https://tiaonline.org/our-work/certifications/tia-942-certification/certifications-and-ratings/)

[9] Victor Avelar. Guidelines for Specifying Data Center Criticality / Tier Levels, White Paper 122 Rev 2 (Schneider Electric, 2011) [https://download.se.com/files?p_Doc_Ref=SPD_VAVR-6PHPBU_EN](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-6PHPBU_EN)

[10] ISO/IEC. ISO/IEC 22237-1:2021 Information technology — Data centre facilities and infrastructures — Part 1: General concepts (2021) [https://cdn.standards.iteh.ai/samples/78550/f79955c9aa3f4590a90c8b19ee5d31ce/ISO-IEC-22237-1-2021.pdf](https://cdn.standards.iteh.ai/samples/78550/f79955c9aa3f4590a90c8b19ee5d31ce/ISO-IEC-22237-1-2021.pdf)

[11] Betsy Beyer, Chris Jones, Jennifer Petoff, Niall Richard Murphy (eds.). Site Reliability Engineering, Appendix A: Availability Table (Google, 2017) [https://sre.google/sre-book/availability-table/](https://sre.google/sre-book/availability-table/)

[12] Marc Alvidrez. Site Reliability Engineering, Chapter 3: Embracing Risk (Google, 2017) [https://sre.google/sre-book/embracing-risk/](https://sre.google/sre-book/embracing-risk/)

[13] A. Mosleh, D. M. Rasmuson, F. M. Marshall. Guidelines on Modeling Common-Cause Failures in Probabilistic Risk Assessment, NUREG/CR-5485 (U.S. Nuclear Regulatory Commission, 1998) [https://nrcoe.inl.gov/publicdocs/CCF/NUREGCR-5485_Guidelines%20on%20Modeling%20Common-Cause%20Failures%20in%20PRA.pdf](https://nrcoe.inl.gov/publicdocs/CCF/NUREGCR-5485_Guidelines%20on%20Modeling%20Common-Cause%20Failures%20in%20PRA.pdf)

[14] Steve Gandy. The Importance Of Considering Common Cause with Redundant Systems (exida, 2023) [https://www.exida.com/blog/the-importance-of-considering-common-cause-with-redundant-systems](https://www.exida.com/blog/the-importance-of-considering-common-cause-with-redundant-systems)

[15] Kevin McCarthy, Victor Avelar. Comparing UPS System Design Configurations, White Paper 75 Rev 4 (Schneider Electric, 2016) [https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)

[16] IEEE. IEEE Std 3006.7-2013 Recommended Practice for Determining the Reliability of 7x24 Continuous Power Systems in Industrial and Commercial Facilities (2013) [https://standards.ieee.org/ieee/3006.7/4446/](https://standards.ieee.org/ieee/3006.7/4446/)

[17] Douglas Donnellan, Andy Lawrence. Annual Outage Analysis 2024 (Uptime Institute, 2024) [https://uptimeinstitute.com/uptime_assets/2564c126499732e5fb721dd333bc7daade3c4f6dff9875b2763a3051578518bf-GA-2024-03-annual-outage-analysis-2024.pdf](https://uptimeinstitute.com/uptime_assets/2564c126499732e5fb721dd333bc7daade3c4f6dff9875b2763a3051578518bf-GA-2024-03-annual-outage-analysis-2024.pdf)

[18] Amazon Web Services. Summary of the AWS Service Event in the Sydney Region (2016) [https://aws.amazon.com/message/4372T8/](https://aws.amazon.com/message/4372T8/)

[19] Google Cloud. Multiple GCP services impacted in the europe-west3-c zone, Incident Report e3yQSE1ysCGjCVEn2q1h (2024) [https://status.cloud.google.com/incidents/e3yQSE1ysCGjCVEn2q1h](https://status.cloud.google.com/incidents/e3yQSE1ysCGjCVEn2q1h)

[20] Google Cloud. Multiple services were experiencing issues in the europe-west2 region, Incident Report Xs2XTHzAVC9YnafnPyzj (2026) [https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj)

[21] Amazon Web Services. Summary of the AWS Service Event in the US East Region (2012) [https://aws.amazon.com/message/67457/](https://aws.amazon.com/message/67457/)

[22] Amazon Web Services. Summary of the Amazon EC2, Amazon EBS, and Amazon RDS Service Event in the EU West Region (2011) [https://aws.amazon.com/message/2329B7/](https://aws.amazon.com/message/2329B7/)

[23] Matthew Prince. Post mortem on the Cloudflare Control Plane and Analytics Outage (Cloudflare Blog, 2023) [https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)

---

上一篇：[FAC-03｜供电｜机柜配电与功率预算：三相平衡、断路器跳闸曲线、铭牌功率与超额订阅](./03-rack-power-budget.md) · [目录](./README.md) · 下一篇：[FAC-05｜制冷｜风冷与气流组织：冷热通道封闭、ASHRAE 温度区间、旁通与回流、PUE 口径](./05-air-cooling-airflow.md)
