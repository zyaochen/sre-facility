# FAC-01｜供电｜数据中心供电链解剖：市电、中压、变压器、ATS、UPS、PDU 与 PSU 的冗余拓扑

> **一句话**：电能从中压进线走到处理器，要经过七层变换与开关；冗余拓扑决定某一层坏掉以后剩下的容量够不够，而负载率、维护状态和两路之间共用的设备，决定这份冗余在出事那一刻是否还在。
>
> 🎯 **这篇文档解决什么问题**：设施侧有几类反直觉现象：2N 两路各带 60% 负载，看起来都在额定以内，失去一路后幸存的一路要扛 120%；服务器两根电源线分别插在 A、B 两路，A 路计划停电时服务器照样掉电，原因是 B 路那颗 PSU 早就坏了，或者两根线插在了同一路；UPS 开 ECO 模式能多出 2–5 个点效率，代价是负载平时直接挂在市电上；两路市电和 10 台柴发同时在场，按复盘的推测，一次变压器接地故障触发的保护动作把它们一起带走。本篇把供电链逐层拆开，给出每种冗余拓扑的负载上限和退化方式，再把隐藏单点和三起公开事故对上号。
>
> 使用方式：第 1 章逐层讲供电链每一级的作用和典型电压；第 2 章讲 N、N+1、2N、2(N+1)、分布式冗余与块冗余的负载上限和维护退化；第 3 章讲双路供电的隐藏单点；第 4 章给可复算的剩余容量、效率链和组合可用性算例；第 5 章对照 AWS 2012、AWS 2011、Cloudflare 2023 三起有官方复盘的事故和一个示意场景。值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **供电链至少有七层，每层都有自己的电压和失效方式**：市电在变电站从 110 kV 以上降到中压（通常低于 50 kV），再在园区或楼内降到 1,000 V 以下的低压，经 UPS、配电单元送到机柜 [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)。中压取值按地区分两套，IEC 60038 的 Series I 有 10、20、35 kV，北美的 Series II 有 12.47、13.8、34.5 kV [[2]](https://www.sis.se/api/document/preview/569923/)；低压在北美多为 480/277 V，在欧洲和多数地区为 400/230 V [[3]](https://download.se.com/files?p_Doc_Ref=SPD_NRAN-6CN8PK_EN)。机柜内部，OCP Open Rack V3 的电源架输出标称 51 V 直流 [[4]](https://www.opencompute.org/documents/open-rack-base-specification-version-3-pdf/)，服务器里再降到 12 V，最后由板上稳压器供给处理器 [[5]](https://www.ti.com/lit/pdf/ssztdb4)。
- **链路效率是各级效率的乘积，LBNL 2008 年的「典型」链路约 60.8%，Barroso 等 2019 年列出的市售先进设备链路约 84.9%**：LBNL 2008 年给出的典型交流链路是 UPS 85%、变压器 98%、PSU 73%，相乘约 61% [[6]](https://datacenters.lbl.gov/sites/default/files/DC%20Power%20Demo_2008.pdf)；Barroso 等 2019 年给出的交流链路是 97%、97%、94%、96% 四级，相乘约 85% [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)。同样输出 1,000 kW，按这两条链路折算，前者的链路输入是 1644 kW，后者是 1178 kW（不含上游变压器和冷却）；两组数据的分级口径不同，见第 4 章。
- **冗余越深，单元的常态负载上限越低**：N+1 并联时每个模块的上限是 $`N/(N+1)`$，Schneider WP 75 的 240 kW 算例里 2×240 kW 是 50%、5×60 kW 是 80% [[7]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)；2N 每路不超过 50%，三路分布式冗余每路不超过 66.7%，2(N+1) 在 N=1 时每个模块常态只带 25%。维护期间这些余量会先被用掉，Uptime Institute 的 Tier 标准明确写了维护时风险升高 [[8]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。
- **双路供电在三处汇合成单点**：上游共用的开关柜或变压器、给单电源设备用的 STS、已坏未告警或处于休眠的那颗 PSU。Tier 标准指出，在关键电源路径上为单电源设备装 STS 的拓扑很可能同时通不过容错和可并行维护两项检验 [[8]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)；Dell 服务器的 hot spare 功能会让一颗 PSU 休眠，由另一颗承担 100% 负载 [[9]](https://www.dell.com/support/manuals/en-us/poweredge-r740xd/per740xd_ism_pub/hot-spare-feature?guid=guid-2a62986e-cda9-448b-b972-390e1f408be2&lang=en-us)。
- **公开事故里出问题的多是切换与保护环节**：AWS 2012 年 us-east-1 一个机房的发电机各自未能输出稳定电压，约 7% 的区域内 EC2 实例掉电 [[10]](https://aws.amazon.com/message/67457/)；AWS 2011 年 EU West 一台 PLC 没有把部分发电机并上，AWS 当时判断原因是它检测到了接地故障 [[11]](https://aws.amazon.com/message/2329B7/)；Cloudflare 2023 年 PDX-04 的复盘推测，一次接地故障让保护动作停掉了全部柴发（这段写在复盘的推测一节，运营商未确认），按说能撑约 10 分钟的电池 4 分钟后开始失效 [[12]](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)。Uptime 的年度调查也显示，现场配电问题一直是造成严重停机最常见的原因 [[13]](https://uptimeinstitute.com/uptime_assets/2564c126499732e5fb721dd333bc7daade3c4f6dff9875b2763a3051578518bf-GA-2024-03-annual-outage-analysis-2024.pdf)。

本篇是全书电力连续性维度的起点：它画出供电链的地图，并给出冗余拓扑的负载算术。UPS 后备分钟数和柴发带载留给 FAC-02，机柜三相与断路器留给 FAC-03，Tier 等级与组合可用性留给 FAC-04。另外三个维度在这里只露出接口：两路共用的开关柜和变压器属于物理故障域（FAC-11），PSU 故障率和更换周期属于硬件可靠性（FAC-13、FAC-15），制冷设备是否接在 UPS 后面决定了热余量能撑多久（FAC-08）。

![从中压进线到处理器，电能要过七层变换与开关](assets/01-power-chain/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · 逐层解剖 | 这一层坏了，影响多大的范围、多长的时间 | 变压、切换、储能、配电、AC/DC 与 DC/DC 变换 | 单线图、IEC 60038、ITI 曲线 |
| 第 2 章 · 冗余拓扑 | 现在的负载，坏一个单元后还扛得住吗 | N、N+1、2N、2(N+1)、分布式冗余、块冗余 | 负载上限 $`N/(N+1)`$、$`(k-1)/k`$ |
| 第 3 章 · 隐藏单点 | 为什么双路供电的设备还会单路掉电 | 共用上游、STS、PSU 休眠与静默故障 | Redfish `LineInputStatus`、IPMI SDR |
| 第 4 章 · 可复算算例 | 剩余容量、链路损耗、组合可用性各是多少 | 负载转移、效率相乘、串并联 | `calc/01.py` |
| 第 5 章 · 公开事故 | 真实设施在哪一环断开 | 发电机切换、PLC 并机、接地保护 | 官方复盘原文 |
| 第 6 章 · Runbook | 维护前和告警时先查什么 | 12 项检查与阈值 | 配电监控、BMC、单线图 |

## 第 1 章 · 从电网到芯片：每一级做什么、电压多少、坏了影响多大

越靠近电网的设备，坏一次影响的机柜越多；越靠近芯片的设备，数量越多、单次影响越小。供电链的冗余设计，就是在每一层决定用多少备份去换多少影响范围。

### 1.1 市电进线与中压开关柜

Barroso、Hölzle 与 Ranganathan 在《The Datacenter as a Computer》第 4 章描述了一条典型路径：电力先进入公用变电站，从通常 110 kV 及以上的高压降到通常低于 50 kV 的中压；中压在园区内送到一级配电中心（也叫 unit substation），那里有一级开关柜和中低压变压器 [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)。他们举的大型设施例子里，楼内变压器把电压降到 11–15 kV 的中压，再分配到各电气间。

中压的具体取值看地区。IEC 60038 表 3 把 1 kV 到 35 kV 的三相系统分成两列：Series I 用于 50 Hz 与 60 Hz 系统，标称值有 10、20、35 kV 等；Series II 是北美做法，标称值有 12.47、13.2、13.8、34.5 kV 等。标准还建议一个国家只采用其中一列 [[2]](https://www.sis.se/api/document/preview/569923/)。Cloudflare 的复盘在描述这次接地故障时提到 12,470 V 高压线路，正是 Series II 里的 12.47 kV [[12]](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)。

中压开关柜的作用是分合与保护：一路进线出故障时把它隔离，两路进线之间可以通过联络开关互为备用。Barroso 等描述的径向（radial）拓扑里，整个机房的电力从一对中压母线扇出，两条母线在一路市电失去时互为备用 [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)。这一层的失效影响整栋楼或整个园区，第 5 章三起事故的起点都在这一层附近。

Uptime Institute 的 Tier 标准对市电的定位值得一提：它把现场发电（柴发、燃料电池等）视为数据中心的主电源，把市电视为经济上的替代来源，市电中断属于预期中的运行状况，不算故障 [[8]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。这个视角决定了后面所有的冗余计算都以「市电随时会没」为前提。

### 1.2 变压器、低压配电与 ATS、STS

中低压变压器把中压降到 1,000 V 以下 [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)。低压的常见取值同样按地区分：IEC 60038 表 1 里 50 Hz 系统是 230/400 V，60 Hz 系统还有 277/480 V 和 120/208 V 等，标准注明 230/400 V 由 220/380 V 和 240/415 V 两种旧制式演变而来，旧制式至今仍有在用 [[2]](https://www.sis.se/api/document/preview/569923/)。本书按「线电压/相电压」写，即 400/230 V、480/277 V。

低压侧的第一个关键设备是自动转换开关（ATS）：它在市电和柴发之间选择一路作为输入。Barroso 等写道，市电失去后，转换开关要等到发电机启动并准备好才切换，发电机启动并承担满额负载通常需要 10–15 s [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)。这 10–15 s 由 UPS 的储能桥接，具体放电时长与柴发带载细节见 FAC-02。

静态转换开关（STS）用电力电子器件代替机械触点，常用来在两套 UPS 之间切换。Schneider WP 75 写道，STS 有两路输入、一路输出，主供 UPS 失效后大约 4–8 ms 把负载转到备用 UPS [[7]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)。这个时间能否被 IT 设备承受，可以对照 ITI（CBEMA）曲线：它描述了多数 IT 设备不中断功能可以承受的交流输入包络，其中电压完全中断最长 20 ms，适用于 120 V、60 Hz 标称电压 [[14]](https://portal.itic.org/resources/Oct2000Curve-UPDATED.doc)。4–8 ms 的 STS 切换离 20 ms 还有 12–16 ms 的余量；机械 ATS 的切换间隙则要由下游 UPS 或 PSU 的保持时间覆盖。

### 1.3 UPS：双变换与 ECO 模式

Barroso 等把 UPS 的作用拆成三件事：内含一个在市电与发电机之间选择输入的转换开关；带储能，桥接从市电失去到发电机可用之间的时间；对输入电力做调理，去掉电压尖峰、跌落和谐波 [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)。传统做法是双变换：输入交流先整流成直流，挂在接有电池组的内部直流母线上，再逆变回交流送往 PDU。市电失去时直流母线由电池维持，输出不中断。他们也指出，传统双变换结构可能把流经功率的 15% 变成热，而较新的设计在较宽的负载范围内能做到 96–98%。

很多双变换 UPS 提供 ECO 模式（各厂商叫法不同）。Schneider WP 157 对比了两种运行方式：在线模式下 UPS 持续用逆变器重新生成输出电压，市电扰动时不需要换路径；ECO 模式下负载平时走旁路，直接由市电供电，逆变器处于待命状态，市电一旦异常才切换到逆变器 [[15]](https://www.facilitiesnet.com/whitepapers/pdfs/apc_022812.pdf)。旁路路径的效率通常是 98%–99%，UPS 本身在线效率是 94%–97%，所以 ECO 能多出 2–5 个点的 UPS 效率；折算到整个数据中心，能耗下降 2–4%。

![ECO 模式多出 2–5 个点效率，代价是负载平时直连市电](assets/01-power-chain/fig-03.svg)

代价在切换。WP 157 给出了一台实际 UPS 在 ECO 模式下响应断电的输出波形，并指出这家厂商宣称的 1.2 ms 检测与切换时间在该例中并未达到 [[15]](https://www.facilitiesnet.com/whitepapers/pdfs/apc_022812.pdf)。它还给了一个折算：在 50% 负载下，UPS 损耗从 5% 降到 2%，PUE 只从 1.57 降到 1.52，总能耗节省 3.3%。是否启用 ECO，属于用几个百分点能耗去换「平时无调理、异常时靠检测切换」的取舍；对运维来说，至少要知道哪些 UPS 开了 ECO，以及它在什么条件下会退回在线模式。

### 1.4 PDU、RPP、母线槽与机柜 PDU

UPS 输出送到机房地板上的配电单元。Barroso 等描述，PDU 像住宅里的断路器配电箱，把一路大馈线拆成许多小回路，每个回路有自己的断路器，所以一台服务器或一颗电源短路只会跳开它所在回路的断路器，不会带掉整个 PDU 或 UPS；传统 PDU 承载 75–225 kW，传统回路最多约 6 kW（110–230 V 下 20 或 30 A）[[1]](https://doi.org/10.1007/978-3-031-01761-2_4)。Schneider WP 129 给出的传统 PDU 额定范围是 50 kVA 到 500 kVA，并说明在一些地区 PDU 特指带变压器的配电单元，不带变压器的叫 RPP（远程配电柜）[[16]](https://download.se.com/files?p_Doc_Ref=SPD_WTOL-7ANTKY_EN)。

变压器放在哪里，与地区电压直接相关。北美大型数据中心传统上用 480/277 V 三相系统给 PDU 供电，PDU 再降到 208/120 V，供 208 V 和 120 V 单相回路 [[3]](https://download.se.com/files?p_Doc_Ref=SPD_NRAN-6CN8PK_EN)；欧洲 PDU 的输入通常是 400 V 三相，取任意一相对中性线就得到 230 V，省掉一级变压 [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)。WP 128 还指出，因为 PDU 常在负载到位之前很久就装好，多台 PDU 隔离变压器合起来通常按 UPS 容量的 1.5–3 倍选型，过大的隔离变压器会增加能耗 [[3]](https://download.se.com/files?p_Doc_Ref=SPD_NRAN-6CN8PK_EN)。

母线槽（busway）是 PDU 加电缆之外的另一种做法。WP 129 描述，母线槽架设在 IT 机柜列的上方或地板下，机柜通过带断路器盒的插接单元直接取电，改动时不用重新布线；这类系统通常在建设初期就按最大预期负载装好 [[16]](https://download.se.com/files?p_Doc_Ref=SPD_WTOL-7ANTKY_EN)。对故障域来说，一条母线槽和一台 PDU 的地位类似：它的进线断路器跳开，整列机柜的这一路一起失电。

机柜 PDU 是链路上最后一级配电设备。双路架构里每个机柜通常有 A、B 两条，分别来自两路上游。上一级的楼层 PDU 也可以做双路：Barroso 等提到，有的 PDU 接受两路独立电源（A 和 B），能在两者之间短延时切换，这时 UPS 一般也在 A、B 两侧各配一套 [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)。

![中低压取值按地区分两套，到机柜内部开始趋同](assets/01-power-chain/fig-02.svg)

### 1.5 服务器 PSU、48 V 母线与 VRM

电力进入服务器后还要经过两到三级变换。TI 的一篇技术文章把传统架构概括为：中压约 13 kV 降到 480 V 线电压（相电压 277 V），经 UPS 缓冲后送到机柜，服务器里的 PSU 做功率因数校正并输出 12 V，再由各种稳压器和负载点稳压器（PoL）生成处理器、内存与通信芯片需要的电压；这种架构在机柜功率 10–20 kW 时运转良好 [[5]](https://www.ti.com/lit/pdf/ssztdb4)。

机柜功率上升以后，PSU 从每台服务器里挪到了机柜的电源架上。TI 文章描述的第二代架构里，一个电源架通常有六颗 PSU，按 N+1 配置，输出约 50 V 直流，经机柜背后的大电流母排送到各个 IT 托盘，托盘里的中间母线变换器再降到 12 V；有的设计保留 UPS，有的改用机柜内的电池备份单元（BBU）[[5]](https://www.ti.com/lit/pdf/ssztdb4)。OCP Open Rack V3 基础规范给出了这个母线的电压：选项 1 标称 51 V 直流，IT 设备要在 46–52 V 范围内正常工作；选项 2 标称 54 V，范围 52–56 V [[4]](https://www.opencompute.org/documents/open-rack-base-specification-version-3-pdf/)。OCP 2026 年发布的 HPR V2 72 kW 电源架规范要求电源架内的 PSU 至少 N+1 冗余，其中一种选项是 6 颗 12 kW PSU、双路输入、按 N+1 输出 60 kW，交流输入为每相对回线 230–277 V [[17]](https://www.opencompute.org/documents/open-rack-v3-hpr-v2-72kw-power-shelf-spec-v1-0-0-pdf)。这是 N+1 落到单个机柜里的样子：装了 72 kW，可用 60 kW。

PSU 的效率随负载变化。80 PLUS 对 230 V 数据中心冗余电源的 Titanium 等级要求是：10% 负载 90%、20% 负载 94%、50% 负载 96%、100% 负载 91% [[18]](https://www.clearesult.com/80plus/80plus-psu-ratings-explained)。效率峰值在半载附近，这一点会在第 3 章和第 4 章与双路均流的取舍连起来。

链路的最后一级是主板上的电压调节模块（VRM）。它把 12 V 或更高的中间母线电压降到处理器核心需要的电压。Barroso 等的功率链示意图把 VR 单独列为一级，效率取 96% [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)。VRM 的失效通常只影响一台服务器，归入硬件可靠性维度；处理器侧的电源异常会表现为单机重启或 MCE，检测机制见 SRE-System 的 SYS-01。

LBNL 的报告总结过这一路变换的规模：设施入口到处理器之间可能有六级甚至更多功率变换；在他们引用的估算里，每 1 W 用于处理数据的功率，大约要额外 0.9 W 支撑功率变换，还要 0.6–1 W 去冷却这些变换设备 [[6]](https://datacenters.lbl.gov/sites/default/files/DC%20Power%20Demo_2008.pdf)。这个比例来自 2008 年前后的设备水平，第 4 章会用两组公开数据算出效率链十几年来的变化。

## 第 2 章 · 冗余拓扑：N、N+1、2N、2(N+1)、分布式冗余与块冗余

冗余拓扑回答的问题只有一个：坏掉一个单元以后，剩下的单元能否在额定以内接住全部负载。拓扑越深，每个单元平时能带的负载越少，买来的容量闲置得越多。

### 2.1 N 指什么

Schneider WP 75 给的定义很直接：N 就是关键负载的需求（need），即给关键负载供电所需的功率容量；它用 RAID 类比，需要 4 块盘的容量就装 4 块是 N，装 5 块是 N+1 [[7]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)。写冗余时要说清楚 N 的单位：几台 UPS 模块、几套 UPS 系统，还是几条配电路径。同一个机房可以 UPS 模块是 N+1、配电路径是 2N，两者不能混在一个数里。

Tier 标准的汇总表把容量组件和配电路径分开写：Tier I 容量组件为 N、单一路径；Tier II 为 N+1、单一路径；Tier III 为 N+1，电力主干一主一备，UPS 输出到 IT 设备的关键配电为两路同时在用；Tier IV 要求任何一次故障后仍有 N 的容量，主干和关键配电都是两路同时在用 [[8]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。等级定义与可用性的关系见 FAC-04，这里只用它说明一点：容量冗余和路径冗余是两个独立的维度。

### 2.2 N+1 并联与块冗余

并联冗余（parallel redundant）把多个同容量、同型号的 UPS 模块输出同步后并到一条母线上，备用容量至少等于一个模块时叫 N+1，等于两个模块时叫 N+2 [[7]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)。所有模块平均分担负载，坏一个以后其余 N 个满载，所以常态负载上限是：

$$\rho_{\max} = \frac{N}{N+r}$$

其中 $`r`$ 是冗余模块数。WP 75 用 240 kW 负载给了一张表：2×240 kW 时每个模块带 50%，3×120 kW 时 66%（精确值 66.7%），4×80 kW 时 75%，5×60 kW 时 80%。模块越小越多，平时每个模块带得越满，效率也越高，但这条母线本身依然是单点。WP 75 指出，即便这种系统能防住单个 UPS 模块故障，并联母线仍然是单点故障。

块冗余（catcher，也叫 isolated redundant）换了一种思路：主模块各自带一部分负载，一个备用模块平时空载，主模块出问题时由它接住。WP 75 描述了两种实现。一种是传统的隔离冗余：备用模块接在主模块的静态旁路输入上，主模块一旦转旁路，备用模块瞬间接起全部负载；WP 75 引用的故障树分析显示，这种结构与不冗余的单模块系统年不可靠度都是 1.8%，最小割集却从 7 个增加到 30 个，系统级预防性维护每年仍要整体停机 2–4 小时。另一种是分布式冗余的 catcher 变体：第三个模块接在每台 STS 的备用输入上，任何一个主模块失效时由它接住，平时通常空载 [[7]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)。Barroso 等描述的径向拓扑里也有类似安排：一台隔离冗余 PDU 与其他 PDU 完全相同，只在别的低压设备故障或检修时才带载 [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)。

块冗余的好处是主模块可以带到接近满载，备用容量按「一块」而不是「一份」配置；代价是切换依赖 STS 或转换开关，备用模块要能瞬间接住最大的那一块，否则它自己也会转旁路。

### 2.3 2N 与 2(N+1)

2N（system plus system）是两套完全独立的系统，各自都能承担全部负载。双电源设备一根线接 A、一根线接 B，平时各带一半，失去任一路时另一路接住全部。所以每路常态负载不能超过本路额定的 50%，这条约束很容易在不知不觉中被突破：两路各自看都只用了 60%，合起来是单路额定的 120%。

2(N+1) 在 2N 的每一路里再做 N+1。WP 75 的例子是 300 kW 关键负载，配四台 300 kW 模块（4×300 kW），两两组成两条并联母线；单个模块失效时只是被移出回路，同一母线上的另一台接手 [[7]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)。按 `calc/01.py` 的算式，N=1 时每台模块常态只带 25%（75 kW）；失去一整路后，幸存路的两台模块各带 50%；再坏一台，最后一台带满 100%。WP 75 也说明，这种设计最可靠也最贵，较理想的做法是两套系统分别由不同的开关柜供电，甚至来自不同的市电进线和不同的发电机组。

### 2.4 分布式冗余：三套系统互为备份

分布式冗余（distributed redundant，也叫 tri-redundant）用三套或更多 UPS，每套有独立的输入和输出馈线，通过多台 PDU 交叉接到负载上，三套时每套常态各带 1/3 的负载 [[7]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)。WP 75 说这种设计在 1990 年代后期由一家工程公司提出，目的是用少于 2N 的 UPS 数量获得完整的路径冗余，常见于多兆瓦、要求并行维护且空间受限的场合。

负载上限的推导和 2N 一样：$`k`$ 套系统平均分担，失去一套后剩下 $`k-1`$ 套接住全部，每套常态上限是

$$\rho_{\max} = \frac{k-1}{k}$$

三套时是 66.7%，四套时是 75%。比 2N 的 50% 高，省下的是 UPS 模块数量。WP 75 列出的代价也很具体：设计依赖 STS 正常工作，STS 本身是单点且失效模式复杂；大型装置里 UPS、STS、PDU 数量多，要让各套系统负载均衡、并且随时清楚哪套系统在给哪些负载供电，管理难度大；运行模式和模式之间的转换很多，很难把每种模式在故障条件下都测一遍。

最后一条对 SRE 尤其重要。三路分布式冗余的均衡是靠人维护的：三路都随着新机柜上架爬到 70%，每路离 100% 还有 30 个点，看起来余量充足；失去一路时，它的负载按接线关系分到另外两路，按均分估算每路是 105%。如果接线不均，某一路分到的会更多。

![冗余越深，单个 UPS 单元的负载上限越低](assets/01-power-chain/fig-04.svg)

### 2.5 维护期间冗余怎样退化

冗余在维护窗口里先被用掉。Tier 标准对 Tier III（可并行维护）的说明是：电力主干和机械配电路径在任一时刻只需一条路径服务关键环境，计划内维护可以利用冗余组件和路径来进行，维护期间中断风险可能升高 [[8]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。对 Tier IV（容错）它写得更直白：维护期间如果冗余组件或一条配电路径停下，剩下那条路径上再出故障时，关键环境面临更高的中断风险；这种维护状态并不否定正常运行时的等级。

把这句话落到每种拓扑上：

- N+1 并联：检修一个模块时退化为 N，再坏一个就要转旁路或掉电；
- 块冗余：检修备用模块时退化为 N，检修主模块时备用模块已经顶上，同样不剩余量；
- 三路分布式冗余：检修一套系统时剩两套，每套负载按交叉关系升到上限附近，此时任何一套再出故障都没有冗余；
- 2N：一路检修时另一路单独带全部负载，等同于 N；
- 2(N+1)：一路检修时另一路仍有 N+1，这是它比 2N 多花钱换来的东西。

隔离冗余的维护问题更早出现：WP 75 提到它仍需要维护旁路，因为输出端的单点还在，而且整个系统每年要停机 2–4 小时做系统级维护 [[7]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)。维护窗口的作业流程与风险控制见 FAC-12。

## 第 3 章 · 双路供电的隐藏单点

双路供电的设计目标是任何一路失去都不影响负载。实际运行中，这个目标会在三个地方被悄悄打破：服务器内部、单电源设备的转换开关、以及两路上游共用的设备。

### 3.1 PSU：已坏未发现、休眠与不均流

双电源服务器的冗余建立在两颗 PSU 都健康、并且各接一路的前提上。WP 75 提到两种情况：两根电源线被误插到同一路；有客户称拔掉一根冗余电源线后设备停机，并归因于电源模块故障 [[7]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)。这两种情况在平时都不会表现出来，只在一路计划停电或故障时一起暴露。

第三种情况来自节能功能。Dell PowerEdge 服务器的 hot spare 功能开启后，冗余 PSU 中的一颗进入休眠，活动 PSU 承担 100% 的系统负载以获得更高效率；按默认设置，当活动 PSU 的负载超过其额定功率的 50% 时，休眠的那颗被唤醒，负载降到 20% 以下时它再次休眠（阈值可在 iDRAC 中配置） [[9]](https://www.dell.com/support/manuals/en-us/poweredge-r740xd/per740xd_ism_pub/hot-spare-feature?guid=guid-2a62986e-cda9-448b-b972-390e1f408be2&lang=en-us)。按第 1 章的 80 PLUS Titanium 认证门槛（只规定 10%、20%、50%、100% 四个负载点的最低效率，不是实测曲线），一台 400 W 的服务器配两颗 800 W PSU（示意），均流时每颗只在 25% 负载，介于 20% 点（94%）和 50% 点（96%）之间；hot spare 让活动 PSU 工作在 50%，正好落在效率峰值附近 [[18]](https://www.clearesult.com/80plus/80plus-psu-ratings-explained)。这是一个合理的节能设计，对配电监控的影响在于：机柜 PDU 的 A、B 两侧读数会长期一高一低，单看任何一侧都在额定以内，第 4 章会算出这种不均流怎样掩盖了单路失电后的超载。

检测手段在 BMC 上。DMTF Redfish 的 PowerSupply 模型里有 `LineInputStatus` 属性，取值为 `Normal`、`LossOfInput`（线路输入无电）和 `OutOfRange`（输入电压或电流超出正常范围），资源位于 `/redfish/v1/Chassis/{ChassisId}/PowerSubsystem/PowerSupplies/{PowerSupplyId}`，对应的 Metrics 资源提供 `InputPowerWatts` 和 `OutputPowerWatts` [[19]](https://github.com/DMTF/Redfish-Publications/blob/main/json-schema/PowerSupply.v1_8_0.json)。巡检时要找的是三类服务器：任一 PSU 的 `Status.Health` 不为 OK；任一 PSU 的 `LineInputStatus` 为 `LossOfInput`；两颗 PSU 的输入功率长期严重不对称且未启用 hot spare。

一次巡检的请求形态如下，BMC 地址与账号由环境变量提供：

```bash
# list power supplies of one chassis, then read health and line input of each
curl -sk -u "$BMC_USER:$BMC_PASS" \
  "https://$BMC/redfish/v1/Chassis/$CHASSIS/PowerSubsystem/PowerSupplies" \
  | jq -r '.Members[]."@odata.id"' \
  | while read -r ps; do
      curl -sk -u "$BMC_USER:$BMC_PASS" "https://$BMC$ps" \
        | jq -c '{Id, Health: .Status.Health, LineInputStatus}'
      curl -sk -u "$BMC_USER:$BMC_PASS" "https://$BMC$ps/Metrics" \
        | jq -c '{In: .InputPowerWatts.Reading, Out: .OutputPowerWatts.Reading}'
    done
```

输出里任一行出现 `"Health":"Critical"` 或 `"LineInputStatus":"LossOfInput"`，这台服务器在单路维护中就会掉电；两颗 PSU 的 `In` 读数相差数倍且其中一颗接近 0，要么是休眠，要么是那一路没电，需要结合 `LineInputStatus` 区分。老机型不支持 PowerSubsystem 时，可以用 `ipmitool sdr type "Power Supply"` 读传感器状态。

### 3.2 单电源设备：STS 与机柜 ATS

仍有一部分设备只有一根电源线，比如某些网络设备、老旧服务器和带外管理设备。Tier III 与 Tier IV 的定义都要求 IT 设备双电源，做不到的关键设备要加点位转换开关（point-of-use switch）[[8]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。

转换开关放在哪里有讲究。WP 75 指出，双路架构的最佳实践是让两条路径互相隔离，一侧的故障不会传到另一侧，而在双路架构中使用 STS 会破坏这种隔离；大型 STS 有可能把故障向上传到多套 UPS，把几百台单电源设备挂在同一台大 STS 上本身就是风险，分散的机柜式转换开关则没有这种向上游传播的失效模式 [[7]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)。Tier 标准的评论部分说得更重：在关键电源路径上为单电源设备装 STS 的拓扑，很可能同时通不过容错和可并行维护两项检验 [[8]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。

STS 还带来一个跨路径的耦合：两套 UPS 的输出最好保持同步，否则切换时可能发生不同相位的转换。WP 75 提到可以在两套 UPS 之间装同步单元，但同步单元本身又引入了一个可能让所有 UPS 同时掉线的故障点 [[7]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)。

### 3.3 两路上游共用了什么

两条路径在纸面上独立，在单线图上常常有交汇点。Tier 标准的评论部分列了一个常见情况：共用输入和输出开关柜的 UPS 配置，几乎都无法在不中断关键环境的情况下维护，会通不过 Tier III 的要求 [[8]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。按共用对象从上到下，常见的交汇点有：

- 同一座变电站或同一台主变压器：两路市电在上游汇合，Cloudflare 复盘推测出故障的变压器是给仍在运行的第二路进线降压的那一台 [[12]](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)；
- 同一套发电机并机控制：AWS 2011 年事故里，一台 PLC 负责让部分发电机同相后并网，它未能完成任务，这一部分发电机就全部没上 [[11]](https://aws.amazon.com/message/2329B7/)；
- 同一个品牌、同期安装的发电机与切换设备：AWS 2012 年事故的复盘写明，出故障那个机房的发电机和电气切换设备是同一品牌，安装于 2010 年底和 2011 年初 [[10]](https://aws.amazon.com/message/67457/)；
- 同一条并联母线、同一台同步单元、同一台大 STS，如 3.2 节所述。

这些交汇点把物理故障域从「一条路径」放大到「整个机房」。共用基础设施怎样定义故障域、两个「独立」机房到底共享什么，见 FAC-11；从软件视角看相关故障与爆炸半径，见 SRE-RunBook 的 SRE-03。

![A/B 两路在三个地方悄悄汇合成单点](assets/01-power-chain/fig-06.svg)

### 3.4 一路失电时，另一路接得住吗

前面三节讲的是「有没有另一路」，这一节讲「另一路够不够」。双路设备的负载在两路之间分配，单路失电时全部转移到另一路，转移以后的负载要同时在三处额定以内：机柜 PDU 的回路断路器、上游 PDU 或母线槽的馈线断路器、以及这一路的 UPS 系统。

判断规则可以写成一句话：同一组双路负载，A、B 两侧读数之和不能超过单侧的额定。单看一侧读数是否低于某个百分比没有意义，因为均流比例会变，hot spare 和 PSU 故障都会让一侧读数变低。断路器的持续负载降额（例如北美 NEC 的 80% 规则）和跳闸曲线属于 FAC-03 的内容，本篇算例只比较额定值。

## 第 4 章 · 可复算算例：剩余容量、效率链与组合可用性

本章所有数字都来自 `calc/01.py`，运行 `python3 calc/01.py` 可复现。标注「示意」的参数是假设值，用来演示算法，不代表任何设备的实测。

### 4.1 单点故障后的剩余容量与负载率

先看 UPS 层。$`k`$ 套等负载的系统失去一套，幸存者的负载率是

$$\rho_{\text{after}} = \rho \cdot \frac{k}{k-1}$$

脚本输出如下：

```text
== 2. k systems surviving one loss: per-system limit
  2N: 50.0%
  3-way DR: 66.7%
  4-way DR: 75.0%
  load after one loss (illustrative pre-loads):
    2N at 50.0% each -> 100.0%
    2N at 60.0% each -> 120.0%
    3-way DR at 66.7% each -> 100.0%
    3-way DR at 70.0% each -> 105.0%
```

读法：2N 每路 50% 是上限，失去一路刚好满载；每路多带 10 个点到 60%，失去一路后幸存者是 120%。三路分布式冗余的上限是 66.7%，每路到 70% 时失去一路后是 105%。这些超载在 UPS 层会触发转旁路或过载保护，在断路器层会按跳闸曲线延时跳开。

![2N 每路多带 10 个点，失去一路后就要扛 120%](assets/01-power-chain/fig-05.svg)

再看机柜层，用一组示意参数：每侧机柜 PDU 为 230 V、32 A 单相，额定 7.36 kVA，按功率因数取 1 折为 7.36 kW；机柜总负载 8.0 kW。

```text
== 4. Rack PDU A/B (illustrative: 230 V x 32 A per side, 8.0 kW rack)
  side rating = 7.36 kW
  even split: A 54.3%, B 54.3%, after A lost B = 108.7%
  70/30 split: A 5.6 kW = 76.1%, B 2.4 kW = 32.6%, after A lost B = 108.7%
  largest rack load one side can carry alone = 7.36 kW
```

均流时两侧各 54.3%，看上去离满载很远，A 侧失电后 B 侧是 108.7%。不均流时 A 侧 5.6 kW（76.1%）、B 侧 2.4 kW（32.6%），两侧都低于 80%，按 80% 单侧阈值写的告警不会响，A 侧失电后 B 侧仍然是 108.7%。这台机柜在单路运行下最多能带 7.36 kW，判断依据是两侧之和，与两侧怎么分配无关。

N+1 的例子可以对照 OCP 电源架：6 颗 12 kW PSU 装机 72 kW，按 N+1 可用 60 kW [[17]](https://www.opencompute.org/documents/open-rack-v3-hpr-v2-72kw-power-shelf-spec-v1-0-0-pdf)。机柜负载超过 60 kW 时，电源架在纸面上仍然「装得下」，但已经没有 N+1。

### 4.2 效率链：各级相乘

串联的变换级，总效率是各级效率的乘积：

$$\eta_{\text{chain}} = \prod_i \eta_i, \qquad P_{\text{in}} = \frac{P_{\text{out}}}{\eta_{\text{chain}}}$$

两组公开数据：

- LBNL 2008 年的报告给出当时「典型」交流系统的 UPS 约 85%、变压器 98%、PSU 约 73%，系统效率 61%；同一报告实测的两套高效交流系统是 90%、98%、90%，系统效率 79%；实测的两套直流系统分别是 94%、100%、92%（87%）和 92%、100%、92%（85%），本篇取后者 [[6]](https://datacenters.lbl.gov/sites/default/files/DC%20Power%20Demo_2008.pdf)。这三组不含主板 VR。
- Barroso 等 2019 年的功率链示意图按 UPS、PDU、服务器 PSU、板上 VR 四级给出交流架构 97%×97%×94%×96%=85%、直流架构 99%×98%×96%×96%=89% [[1]](https://doi.org/10.1007/978-3-031-01761-2_4)。

```text
== 5. Efficiency chains
  LBNL 2008 typical AC (UPS 85% x xfmr 98% x PSU 73%): 60.8%
  LBNL 2008 measured AC (90% x 98% x 90%): 79.4%
  LBNL 2008 measured DC (92% x 100% x 92%): 84.6%
  Barroso 2019 AC (97% x 97% x 94% x 96%): 84.9%
  Barroso 2019 DC (99% x 98% x 96% x 96%): 89.4%
  Barroso AC with UPS at 99% (eco-mode, illustrative): 86.7%
    1,000 kW delivered -> input 1644 kW, loss 644 kW  [LBNL 2008 typical AC (]
    1,000 kW delivered -> input 1178 kW, loss 178 kW  [Barroso 2019 AC (97% x]
    1,000 kW delivered -> input 1154 kW, loss 154 kW  [Barroso AC with UPS at]
    eco-mode swap saves 24 kW of input per 1,000 kW delivered
```

脚本按原始各级数值重算，结果与两份文献的取整值一致（60.8% 对 61%，79.4% 对 79%，84.6% 对 85%，84.9% 对 85%，89.4% 对 89%）。带 eco-mode 字样的几行是示意：把 Barroso 交流链里的 UPS 从 97% 换成 WP 157 给出的旁路效率上限 99%，链路效率从 84.9% 到 86.7%，送 1,000 kW 到芯片时输入从 1178 kW 降到 1154 kW，少取 24 kW。

两个口径要注意。第一，LBNL 的三级不含 VR，Barroso 的四级含 VR，两者的 61% 与 85% 不是同一口径，若把 VR 也算进 LBNL 的链路，差距还会更大。第二，每级效率随负载率变化。第 2 章的冗余拓扑让 UPS 常态只带 25%–80%，第 3.1 节示意例子里的 PSU 在双路均流下只在 25% 负载，实际链路效率取决于这些设备在各自效率曲线上的位置。WP 75 也提醒，轻载 UPS 的效率通常低于接近满载的 UPS，具体数值因厂商而异 [[7]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)。冗余和效率在这里正面冲突，PUE 的口径与测量见 FAC-05 和 FAC-20。

![各级效率相乘，2008 年典型链路 60.8%，市售先进设备链路 84.9%](assets/01-power-chain/fig-07.svg)

### 4.3 串并联组合可用性（示意）

可靠性的概率计算方法有专门的标准，IEEE 3006.7-2013 就是针对 7×24 连续供电系统的推荐实践（IEEE 已于 2024 年 3 月将其列为 Inactive-Reserved），先讲概率方法，再讲如何评估结果和实施改进 [[20]](https://standards.ieee.org/ieee/3006.7/4446/)。这里只用最基本的两条公式，演示「共用一个元件」对 2N 的影响：

$$A_{\text{series}} = \prod_i A_i, \qquad A_{\text{parallel}} = 1 - \prod_i (1 - A_i)$$

示意参数：一条路径上变压器 0.9999、UPS 系统 0.9995、PDU 0.9999、机柜 PDU 0.9998，四级串联；两条这样的路径组成 2N 并联；两路上游再共用一台可用性为 0.99995 的开关柜。年停机分钟按 $`(1-A) \times 525{,}600`$ 计算。

```text
== 7. Availability (illustrative element values)
  single path: A = 0.9991002, downtime = 472.91 min/yr
  2N independent: A = 0.9999992, downtime = 0.43 min/yr
  2N + shared switchgear: A = 0.9999492, downtime = 26.71 min/yr
  shared element alone: downtime = 26.28 min/yr
```

单路串联每年约 472.91 分钟不可用；两路完全独立时降到 0.43 分钟；两路共用一台开关柜后回到 26.71 分钟，其中 26.28 分钟来自这台开关柜自己。冗余部分的贡献被共用元件压住了，2N 的效果几乎只剩下共用元件的可用性。

这个算例有三个前提：故障相互独立、维修时间已折算进可用性、两路负载转移总能成功。第 3 章的隐藏单点正好破坏了前两个前提，第 5 章的事故破坏了第三个。共因失效的 beta 因子模型、Tier 等级与可用性的关系见 FAC-04。

![共用开关柜让 2N 年停机从 0.43 分钟升到 26.71 分钟](assets/01-power-chain/fig-08.svg)

## 第 5 章 · 典型故障与公开事故：切换、并机与保护动作

三起公开事故都发生在第 1 章所说的上游几层，起因各不相同，共同点是冗余设备都在现场，在切换、并机或保护动作的那一环没有按预期工作。下面每个案例只写复盘原文明确写到的内容。

### 5.1 【公开事故】AWS us-east-1，2012-06-29：发电机输出不稳，切换设备不接

复盘原文 [[10]](https://aws.amazon.com/message/67457/) 的经过如下。6 月 29 日周五晚，一场大范围雷暴经过北弗吉尼亚。太平洋时间 19:24，支撑同一个可用区的两个机房的电气切换设备遇到一次大电压尖峰，两个机房的所有市电开关都启动向发电机的切换。其中一个机房切换顺利；另一个机房的发电机都启动成功，但每台发电机在投入时各自都没能提供稳定电压，于是发电机没有接起负载，服务器靠 UPS 继续运行。随后市电恢复，人员把机房切回市电。19:57 市电第二次失去，这个机房的所有房间再次未能切到发电机，而区域内其他机房都没有受影响。现场人员设法稳定发电机期间 UPS 逐渐耗尽，20:04 服务器开始掉电；十分钟后发电机电源稳定，UPS 重启，20:14 开始恢复供电，20:24 全部机柜恢复供电。约 7% 的 us-east-1 EC2 实例位于受影响的可用区并因断电受影响。

复盘写明，出故障机房的发电机和电气切换设备是同一品牌，都在 2010 年底和 2011 年初安装；投运时通过了约 8 小时的带载测试，当年 5 月 12 日还做过一次全机房切到发电机的满载测试，平时每周测试。人工投入以后，这些发电机连续正常运行了 30 多个小时。整改包括：延长切换设备在判断发电机能否接载之前给发电机达到稳定的时间；放宽判断是否切到发电机时允许的电能质量容差；扩大现场 7×24 工程人员，确保必要时能在 UPS 放完之前手动完成切换。

对本篇的意义：从 19:57 第二次失电到 20:04 服务器开始掉电是 7 分钟，掉电持续 10 分钟到 20:14 开始恢复，到 20:24 全部恢复共 20 分钟。冗余的发电机在场，但每台发电机投入时都没能输出稳定电压。复盘没有给出根因：它只写了设备将返厂修复、重新认证或整体更换，并在此之前先延长稳定等待时间、放宽电能质量容差；出故障机房的发电机与切换设备同一品牌、同期安装，这一点是否解释了所有房间同时失败，复盘没有下结论。UPS 后备时长与人工切换窗口的关系见 FAC-02。

### 5.2 【公开事故】AWS EU West，2011-08-07：一台 PLC 没把发电机并上

复盘原文 [[11]](https://aws.amazon.com/message/2329B7/) 写道，太平洋时间 8 月 7 日 10:41，供电商一台 110 kV、10 MW 的变压器故障，接在这台变压器上的所有用户全部断电，其中包括受影响可用区的很大一部分。供电商起初判断是雷击，后来认为不是，仍在调查根因。正常情况下，市电失去后负载会由备用发电机无缝接起；发电机并网前由可编程逻辑控制器（PLC）确保各台发电机的电气相位同步。这一次，其中一台 PLC 没有完成一部分发电机的并网。AWS 当时的判断（复盘注明有该 PLC 的状态与行为观测支持）是：PLC 检测到一个大的接地故障，导致它没有完成任务。

结果是这个可用区的大部分在没有市电、也没有这部分发电机的情况下运行，提供短时电池供电的 UPS 很快放完，该可用区几乎所有 EC2 实例和 58% 的 EBS 卷失电，连接该可用区与互联网及其他可用区的网络设备也失电。11:54，人工对电源做相位同步后，部分备用发电机上线。整改的第一条是给 PLC 增加冗余和隔离，除了修正主 PLC 的隔离，还要与供应商一起做一台冷备、环境隔离的备份 PLC。

对本篇的意义：发电机组按台数是冗余的，但其中一部分发电机的并机依赖同一台 PLC；按 AWS 当时的判断，这台 PLC 因检测到接地故障而没有完成并机。从 10:41 变压器故障到 11:54 人工同步后部分发电机上线，间隔 73 分钟。这是第 3 章「共用上游」的一个控制面版本。

### 5.3 【公开事故】Cloudflare PDX-04，2023-11-02：接地故障带走全部柴发

这起事故的复盘由 Cloudflare 撰写 [[12]](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)，设施由第三方运营商负责。复盘明确区分了确认的事实和「有依据的推测」，下面照此区分。

复盘的叙述分两段：08:50 一路停电、运营商未通知，以及 11:44 起 Cloudflare 自己观测到的现象，是复盘正文陈述的事实；从运营商开启柴发之后的设施内部经过（含 11:40 接地故障与柴发被一起停掉），写在复盘题为「Informed Speculation On What Happened Next」的一节里，Cloudflare 说明尚未从运营商得到根因确认。UTC 08:50，当地供电公司一次计划外检修影响了 PDX-04 的一路独立进线，这一路停电；运营商启动发电机补充这一路的缺口，同时保留另一路市电运行，没有通知 Cloudflare，Cloudflare 的观测工具也没有察觉电源来源变化。约 11:40，PDX-04 的一台供电公司变压器发生接地故障。复盘写道，12,470 V 高压线路的接地故障会让电气系统迅速断开以防损坏，这一次保护动作把 PDX-04 的所有发电机也一起停了，于是两路市电和 10 台发电机全部离线。设施的 UPS 电池按说能支撑约 10 分钟，从 Cloudflare 自己设备失效的情况看，电池 4 分钟后就开始失效。11:44 连接该设施的两台路由器离线，Cloudflare 由此发现问题。12:48 发电机重新启动，部分区域恢复供电；按回路逐一送电时，给 Cloudflare 回路供电的断路器被发现有故障，而且坏的数量多于现场备件。13:40 Cloudflare 决定切到欧洲的容灾站点，13:43 首批服务在容灾站点拉起，17:57 大部分控制面在容灾站点恢复。整个事件从 11 月 2 日 11:44 持续到 11 月 4 日 04:25（UTC）。

推测的部分（复盘原文注明未获运营商或供电公司确认）：出故障的变压器是给仍在运行的第二路进线降压的那一台；接地故障可能由影响第一路的那次检修引起；发电机恢复慢的原因包括接地故障跳开回路后需要现场手动重启、门禁系统未接电池、夜班没有资深电气人员。

Cloudflare 自己的教训落在软件侧：它测试过另外两个设施整体离线，也测试过 PDX-04 中高可用部分离线，但从未测试过整个 PDX-04 离线。对本篇的意义：从 08:50 一路停电到约 11:40 全部离线隔了约 170 分钟，这段时间设施处于「一路市电 + 柴发」的非常规运行方式，冗余已经部分用掉，使用方却不知道；接地保护动作同时作用于市电和发电机，相当于两路电源共用了一个保护逻辑；断路器在断电前是否已经损坏，复盘写明不清楚。电池按说能撑约 10 分钟，从 Cloudflare 自己设备的失效看 4 分钟后就开始失效，复盘另写 11:44 到 12:01 之间电池耗尽、全部客户失电；电池实际支撑了多久、为何提前失效，属于 FAC-02 的范围。事件从 11:44 到 11 月 4 日 04:25，共 40 h 41 min。

![一路停电 170 分钟后，市电与柴发全部离线](assets/01-power-chain/fig-09.svg)

### 5.4 【示意】A 路计划停电，双电源服务器成批掉电

以下为按机制构造的示意场景，数字为算例。

一个机房按 2N 设计，每台服务器两颗 PSU 分别接 A、B 两路。设施团队计划在周末对 A 路的一台 PDU 做预防性维护，按流程提前一周通知，A 路断电时间 30 分钟。断电开始后，一个机柜列里有 6 台服务器立即掉电，另有一台机柜 PDU 的 B 侧在 40 秒后跳闸，又带掉 14 台。

事后核查发现三件事。第一，掉电的 6 台里有 4 台的 B 路 PSU 早在几个月前就报过 `Status.Health` 告警，因为服务器仍在运行，工单优先级被调低；另外 2 台两根电源线都插在 A 路的机柜 PDU 上，是一次换机后的接线错误。第二，跳闸的那台机柜 PDU 所在机柜，有一批服务器开启了 PSU 休眠功能，A 侧读数常年在额定的 70% 左右，B 侧在 30% 左右，两侧都低于告警阈值，合计超过单侧额定。第三，维护前的检查单只确认了「B 路 UPS 负载率低于 50%」，没有下沉到机柜和服务器。

这个场景里的每一个环节都对应第 3 章的一个隐藏单点。把检查下沉到服务器 PSU 状态、接线关系和机柜两侧读数之和，是第 6 章 Runbook 的前几项。

## 第 6 章 · Runbook：供电链冗余核查与单路维护前检查

下面的检查项按「先确认冗余还在，再确认负载转移接得住，最后确认切换链路可用」的顺序排列。负载上限类阈值来自本篇第 2–4 章，80:20 均流比、15 分钟通知等为本篇建议值；断路器降额、UPS 后备时长等数值以 FAC-02、FAC-03 为准。

- [ ] **确认每层冗余的 N 与当前负载**：从单线图逐层列出 UPS 模块、UPS 系统、PDU、母线槽的数量与额定，算出每层负载率。N+1 并联每个模块超过 $`N/(N+1)`$、2N 每路超过 50%、三路分布式冗余每路超过 66.7% 时，这一层已经没有冗余，记为风险并安排扩容或迁移负载。
- [ ] **按路径而不是按设备看负载**：对 2N 或分布式冗余，把同一组负载在各路上的读数加总，与单路额定比较。用 `python3 calc/01.py` 中的 `load_after_loss` 算失去一路后的负载率，超过 100% 时，在下一次单路维护前先处理。
- [ ] **机柜两侧读数之和**：对每个双路机柜取 A、B 两侧机柜 PDU 的实时功率，计算 $`(P_A + P_B) / P_{\text{side}}`$。超过 100% 则任何一路失电都会超载，超过 FAC-03 给出的持续降额比例时同样列入整改；不用单侧百分比做判断。
- [ ] **PSU 健康状态**：用第 3.1 节的 Redfish 请求或 `ipmitool sdr type "Power Supply"` 读取每台服务器的电源状态。任一 PSU 的 `Status.Health` 不为 `OK`，或 `LineInputStatus` 为 `LossOfInput`、`OutOfRange`，该服务器已经是单电源，单路维护前先修复或迁走业务。
- [ ] **PSU 均流与休眠配置**：读 `.../PowerSupplies/{PowerSupplyId}/Metrics` 的 `InputPowerWatts`，两颗 PSU 的输入功率比长期超过 80:20 时，确认是否启用了 hot spare 一类功能。启用的机型在两侧读数之和检查中单独标出，维护前确认休眠 PSU 能被唤醒。
- [ ] **接线关系核对**：对新上架或换机的服务器，核对两根电源线分别接在 A、B 两侧的机柜 PDU 上。带插座级计量的机柜 PDU 可以按插座功率反查；没有计量时，在维护窗口内逐台做单路断电验证，并把结果写进资产系统。
- [ ] **单电源设备清单**：列出所有单电源设备及其所接的 STS 或机柜 ATS，统计每台 STS 承载的设备数与功率。单台 STS 承载的关键设备超过一个机柜列时，评估拆分到机柜级转换开关。
- [ ] **转换时间对照**：查 STS 与机柜 ATS 的标称转换时间，与 ITI（CBEMA）曲线 20 ms 的中断容限比较；超过 20 ms 的转换开关，下游设备要靠 PSU 保持时间或 UPS 覆盖，在设备选型记录中注明。
- [ ] **UPS 运行模式**：确认每套 UPS 是在线双变换还是 ECO 模式，以及 ECO 退回在线模式的条件。开启 ECO 的 UPS 在雷雨季节、电网检修通知期间，考虑切回在线模式，并记录切换时间。
- [ ] **上游共用设备**：在单线图上从每对 A/B 路径向上追溯，标出共用的变压器、开关柜、并联母线、同步单元、发电机并机控制器（PLC）。每个共用点记为一个物理故障域，计入 FAC-11 的故障域清单，并按第 4.3 节的算法评估它对可用性的影响。
- [ ] **非常规运行方式通知**：与设施方约定，一路市电失去、转柴发运行、任一 UPS 转旁路、任一路进入维护时，在 15 分钟内通知使用方。Cloudflare 2023 年事故里设施在一路市电加柴发的状态下运行了约 170 分钟，使用方并不知道。
- [ ] **单路维护前的冻结与演练**：单路维护开始前确认上述各项都已通过，冻结同一故障域内的变更，准备回切方案。每年至少做一次整个设施或整个可用区断电的演练或推演，覆盖「从未整体离线过」的设施，演练方法见 [SRE-RunBook 的混沌演练篇](https://zyaochen.github.io/sre-runbook/16-chaos-drills/)。

## 延伸阅读

- 📎 [FAC-02｜供电｜UPS 与柴油发电机：电池放电时长、柴发启动带载、燃料储备与切换失败](./02-ups-generator.md)：本篇三起事故里电池时长与发电机切换的细节，以及 UPS 后备时间如何覆盖柴发启动、同步与转换。
- 📎 [FAC-03｜供电｜机柜配电与功率预算：三相平衡、断路器跳闸曲线、铭牌功率与超额订阅](./03-rack-power-budget.md)：第 3.4 节与第 4.1 节机柜两侧读数之和的检查，加上持续负载降额和跳闸曲线以后怎样算。
- 📎 [FAC-04｜供电｜设施等级与可用性算术：Tier I–IV、并行维护与容错、单路径负载与组合可用性](./04-tier-availability-math.md)：Tier 等级的完整定义、Tier 与可用性百分比的关系、共因失效对并联可用性的折扣。
- 📎 [FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障](./11-physical-fault-domains.md)：第 3.3 节列出的共用变压器、开关柜和控制器，怎样落进故障域清单。
- 📎 [FAC-12｜灾害与故障域｜设施运维与人为失误：MOP 与 SOP、维护窗口、单路检修期间的风险暴露](./12-facility-ops-human-error.md)：第 2.5 节维护期间冗余退化的作业流程控制。
- 📎 [FAC-17｜AI 设施｜GPU 机柜功率密度：从十几 kW 到 100 kW 以上的供配电与制冷改造](./17-gpu-rack-power-density.md)：第 1.5 节 48 V 电源架和更高电压直流母线在高密机柜里的演进。
- 📎 [SRE-03｜地基｜可用性的乘法、冗余的加法：故障域、相关故障与爆炸半径](https://zyaochen.github.io/sre-runbook/03-failure-domains/)：第 4.3 节串并联公式在软件系统中的用法，以及相关故障怎样让冗余失效。
- 📎 [SRE-22｜云原生｜云也会坏：公有云事故、多区域与多云的取舍、FinOps](https://zyaochen.github.io/sre-runbook/22-cloud-also-fails/)：从使用方角度看第 5 章这类设施事故，多可用区与多区域怎样分担风险。
- 📎 [CTL-17｜算力与流量护栏｜功率封顶控制环：机柜与机房超额订阅、封顶时延与优先级降频](https://zyaochen.github.io/sre-control/17-power-capping-control/)：当第 4.1 节的单路负载接近额定时，用功率封顶控制环兜底。
- 📎 [SYS-01｜内核｜CPU 微架构与硬件异常：流水线、IPC、Cache 一致性与 MCE/EDAC](https://zyaochen.github.io/sre-system/01-cpu-cache-hw/)：第 1.5 节 VRM 之后，处理器侧电源异常在单机上的表现与检测。

## 参考文献

[1] Luiz André Barroso, Urs Hölzle, Parthasarathy Ranganathan. The Datacenter as a Computer: Designing Warehouse-Scale Machines, Third Edition, Chapter 4: Data Center Basics: Building, Power, and Cooling (Springer, Synthesis Lectures on Computer Architecture, 2019) [https://doi.org/10.1007/978-3-031-01761-2_4](https://doi.org/10.1007/978-3-031-01761-2_4)

[2] International Electrotechnical Commission. IEC 60038:2009 IEC standard voltages, Edition 7.0 (preview via SIS) (2009) [https://www.sis.se/api/document/preview/569923/](https://www.sis.se/api/document/preview/569923/)

[3] Neil Rasmussen. High-Efficiency AC Power Distribution for Data Centers, White Paper 128 Rev 2 (Schneider Electric, 2011) [https://download.se.com/files?p_Doc_Ref=SPD_NRAN-6CN8PK_EN](https://download.se.com/files?p_Doc_Ref=SPD_NRAN-6CN8PK_EN)

[4] Glenn Charest, Steve Mills, Loren Vorreiter. Open Rack V3 Base Specification, Revision 1.0 (Open Compute Project, 2022) [https://www.opencompute.org/documents/open-rack-base-specification-version-3-pdf/](https://www.opencompute.org/documents/open-rack-base-specification-version-3-pdf/)

[5] Brent McDonald. Data centers evolve to meet AI's massive power needs, SSZTDB4 (Texas Instruments, 2025) [https://www.ti.com/lit/pdf/ssztdb4](https://www.ti.com/lit/pdf/ssztdb4)

[6] My Ton, Brian Fortenbery, William Tschudi. DC Power for Improved Data Center Efficiency (Lawrence Berkeley National Laboratory, 2008) [https://datacenters.lbl.gov/sites/default/files/DC%20Power%20Demo_2008.pdf](https://datacenters.lbl.gov/sites/default/files/DC%20Power%20Demo_2008.pdf)

[7] Kevin McCarthy, Victor Avelar. Comparing UPS System Design Configurations, White Paper 75 Rev 4 (Schneider Electric, 2016) [https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)

[8] Uptime Institute. Data Center Site Infrastructure Tier Standard: Topology (2018) [https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)

[9] Dell Technologies. Dell EMC PowerEdge R740xd Installation and Service Manual: Hot spare feature (n.d.) [https://www.dell.com/support/manuals/en-us/poweredge-r740xd/per740xd_ism_pub/hot-spare-feature?guid=guid-2a62986e-cda9-448b-b972-390e1f408be2&lang=en-us](https://www.dell.com/support/manuals/en-us/poweredge-r740xd/per740xd_ism_pub/hot-spare-feature?guid=guid-2a62986e-cda9-448b-b972-390e1f408be2&lang=en-us)

[10] Amazon Web Services. Summary of the AWS Service Event in the US East Region (2012) [https://aws.amazon.com/message/67457/](https://aws.amazon.com/message/67457/)

[11] Amazon Web Services. Summary of the Amazon EC2, Amazon EBS, and Amazon RDS Service Event in the EU West Region (2011) [https://aws.amazon.com/message/2329B7/](https://aws.amazon.com/message/2329B7/)

[12] Matthew Prince. Post mortem on the Cloudflare Control Plane and Analytics Outage (Cloudflare Blog, 2023) [https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)

[13] Uptime Institute. Annual Outage Analysis 2024 (2024) [https://uptimeinstitute.com/uptime_assets/2564c126499732e5fb721dd333bc7daade3c4f6dff9875b2763a3051578518bf-GA-2024-03-annual-outage-analysis-2024.pdf](https://uptimeinstitute.com/uptime_assets/2564c126499732e5fb721dd333bc7daade3c4f6dff9875b2763a3051578518bf-GA-2024-03-annual-outage-analysis-2024.pdf)

[14] Information Technology Industry Council. ITI (CBEMA) Curve Application Note (2000) [https://portal.itic.org/resources/Oct2000Curve-UPDATED.doc](https://portal.itic.org/resources/Oct2000Curve-UPDATED.doc)

[15] Neil Rasmussen. Eco-mode: Benefits and Risks of Energy-saving Modes of UPS Operation, White Paper 157 Rev 0 (Schneider Electric, 2011) [https://www.facilitiesnet.com/whitepapers/pdfs/apc_022812.pdf](https://www.facilitiesnet.com/whitepapers/pdfs/apc_022812.pdf)

[16] Neil Rasmussen, Wendy Torell. Comparing Data Center Power Distribution Architectures, White Paper 129 Rev 3 (Schneider Electric, 2013) [https://download.se.com/files?p_Doc_Ref=SPD_WTOL-7ANTKY_EN](https://download.se.com/files?p_Doc_Ref=SPD_WTOL-7ANTKY_EN)

[17] Open Compute Project. Open Rack V3 HPR V2 72kW Power Shelf, Rev 1.0.0 (2026) [https://www.opencompute.org/documents/open-rack-v3-hpr-v2-72kw-power-shelf-spec-v1-0-0-pdf](https://www.opencompute.org/documents/open-rack-v3-hpr-v2-72kw-power-shelf-spec-v1-0-0-pdf)

[18] CLEAResult. What do the different PSU (power supply units) ratings mean? 80 PLUS (n.d.) [https://www.clearesult.com/80plus/80plus-psu-ratings-explained](https://www.clearesult.com/80plus/80plus-psu-ratings-explained)

[19] DMTF. Redfish PowerSupply schema v1.8.0, Redfish-Publications (2026) [https://github.com/DMTF/Redfish-Publications/blob/main/json-schema/PowerSupply.v1_8_0.json](https://github.com/DMTF/Redfish-Publications/blob/main/json-schema/PowerSupply.v1_8_0.json)

[20] IEEE. IEEE 3006.7-2013 Recommended Practice for Determining the Reliability of 7x24 Continuous Power Systems in Industrial and Commercial Facilities (2013) [https://standards.ieee.org/ieee/3006.7/4446/](https://standards.ieee.org/ieee/3006.7/4446/)

---

[目录](./README.md) · 下一篇：[FAC-02｜供电｜UPS 与柴油发电机：电池放电时长、柴发启动带载、燃料储备与切换失败](./02-ups-generator.md)
