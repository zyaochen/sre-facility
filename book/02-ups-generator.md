# FAC-02｜供电｜UPS 与柴油发电机：电池放电时长、柴发启动带载、燃料储备与切换失败

> **一句话**：市电断开后，柴发自动启动、并机、分步加载只要几十秒，UPS 电池设计上留的几分钟，复盘写明是给自动接力用的，但自动接力正常时只用掉其中一小部分，余下的时间只在自动接力失败、要靠人工处置时才派上用场；本篇引用的四份公开复盘里，从失电到负载掉电只隔了 4–7 分钟，都没能在这段时间内完成接力。
>
> 🎯 **这篇文档解决什么问题**：电源侧有几类反直觉现象：按说能撑约 10 分钟的电池，4 分钟后就开始让设备掉电；同一块铅酸电池 5 分钟放完时，放出的能量只有 90 分钟放完时的 35.2%，在第 4.1 节的算例里，负载减半，时长却能拉长到约 2.6 倍；柴发按 N+1 配了台数，启动判据和并机控制却集中在一台 PLC 上，柴发本身完好，就是接不上负载；铭牌功率一样的两台柴发，一台按备用额定、一台按持续额定，能算进 Tier III 容量的出力并不一样。本篇把 UPS、电池、柴发、燃料四段拆开，给出电池时长、接力时间预算和燃料储量的算法，再用官方复盘核对每一段在哪里断开。
>
> 使用方式：第 1 章讲 UPS 的类型与运行模式，回答断电瞬间有没有间隙；第 2 章讲电池为什么撑不到标称时间；第 3 章讲柴发的启动带载、并机控制、额定与燃料；第 4 章给可复算的电池组配置、接力预算和燃料算例；第 5 章对照 Google Cloud 2026、Azure 2026 与 2024 三份复盘，再补 AWS 2012、Cloudflare 2023、Google 2015 三起事故里与电池相关的部分。值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **UPS 的类型决定断电那一刻有没有间隙**：IEC 62040-3 用 AAA-BB-CC 三段描述 UPS 的输出性能，在线双变换 UPS 断电时不动任何开关，转换时间 0 ms，分类为 VFI-SS-11；后备式、在线互动式和双变换的旁路节能模式要先检测断电再切换，通常需要将近 10 ms [[1]](https://download.se.com/files?p_Doc_Ref=SPD_SADE-5TNM3Y_EN)。大于 10 kVA 的场合，双变换是最常见的类型。
- **电池时长不等于容量除以功率**：一块 12 V 铅酸电池按恒功率 5 分钟放完时放出 349.8 Wh，90 分钟放完时放出 994.5 Wh，前者只有后者的 35.2% [[2]](https://csb-battery.com/wp-content/uploads/2024/07/CSB-Datasheet-HRL12390W-%E2%80%93-053124.pdf)。UPS 用的是放电曲线最陡的那一段，按 Peukert 形式在恒功率表上拟合，5–60 分钟区间的指数约 1.62（改用同一手册的恒流表约 1.50），比铅酸电池常被引用的 1.1–1.3 大得多，阀控 AGM 电池常被写成 1.05–1.15 [[3]](https://en.wikipedia.org/wiki/Peukert%27s_law)。电池容量低于额定的 80% 时，IEEE 450 与 1188 建议更换 [[4]](https://www.vertiv.com/globalassets/shared/ups-battery-maintenance-solutions-ebook-chapter-1-4-0.pdf)；环境温度每升高 8–10 ℃，使用寿命约减半 [[5]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-A5AJXY_EN)。
- **柴发自动带载按秒计，多台并机很难保证在 10 秒内完成**：NFPA 110 的 Level 1、Type 10 要求 10 秒内由备用电源带上全部应急负载，其中通常有 1–3 秒是防误启动的确认延时 [[6]](https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf)。Cummins 的白皮书指出，10 秒不够让多台机组完成启动、同步和合闸 [[7]](https://mart.cummins.com/imagelibrary/data/assetfiles/0056567.pdf)；ISO 8528-5 按平均有效压力把加载分成最多六步 [[8]](https://mart.cummins.com/imagelibrary/data/assetfiles/0058623.pdf)。本篇的示意时间线是确认 3 s、启动 10 s、并机 5 s、分 4 步各 5 s，共 38 s。
- **额定与燃料决定柴发能跑多久**：Uptime 的 Tier 标准把现场发电视为数据中心的主电源，要求 Tier III、IV 的柴发在 N 负载下连续运行时数不受限，基本额定机组按 ISO 8528-1 降到 70% 才算无限时长，各级都要求 12 小时现场储油 [[9]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。按 Cat 3516 规格书给出的油耗，10 MW 负载在 8 台柴发上跑 12 小时需要 31,721 L，约 3.2 万升 [[10]](https://emc.cat.com/pubdirect.ashx?media_string_id=SS-9599243-1000006026-062.pdf)。
- **公开事故里，电池时长与控制逻辑一起失守**：Google Cloud 2026 年 europe-west2-b 的 PLC 因欠压传感接在断开的断路器上游，没有给柴发发启动命令，约 5 分钟的 UPS 电池放完后整个机房掉电 [[11]](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj)；Azure 2026 年 West US 的柴发启动了，控制系统却没把负载转过去，电池撑了几分钟 [[12]](https://azure.status.microsoft/en-us/status/history/?trackingId=_SVS-5_G)；Azure 2024 年 South Central US 有一个机房模块在转柴发途中出现 UPS 电池故障，负载直接掉了 [[13]](https://azure.status.microsoft/en-us/status/history/?trackingId=CNF4-N_0)。Uptime 的年度分析也写道，很多停机发生在 UPS 或柴发没有响应电网扰动的时候 [[14]](https://uptimeinstitute.com/uptime_assets/2564c126499732e5fb721dd333bc7daade3c4f6dff9875b2763a3051578518bf-GA-2024-03-annual-outage-analysis-2024.pdf)。

本篇落在全书电力连续性维度的时间轴上：FAC-01 画出了供电链的拓扑，本篇回答市电断开后负载靠什么撑、能撑多久、接力在哪一步会断。机柜配电与断路器留给 FAC-03，Tier 等级与组合可用性留给 FAC-04。另外三个维度在这里各有一个接口：制冷设备通常不在 UPS 后面，柴发接上之前机房已经开始升温，热时间常数见 FAC-08；锂电池热失控与灭火属于物理故障域，见 FAC-09；电池与柴发的定期测试、维护期间的风险暴露，作业流程见 FAC-12。

![自动接力只要 38 秒，UPS 的分钟数是留给人工的](assets/02-ups-generator/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · UPS 类型与模式 | 断电那一刻负载有没有间隙，UPS 自己会怎么坏 | 双变换、旁路节能、静态旁路、STS 往返切换 | IEC 62040-3 分类、UPS-MIB `upsOutputSource` |
| 第 2 章 · 电池时长 | 标称 10 分钟的电池为什么撑不到 10 分钟 | 放电倍率、老化、温度、串联单点 | 厂商恒功率放电表、内阻与容量测试 |
| 第 3 章 · 柴发 | 柴发多快能带载、能跑多久、为什么接不上 | 启动带载、分步加载、并机控制、额定、燃料 | NFPA 110、ISO 8528、Tier 标准 |
| 第 4 章 · 可复算算例 | 电池组配几串、接力要多少秒、油要存多少 | 恒功率插值、时间预算、油耗曲线 | `calc/02.py` |
| 第 5 章 · 公开事故 | 真实设施在接力的哪一步断开 | PLC 传感、控制系统、电池故障、重复放电 | 官方复盘原文 |
| 第 6 章 · Runbook | 日常巡检和市电告警时先查什么 | 12 项检查与阈值 | UPS-MIB、电池监测、柴发测试记录 |

## 第 1 章 · UPS 的类型与模式：断电那一刻有没有间隙

UPS 在市电断开时要做的事情只有一件：让输出不中断。不同类型的 UPS 做这件事的方式不同，差别集中在一个问题上：断电那一刻，功率路径要不要换。

### 1.1 IEC 62040-3 的三段式分类

Schneider Electric 的 WP 1（Version 10）总结了 IEC 62040-3 对静态 UPS 输出性能的分类，写成 AAA-BB-CC 三段 [[1]](https://download.se.com/files?p_Doc_Ref=SPD_SADE-5TNM3Y_EN)：

- 第一段是输入依赖性：VFD 表示输出电压和频率都随输入变化，VI 表示能调节电压、不能调节频率，VFI 表示电压和频率都与输入无关；
- 第二段是输出波形，前一个字母描述市电供电时，后一个描述电池供电时，S 是低谐波正弦波，Y 是方波或阶梯波；
- 第三段是动态性能，前一个数字描述工作模式切换时的电压变化，1 表示无中断，2 表示最多 1 ms 中断，3 表示最多 10 ms 中断。

对 SRE 有用的是第三段的第一个数字：它直接告诉你断电时 IT 设备会不会看到一个间隙。FAC-01 第 1.2 节引用的 ITI（CBEMA）曲线给出的电压完全中断容限是 20 ms，10 ms 级的转换间隙通常在容限内，但它与 STS 切换、PSU 保持时间叠加以后还剩多少余量，要逐级核对。

### 1.2 四种类型：从后备式到双变换

WP 1 把静态 UPS 分成四种 [[1]](https://download.se.com/files?p_Doc_Ref=SPD_SADE-5TNM3Y_EN)：

- 后备式：常态下市电直通负载，断电后转换开关切到逆变器。检测断电、动作开关、启动逆变器通常需要将近 10 ms，分类为 VFD-SY-33，典型功率 0.2–2 kVA；
- 在线互动式：逆变器始终接在输出端，常态时反向运行给电池充电，带自动调压变压器，能调电压不能调频率，分类为 VI-SS-31，典型功率 0.5–5 kVA；
- 混合转换在线式：用一个整流逆变一体的变换器，常态时功率经过变换器，断电时功率路径不变，分类为 VI-SS-11，典型功率 1–3 kVA；
- 双变换在线式：常态时功率经整流器、直流母线和逆变器送往负载，断电时整流器停机，逆变器改从电池取电，功率路径不变，没有开关动作，转换时间 0 ms，分类为 VFI-SS-11，典型功率 10–1500 kVA。

WP 1 写道，双变换在 10 kVA 以上最常见，常用来保护大量关键服务器、存储和网络设备。数据中心机房级 UPS 的功率远在 10 kVA 以上，下文不另说明时，UPS 指双变换 UPS。

![断电那一刻要不要动开关，决定了 UPS 的转换间隙](assets/02-ups-generator/fig-02.svg)

### 1.3 旁路节能模式：用转换间隙换效率

双变换 UPS 往往还有一到两种「高效常态模式」。WP 1 描述了两种 [[1]](https://download.se.com/files?p_Doc_Ref=SPD_SADE-5TNM3Y_EN)：

- 旁路常态模式（各厂商常称 ECO 模式）：负载经静态旁路开关直接由市电供电，整流器只以小功率给电池充电，逆变器待命。断电时要先检测、断开旁路开关、启动逆变器，通常需要将近 10 ms，分类退化为 VFD-SS-31；
- PFC 旁路常态模式：主功率仍走旁路，但逆变器保持在线，向输入侧补偿电流，使输入电流为正弦且功率因数高；因为逆变器一直在工作，断电时没有中断，分类为 VFD-SS-11，转换时间回到 0 ms。

WP 1 还指出，几乎所有提供高效常态模式的 UPS 都会在高效模式与标准常态模式之间自动切换。这意味着同一台 UPS 在不同时刻的分类不同。巡检时看到的「在线」状态，不代表雷雨季节的那一刻它仍在在线模式。ECO 模式的效率收益（UPS 损耗下降几个百分点）和切换不及时的风险，FAC-01 第 1.3 节已经用 WP 157 的数据讲过，这里不重复。

### 1.4 UPS 自己也会坏：整流器与 STS 往返切换

UPS 被当作保护设备，它自己的失效容易被忽略。Azure 2023 年 9 月 East US 的复盘给了一个具体的序列 [[15]](https://azure.status.microsoft/en-us/status/history/?trackingId=2LZ0-3DG)：一台主 UPS 的整流器故障，下游三台 STS 按设计切到冗余 UPS；随后主 UPS 以降级状态短暂恢复，STS 在 5 秒的回切延时后切回主 UPS，主 UPS 无法承担全部负载，完全失效。这时 STS 本该再切回冗余 UPS，但它有一段逻辑：短时间内多次往返切换时要错开动作，这段逻辑挡住了第三次切换，数据中心内一部分规模单元（scale unit）在 07:24 UTC 断电 1.9 秒。复盘写明，这种短时间内在降级 UPS 之间来回切换的场景，设计时没有考虑到。

1.9 秒在供电侧很短，在服务侧却足以让主机重启。这次事件后续的影响主要来自主机启动环节的 BIOS 缺陷，属于软件与固件范畴；对本篇的意义在于，UPS 与 STS 之间的切换逻辑是一个独立的失效来源，它与电池是否充足无关。

对 SRE 来说，UPS 的工作状态可以从 SNMP 读到。RFC 1628 定义的 UPS-MIB 里，`upsOutputSource` 给出当前输出来自哪里，取值包括 `normal(3)`、`bypass(4)`、`battery(5)`；`upsSecondsOnBattery` 给出切到电池以后经过的秒数；`upsEstimatedMinutesRemaining` 给出按当前负载估算的剩余分钟数，市电正常时它表示「如果现在断电」能撑多久 [[16]](https://www.rfc-editor.org/rfc/rfc1628)。

```bash
# poll one UPS through the standard UPS-MIB (RFC 1628); community and host from env
snmpget -v2c -c "$UPS_COMMUNITY" "$UPS_HOST" \
  UPS-MIB::upsOutputSource.0 \
  UPS-MIB::upsBatteryStatus.0 \
  UPS-MIB::upsSecondsOnBattery.0 \
  UPS-MIB::upsEstimatedMinutesRemaining.0
```

读法：`upsOutputSource` 为 `bypass` 时，负载正直接挂在市电上，断电时要靠旁路断开与逆变器启动；为 `battery` 且 `upsSecondsOnBattery` 超过柴发接力预算（第 4 章）时，接力已经出了问题；`upsBatteryStatus` 为 `batteryLow(3)` 表示剩余时间已低于设定的低电量阈值。厂商 MIB 往往还有更细的字段，但这四个是跨厂商都能读的公共部分。`upsEstimatedMinutesRemaining` 是 UPS 自己的估算，第 2 章会说明为什么它在老化电池上偏乐观。

## 第 2 章 · 电池：标称时长为什么撑不到

FAC-01 讲到 Cloudflare 2023 年 PDX-04 事故时提过一组数字：设施的 UPS 电池按说能撑约 10 分钟，Cloudflare 从自己设备的失效情况看，4 分钟后电池就开始失效 [[17]](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)；复盘另写 11:44 到 12:01 之间柴发没有完全重启、UPS 电池耗尽，全部客户失电。前两句写在复盘题为「Informed Speculation On What Happened Next」、注明尚未得到运营商确认的一节里，「约 10 分钟」是「按说」，不是复盘给出的设计值。复盘没有给出电池提前失效的原因。本章给出电池时长打折的三个公开机制：放电倍率、老化与温度、串联结构。哪一个在 PDX-04 起了作用，复盘没写，本篇不做推断。

### 2.1 能量与功率：放得越快，放出越少

WP 229 用一个例子区分能量和功率：电池系统以 100 V、10 A 输出，能带 1,000 W 负载；以 1,000 W 供电 6 分钟（0.1 小时），放出 100 Wh 能量 [[5]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-A5AJXY_EN)。如果电池能放出的能量是固定的，时长就等于能量除以功率。铅酸电池不是这样。

CSB 的 HRL 12390W 是一款面向大倍率 UPS 放电设计的 12 V 铅酸电池，数据手册给出了 25 ℃、放到 1.67 V/单体（即每块 10.02 V）时的恒功率放电表：5 分钟放完对应每块 4197 W，10 分钟 3141 W，15 分钟 2483 W，30 分钟 1545 W，60 分钟 906 W，90 分钟 663 W [[2]](https://csb-battery.com/wp-content/uploads/2024/07/CSB-Datasheet-HRL12390W-%E2%80%93-053124.pdf)。乘上时间，得到每种放电速度下实际放出的能量：

```text
== 1. Energy per 12 V block by discharge time (CSB HRL 12390W, 1.67 VPC, 25 C)
    5 min @  4197 W ->   349.8 Wh  ( 35.2% of 90-min energy)
   10 min @  3141 W ->   523.5 Wh  ( 52.6% of 90-min energy)
   15 min @  2483 W ->   620.8 Wh  ( 62.4% of 90-min energy)
   30 min @  1545 W ->   772.5 Wh  ( 77.7% of 90-min energy)
   60 min @   906 W ->   906.0 Wh  ( 91.1% of 90-min energy)
   90 min @   663 W ->   994.5 Wh  (100.0% of 90-min energy)
  fitted exponent 5..60 min: k = 1.62
  fitted exponent 30..90 min: k = 1.30
```

5 分钟放完只放出 349.8 Wh，是 90 分钟放完时 994.5 Wh 的 35.2%；10 分钟放完是 52.6%。UPS 电池的设计时长多在 5–10 分钟，WP 229 也写道，UPS 应用需要电池在 5–10 分钟内提供大功率 [[5]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-A5AJXY_EN)。这正是放电曲线最陡的一段。

![5 分钟放完，只拿得到 90 分钟放电量的 35.2%](assets/02-ups-generator/fig-03.svg)

描述这种现象的经典公式是 Peukert 定律。Wilhelm Peukert 在 1897 年提出，恒流放电时间 $`t = H\,(C/(IH))^{k}`$，其中 $`H`$ 是额定放电时间、$`C`$ 是额定容量、$`I`$ 是实际电流、$`k`$ 是 Peukert 常数；铅酸电池的 $`k`$ 通常在 1.1–1.3 之间，阀控 AGM 电池一般在 1.05–1.15 [[3]](https://en.wikipedia.org/wiki/Peukert%27s_law)。把同样的幂律形式套在恒功率表上，$`t \propto P^{-k}`$，可以从两个表点反解出

$$k = \frac{\ln(t_2/t_1)}{\ln(P_1/P_2)}$$

脚本算出的结果是：30–90 分钟区间 $`k \approx 1.30`$，落在常被引用的范围上沿；5–60 分钟区间 $`k \approx 1.62`$。这是恒功率口径：放电越快端电压越低、电流越大，它比 Peukert 原本的恒流口径偏大；用同一份手册的恒流放电表按 $`t \propto I^{-k}`$ 计算，30–90 分钟区间 $`k \approx 1.24`$，5–60 分钟区间 $`k \approx 1.50`$。HRL 12390W 本身就是 AGM 阀控电池，无论哪种口径，UPS 关心的分钟级区间都与 AGM 常被引用的 1.05–1.15 相差很远。同一个维基条目也写明，Peukert 方程不考虑温度，只在恒流、恒温放电时才能较准确地预测电量，放电电流很大时，实际电池放出的电量比固定指数预测的还少 [[3]](https://en.wikipedia.org/wiki/Peukert%27s_law)。

结论很直接：估算 UPS 电池时长，用厂商在目标终止电压下的恒功率或恒流放电表做插值，不要拿 20 小时率的 Ah 容量去除负载功率，也不要套用一个从小倍率测出来的 $`k`$。第 4 章的算例就是在这张表上做对数插值。

### 2.2 铅酸与锂电：功率型电芯和能量型电芯

数据中心 UPS 长期用阀控铅酸电池（VRLA），锂离子电池近年进入这个市场。WP 229（Rev 1）把两者放在同一个 1 MW、6 分钟后备的算例里比较 [[5]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-A5AJXY_EN)：

- VRLA：日历寿命 5 年，使用寿命 4 年，占地 5.4 m²，重量 11,340 kg，按 UPS 10 年寿命要在第 4 年和第 8 年各换一次电池；
- 锂离子（LMO/NMC）：日历寿命 17 年，使用寿命 12 年，占地 2.2 m²，重量 2,767 kg，10 年内不需要更换。

按这组假设，锂电的使用寿命是 VRLA 的 3 倍（12 年对 4 年），占地约为 41%，重量约为 24%。

WP 229 区分了两个寿命口径：使用寿命是在特定应用的实际运行条件下、容量降到 80% 之前的估计寿命，因而波动很大；日历寿命是在 25 ℃ 下一直浮充、从不停电时的估计寿命。它给出的一般范围是 VRLA 使用寿命 3–6 年，锂电可以超过 10 年，但锂电的这个数字来自加速寿命测试，实际使用寿命的现场数据还要几年才有。

![同样 1 MW、6 分钟，锂电使用寿命约为铅酸的 3 倍](assets/02-ups-generator/fig-04.svg)

另一个区别与第 2.1 节直接相关。WP 229 写道，锂电可以做成功率型电芯：在 UPS 应用中提供 1–2 分钟满载时长，同时放出约 80% 的电池能量；也可以做成能量型电芯，提供同样的功率和时长，只放出 10%–30% 的能量。铅酸电池的化学体系只允许它做成能量型 [[5]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-A5AJXY_EN)。换句话说，铅酸电池为了在 5–10 分钟内放出足够功率，能量上是超配的，第 2.1 节的 35.2% 就是这种超配的另一面。

锂电的新增风险是热失控。UL 9540A 是美国和加拿大用于评估电池储能系统热失控火灾蔓延的国家标准，按电芯、模组、单元、安装四级测试，NFPA 855 在大尺度火灾测试上明确引用的共识标准只有它 [[18]](https://www.ul.com/services/ul-9540a-test-method)。锂电池起火与灭火的工程问题留给 FAC-09，本篇只关心它对后备时长和寿命的影响。

### 2.3 老化、温度与串联：时长在不知不觉中缩水

电池的后备时长会随时间下降，而 UPS 面板上的估算值未必跟得上。三个机制叠加：

- 老化：Vertiv 的电池维护手册写道，IEEE 450（排气式铅酸）与 IEEE 1188（阀控铅酸）都建议在容量低于厂商额定的 80% 时更换电池，更换最长不超过一年；容量比上次测试下降超过 10%，或低于额定的 90%，就视为出现退化 [[4]](https://www.vertiv.com/globalassets/shared/ups-battery-maintenance-solutions-ebook-chapter-1-4-0.pdf)。IEEE 1188 的新版 IEEE 1188-2025 于 2025 年 12 月获批、2026 年 10 月出版，取代 1188-2005，范围包括维护、测试计划、测试方法，以及判断何时更换的指导；Vertiv 手册成书于 2017 年，上面的 80% 更换线出自旧版，新版是否沿用本篇没有核对 [[19]](https://standards.ieee.org/ieee/1188/11656/)。
- 温度：WP 229 给出的经验规则是，无论 VRLA 还是锂电，平均环境温度每升高 8–10 ℃，使用寿命减半 [[5]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-A5AJXY_EN)。按这个规则，25 ℃ 下使用寿命 4 年的 VRLA，长期在 35 ℃ 运行时只剩 1.7–2.0 年；锂电从 12 年降到 5.0–6.0 年。WP 229 还提醒，放电过程中电芯内部会升温，VRLA 的放电温升通常要限制在 10 ℃ 以内。
- 串联：一组 UPS 电池由几十块电池串联成一串，再由多串并联。Vertiv 手册用节日彩灯打比方：一个灯泡坏了，整串都受影响；加一串电池能提供一些保护，但如果其中一串有坏电池、两串之间的连接又不良，负载仍然会掉 [[4]](https://www.vertiv.com/globalassets/shared/ups-battery-maintenance-solutions-ebook-chapter-1-4-0.pdf)。

测试方法上有两种取向。内阻（ohmic）测试快、不放电，适合频繁做；容量测试要真的放电，慢而贵。Vertiv 手册引用了美国电力研究院（EPRI）的结论：内阻测量能反映内部退化，但不能绝对证明电池的容量，只有容量测试能确定总容量 [[4]](https://www.vertiv.com/globalassets/shared/ups-battery-maintenance-solutions-ebook-chapter-1-4-0.pdf)。对后备时长有要求的系统，实用的组合是用内阻和浮充电流做持续趋势监测，用容量测试定期校准，并以「容量 80%」时的后备时长作为设计与告警的依据。

第 2.1 节到第 2.3 节合在一起，解释了标称时长与实际时长之间的差距：标称值通常对应新电池、25 ℃、厂商表上的某个功率点，现场的电池可能已经老化、在更高温度下运行、其中一串有一块坏电池，负载功率也可能高于设计时的估计。第 4.1 节把这几个因素放进同一个算例。

## 第 3 章 · 柴发：多快能带载、能跑多久、为什么接不上

柴发的指标可以分成三组：多快能带上负载（秒级），能连续跑多久（小时级到天级），以及多台柴发之间怎样协同。三组指标各有标准可查，公开事故大多出在第三组。

### 3.1 启动到带载：NFPA 110 的 Level、Class 与 Type

NFPA 110 是美国应急与备用电源系统的标准。Rehlko 的解读白皮书把它的分类概括为三个维度 [[6]](https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf)：

- Level：按负载失效的后果分级，Level 1 用于失效会导致人员伤亡的场合，Level 2 用于对生命安全不那么关键的负载。NFPA 110 本身不规定哪些应用属于 Level 1 或 Level 2，由当地主管机构（AHJ）判断；不在 NFPA 110 范围内的应用归为「可选备用」，由美国国家电气规范（NEC）第 702 条覆盖。
- Class：不补油情况下以额定满出力运行的最短小时数，例如 Class 2 是 2 小时，Class 6 是 6 小时，Class 48 是 48 小时。
- Type：断电后多少秒内恢复供电，Type U 基本不间断（即 UPS），Type 10 是 10 秒，Type 60 是 60 秒，Type 120 是 120 秒，Type M 为手动、不限时。

白皮书写道，被定义为 Level 1、Type 10 的应急电源要求 10 秒：从检测到市电失去、柴发启动到负载转换，全部在 10 秒内完成，不论系统大小。为了避免短暂的电压扰动引起误启动，转换前通常有 1–3 秒的确认延时，留给启动和带载的时间就更少了；延时 3 秒时剩 7 秒 [[6]](https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf)。

数据中心的 IT 负载一般不是生命安全负载，是否适用 NFPA 110 以及适用哪一级，取决于当地主管机构。本篇把 Type 10 的 10 秒当作一个公开、可引用的量级：一台柴发从静止到带上负载，能做到十秒左右。Cat 3516 的规格书写明，这款机组能一次接受 100% 的阶跃负载，并满足 NFPA 110 的其他加载要求 [[10]](https://emc.cat.com/pubdirect.ashx?media_string_id=SS-9599243-1000006026-062.pdf)。

### 3.2 分步加载：柴发不是无穷大电源

市电对单个数据中心来说近似无穷大电源，柴发不是。Cummins 的瞬态性能白皮书写道，突加负载时柴发的频率和电压会下跌，下跌幅度和恢复时间是选型的关键指标 [[8]](https://mart.cummins.com/imagelibrary/data/assetfiles/0058623.pdf)。ISO 8528-5:2018 按发动机在额定功率下的平均有效压力（BMEP）规定突加负载的参考值，共五个功率级，因而最多分六步加载；卸载则一律按一次卸掉 100% 负载考核。

白皮书按 ISO 8528-5:2018 第 16 章整理了各等级对应的典型限值，以柴油机组为例：G2 级突加负载时频率下跌不超过 10%、5 秒内恢复，电压下跌不超过 20%、6 秒内恢复；G3 级频率下跌不超过 7%、3 秒内恢复，电压下跌不超过 15%、4 秒内恢复 [[8]](https://mart.cummins.com/imagelibrary/data/assetfiles/0058623.pdf)。这些秒数解释了为什么接力要分步：每一步加载以后，要等频率和电压回到稳态带内，下一步才能加上去。

对 UPS 来说，柴发输出在加载瞬间的频率和电压波动，也是它判断「柴发是否可用」的输入。FAC-01 第 5.1 节讲的 AWS 2012 年事故里，切换设备认为发电机电压不稳定而拒绝接载，整改之一就是放宽判断切到发电机时允许的电能质量容差 [[20]](https://aws.amazon.com/message/67457/)。判据太严，柴发接不上；判据太松，不稳定的电源会被接到负载上。这个阈值是接力设计里最难测的一项。

### 3.3 并机：N+1 台柴发与一个控制器

单台柴发的容量有限，数兆瓦以上的机房通常把多台柴发并到一条母线上。Cummins 的两份并机白皮书描述了并机的步骤和风险 [[21]](https://mart.cummins.com/imagelibrary/data/assetfiles/0056622.pdf)[[7]](https://mart.cummins.com/imagelibrary/data/assetfiles/0056567.pdf)：

- 同步：两台机组并联前，输出电压的幅值、频率和相位都要一致，相位差会在两个电源之间形成电位差；
- 首台合闸：在一条没电的母线（死母线）上，只能有一台机组先合闸，机组之间要做「首台启动仲裁」，防止多台不同步的机组同时合到同一条母线上；
- 其余并入：随机接入式并机中，第一台达到额定转速和电压的机组先合闸，其余机组主动同步后依次并入，Cummins 认为这是最可靠、在关键场合最常用的方式。

Cummins Power Topic #5590 对控制结构的意见很明确：依赖一台主控制器发出启动和合闸信号的并机系统，等于把一个故障点换成了两个，主控制器和它与机组之间的通信链路各是一个单点。启动、母线电压检测、同步和合闸这些关键功能，宜由每台机组自己的控制器分别执行；启动信号由感知市电失去的转换开关直接发给机组，经过主控制器转发只增加一种失效模式 [[7]](https://mart.cummins.com/imagelibrary/data/assetfiles/0056567.pdf)。

同一份白皮书还写道，美国国家电气规范要求应急负载在市电失去后 10 秒内得到供电，而 10 秒不足以让多台机组启动、同步并合闸，因此每台机组都要大到能单独承担全部应急负载 [[7]](https://mart.cummins.com/imagelibrary/data/assetfiles/0056567.pdf)。另一份白皮书补充，有的厂商无法保证在 10 秒内完成并机，老旧的大型发动机通常启动更慢 [[21]](https://mart.cummins.com/imagelibrary/data/assetfiles/0056622.pdf)。这就是第 4.2 节的示意时间线里，并机和分步加载被放在 10 秒之后的原因：数据中心的全部 IT 负载转到柴发上，量级是几十秒，不是 10 秒。

![启动与并机集中在一处控制，N+1 台柴发就共用一个单点](assets/02-ups-generator/fig-06.svg)

这张图里标红的三处，在公开复盘里都出过问题：AWS 2011 年 EU West 的一台 PLC 没有把一部分发电机并网，复盘的初步判断是它检测到的一次大接地故障让它没能完成任务，当时仍在与供应商确认 [[22]](https://aws.amazon.com/message/2329B7/)，FAC-01 第 5.2 节有完整经过；Google Cloud 2026 年 europe-west2-b 的主备 PLC 运行同一套逻辑、共用同一组上游电压传感，两台都判断市电正常 [[11]](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj)；Azure 2026 年 West US 的柴发按设计启动了，控制系统里的级联故障阻止了负载自动转到柴发 [[12]](https://azure.status.microsoft/en-us/status/history/?trackingId=_SVS-5_G)。后两起见第 5 章。

Cummins 也给出了兜底：关键场合要有预先写好的手动操作序列，让值守人员能手动启动机组、发起同步、合上并机断路器；手动模式下保护功能仍然有效，机组与母线相位不一致时控制器不会让断路器合闸 [[7]](https://mart.cummins.com/imagelibrary/data/assetfiles/0056567.pdf)。手动序列能否在 UPS 电池放完之前做完，是第 4.2 节要算的事。

### 3.4 额定：备用、基本与持续

柴发铭牌上的功率要看是哪一种额定。Tier 标准第 3.3 节引用 ISO 8528-1 的三种主要额定 [[9]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)：

- 持续额定（Continuous）：可以在额定功率下无限时长运行；
- 基本额定（Prime）：在额定功率下只能运行有限时长，按 ISO 8528-1 降额到 70% 才能无限时长运行，厂商另行认证的无限时长出力也可以采用；
- 备用额定（Standby）：按定义有年运行小时数限制，不满足 Tier 对连续运行的要求，除非厂商另行认证某个降低后的无限时长出力。

Tier 标准第 2.5 节把现场发电视为数据中心的主电源，市电只是经济上的替代来源，市电中断是预期中的运行状况；现场发电要在市电失去时自动启动并带载，Tier III、IV 的柴发在 N 负载下不能有连续运行时数限制 [[9]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。它也写明，排放法规对年运行小时的限制不影响这条连续运行要求。

Cat 3516 规格书给出的备用额定定义可以作对照：在市电中断期间以变化的负载输出，平均出力为备用额定的 70%，典型运行时间每年 200 小时，最多每年 500 小时 [[10]](https://emc.cat.com/pubdirect.ashx?media_string_id=SS-9599243-1000006026-062.pdf)。选型时如果只看铭牌千瓦数、不看额定类型，同样 1,600 kW 的机组，能计入 Tier III 容量的出力可能差 30%。第 4.4 节给出台数上的差别。

![同样 1,600 kW 的机组，按基本额定选型要多装 2 台](assets/02-ups-generator/fig-05.svg)

### 3.5 燃料：储量、品质与补给

燃料决定柴发能跑多久。Tier 标准对四个等级都要求现场储存 12 小时的燃料，Tier II 及以上写明是供 N 容量运行 12 小时 [[9]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。NFPA 110 的 Class 是另一种表述：不补油情况下以额定满出力运行的小时数 [[6]](https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf)。Rehlko 的白皮书提醒，偏远地区的燃料送达需要更长时间，储罐容量要考虑补给的交付周期 [[6]](https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf)。长时间停电时，储油小时数之外还要看补油合同、运输路线和道路是否可通行，这部分属于外部灾害与选址的问题，见 FAC-10。

燃料存得住，还要用得上。Caterpillar 的发动机油液建议（SEBU6251-17）对柴油储存给出了一组做法 [[23]](https://caterpillar.scene7.com/is/content/Caterpillar/C10419422)：

- 每周从储罐排出水和沉积物，加油前也要排一次；
- 每 3 个月或怀疑有问题时，对储罐燃料做全项分析，不合格时处理燃料、清洗储罐或换新油；
- 定期检测微生物污染；
- 储存几个月后才用的燃料，可以用加速老化试验预测稳定性：多数馏分燃料在 80 ℃ 下老化 7 天，可以模拟常温储存 4–8 个月；
- 运行时间少的发动机，例如备用发电机组，不用生物柴油，或在接受一定风险的前提下把掺混比例限制在 B5 以内。

### 3.6 带载测试与湿堆积：测试本身的取舍

柴发平时不运行，只有测试能证明它能接载。Rehlko 的 NFPA 110 白皮书写道，应急电源系统安装后要做现场验收测试和 2 小时带载测试；投运以后每周巡检、每月做带载测试；Level 1 系统每 36 个月做一次延长测试，时长按 Class 确定，最长可能运行 4 小时 [[6]](https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf)。

月度测试的负载大小有讲究。Rehlko 另一份白皮书解释了湿堆积（wet stacking）：柴发长时间在低于 30% 容量下运行时，燃烧室温度不够，燃料燃烧不完全，未燃燃料积在排气系统里，时间长了会污染喷油器、加速气门导管磨损、损伤活塞和缸套 [[24]](https://www.powersystems.rehlko.com/sea/wp-content/uploads/rehlko-g26-41_benefits-of-no-load-exercising-for-diesel-generators.pdf)。NFPA 110 的月度试运行要求连续 30 分钟，负载为额定的 30%，或者达到厂商规定的最低排气温度。负载不够时要接负载箱，白皮书举的例子是，一台 3250 kW 机组每月带载运行 30 分钟，一年要烧约 1,913 L 柴油；这份白皮书本身的主张是，按 Rehlko KD 系列的测试和现场经验，部分新型机组可以每月空载试运行、每年做一次带载测试 [[24]](https://www.powersystems.rehlko.com/sea/wp-content/uploads/rehlko-g26-41_benefits-of-no-load-exercising-for-diesel-generators.pdf)。

测试的另一面是，它会把设施暂时放进非常规的运行方式。Google Cloud 2026 年 europe-west2 的复盘写明，10 月 14 日的季度柴发带载测试发现了问题，为了修复，B 路进线断路器被打开，设施进入单路运行的维护状态，6 天后 A 路外部电缆故障，触发了第 5.1 节的事故 [[11]](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj)。测试发现问题是测试的目的；修复期间冗余退化，要按 FAC-12 的维护窗口流程管理。AWS 2012 年事故的复盘则说明另一件事：出故障的发电机投运时通过了约 8 小时带载测试，事故前一个多月做过满载切换测试，平时每周测试，仍然在真实的电网扰动下没有接上 [[20]](https://aws.amazon.com/message/67457/)。测试证明的是测试条件下的接力，不覆盖所有电网扰动的形态。

## 第 4 章 · 可复算算例：电池组配置、接力预算与燃料储量

本章所有数字都来自 `calc/02.py`，运行 `python3 calc/02.py` 可复现。标注「示意」的参数是假设值，用来演示算法，不代表任何设备或设施的实测。

### 4.1 电池组配几串，老化和断串以后剩几分钟

示意参数：UPS 输出 1,000 kW，逆变效率 96%，所以电池要提供 $`1000 / 0.96 = 1041.7`$ kW 直流功率；每串 40 块 HRL 12390W；目标后备时间 10 分钟。老化按 Vertiv 手册的更换线取健康度 80%，并近似为同样时长下出力打八折（真实老化曲线以厂商数据为准）。每块电池需要承担的功率是

$$P_{\text{block}} = \frac{P_{\text{DC}}}{n_{\text{string}} \cdot n_{\text{block}} \cdot h}$$

其中 $`h`$ 是健康度。在恒功率表上做对数插值，就得到时长：

```text
== 2. String sizing (illustrative: 1,000 kW UPS output, inverter 96%, 40 blocks/string)
  DC power from battery = 1041.7 kW
  strings for 10 min, new battery: 9
  strings for 10 min at 80% health: 11
  11 strings, new, full load: 2367 W/block -> 16.1 min
  11 strings, 80% health, full load: 2959 W/block -> 11.1 min
  11 strings, new, one string open: 2604 W/block -> 13.8 min
  11 strings, 80% health, one string open: 3255 W/block -> 9.3 min
  11 strings, new, half load: 1184 W/block -> 42.4 min
  half load / full load runtime = 2.6x
```

读法：只按新电池算，9 串够 10 分钟；按 80% 健康度算要 11 串。11 串新电池满载能撑 16.1 分钟，老化到 80% 时是 11.1 分钟，仍在目标之上；如果再有一串因为一块坏电池或一处连接不良而断开，剩下 10 串在老化状态下只有 9.3 分钟，低于 10 分钟的目标。同一组新电池带半载时是 42.4 分钟，约为满载 16.1 分钟的 2.6 倍：负载减半，每块电池的放电功率落到表上更平缓的一段。

这个算例对运维有两个含义。第一，UPS 面板上的剩余时间估算如果没有跟着容量测试校准，在老化电池上会偏乐观，因为它的模型通常建立在新电池的放电曲线上（这是推断，具体取决于厂商实现）。第二，「断一串」的影响取决于并联串数，串数越少，断一串损失的比例越大；只有 2 串时断一串，剩下一串的每块电池要承担双倍功率：按同一张放电表，原本 30 分钟的工作点只剩约 10.3 分钟，原本 15 分钟的工作点只剩约 2.7 分钟，时长损失远超一半。

![按 80% 健康度配 11 串，老化后再断一串就跌破 10 分钟](assets/02-ups-generator/fig-07.svg)

### 4.2 接力预算：自动 38 秒，人工几分钟

把第 3 章的几个时间串起来，就是 UPS 电池要覆盖的接力预算。Google Cloud 2026 年的复盘把 UPS 的职责写得很清楚：约 5 分钟的电池后备，用来保证 PLC 检测市电欠压、启动柴发、同步柴发、转移站点负载期间不间断运行 [[11]](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj)。示意时间线如下：

```text
== 4. Relay budget (illustrative automatic sequence)
  detect 3 s + start 10 s + sync 5 s + 4 steps x 5 s = 38 s
  share of a 5-min UPS: 12.7%
  share of a 10-min UPS: 6.3%
```

确认延时 3 s 取 Rehlko 给出的 1–3 s 上限 [[6]](https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf)，启动 10 s 对应 Type 10 的量级，并机 5 s 和每步 5 s 是示意值，量级参照第 3.2 节 G2、G3 等级 3–6 s 的恢复时间 [[8]](https://mart.cummins.com/imagelibrary/data/assetfiles/0058623.pdf)。自动接力全程 38 s，只用掉 5 分钟电池的 12.7%、10 分钟电池的 6.3%。

如果自动接力一切正常，电池只需要几十秒。设计上仍然留几分钟，是给两类情况：自动序列中某一步重试，以及自动序列失败后由人工完成。公开复盘里的数字说明了后一种情况有多紧：

```text
  minutes from source loss to load loss in public reports:
    AWS 2012 (19:57 -> 20:04): 7 min
    Cloudflare 2023 (~11:40 -> 11:44): 4 min (batteries said to last ~10 min)
    Azure West US 2026 (07:54 -> 07:58): 4 min
    Google europe-west2 2026 (06:53 -> 07:00): 7 min
```

这些数字是复盘时间戳之差，口径并不完全相同：AWS 2012 是第二次市电失去到服务器开始掉电 [[20]](https://aws.amazon.com/message/67457/)；Cloudflare 2023 是约 11:40 的接地故障到 Cloudflare 自己的路由器离线，复盘写的是电池在约 4 分钟后开始失效，接地故障时刻与电池时长都出自复盘注明未获运营商确认的推测一节 [[17]](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)；Azure 2026 是变压器故障到用户开始受影响 [[12]](https://azure.status.microsoft/en-us/status/history/?trackingId=_SVS-5_G)；Google 2026 是电力扰动到影响开始 [[11]](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj)。共同点是，四起事故都没有在 4–7 分钟内完成接力；AWS 2012、Cloudflare 2023 与 Google 2026 的复盘写到了现场人员在这段时间里的处置，Azure 2026 的复盘没有写。

AWS 2012 与 Google 2026 两份复盘的整改项都落在同一件事上：让人工处置在电池时长之内可完成。AWS 2012 年扩大了现场 7×24 工程人员，确保必要时能在 UPS 放完之前手动切到发电机 [[20]](https://aws.amazon.com/message/67457/)；Google 2026 年更新了应急操作规程，加入在 UPS 电池时长内手动恢复市电、手动重启柴发、手动转换到其他市电的步骤，并要求现场团队每个班次演练两次 [[11]](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj)。把这些整改反过来读，就是一条可检查的要求：人工接力的实测时长，要短于电池在老化状态下的时长，第 6 章 Runbook 把它列为一项。

### 4.3 燃料：存多少、烧多快

Cat 3516 规格书（1600 ekW / 2000 kVA、50 Hz、备用额定、低油耗版本）给出了四个负载点的油耗 [[10]](https://emc.cat.com/pubdirect.ashx?media_string_id=SS-9599243-1000006026-062.pdf)。示意站点：10 MW 负载由 8 台这样的机组平均分担（N = 7，再加 1 台冗余），负载点之间线性插值。规格书对备用额定的定义是平均出力为备用额定的 70%，按第 3.4 节它也不能直接计入 Tier III 容量，这里只借它的油耗曲线估算储油量级：

```text
== 5. Fuel (Cat 3516 1600 ekW standby, illustrative 10 MW site)
  25% load: 132.1 L/h = 0.330 L/kWh
  50% load: 226.0 L/h = 0.282 L/kWh
  75% load: 317.5 L/h = 0.265 L/kWh
  100% load: 420.9 L/h = 0.263 L/kWh
  8 units: 78.1% each, 330.4 L/h each, site 2643 L/h
  7 units: 89.3% each, 376.6 L/h each, site 2636 L/h
  12 h at 8 units: 31,721 L
  24 h at 8 units: 63,442 L
  48 h at 8 units: 126,883 L
```

三点读法。第一，8 台各带 78.1% 时站点每小时烧 2643 L，按 Tier 的 12 小时储油要求是 31,721 L，约 3.2 万升；48 小时是 126,883 L。第二，坏掉一台、剩 7 台各带 89.3% 时，站点油耗是 2636 L/h，几乎不变：在较高负载率区间，油耗主要由总发电量决定，储油量按负载和小时数算，与台数关系不大。第三，单台在 25% 负载时每 kWh 耗油 0.330 L，满载时 0.263 L，75% 负载时 0.265 L；75%–100% 之间几乎不变，轻载时既费油，又落在第 3.6 节的湿堆积区间。轻载时减少运行台数能让每台回到较高负载率，前提是剩下的台数仍满足 N+1。

![10 MW 负载在柴发上跑 12 小时，要 3.2 万升柴油](assets/02-ups-generator/fig-08.svg)

### 4.4 额定类型与台数

沿用 10 MW、单台 1,600 kW、N+1 的示意场景，按第 3.4 节 Tier 标准的口径计算台数：

```text
== 6. Generator rating vs unit count (illustrative 10 MW, 1,600 kW units, N+1)
  continuous (100%): 1,600 kW counted per unit, N = 7, N+1 = 8
  prime derated to 70%: 1,120 kW counted per unit, N = 9, N+1 = 10
```

持续额定的机组按铭牌计入，$`\lceil 10000/1600 \rceil = 7`$，加冗余共 8 台；基本额定的机组降到 70%，每台按 1,120 kW 计入，$`\lceil 10000/1120 \rceil = 9`$，共 10 台，多 2 台。备用额定的机组要看厂商认证的无限时长出力，没有认证时不能计入。这一步算错，Tier 评估时会发现柴发容量不足；更糟的情况是没人发现，直到一次持续几十小时的市电中断。

## 第 5 章 · 典型故障与公开事故：电池没撑住，柴发没接上

本章的复盘覆盖了接力链上的不同环节：启动判据（Google 2026）、转换控制（Azure 2026）、电池本身（Azure 2024），以及 FAC-01 已经讲过的切换判据（AWS 2012）与保护动作（Cloudflare 2023），另加一起反复放电导致数据丢失的旧事故（Google 2015）。下面每个案例只写复盘原文明确写到的内容，推断会标明。

![四份复盘里，从失电到掉电只隔了 4–7 分钟](assets/02-ups-generator/fig-09.svg)

### 5.1 【公开事故】Google Cloud europe-west2-b，2026-10-20：PLC 认为市电还在

复盘原文 [[11]](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj) 交代了设施背景：承载 europe-west2-b 的英国机房采用 2N 市电架构，每个关键负载都有完全重复的供电路径，后面是一组高压柴发，由主备冗余的 PLC 管理；主市电通过 A、B 两路独立进线接入，另有一路备用市电，用于维护或紧急情况下手动切换整个园区；UPS 电池提供约 5 分钟的自主运行时间，覆盖 PLC 检测欠压、启动柴发、同步并转移负载的过程。

事故之前，设施已处于临时的单路（1N）维护状态：10 月 14 日季度柴发带载测试发现问题，B 路进线断路器被打开以便修复，A 路单独承担全部关键负载。10 月 20 日 06:53（英国夏令时），A 路因设施外部的地下电缆故障失电。

根因在 PLC 的判据。PLC 的欠压传感接在两路进线断路器的上游（线路侧），程序只检查线路侧是否有电压，不同时检查断路器位置。B 路断路器虽然断开，上游仍然带电，主备两台 PLC 运行同一套逻辑、共用同一组上游传感器，都判断有一路健康的市电可用，于是没有向柴发发出启动命令。现场团队尝试通过 PLC 远程转移负载，被同一个电压读数闭锁。团队判断远程操作来不及在电池放完之前完成，改为把设施切到备用市电，负载在这个过程中随着电池耗尽而失电。

时间线：06:53 失电，07:00 影响开始，主机、本地存储和网络汇聚设备掉电；07:04 自动监控告警；07:54 备用市电恢复，开始给数据大厅送电；08:20 数据大厅恢复市电。随后因为大量存储设备非正常关机，响应人员选择先等待存储恢复，再逐步放回流量，主要影响在 6 小时 8 分钟内解除，13:08 时 99.5% 的虚拟机恢复。整改项包括：重新配置 PLC，使其同时校验欠压和断路器位置；在 UPS 电池计时器之内通过 PLC 信号自动启动柴发的全负载转换测试；与设施供应商一起做 PLC 代码审查和多故障场景下的韧性评估；在拓扑和 PLC 厂商相同的其他站点核查配置；冻结类似拓扑站点的计划维护，并对标准设计之外的配置变更提高审批级别。

对本篇的意义：柴发、UPS、备用市电都在，失守的是「何时启动柴发」的判据，而主备 PLC 共用传感器和逻辑，冗余没有起作用。从 06:53 到 07:00 是 7 分钟，人工判断、尝试远程操作、改走备用市电，都要在这几分钟里完成；从失电到数据大厅恢复市电（08:20）是 87 分钟。维护状态下的单路运行把一个潜伏的传感接线问题变成了触发条件，这一点与 FAC-01 第 5.3 节 Cloudflare 的「一路市电加柴发」非常规运行方式相似。

### 5.2 【公开事故】Azure West US，2026-02-07：柴发启动了，负载没转过去

复盘原文 [[12]](https://azure.status.microsoft/en-us/status/history/?trackingId=_SVS-5_G) 写道：市电仍然在线，但一台现场变压器的电气故障导致数据中心失去市电。柴发按设计启动，控制系统内的一个级联故障阻止了负载从市电自动转到柴发，UPS 电池承担负载几分钟直到完全耗尽，用户最早在 07:58 UTC 受到影响。时间线写明，变压器故障发生在 07:54，各 UPS 电池撑了几分钟。

恢复分阶段进行：运维团队利用现场柴发给 IT 机柜恢复供电，09:31 时 90% 的机柜有电；一部分网络、存储和计算设备需要进一步排查电气控制系统才能送电，11:29 全部改由柴发供电。复盘写明，送电顺序有意放慢，一是避免影响已经恢复的部分，二是因为控制系统处于不一致的状态。之后的影响主要来自存储：六个存储单元中有两个恢复缓慢，19:05 存储恢复完成，计算节点 23:30 基本恢复，全部服务在 2 月 8 日 04:24 确认缓解；2 月 9 日 03:42 才切回市电。整改项第一条是对控制系统及相关部件做检查、重新配置和验证，使转柴发事件更可靠；第二条是重新评估供电恢复的先后顺序，把关键基础设施排在前面。

对本篇的意义：柴发按设计启动了，掉电出在转换控制这一环。复盘没有说明这个控制系统的冗余结构；把它读成第 3.3 节所说的集中控制单点，是本篇的推断。从 07:54 到 07:58 只有 4 分钟，从失电到 100% 柴发供电是 215 分钟。控制系统在故障后处于不一致状态，还拖慢了恢复，这说明手动操作序列要能在控制系统状态不可信的情况下执行。

### 5.3 【公开事故】Azure South Central US，2024-12-26：转柴发途中电池故障

复盘原文 [[13]](https://azure.status.microsoft/en-us/status/history/?trackingId=CNF4-N_0) 写道：18:40 UTC，一条埋地高压线路发生相对地短路，给数据中心供电的断路器跳开，市电失去。按设计，配电系统转到柴发，转换期间由 UPS 电池带载；受影响的三个数据大厅中有两个转换成功，第三个在转柴发途中出现 UPS 电池故障，负载在转换中掉电。复盘时间线把受影响数据大厅的失电记在 18:40 UTC，与市电失去是同一分钟；结合「转换途中掉载」，电池几乎没有提供后备时间，第 5 章开头的图里按 0 分钟记（时间线只精确到分钟）。

恢复时，安全评估先于送电，20:13 开始恢复；通过对故障 UPS 做旁路，在柴发上手动给 IT 负载重新送电，20:35 基础设施开始恢复，20:56 供电完全恢复。存储方面，一个标准存储单元下的多台网络交换机在断电后无法工作，靠备件替换和重新配置才恢复；计算方面，有一部分主机因启动过程中的竞态条件和一个引导程序缺陷恢复缓慢。事件在 12 月 27 日 19:30 宣布缓解。整改项包括：确认 UPS 电池健康后再把负载从柴发切回市电（已完成）；按全球电池标准和维护流程审视这次 UPS 电池故障的性质，以降低整个机群同类问题的风险。

对本篇的意义：这是第 5 章里唯一一起由设施 UPS 电池故障直接造成掉载的事故。电池只需要撑过柴发接力的几十秒，三个大厅里有一个没撑住；故障的具体形态（容量不足、单体失效还是连接问题）复盘没有披露，本篇不推断它与第 2.3 节哪一种机制对应。整改项把电池故障放回「全球电池标准和维护流程」里审视，说明它被当作机群级的问题处理。从 18:40 失电到 20:13 开始恢复是 93 分钟，这段时间先做安全评估；到 20:56 供电完全恢复共 136 分钟。电气故障后的恢复时间有一部分由安全评估决定，与电池时长无关。

### 5.4 【公开事故】三起旧事故里的电池：AWS 2012、Cloudflare 2023、Google 2015

AWS 2012 年 us-east-1 与 Cloudflare 2023 年 PDX-04 的完整经过见 FAC-01 第 5.1、5.3 节，这里只补与电池相关的部分。

- AWS us-east-1，2012-06-29：19:24 第一次市电失去时，发电机未能提供稳定电压，服务器靠 UPS 继续运行，不久市电恢复；19:57 市电第二次失去，这个机房再次没切到发电机，UPS 逐渐放完，20:04 服务器开始掉电 [[20]](https://aws.amazon.com/message/67457/)。复盘没有写第二次失电时电池是否已经充满。推断：两次失电相隔 33 分钟，第一次放电后电池未必充满，第二次的 7 分钟可能短于满充时的时长。
- Cloudflare PDX-04，2023-11-02：复盘在注明未获运营商确认的推测一节里写道，电池按说能撑约 10 分钟，这段时间本意是覆盖从断电到柴发自动启动之间的空档；Cloudflare 从自己设备的失效看，约 4 分钟后电池就开始失效 [[17]](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)。11:44 到 12:01 之间，柴发没有完全重启，UPS 电池耗尽，设施的全部用户失电。柴发为何要现场手动重启、夜班人手等经过见 FAC-01 第 5.3 节。
- Google Compute Engine europe-west1-b，2015-08-13：当地电网四次连续雷击，造成存储系统短暂失电；自动辅助系统很快恢复了供电，存储系统也设计了电池后备，但一部分最近写入的数据位于更容易受长时间或反复电池放电影响的存储系统上，最终永久丢失的数据不到该区持久磁盘空间的 0.000001% [[25]](https://status.cloud.google.com/incident/compute/15056)。整改项之一是继续升级硬件，提高瞬时断电期间缓存数据的保持能力。

反复放电值得单独核对：Google 2015 的复盘直接写到长时间或反复的电池放电，AWS 2012 两次失电相隔 33 分钟（第二次时电池是否充满是推断），Cloudflare 2023 的复盘没有写到反复放电。电池的设计时长按一次完整放电计算，连续几次短时失电会在电池充满之前再次消耗它。

### 5.5 【示意】雷雨夜两次闪断，第二次柴发没接上

以下为按机制构造的示意场景，数字为算例。

一个机房按第 4.1 节配置：11 串电池，新电池满载约 16.1 分钟，已运行 3 年，最近一次容量测试显示健康度约 85%。雷雨夜里市电先闪断一次，柴发启动并接载，UPS 放电约 40 秒；20 分钟后市电恢复，系统按设定延时切回市电，柴发进入冷却停机。又过了 10 分钟，市电第二次失去。

第二次失电时，电池尚未充满。柴发控制器在第一次运行后报了一条冷却液温度告警，处于需要人工复位的闭锁状态，没有自动启动。值班人员 2 分钟后看到 `upsOutputSource` 为 `battery`、`upsSecondsOnBattery` 持续增加，联系现场；现场只有一名电工，需要走到柴发机房确认告警、复位、手动启动并合闸。UPS 面板显示的剩余时间是 12 分钟，实际在第 8 分钟出现第一批低电压告警，第 9 分钟一个电池柜的直流断路器因一串电池电压异常跳开，剩余各串分担后，第 10 分钟负载开始掉电，柴发在第 11 分钟合闸。

事后复盘列出四个问题：面板剩余时间按满充、新电池估算，没有考虑部分放电和老化；切回市电后柴发的闭锁告警没有进入值班告警；手动操作序列从未计时演练；第 4.1 节算出的「老化加断一串」时长 9.3 分钟，与实际的 10 分钟接近，但这个数字没有出现在任何值班手册里。

## 第 6 章 · Runbook：UPS 电池与柴发接力的检查项

下面的检查项按「先确认电池时长，再确认柴发能接，最后确认人能在时长内接手」的顺序排列。阈值来自第 2–4 章；断路器降额、维护窗口流程以 FAC-03、FAC-12 为准。

- [ ] **UPS 运行模式**：对每台 UPS 读 `UPS-MIB::upsOutputSource.0`，并在厂商界面确认是否启用了旁路节能（ECO）模式及其自动切换条件。值为 `bypass(4)` 时负载直连市电，断电转换约 10 ms；需要 0 ms 转换的负载，确认 UPS 处于在线双变换或 PFC 旁路模式，并记录每次模式切换。
- [ ] **按健康度算后备时长**：用厂商恒功率放电表和最近一次容量测试的健康度，按 `python3 calc/02.py` 的 `runtime_min` 与 `per_block_w` 计算老化状态下的时长，不用面板上的 `upsEstimatedMinutesRemaining` 作为唯一依据。老化状态下的时长低于设计目标时，安排扩串或换电池。
- [ ] **容量测试与 80% 更换线**：按 IEEE 1188 一类的计划做容量测试，容量比上次下降超过 10% 或低于额定 90% 时列为退化，低于 80% 时在一年内更换，并把更换日期写进资产记录。
- [ ] **内阻与浮充趋势**：对每块电池采集内阻和浮充电压，按投运时的基线比较趋势；单块电池内阻相对同组明显升高时，安排单体容量核查，不等整串到期。
- [ ] **断一串余量**：统计每台 UPS 的并联串数，计算断开一串后老化状态下的时长。只有 2 串的 UPS，断一串后每块电池的放电功率翻倍，时长损失远超一半（见第 4.1 节），断串后低于 10 分钟时列为风险。
- [ ] **电池间温度**：电池间或电池柜内的平均温度长期高于 25 ℃ 时，按每升高 8–10 ℃ 寿命减半折算剩余寿命，调整更换计划；高于厂商允许范围时作为告警处理。
- [ ] **接力时间实测**：每次柴发带载测试都记录从市电失去到全部负载转到柴发的秒数，与第 4.2 节的预算比较；超过电池老化时长的 20% 时，排查确认延时、并机和分步加载哪一步变慢。
- [ ] **启动判据核对**：在单线图上标出触发柴发启动的欠压传感点，确认它在进线断路器的负载侧，或者逻辑同时校验断路器位置；主备 PLC 是否共用传感器和程序，如果共用，按单点处理并在维护前评估。
- [ ] **柴发闭锁与告警**：柴发控制器的闭锁、需人工复位的告警、燃油低液位，与 UPS 告警进入同一条值班告警路径；`upsSecondsOnBattery` 超过接力预算（例如 60 s）而柴发未合闸时，按最高级别通知现场。
- [ ] **燃料储量与品质**：按第 4.3 节的方法用实际负载和厂商油耗曲线计算储油小时数，低于 12 小时或合同约定值时补油；每周排水排沉积物，每 3 个月做燃料全项分析，记录补油合同的响应时间。
- [ ] **额定与湿堆积**：核对每台柴发的额定类型和厂商认证的无限时长出力，按第 4.4 节重算 N；月度试运行负载低于额定 30% 且达不到最低排气温度时，接负载箱或调整测试方式，并记录油耗。
- [ ] **人工接力演练**：把手动启动、手动同步合闸、手动切换到备用市电的步骤写成操作序列，每个班次能独立执行；每季度计时演练一次，实测时长要短于老化状态下的电池时长，留出至少一半余量。软件侧的演练方法见 [SRE-RunBook 的演练篇](https://zyaochen.github.io/sre-runbook/16-chaos-drills/)。

## 延伸阅读

- 📎 [FAC-01｜供电｜数据中心供电链解剖：市电、中压、变压器、ATS、UPS、PDU 与 PSU 的冗余拓扑](./01-power-chain.md)：本篇第 5.4 节两起事故的完整经过，以及 ECO 模式效率、STS 转换时间与 ITI 曲线。
- 📎 [FAC-03｜供电｜机柜配电与功率预算：三相平衡、断路器跳闸曲线、铭牌功率与超额订阅](./03-rack-power-budget.md)：柴发分步加载以后，负载怎样落到机柜回路上，断路器的持续降额怎样计算。
- 📎 [FAC-04｜供电｜设施等级与可用性算术：Tier I–IV、并行维护与容错、单路径负载与组合可用性](./04-tier-availability-math.md)：第 3.4 节 Tier 对柴发和燃料的要求，放回完整的等级定义里。
- 📎 [FAC-08｜制冷｜制冷中断后的热时间常数：升温速率、蓄冷、温度告警阈值与有序关机次序](./08-thermal-ride-through.md)：UPS 只保 IT 负载时，柴发接上之前冷机停转的那几十秒到几分钟里机房升温多少。
- 📎 [FAC-09｜灾害与故障域｜火灾与灭火：锂电池热失控、气体与水喷淋、早期烟雾探测与整栋楼损毁](./09-fire-suppression.md)：第 2.2 节锂电 UPS 的热失控与 UL 9540A 测试结果怎样用于防火设计。
- 📎 [FAC-12｜灾害与故障域｜设施运维与人为失误：MOP 与 SOP、维护窗口、单路检修期间的风险暴露](./12-facility-ops-human-error.md)：第 5.1 节单路维护状态下的风险，以及柴发测试、电池更换的作业流程。
- 📎 [SRE-03｜地基｜可用性的乘法、冗余的加法：故障域、相关故障与爆炸半径](https://zyaochen.github.io/sre-runbook/03-failure-domains/)：主备 PLC 共用传感器这类共因故障，在软件系统里的对应物。
- 📎 [SRE-22｜云原生｜云也会坏：公有云事故、多区域与多云的取舍、FinOps](https://zyaochen.github.io/sre-runbook/22-cloud-also-fails/)：从使用方角度看第 5 章的设施事故，单可用区负载怎样分担风险。
- 📎 [DATA-05｜存储引擎｜静默损坏、逻辑误删与 PITR 恢复：端到端校验和、物理快照、日志回放速度与恢复演练算术](https://zyaochen.github.io/sre-data/05-corruption-backup-pitr/)：第 5.1 节和第 5.4 节里，非正常断电后存储恢复慢、最近写入数据丢失的数据侧机制。

## 参考文献

[1] Jim Spitaels, Linda Zhang, Paul Lin. The Different Types of UPS Systems, White Paper 1 Version 10 (Schneider Electric, 2024) [https://download.se.com/files?p_Doc_Ref=SPD_SADE-5TNM3Y_EN](https://download.se.com/files?p_Doc_Ref=SPD_SADE-5TNM3Y_EN)

[2] CSB Battery. HRL 12390W Datasheet, 12V Top Terminal VRLA-AGM, RA240531 (2024) [https://csb-battery.com/wp-content/uploads/2024/07/CSB-Datasheet-HRL12390W-%E2%80%93-053124.pdf](https://csb-battery.com/wp-content/uploads/2024/07/CSB-Datasheet-HRL12390W-%E2%80%93-053124.pdf)

[3] Wikipedia. Peukert's law (n.d.) [https://en.wikipedia.org/wiki/Peukert%27s_law](https://en.wikipedia.org/wiki/Peukert%27s_law)

[4] Vertiv. Battery Maintenance Solutions for Critical Facilities, eBook Chapters 1–4 (2017) [https://www.vertiv.com/globalassets/shared/ups-battery-maintenance-solutions-ebook-chapter-1-4-0.pdf](https://www.vertiv.com/globalassets/shared/ups-battery-maintenance-solutions-ebook-chapter-1-4-0.pdf)

[5] Victor Avelar, Martin Zacho. Battery Technology for Data Centers: VRLA vs. Li-ion, White Paper 229 Rev 1 (Schneider Electric, 2018) [https://download.se.com/files?p_Doc_Ref=SPD_VAVR-A5AJXY_EN](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-A5AJXY_EN)

[6] Brady Eifrid. Understanding NFPA 110, White Paper G26-27 (Rehlko, 2025) [https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf](https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf)

[7] Rich Scroggins. Reliability considerations in simple paralleling applications, Power Topic #5590 (Cummins Power Generation, 2013) [https://mart.cummins.com/imagelibrary/data/assetfiles/0056567.pdf](https://mart.cummins.com/imagelibrary/data/assetfiles/0056567.pdf)

[8] Pedro Ponte. Transient Performance of Generating Sets, White Paper 5544386 (Cummins, 2025) [https://mart.cummins.com/imagelibrary/data/assetfiles/0058623.pdf](https://mart.cummins.com/imagelibrary/data/assetfiles/0058623.pdf)

[9] Uptime Institute. Data Center Site Infrastructure Tier Standard: Topology (2018) [https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)

[10] Caterpillar. 3516 Diesel Generator Set, 1600 ekW / 2000 kVA 50 Hz Standby, Spec Sheet SS-9599243 (2019) [https://emc.cat.com/pubdirect.ashx?media_string_id=SS-9599243-1000006026-062.pdf](https://emc.cat.com/pubdirect.ashx?media_string_id=SS-9599243-1000006026-062.pdf)

[11] Google Cloud. Multiple services were experiencing issues in the europe-west2 region, Incident Report (2026) [https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj)

[12] Microsoft Azure. Post Incident Review (PIR) – Power event impacting multiple services – West US, Tracking ID _SVS-5_G (2026) [https://azure.status.microsoft/en-us/status/history/?trackingId=_SVS-5_G](https://azure.status.microsoft/en-us/status/history/?trackingId=_SVS-5_G)

[13] Microsoft Azure. Post Incident Review (PIR) – Services impacted after zonal power issue – South Central US, Tracking ID CNF4-N_0 (2024) [https://azure.status.microsoft/en-us/status/history/?trackingId=CNF4-N_0](https://azure.status.microsoft/en-us/status/history/?trackingId=CNF4-N_0)

[14] Uptime Institute. Annual Outage Analysis 2024 (2024) [https://uptimeinstitute.com/uptime_assets/2564c126499732e5fb721dd333bc7daade3c4f6dff9875b2763a3051578518bf-GA-2024-03-annual-outage-analysis-2024.pdf](https://uptimeinstitute.com/uptime_assets/2564c126499732e5fb721dd333bc7daade3c4f6dff9875b2763a3051578518bf-GA-2024-03-annual-outage-analysis-2024.pdf)

[15] Microsoft Azure. Post Incident Review (PIR) – Services impacted by power, BIOS, and Virtual Machine issues – East US, Tracking ID 2LZ0-3DG (2023) [https://azure.status.microsoft/en-us/status/history/?trackingId=2LZ0-3DG](https://azure.status.microsoft/en-us/status/history/?trackingId=2LZ0-3DG)

[16] J. Case (Editor). RFC 1628: UPS Management Information Base (IETF, 1994) [https://www.rfc-editor.org/rfc/rfc1628](https://www.rfc-editor.org/rfc/rfc1628)

[17] Matthew Prince. Post mortem on the Cloudflare Control Plane and Analytics Outage (Cloudflare Blog, 2023) [https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)

[18] UL Solutions. UL 9540A Test Method for Battery Energy Storage Systems (BESS) (n.d.) [https://www.ul.com/services/ul-9540a-test-method](https://www.ul.com/services/ul-9540a-test-method)

[19] IEEE. IEEE 1188-2025 Recommended Practice for Maintenance, Testing, and Replacement of Valve-Regulated Lead-Acid (VRLA) Batteries for Stationary Applications (2025) [https://standards.ieee.org/ieee/1188/11656/](https://standards.ieee.org/ieee/1188/11656/)

[20] Amazon Web Services. Summary of the AWS Service Event in the US East Region (2012) [https://aws.amazon.com/message/67457/](https://aws.amazon.com/message/67457/)

[21] Robert Patrick. Considerations when Paralleling Generating Sets, Power Topic #5410679 (Cummins, 2017) [https://mart.cummins.com/imagelibrary/data/assetfiles/0056622.pdf](https://mart.cummins.com/imagelibrary/data/assetfiles/0056622.pdf)

[22] Amazon Web Services. Summary of the Amazon EC2, Amazon EBS, and Amazon RDS Service Event in the EU West Region (2011) [https://aws.amazon.com/message/2329B7/](https://aws.amazon.com/message/2329B7/)

[23] Caterpillar. Cat Commercial Diesel Engine Fluids Recommendations, SEBU6251-17 (2014) [https://caterpillar.scene7.com/is/content/Caterpillar/C10419422](https://caterpillar.scene7.com/is/content/Caterpillar/C10419422)

[24] Justin Loritz. Benefits of No-Load Exercising for Diesel Generators, G26-55 (Rehlko, 2024) [https://www.powersystems.rehlko.com/sea/wp-content/uploads/rehlko-g26-41_benefits-of-no-load-exercising-for-diesel-generators.pdf](https://www.powersystems.rehlko.com/sea/wp-content/uploads/rehlko-g26-41_benefits-of-no-load-exercising-for-diesel-generators.pdf)

[25] Google Cloud. Google Compute Engine Incident #15056 (2015) [https://status.cloud.google.com/incident/compute/15056](https://status.cloud.google.com/incident/compute/15056)

---

上一篇：[FAC-01｜供电｜数据中心供电链解剖：市电、中压、变压器、ATS、UPS、PDU 与 PSU 的冗余拓扑](./01-power-chain.md) · [目录](./README.md) · 下一篇：[FAC-03｜供电｜机柜配电与功率预算：三相平衡、断路器跳闸曲线、铭牌功率与超额订阅](./03-rack-power-budget.md)
