# FAC-20｜AI 设施｜能效与可持续：PUE、WUE、碳强度口径与需求响应

> **一句话**：PUE、WUE、CUE 和碳强度是同一个分母（IT 能耗）上的不同比值，彼此可以此消彼长；能效上的每一次改善，几乎都挪用了一块原本留作缓冲的余量：提温用掉热余量，ECO 模式用掉 UPS 对电网的隔离，零蒸发风冷用掉一部分能效，需求响应用掉柔性算力和切流余量。读指标先问口径，做改进先算用掉了多少分钟、毫秒和兆瓦。
>
> 🎯 **这篇文档解决什么问题**：设施与线上交界处有四个反直觉现象。第一，把蒸发冷却换成零蒸发风冷，现场 WUE 从 0.30 L/kWh 降到 0，把发电厂的耗水算进来以后，按本篇示意参数两种设计都在 2.4 L/kWh 上下，风冷反而略高。第二，同一家公司同一年的范围二排放可以报出两个合规的数：Google 2024 年按位置法是 1,128.3 万吨，按市场法是 305.9 万吨，前者是后者的 3.69 倍；亚太地区两者几乎一样。第三，进风设定点从 22 ℃ 提到 27 ℃，按全书 10 kW 机柜的升温斜率，失冷后到 40 ℃ 的时间从 8.2 分钟缩到 5.9 分钟，为 22 ℃ 设计的第一级降载阈值从 2.7 分钟后触发变成 0.5 分钟后触发。第四，2024 年 7 月 10 日美国东部一条 230 kV 线路 82 秒内 6 次故障，约 1,500 MW 数据中心负荷同时转到自己的备用电源，其中约 1,260 MW 几个小时没有回到电网，报告把主因归于线路自动重合闸序列与各数据中心扰动计数保护之间的相互作用。
>
> 使用方式：第 1 章讲 PUE、WUE、CUE 的定义、公开数据怎么读和节水与节电的取舍；第 2 章讲碳强度的位置法、市场法和逐小时无碳能源匹配；第 3 章讲碳感知调度和需求响应怎样把算力变成可调负荷；第 4 章讲能效与可靠性的三处冲突：进风温度、ECO 模式和冷却方式；第 5 章用 NERC 的事件审查和三个示意场景说明这些冲突在什么时候变成故障。值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月，算例由 `calc/20.py` 复算。

## 导读 · 先给结论

- **三个比值共用一个分母，各看一种资源**：PUE 是总设施能耗除以 IT 能耗，理想值 1.0 [[1]](https://www.thegreengrid.org/system/files/store/WP49-PUE%20A%20Comprehensive%20Examination%20of%20the%20Metric_v6.pdf)；WUE 是现场年耗水除以 IT 能耗，单位 L/kWh，理想值 0 [[2]](https://web.archive.org/web/20110618033852/http://www.thegreengrid.org:80/~/media/WhitePapers/WUE)；CUE 等于电网碳排放因子乘以 PUE，单位 kgCO2e/kWh [[3]](https://web.archive.org/web/20160509043109/http://www.thegreengrid.org:80/~/media/WhitePapers/Carbon%20Usage%20Effectiveness%20White%20Paper_v3.pdf)。三者都不说明 IT 设备本身做了多少有用功，也互相不约束：Microsoft 在宣布新一代零蒸发冷却设计时写明，用机械制冷替代蒸发冷却会抬高 PUE [[4]](https://www.microsoft.com/en-us/microsoft-cloud/blog/2024/12/09/sustainable-by-design-next-generation-datacenters-consume-zero-water-for-cooling/)。
- **公开 PUE 要连边界一起读**：Google 2025 年全机群年均 PUE 为 1.09，口径是滚动 12 个月、所有稳定运行的大型数据中心，开销里含变电站、变压器、水处理厂和办公楼（Google 2013 年写明，当时不计这些可以做到 1.06 或更低）[[5]](https://datacenters.google/efficiency/)。同一机群在 2026 年第 2 季度的园区滚动 PUE 从 1.04 到 1.15 不等，Uptime 2026 年调查的行业均值是 1.52 [[6]](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/UptimeInstitute.GlobalDataCenterSurvey.2026.pdf)。
- **碳强度有两种口径，差距能到几倍**：GHG Protocol 要求在有合约工具的市场同时报告基于位置和基于市场的范围二排放 [[7]](https://ghgprotocol.org/sites/default/files/2023-03/Scope%202%20Guidance.pdf)。Google 2024 年两者分别为 1,128.3 万吨和 305.9 万吨，全年 100% 可再生能源匹配之外，逐小时的无碳能源（CFE）比例是 66% [[8]](https://www.gstatic.com/gumdrop/sustainability/google-2025-environmental-report.pdf)。按本篇示意参数，一个按天 100% 匹配的数据中心，逐小时 CFE 只有 65.0%，把柔性负载挪进光伏时段后到 71.0%。
- **算力可以当可调负荷，但削减的功率小于削减的算力**：Google 的碳智能计算平台按日前预报给每个集群设逐小时虚拟容量上限，只推迟柔性负载，当日总量不变 [[9]](https://doi.org/10.1109/TPWRS.2022.3173250)；同一套软件后来用于需求响应，2024 年在电网事件中削减过机器学习负载，2025 年签了首批以机器学习负载为对象的需求响应协议 [[10]](https://cloud.google.com/blog/products/infrastructure/using-demand-response-to-reduce-data-center-power-consumption) [[11]](https://blog.google/inside-google/infrastructure/how-were-making-data-centers-more-flexible-to-benefit-power-grids/)。服务器有空载功耗，示意 20 MW 集群 CPU 用量减少 28.6%，功率只降 14.6%，即 2.4 MW。
- **能效改进与可靠性在三处直接冲突**：ASHRAE 的相对失效率在 27.5 ℃ 连续运行时是 20 ℃ 的 1.34 倍 [[12]](https://ecoinfo.cnrs.fr/wp-content/uploads/2016/08/ashrae_2011_thermal_guidelines_data_center.pdf)；ECO 模式能省 2–4% 的总能耗，代价是电网扰动要穿过 UPS 1–16 ms 才被接住 [[13]](https://www.facilitiesnet.com/whitepapers/pdfs/apc_022812.pdf)；NERC 记录的那次 1,500 MW 负荷转移，则说明数据中心自己的电压扰动保护会同时作用在整片电网上 [[14]](https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)。

本篇是 AI 设施阶段里讲能效与可持续的一篇，主要落在电力连续性和热余量两个维度上：UPS 运行模式、负荷侧保护和电网互动属于前者，进风设定点和冷却方式属于后者。它也碰到另外两个维度：温度与硬件失效率连向硬件可靠性，同一片电网里的数据中心对同一次故障同时反应，是物理故障域在电网尺度上的样子。PUE 的测量类别、电表位置和 pPUE 失真在 [FAC-05](./05-air-cooling-airflow.md) 第 4 章，本篇不重复；ECO 模式的基本原理和 IEC 62040-3 分类在 [FAC-01](./01-power-chain.md) 第 1.3 节和 [FAC-02](./02-ups-generator.md) 第 1.3 节；失冷后的升温斜率来自 [FAC-08](./08-thermal-ride-through.md) 第 4.1 节；电网接入与容量规划在 [FAC-19](./19-power-capacity-supply-chain.md)；机柜级功率封顶控制在 [CTL-17](https://zyaochen.github.io/sre-control/17-power-capping-control/)。

![每项能效改进都用掉了一块冗余](assets/20-efficiency-sustainability/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · PUE、WUE 与 CUE | 两座机房的 xUE 能不能比，节水的设计为什么更耗电 | 共用 IT 能耗分母、WUEsource、CUE = CEF × PUE | 公开 PUE 表、`calc/20.py` |
| 第 2 章 · 碳强度口径 | 同一年的排放为什么有两个数，100% 可再生为什么不等于无碳 | 位置法与市场法、逐小时 CFE 匹配 | GHG Protocol、CFE 公式 |
| 第 3 章 · 碳感知调度与需求响应 | 算力能削多少电，推迟的作业去了哪里 | 虚拟容量曲线、日总量守恒、空载功耗 | 功率模型、`calc/20.py` |
| 第 4 章 · 能效与可靠性的冲突 | 提温、ECO、风冷各用掉了哪块余量 | X 因子、升温斜率、1–16 ms 切换窗口 | ASHRAE 表、UPS-MIB |
| 第 5 章 · 公开事故与示意 | 这些取舍在什么时候变成故障 | 扰动计数保护、静态开关翻转、需求响应与切流争容量 | NERC 事件审查 |
| 第 6 章 · Runbook | 做能效变更前后查什么 | 13 项检查与量化阈值 | `snmpget`、Redfish、`calc/20.py` |

## 第 1 章 · PUE、WUE 与 CUE：三个比值共用一个分母

一座数据中心可以同时报出很好看的 PUE 和很难看的 WUE，原因是这两个数在同一套冷却设备上此消彼长。

### 1.1 定义、单位与理想值

PUE 由 The Green Grid 提出，WP#49 给出了完整的定义和测量方法 [[1]](https://www.thegreengrid.org/system/files/store/WP49-PUE%20A%20Comprehensive%20Examination%20of%20the%20Metric_v6.pdf)，国际标准 ISO/IEC 30134-2 在 2026 年 1 月发布了第 2 版 [[15]](https://www.iso.org/standard/30134-2)。The Green Grid 随后用同一个分母定义了碳和水两个指标：2010 年的 WP#32 定义 CUE [[3]](https://web.archive.org/web/20160509043109/http://www.thegreengrid.org:80/~/media/WhitePapers/Carbon%20Usage%20Effectiveness%20White%20Paper_v3.pdf)，2011 年的 WP#35 定义 WUE。WP#35 特意说明，WUE 的分母与 PUE、CUE 用同一个 IT 设备能耗值，这样三个指标始终挂在一起 [[2]](https://web.archive.org/web/20110618033852/http://www.thegreengrid.org:80/~/media/WhitePapers/WUE)。

$$\text{PUE} = \frac{E_{\text{total}}}{E_{\text{IT}}},\qquad \text{WUE} = \frac{W_{\text{site}}}{E_{\text{IT}}},\qquad \text{CUE} = \frac{M_{\text{CO}_2}}{E_{\text{IT}}} = \text{CEF} \times \text{PUE}$$

三者的单位和理想值不同。PUE 无量纲，下限 1.0，上不封顶；WUE 的单位是 L/kWh，CUE 的单位是 kgCO2e/kWh，理想值都是 0，同样没有上限。WUE 的分子是现场用水，包括加湿用水，以及为冷却或现场发电而蒸发掉的水 [[2]](https://web.archive.org/web/20110618033852/http://www.thegreengrid.org:80/~/media/WhitePapers/WUE)；Microsoft 公布 WUE 时写的口径是「加湿与冷却的年耗水量除以 IT 设备总能耗」，与此一致 [[4]](https://www.microsoft.com/en-us/microsoft-cloud/blog/2024/12/09/sustainable-by-design-next-generation-datacenters-consume-zero-water-for-cooling/)。CUE 里的 CEF 是所在地区当年的电网碳排放因子，WP#32 建议取政府公布的数据 [[3]](https://web.archive.org/web/20160509043109/http://www.thegreengrid.org:80/~/media/WhitePapers/Carbon%20Usage%20Effectiveness%20White%20Paper_v3.pdf)。

WP#35 还定义了一个容易被忽略的 WUEsource，把发电侧的耗水也算进来 [[2]](https://web.archive.org/web/20110618033852/http://www.thegreengrid.org:80/~/media/WhitePapers/WUE)：

$$\text{WUE}_{\text{source}} = \text{EWIF} \times \text{PUE} + \text{WUE}$$

EWIF 是每发一度电在电厂消耗的水。WP#35 附录给的推荐值是：风电和光伏为 0，燃气 0.8 L/kWh，燃煤 2.2 L/kWh，核电 3.3 L/kWh，不清楚电源构成时用美国火电总体值 1.8 L/kWh。PUE 越高，发电侧耗水越多，所以 WUE 和 PUE 不能分开看；三个指标也都只覆盖运营阶段，不含建设和设备制造 [[2]](https://web.archive.org/web/20110618033852/http://www.thegreengrid.org:80/~/media/WhitePapers/WUE)。

### 1.2 公开数据怎么读

Google 是公开 PUE 数据最完整的运营方之一。它 2025 年全机群的年均 PUE 为 1.09，计算方法是对所有达到稳定运行的大型数据中心做连续测量，报滚动 12 个月的值，覆盖所有季节和全部开销来源。它的开销边界比多数报告宽：除机械与电气损耗外，还包括变电站、变压器、水处理厂、员工餐厅和健身房这类附属建筑以及办公空间，这段说明写在页面 2013 年各季度的报告里，原话是不计这些可以做到 1.06 或更低（当时机群滚动 PUE 为 1.12）；纳入统计的园区门槛是 5 MW [[5]](https://datacenters.google/efficiency/)。

同一页面保留了 2008 年第一次公开时的数据：当年第 3 季度 6 个数据中心的能量加权滚动 PUE 为 1.21 [[5]](https://datacenters.google/efficiency/)。从 1.21 到 1.09，非 IT 开销从 0.21 降到 0.09，少了 57%；不过 Google 在 2011–2013 年间几次把天然气、办公空间和更多站内设施计入开销，2008 年的 1.21 用的是更窄的边界，两数并不同口径，按同一边界算降幅只会更大。Google 用 2025 年 Uptime 行业均值 1.54 算出自己的开销低 83%；换成 Uptime 2026 年的均值 1.52 [[6]](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/UptimeInstitute.GlobalDataCenterSurvey.2026.pdf)，0.09 对 0.52，仍是低 83%。

![同一机群各园区的非 IT 开销相差近 4 倍](assets/20-efficiency-sustainability/fig-02.svg)

机群均值掩盖了园区之间的差别。2026 年第 2 季度，Google 机群的季度 PUE 是 1.10、滚动值 1.09；园区滚动值最低的是俄亥俄 Lancaster 的 1.04，最高的是新加坡二期和内华达 Storey County 的 1.15，非 IT 开销相差近 4 倍。按 PUE − 1 排列，部分园区依次是 Omaha 0.05、Fredericia 0.06、Eemshaven 0.07、Dublin 0.08、Hamina 0.09、Inzai 0.10、新加坡一期 0.12、彰化 0.13。新园区还没有滚动值，只有季度值，例如亚利桑那 Mesa 在 2026 年第 1、2 季度分别是 1.22 和 1.28 [[5]](https://datacenters.google/efficiency/)。Mesa 是 Google 在高缺水风险地区选用风冷的园区之一 [[8]](https://www.gstatic.com/gumdrop/sustainability/google-2025-environmental-report.pdf)，它的 PUE 偏高与风冷在热气候下的能耗一致；但新园区处在投运爬坡期，轻载本身也会抬高 PUE，公开资料没有把两者拆开，这里只能算推断。

Uptime 的提醒可以作为读这些数的前提：设计目标、冗余目标和气候都会影响 PUE，电力与水耗、温度设定点与 IT 能效之间的取舍也不在 PUE 的范围内，它适合看同一站点随时间的变化，不适合在少数几座不同设施之间比较。Uptime 2026 年的样本里，87% 的受访者采集能耗数据，79% 采集 PUE，采集用水数据的超过一半 [[6]](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/UptimeInstitute.GlobalDataCenterSurvey.2026.pdf)。

水的公开数据更少，口径也更乱。Microsoft 报告上一财年数据中心平均 WUE 为 0.30 L/kWh，比 2021 年的 0.49 L/kWh 改善 39%，原因包括减少浪费、扩大运行温度范围和使用再生水 [[4]](https://www.microsoft.com/en-us/microsoft-cloud/blog/2024/12/09/sustainable-by-design-next-generation-datacenters-consume-zero-water-for-cooling/)。Google 报告 2024 年自营数据中心和办公室合计耗水约 81 亿加仑（约 310 亿升），72% 的取水来自缺水风险低的水源。有人会拿这个数除以数据中心用电量 30,825,600 MWh [[8]](https://www.gstatic.com/gumdrop/sustainability/google-2025-environmental-report.pdf)，得到约 1.00 L/kWh，然后当作 WUE 和 Microsoft 的 0.30 比较。这个比值的分子含办公室用水，分母是数据中心总用电而不是 IT 用电，与 WUE 的定义两头都对不上；而且 Microsoft 的 0.30 按取水量计，Google 这个数是耗水量，两边的分子也不是同一个量。

监管在推动口径统一。欧盟能效指令要求能耗较大的数据中心报告能效与水耗数据，授权条例 (EU) 2024/1364 规定了报告的信息和关键指标，欧盟委员会在 2026 年 9 月 21 日提出了统一的数据中心评级方案 [[16]](https://energy.ec.europa.eu/topics/energy-efficiency/energy-efficiency-targets-directive-and-rules/energy-efficiency-directive/energy-performance-data-centres_en)。

### 1.3 节水与节电的跷跷板

WP#35 用一个例子说明两者的取舍：直接膨胀式（DX）空调不用水，冷却塔靠蒸发排热；换成 DX 后现场用水下降，但 DX 往往效率更低，多出的电在发电侧要耗水，整个流域的总耗水可能反而上升 [[2]](https://web.archive.org/web/20110618033852/http://www.thegreengrid.org:80/~/media/WhitePapers/WUE)。

用本篇 `calc/20.py` 的示意参数算一遍。设计 A 用冷却塔蒸发冷却，PUE 1.15，WUE 0.30 L/kWh；设计 B 用零蒸发的风冷冷机，PUE 1.35，WUE 为 0：

```text
== 1. xUE family
  Site vs source water per IT kWh (illustrative designs):
    EWIF 1.8  A evaporative            PUE 1.15  WUE 0.30  WUEsource 2.37 L/kWh
    EWIF 1.8  B air-cooled zero-evap   PUE 1.35  WUE 0.00  WUEsource 2.43 L/kWh
    EWIF 0.0  A evaporative            PUE 1.15  WUE 0.30  WUEsource 0.30 L/kWh
    EWIF 0.0  B air-cooled zero-evap   PUE 1.35  WUE 0.00  WUEsource 0.00 L/kWh
  10 MW IT = 87600 MWh/yr IT; total A 100740 MWh, B 118260 MWh, B uses 17520 MWh (17.4%) more
  Source water per year at EWIF 1.8: A 208 ML, B 213 ML
```

![现场省下的水，在火电电网的发电侧又用回来](assets/20-efficiency-sustainability/fig-03.svg)

读法：电网以火电为主（EWIF 1.8 L/kWh）时，B 现场一滴水不用，但每 kWh IT 电量对应的总耗水 2.43 L 比 A 的 2.37 L 还多；10 MW IT 负载一年下来，B 多用 17,520 MWh 电（多 17.4%），总耗水 213 ML 对 A 的 208 ML。电网以风光为主（EWIF 为 0）时，B 的 0 L/kWh 才是真正的节水。所以「换风冷是否节水」取决于电网，而「换风冷多耗多少电」不取决于电网。

运营方的做法印证了这个取舍。Microsoft 的零蒸发设计用芯片级冷却和闭式循环，每个数据中心每年避免超过 1.25 亿升用水；它承认用机械制冷替代蒸发冷却会抬高 PUE，并靠更高的冷却水温和高效节能冷机把年能耗的增加压到很小，2024 年 8 月起所有新设计都采用这一方案，凤凰城和 Mt. Pleasant 的项目 2026 年试点，按新设计建的站点从 2027 年底开始陆续投运 [[4]](https://www.microsoft.com/en-us/microsoft-cloud/blog/2024/12/09/sustainable-by-design-next-generation-datacenters-consume-zero-water-for-cooling/)。Google 用水风险框架逐个园区评估：英国 Waltham Cross 的水源在近年干旱中承压，评估为高风险，于是改用常规运行不耗水的风冷，亚利桑那 Mesa 和乌拉圭 Canelones 也是同样处理 [[8]](https://www.gstatic.com/gumdrop/sustainability/google-2025-environmental-report.pdf)。

从可靠性看，选哪种冷却方式等于选哪一种故障模式。蒸发冷却依赖补水，补水中断时冷却塔的储水时间就是倒计时，见 [FAC-06](./06-chillers-heatwave.md) 第 3.3 节和第 5.3 节的示意场景；风冷冷机在极端高温下降额，见同篇第 3.1 节；2022 年伦敦热浪中两家云厂商的冷却系统失效，见同篇第 5.1 节。

## 第 2 章 · 碳强度的两种口径：位置法、市场法与逐小时匹配

同一家公司同一年的范围二排放，可以合规地报出相差几倍的两个数。

### 2.1 GHG Protocol 的双重报告

GHG Protocol 的 Scope 2 Guidance（2015）定义了两种方法。基于位置的方法反映用电所在电网的平均排放强度，主要用电网平均排放因子。基于市场的方法反映企业有意选择（或无从选择）的电力，排放因子来自合约工具：能源属性证书（如 REC、GO）、购电协议（PPA）、供电商专属排放率，以及没有这些合约时的剩余组合（residual mix）。在提供这类合约工具的市场有业务的公司，要同时报告两个结果并分别标注，指南称之为双重报告 [[7]](https://ghgprotocol.org/sites/default/files/2023-03/Scope%202%20Guidance.pdf)。

两种方法回答不同的问题。位置法回答「我用的电在当地电网上对应多少排放」；市场法回答「我的采购决策让我对应多少排放」。

### 2.2 一份公开清单里的两个数

Google 2025 年环境报告给出了 Alphabet 2024 年范围二排放的分区域表 [[8]](https://www.gstatic.com/gumdrop/sustainability/google-2025-environmental-report.pdf)：

| 区域 | 基于位置（tCO2e） | 基于市场（tCO2e） | 倍数 |
|---|---|---|---|
| 北美 | 8,293,200 | 1,161,200 | 7.14 |
| 欧洲、中东与非洲 | 1,033,800 | 82,700 | 12.50 |
| 拉美 | 147,100 | 13,900 | 10.58 |
| 亚太 | 1,809,100 | 1,801,300 | 1.00 |
| 全球合计 | 11,283,200 | 3,059,100 | 3.69 |

![同一份清单，位置法是市场法的 3.69 倍，亚太几乎没差](assets/20-efficiency-sustainability/fig-04.svg)

全球合计按位置法是 1,128.3 万吨，按市场法是 305.9 万吨，前者是后者的 3.69 倍。北美 829.3 万吨对 116.1 万吨，欧洲中东非洲 103.4 万吨对 8.3 万吨，拉美 14.7 万吨对 1.4 万吨；亚太 180.9 万吨对 180.1 万吨，几乎没有差别。市场法只有在当地能买到并认领无碳电力合约时才会低于位置法，亚太两数接近，说明这部分用电基本没有被合约覆盖。同一份报告写道，2024 年数据中心用电增长 27%，数据中心能源排放下降 12%，原因是新的清洁能源投入使用 [[8]](https://www.gstatic.com/gumdrop/sustainability/google-2025-environmental-report.pdf)；这个降幅主要来自采购；报告也写明美国多数电网本身在变清洁，对降幅有小幅贡献。

对 SRE 来说，看到碳排放数字先问口径，两种方法不能混在一张趋势图里；做碳感知调度时，按全年用量匹配的市场法排放不会因为把作业从晚上挪到中午而变化（推断：全年采购量和用电量都没变），能反映时间的是逐小时的电网碳强度或下面的逐小时 CFE 比例。

### 2.3 全年 100% 与逐小时无碳能源

Google 自 2017 年起每年保持全球用电 100% 可再生能源匹配，同时追求 24/7 无碳能源（CFE）：2024 年这一比例从 64% 升到 66%，20 个有自营数据中心的电网区里有 9 个达到至少 80% [[8]](https://www.gstatic.com/gumdrop/sustainability/google-2025-environmental-report.pdf)。两个数的区别在匹配的时间粒度。

Google 2021 年公开的方法论给出了逐小时 CFE 的算法 [[17]](https://www.gstatic.com/gumdrop/sustainability/24x7-carbon-free-energy-methodologies-metrics.pdf)：

$$\text{CFE}(h) = \frac{\min(L_h, G_h) + \left[L_h - \min(L_h, G_h)\right] \times g_h}{L_h}$$

其中 $`L_h`$ 是该小时用电，$`G_h`$ 是该小时合约无碳电力的发电量，$`g_h`$ 是电网自身的无碳比例。某小时合约发电超过用电，超出的部分不计入，不能直接记到别的小时；方法论只提到用电池等储能把它存下来、在合约不足的小时放出时才算。方法论里的算例：合约 15 MWh、用电 35 MWh、电网无碳 60%，得 15 + 20 × 60% = 27 MWh，CFE 为 77% [[17]](https://www.gstatic.com/gumdrop/sustainability/24x7-carbon-free-energy-methodologies-metrics.pdf)。

用 `calc/20.py` 做一个一天的示意：100 MW 平稳负载，每天用电 2,400 MWh；签一份每天发 2,400 MWh 的光伏合约，按天看恰好 100% 匹配；电网无碳比例取 40%。

```text
  PPA energy 2400 MWh/day vs load 2400 MWh/day (annual-style match 100%)
  flat 100 MW, grid CFE 40%: contracted 1000 MWh + grid 560 MWh -> hourly CFE 65.0%
  shaped load (80 inflexible + 480 MWh flexible, cap 130 MW): [80, 80, 80, 80, 130, 130, 130, 130, 120, 80, 80, 80]
  shaped: contracted 1240 MWh + grid 464 MWh -> hourly CFE 71.0% (+6.0 points)
```

![按天算 100% 匹配，按小时只有 65%，移峰后到 71%](assets/20-efficiency-sustainability/fig-05.svg)

光伏合约从 06 点起每 2 小时的平均出力依次为 20、160、320、360、260、80 MW，其余时段为 0；中午远超负载，超出部分作废；夜间全靠电网，只拿到 40%。平铺负载下合约电力只用上 1,000 MWh，加上电网的 560 MWh，逐小时 CFE 为 65.0%。如果有 20%（480 MWh）的负载可以挪动，集群功率上限 130 MW，把它们集中到光伏最强的时段，合约电力用上 1,240 MWh，CFE 升到 71.0%，多 6.0 个百分点，而全天用电量和合约量都没变。这正是第 3 章碳感知调度的用武之地，也说明它的上限受集群功率上限约束。

### 2.4 CUE 算例：电网比 PUE 更重要

CUE 把碳强度和 PUE 乘在一起，两个因素哪个影响大可以直接比较。示意：10 MW IT 负载，基准为电网 0.60 kgCO2e/kWh、PUE 1.40：

```text
  CUE grid 0.60, PUE 1.40  = 0.84 kgCO2e/kWh_IT -> 10 MW IT: 73584 tCO2e/yr (vs base +0.0%)
  CUE grid 0.60, PUE 1.10  = 0.66 kgCO2e/kWh_IT -> 10 MW IT: 57816 tCO2e/yr (vs base -21.4%)
  CUE grid 0.10, PUE 1.40  = 0.14 kgCO2e/kWh_IT -> 10 MW IT: 12264 tCO2e/yr (vs base -83.3%)
```

把 PUE 从 1.40 降到 1.10，排放少 21.4%；PUE 不动、把电网碳强度从 0.60 降到 0.10，排放少 83.3%。两组 CEF 都是示意值。CUE 里的 CEF 用位置法还是市场法的因子，结果也会不同，报 CUE 时同样要写明口径。

## 第 3 章 · 碳感知调度与需求响应：把算力当作可调负荷

数据中心用电的增长，把「能不能少用一点电」从环保话题变成了电网可靠性问题。

美国能源部发布的 LBNL 报告估计，美国数据中心用电从 2014 年的 58 TWh 增长到 2023 年的 176 TWh，占全国用电约 4.4%，2028 年将达到 325–580 TWh，占 6.7%–12% [[18]](https://www.energy.gov/articles/doe-releases-new-report-evaluating-increase-electricity-demand-data-centers)。IEA 估计 2024 年全球数据中心用电约 415 TWh，约占全球用电 1.5%，到 2030 年翻倍以上，达到约 945 TWh。IEA 同时指出，面向 AI 的数据中心资本密集度是电解铝厂的 10 倍，削减负荷代价很高，但很多数据中心留有备用服务器容量，可以考虑激励运营方用这部分容量或备用发电与储能参与电网调节 [[19]](https://www.iea.org/reports/energy-and-ai/executive-summary)。

### 3.1 Google 的碳智能计算平台

Google 在 2020 年上线碳智能计算平台，把非紧急的计算任务（例如 Google 相册新滤镜的生成、YouTube 视频处理、Google 翻译添加新词）挪到低碳电力充足的时段，第一版只在同一数据中心内按时间挪动 [[20]](https://blog.google/inside-google/infrastructure/data-centers-work-harder-sun-shines-wind-blows/)。Radovanović 等 2023 年在 IEEE Transactions on Power Systems 上发表了这套系统的方法 [[9]](https://doi.org/10.1109/TPWRS.2022.3173250)，要点如下。

- **只动柔性负载**：Search、Maps、YouTube 这类面向用户的服务和云客户的虚拟机不受影响，系统只约束可以推迟的作业。
- **日前规划、逐小时上限**：每天取各电网区次日逐小时的平均碳强度预报，预测每个集群次日的柔性与非柔性用量，再用风险感知的优化为每个集群算出次日每小时的虚拟容量曲线（VCC），在碳强度高的时段压低柔性负载的可用容量。
- **当日总量守恒**：柔性负载在各小时的增减之和为 0，保证所有柔性作业当天完成；优化同时受集群功率封顶和合同功率上限约束。
- **功率模型**：用分段线性函数把集群 CPU 用量映射到功率，超过 95% 的功率域日平均绝对百分比误差低于 5%。
- **可靠性设计**：配置逐步推出、可回滚；集群提前拿到次日 VCC，留出降载时间；柔性负载当日需求持续得不到满足时触发 SLO 违约检测和反馈。

![碳感知调度只动柔性负载，按小时给次日设容量上限](assets/20-efficiency-sustainability/fig-06.svg)

论文讨论了用平均碳强度还是边际碳强度作为信号 [[9]](https://doi.org/10.1109/TPWRS.2022.3173250)，这与第 2.2 节的口径问题是同一类问题：信号不同，挪动的方向就可能不同。

### 3.2 从降碳到需求响应

Google 2023 年 10 月公开了把同一套软件用于需求响应的做法：电网运营方预告某地将出现供电紧张时，系统为指定数据中心生成逐小时指令，在事件期间限制非紧急任务，事件过后再补跑，可行时把部分任务转到另一个电网上的数据中心；Search、Maps、YouTube、Google Cloud 和 Workspace 不受影响。公开的实例有三类：2022 年 12 月到 2023 年 3 月欧洲天然气短缺期间，在荷兰、比利时、爱尔兰、芬兰和丹麦的数据中心每天 17–21 点的用电高峰削减负荷；2022 年和 2023 年夏季参加台湾电力公司的可靠性计划，每天高峰时段降负荷；在俄勒冈、内布拉斯加和美国东南部的热浪和寒潮期间配合当地电力公司降负荷 [[10]](https://cloud.google.com/blog/products/infrastructure/using-demand-response-to-reduce-data-center-power-consumption)。

2025 年 8 月，Google 宣布与 Indiana Michigan Power 和 Tennessee Valley Authority 签订协议，第一次以机器学习负载为对象提供需求响应；此前它在 Omaha Public Power District 的三次电网事件中削减过机器学习负载。同一篇文章也写明了边界：一个数据中心能有多大弹性是有限的，Search、Maps 和医疗等关键行业云客户对可靠性要求很高 [[11]](https://blog.google/inside-google/infrastructure/how-were-making-data-centers-more-flexible-to-benefit-power-grids/)。

### 3.3 可调负荷的算术：空载功耗与补跑

承诺给电网的是兆瓦，调度系统能直接控制的是 CPU 或加速器用量，两者之间隔着空载功耗。用线性功率模型 $`P = P_{\max} \times [\,i + (1 - i)\,u\,]`$ 做示意，$`i`$ 是空载功耗占峰值的比例，$`u`$ 是利用率：

```text
== 3. Flexible load
  20 MW cluster, idle 40%: util 70% -> 16.4 MW, 50% -> 14.0 MW; shed 2.4 MW (14.6% of power for 28.6% less CPU)
```

20 MW 集群、空载 40%（示意），利用率从 70% 降到 50%，CPU 用量少了 28.6%，功率只从 16.4 MW 降到 14.0 MW，少 14.6%。要兑现更大的削减，要么削更多算力，要么动态开关机器：论文只把「借助日前规划动态开关机器」列为这套方法可能的扩展 [[9]](https://doi.org/10.1109/TPWRS.2022.3173250)，并没有说已经这样做；关机的代价是恢复时要重新开机（推断，论文没有讨论）。

推迟的作业不会消失。当日总量守恒意味着削减窗口之后的几个小时要补跑：窗口里暂停 $`\Delta P`$ 兆瓦、持续 $`T`$ 小时，事后就有 $`\Delta P \times T`$ 兆瓦时的积压，要在功率上限以内的剩余空间里跑完。这块剩余空间也是故障切换时承接外区流量的余量，两者撞在一起时会发生什么，见第 5.3 节。

## 第 4 章 · 能效与可靠性的冲突：进风温度、ECO 模式与冷却方式

本章的三种做法省下的能量来自同一个地方：把原本留作缓冲的东西拿来用。

### 4.1 提高进风温度：失效率与失冷时间

ASHRAE TC 9.9 在 2011 年的温度指南白皮书里给出了服务器相对失效率随进风温度变化的表，称为 X 因子，以 20 ℃ 全年连续运行为 1.00：22.5 ℃ 为 1.13，25 ℃ 为 1.24，27.5 ℃ 为 1.34，30 ℃ 为 1.42，32.5 ℃ 为 1.48，35 ℃ 为 1.55，并给出上下界。白皮书的解释是：X 因子表示故障台数的相对增加，例如每 1,000 台每年 4 次故障的机房，X 因子为 1.2 时变成约 5 次。它还引用了两组现场数据：送风约 20 ℃ 的两个机房，刀片服务器 12 个月内需要硬件处理的比例为 2.5%–3.8%；一个海拔约 1,600 m、带风侧节能器、温度偶尔到 35 ℃ 的类似机房为 4.5% [[12]](https://ecoinfo.cnrs.fr/wp-content/uploads/2016/08/ashrae_2011_thermal_guidelines_data_center.pdf)。

X 因子要按时间加权使用。白皮书算的芝加哥风侧节能器案例，全年多数小时在 15–20 ℃，加权后 X 因子只有 0.99 [[12]](https://ecoinfo.cnrs.fr/wp-content/uploads/2016/08/ashrae_2011_thermal_guidelines_data_center.pdf)。把设定点整体上调、全年都在高温运行，是最不利的情形。用 `calc/20.py` 对 10,000 台服务器做示意，20 ℃ 时年硬件事件率取 3%（落在上面 2.5%–3.8% 的范围内）：

```text
  10,000 servers, 3%/yr at 20 C, continuous 20.0 C: 300 events/yr (264-342), +0
  10,000 servers, 3%/yr at 20 C, continuous 22.5 C: 339 events/yr (288-393), +39
  10,000 servers, 3%/yr at 20 C, continuous 25.0 C: 372 events/yr (312-429), +72
  10,000 servers, 3%/yr at 20 C, continuous 27.5 C: 402 events/yr (336-462), +102
  10,000 servers, 3%/yr at 20 C, continuous 30.0 C: 426 events/yr (357-489), +126
  10,000 servers, 3%/yr at 20 C, continuous 32.5 C: 444 events/yr (381-507), +144
  10,000 servers, 3%/yr at 20 C, continuous 35.0 C: 465 events/yr (405-522), +165
```

![进风从 20 ℃ 提到 27.5 ℃，硬件事件多三分之一](assets/20-efficiency-sustainability/fig-07.svg)

连续运行在 27.5 ℃，每年多 102 次硬件事件（上下界 336–462 次）；这些事件要进维修闭环，所需的备件和人工见 [FAC-15](./15-repair-rma-spares.md)。

提温还会吃掉另一块余量。The Green Grid 2012 年的 WP#50 总结运营方不愿扩大运行温度范围的原因，其中一条是更高的温度减少了处理制冷故障的余地和响应时间 [[21]](https://web.archive.org/web/20160222024549/http://www.thegreengrid.org:80/~/media/WhitePapers/WP50-Data%20Center%20Efficiency%20and%20IT%20Equipment%20Reliability%20at%20Wider%20Operating%20Temperature%20and%20Humidity%20Ranges.pdf)。用 [FAC-08](./08-thermal-ride-through.md) 第 4.1 节 10 kW 机柜的气固耦合升温斜率 2.19 ℃/min 线性外推：

```text
  start 20 C at 2.19 C/min: to 32 C 5.5 min, to 40 C 9.1 min
  start 22 C at 2.19 C/min: to 32 C 4.6 min, to 40 C 8.2 min
  start 25 C at 2.19 C/min: to 32 C 3.2 min, to 40 C 6.8 min
  start 27 C at 2.19 C/min: to 32 C 2.3 min, to 40 C 5.9 min
```

进风从 22 ℃ 提到 27 ℃，失冷后到 A1 允许上限 32 ℃ 的时间从 4.6 分钟减半到 2.3 分钟，到 40 ℃ 的时间从 8.2 分钟缩到 5.9 分钟。这里忽略了起点不同时服务器风扇和热容的变化，只用来看量级。

能耗方面也不是越高越省。服务器风扇功率按转速的三次方增长，进风越过约 25 ℃ 后，风扇多耗的电会吃掉冷机省下的电，而风扇功率计在 PUE 分母里，于是出现 PUE 下降、总输入功率上升的情况，完整算例见 [FAC-05](./05-air-cooling-airflow.md) 第 3.4 节。

### 4.2 ECO 模式：省下的几个百分点与 1–16 ms 的暴露

ECO 模式让负载平时走静态旁路、直接由市电供电，逆变器待命，市电异常时再切换。Schneider WP 157 估计启用后总能耗能省 2%–4%，并指出随着新一代 UPS 本身效率提高，这个收益在变小 [[13]](https://www.facilitiesnet.com/whitepapers/pdfs/apc_022812.pdf)。用 `calc/20.py` 对 20 MW IT 负载做示意（PUE 1.30，电网 0.40 kgCO2e/kWh）：

```text
  eco-mode 20 MW IT, online 96% -> bypass 99%: saves 0.631 MW = 2.4% of facility, 5530 MWh/yr, 2212 tCO2e/yr at CEF 0.40
  eco-mode 20 MW IT, online 97% -> bypass 99%: saves 0.417 MW = 1.6% of facility, 3649 MWh/yr, 1460 tCO2e/yr at CEF 0.40
```

在线效率 96% 时省 0.631 MW，占全站 2.4%，一年 5,530 MWh、约 2,212 吨 CO2e；在线效率已有 97% 时，只省 0.417 MW，占 1.6%。

代价在扰动发生的那几毫秒。WP 157 把 ECO 模式的响应拆成四步：检测到电源问题、判断是否以及如何响应、逆变器起动、转换开关动作；这四步合计 1–16 ms，其间电网扰动原样到达负载 [[13]](https://www.facilitiesnet.com/whitepapers/pdfs/apc_022812.pdf)。Schneider WP 1 按 IEC 62040-3 把旁路常态模式归为动态输出性能第 3 类，即允许最长 10 ms 中断，原因是检测断电、断开静态旁路开关并起动逆变器通常需要将近 10 ms [[22]](https://download.se.com/files?p_Doc_Ref=SPD_SADE-5TNM3Y_EN)。ITI（CBEMA）曲线给出了信息技术设备的耐受包络：严重跌落或完全中断最多 20 ms，跌到 70% 最多 0.5 s，跌到 80% 最多 10 s；该曲线适用于 120 V 标称电压的 60 Hz 系统 [[23]](https://portal.itic.org/resources/Oct2000Curve-UPDATED.doc)。

![ECO 模式下，电网跌落要穿过 UPS 1–16 ms 才被接住](assets/20-efficiency-sustainability/fig-08.svg)

一台服务器大概率撑得过 1–16 ms，WP 157 列出的失效方式都落在服务器之外 [[13]](https://www.facilitiesnet.com/whitepapers/pdfs/apc_022812.pdf)：

- 变压器断电 8 ms 后恢复供电，可能饱和并引起断路器跳闸；
- 带静态切换开关（STS）的 PDU 只要几毫秒失电就会切换状态，可能让配电系统进入不期望的状态，出现过载和负载掉电；
- 水泵和风机的保护装置可能在 16 ms 以内动作；
- 交换机等非服务器设备对 1–16 ms 的跌落不一定像服务器那样耐受；
- 静态开关挡不住半周波以内的过电压，谐波在两个方向上都不再隔离；
- 每次扰动都让逆变器从待命突然带满载，热冲击正好发生在最需要 UPS 的时刻。

WP 157 给出的运维建议之一，是在风暴临近时按流程关闭 ECO 模式；它还指出，开 ECO 以后模式切换更频繁、负载直接接触未经调理的电力，事后做电能质量取证的需要明显增加 [[13]](https://www.facilitiesnet.com/whitepapers/pdfs/apc_022812.pdf)。第 5.1 节 NERC 记录的那次故障，6 次电压跌落每次持续 42–66 ms，跌到 0.25–0.40 标幺值 [[14]](https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)，持续时间是 ITIC 曲线 20 ms 上限的 2.1–3.3 倍，靠 UPS 的隔离才能让 IT 设备不受影响；开着 ECO 的 UPS，每次都会让前 1–16 ms 透过去。

### 4.3 冷却方式：把故障模式从一处挪到另一处

第 1.3 节的水电取舍，在可靠性上对应三种不同的故障模式：

- **蒸发冷却**：依赖市政补水和水处理，补水中断后冷却塔储水是倒计时；水质失控会结垢，降低换热，见 [FAC-06](./06-chillers-heatwave.md) 第 3.3 节。
- **风冷冷机**：冷凝温度受室外干球温度限制，热浪中降额，N+1 可能在不知不觉中变成 N，见同篇第 3.1、3.2 节。
- **闭式液冷**：不耗水，但引入泄漏和失流两种秒级故障，见 [FAC-07](./07-liquid-cooling.md) 第 4 章。

Microsoft 的零蒸发方案把冷却水温度提高，以减少冷机耗电 [[4]](https://www.microsoft.com/en-us/microsoft-cloud/blog/2024/12/09/sustainable-by-design-next-generation-datacenters-consume-zero-water-for-cooling/)，这又回到了第 4.1 节的问题（推断，Microsoft 没有讨论这一点）：水温更高时，失去冷源后的缓冲更短。

## 第 5 章 · 典型故障与公开事故：负荷侧保护、需求响应与提温

能效决策很少作为根因出现在事故复盘里，它们改变的是事故发生时的余量。本章的公开事故来自电网监管机构的事件审查，另外三个是按机制构造的示意场景。案例库里已有的热浪事故（2022 年 7 月 19 日伦敦，Google Cloud 与 Oracle Cloud）与高温下的冷却失效相关，完整经过见 [FAC-06](./06-chillers-heatwave.md) 第 5.1 节，这里不再展开。

### 5.1 【公开事故】NERC 事件审查：2024-07-10 美国东部互联电网 230 kV 线路故障，约 1,500 MW 数据中心负荷同时转入备用电源

北美电力可靠性公司（NERC）在 2025 年 1 月 8 日发布了这次事件的审查报告 [[14]](https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)。报告没有点名涉及的数据中心运营方，只写明事件发生在东部互联电网中数据中心负荷高度集中的区域。以下经过与数字均来自该报告。

2024 年 7 月 10 日美国东部时间约 19:00，一条 230 kV 输电线路上的避雷器损坏，形成永久性故障。这条线路的自动重合闸配置为两端各尝试 3 次、错开进行，于是在 82 秒内出现 6 次系统故障；保护系统每次都正确切除了故障，最短一次 42 ms，最长 66 ms，故障期间负荷区电压跌到 0.25–0.40 标幺值。与这 6 次故障同时，同一区域减少了约 1,500 MW 负荷。这些负荷不是被电力公司的设备切掉的，而是用户侧的保护与控制把它们断开，经核实全部是数据中心类负荷 [[14]](https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)。

![82 秒里 6 次故障，第 3 次跌落时约 1,260 MW 离网](assets/20-efficiency-sustainability/fig-09.svg)

报告与数据中心业主沟通后确认，这些数据中心在扰动中把负荷转到了自己的备用电源系统。报告描述了三种行为：集中式 UPS（通常 2–5 MW）和机柜级 UPS（通常 3–4 kW）由电池接管，电网电压恢复后再把负荷转回电网，电网看到的是一次很快恢复的短时负荷损失；柴油旋转式 UPS（DRUPS）检测到扰动后由飞轮带载并起动柴油机，扰动清除后不会很快转回电网，通常要人工转回；第三种是电压扰动计数方案，在一定时间内检测到一定次数的扰动后，把负荷转到备用系统并保持，直到人工重新并网，典型整定是 1 分钟内 3 次。持续性的负荷减少大多与第 3 次电压跌落同时发生，也就是第 2 轮重合闸，那时约 1,260 MW 负荷离开电网，几个小时没有回来。报告的判断是：这次负荷损失的主要原因，是故障线路的自动重合闸序列与数据中心扰动计数保护之间的相互作用 [[14]](https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)。

用 `calc/20.py` 把报告表 1 的时刻换成相对秒数：第 3 次跌落发生在首次故障后 15.9 秒，落在 1 分钟窗口内；1,260 MW 占 1,500 MW 的 84%。

```text
  depression 1 at +0.0 s, 42 ms
  depression 2 at +0.5 s, 66 ms
  depression 3 at +15.9 s, 58 ms
  depression 4 at +21.3 s, 50 ms
  depression 5 at +76.2 s, 66 ms
  depression 6 at +81.7 s, 59 ms
  third depression 15.9 s after the first (< 60 s, trips a 3-in-1-min scheme)
  sustained 1,260 of 1,500 MW = 84%
```

负荷突减使频率升到 60.047 Hz，约 4 分钟后回到 60.0 Hz；电压最高升到 1.07 标幺值，调度员切除了本地并联电容器组才把电压调回正常范围。这次没有造成严重问题，重新并网也没出麻烦；但报告提醒，大量负荷如果不受控地重新并网，会给平衡机构和输电运营方带来困难，负荷并网的爬坡速率和发电爬坡一样关键 [[14]](https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)。

NERC 给输电运营方和规划方的建议是：要求大负荷提供动态响应模型，研究故障下可能损失的负荷量，配置自动重合闸时考虑电压敏感负荷，在运行协议里写明重新并网的爬坡速率；大负荷是否要注册为 NERC 实体，报告列为待回答的问题 [[14]](https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)。

对 SRE 有四点含义。第一，扰动计数保护是站点层面合理的可靠性选择，却让同一片电网里的多个数据中心对同一次线路故障同时做出同样的反应，这是物理故障域在电网尺度上的表现（站点级的共因分析见 [FAC-11](./11-physical-fault-domains.md)）。第二，转到备用电源以后，站点要靠柴发运行几个小时，燃料、柴发并机和失去市电那一路的冗余都变成了当下的问题，见 [FAC-02](./02-ups-generator.md) 第 3 章。第三，从电网看，这 1,260 MW 是一次不受控的需求响应，规模远大于第 3.2 节那些计划内的削减；数据中心越多地参与有序的需求响应，越需要把这类保护的整定、人工并网流程和爬坡速率告诉电网一方。第四，42–66 ms、0.25–0.40 标幺值的跌落超过了 ITIC 曲线的掉电耐受，UPS 的隔离在这里是必要条件，开着 ECO 的 UPS 会让每次跌落的前 1–16 ms 到达负载。

这起事件对电网接入要求与容量规划的含义，见 [FAC-19](./19-power-capacity-supply-chain.md) 第 5.1 节。

### 5.2 【示意】雷雨季开着 ECO 模式：STS 翻转让单电源交换机掉线

以下为按机制构造的示意场景，数字为算例。

一个 20 MW 的机房为了能效指标，把 A、B 两路的 UPS 都设为 ECO 模式，全年平均每月记录到 1–2 次切换。大部分服务器是双电源，分别接 A、B 两路；每排机柜顶部的单电源交换机经机柜级 STS 同时接到 A、B 两路。

雷雨夜里上游线路故障并重合闸，1 分钟内出现 3 次电压跌落，每次约 60 ms、跌到 0.35 标幺值。两路 UPS 每次都要从旁路切到逆变器，从跌落开始到逆变器带载约 12 ms，服务器电源在 ITIC 的 20 ms 以内，没有掉电。STS 的情况不同：它在跌落开始后几毫秒判定 A 路异常，切到 B 路，而 B 路接的是同一个电网，这时也在跌落；两路 UPS 接管后，STS 再按设定切回 A 路。第 3 次跌落时，交换机电源先经历约 12 ms 的跌落，紧接着又碰上 STS 的一次切换中断，累计接近 20 ms，交换机重启。6 个机柜的服务器全部在线，但网络不可达 4 分钟，上层把这 6 个机柜判为故障并开始迁移副本。

复盘指出三点：两路 UPS 都开 ECO 时，A、B 两路对电网扰动不再独立，STS 在两个同时跌落的电源之间来回切换，反而增加了中断；雷雨季没有关闭 ECO 的流程，WP 157 建议的做法没有落地 [[13]](https://www.facilitiesnet.com/whitepapers/pdfs/apc_022812.pdf)；UPS 的运行模式和每次切换没有进入监控，排查时只能靠现场面板，读法见 [FAC-02](./02-ups-generator.md) 第 1.3 节的 `upsOutputSource`。

### 5.3 【示意】需求响应窗口撞上跨区切流

以下为按机制构造的示意场景，数字为算例。

区域 A 的合同功率上限 24 MW，平时负载 18 MW，其中非柔性 12 MW、柔性 6 MW。运营方与当地电力公司签了需求响应协议，需求响应窗口持续 4 小时，窗口内负荷要压在 14 MW 以下。某天下午电网发出通知，窗口刚开始，区域 B 因故障整体切流，按预案有 6 MW 非柔性负载切到 A。

```text
  DR + failover: during window 20 MW vs target 14 (need 6 more, can pause 2, shortfall 4 MW); after window 24 MW vs cap 24 (headroom 0 MW); backlog 24 MWh
```

为了兑现 14 MW 的承诺，A 先暂停 4 MW 柔性负载；B 的 6 MW 切进来以后 A 到了 20 MW，再把剩下 2 MW 柔性也停掉，仍是 18 MW，比承诺多 4 MW。非柔性负载不能停，所以这 4 MW 只有两种处理：违约，或者把 B 的流量再分一部分到第三个区域。窗口结束后，A 的非柔性 12 MW、切入的 6 MW 和恢复的柔性 6 MW 合计 24 MW，正好顶到合同上限，没有空间补跑窗口里积压的 24 MWh 柔性作业，柔性负载当天的 SLO 违约。

这个场景里没有任何设备故障，冲突来自两份都正确的计划：需求响应按平时负载计算可削减量，切流预案按平时余量计算承接能力。Google 论文中的设计，柔性负载受当日总量和 SLO 约束，非柔性负载不受影响 [[9]](https://doi.org/10.1109/TPWRS.2022.3173250)，这意味着故障切换进来的流量不在可削减的范围内。需求响应能承诺的削减量，要按切流后的负载重新算，或者在协议里写明可靠性事件优先；切流余量的规划方法见 [SRE-13](https://zyaochen.github.io/sre-runbook/13-traffic-failover/)。

### 5.4 【示意】提温以后冷机跳机，降载阈值来不及响应

以下为按机制构造的示意场景，数字为算例。

一个 10 kW 机柜的机房为了延长自然冷却时间，把进风设定点从 22 ℃ 提到 27 ℃，仍在 ASHRAE 推荐区间以内，年度 PUE 下降。分级降载沿用 [FAC-08](./08-thermal-ride-through.md) 第 3.3 节按 22 ℃ 起点设计的五级阈值：28 ℃ 切走无状态流量，31 ℃ 训练存盘停机，34 ℃ 排空缓存，37 ℃ 停存储数据面，40 ℃ 停控制面。

```text
  start 22 C: FAC-08 thresholds T1-T5 (28/31/34/37/40 C) reached at 2.7, 4.1, 5.5, 6.8, 8.2 min
  start 27 C: FAC-08 thresholds T1-T5 (28/31/34/37/40 C) reached at 0.5, 1.8, 3.2, 4.6, 5.9 min
```

一台冷机跳机后，按 2.19 ℃/min 的斜率，第一级阈值 0.5 分钟后就触发，22 ℃ 起点时要 2.7 分钟；加上 15 秒防抖和约 15 秒的切流生效时间，第一级动作完成时进风已过 29 ℃。训练作业的存盘窗口从 4.1 分钟缩到 1.8 分钟，存储数据面在 4.6 分钟时停机，原设计里这一步在 6.8 分钟。

复盘把提温列为变更：设定点改变时，要按新起点重算每一级阈值的触发时间，并核对每一级动作的耗时是否还放得下；同时按第 4.1 节的 X 因子，评估连续高温运行带来的硬件事件增量。

## 第 6 章 · Runbook：能效变更前后的可靠性检查项

下面的检查项按「改之前、运行中、出事时」排列。数字阈值是本篇算例的量级，按自己机房的参数用 `calc/20.py` 重算。

- [ ] **PUE 报表口径**：核对测量类别、电表位置和边界（全站还是白空间），方法见 [FAC-05](./05-air-cooling-airflow.md) 第 4 章。IT 负载不变而 PUE 一个季度内变化超过 0.05，先查电表和边界有没有变，再查设备。
- [ ] **WUE 与 WUEsource 一起报**：报 WUE 时附上 PUE 和所在电网的 EWIF，按 $`\text{EWIF} \times \text{PUE} + \text{WUE}`$ 算出 WUEsource；比较两种冷却设计时，WUEsource 差距小于 0.1 L/kWh 视为持平，此时按能耗和故障模式选。
- [ ] **碳排放口径**：报表同时列位置法和市场法的范围二排放，并注明 CEF 的来源与年份；用于调度的碳信号只用逐小时的电网碳强度或 CFE 比例，不用全年匹配的市场法数字。
- [ ] **提温变更前重算失冷时间**：用 [FAC-08](./08-thermal-ride-through.md) 第 4.1 节的斜率，算出新设定点下到 32 ℃ 和 40 ℃ 的分钟数。到 32 ℃ 少于 3 分钟时，人工电话处置来不及，降载改为自动执行；各级降载阈值按新起点重算（第 5.4 节）。
- [ ] **提温后的硬件事件**：变更前后各统计 3 个月、每 1,000 台服务器每月的硬件事件数。增幅超过 ASHRAE X 因子对应温度的上界（例如 27.5 ℃ 时 1.54 倍）时，排查局部热点与回流，方法见 FAC-05 第 3.3 节。
- [ ] **进风温度分布**：批量读每台服务器的进风温度，例如 `ipmitool -I lanplus -H $BMC -U $USER -P $PASS sdr type Temperature | grep -i inlet`（传感器名因厂商而异，Redfish 读法见 FAC-05 第 2.4 节）。超过推荐区间上限 27 ℃ 的服务器占比大于 1% 时，暂停继续提温。
- [ ] **UPS 运行模式**：对每台 UPS 读 `snmpget -v2c -c $COMMUNITY $UPS UPS-MIB::upsOutputSource.0`，`bypass(4)` 表示负载正直接挂在市电上。把模式和每次切换写进时序库；一个月内切换超过 4 次，检查电网质量和 UPS 灵敏度设置。
- [ ] **雷雨季与电网检修预警**：收到雷暴预警或电力公司的检修、重合闸试验通知时，按流程把 ECO 模式的 UPS 切回在线双变换，事后再切回，并记录切换时刻（第 4.2 节）。
- [ ] **ECO 下游负载清单**：列出开着 ECO 的 UPS 下游所有 STS、变压器、单电源网络设备和风机水泵。清单里有单电源核心设备时，这一路 UPS 不开 ECO（第 5.2 节）。
- [ ] **电压扰动保护整定**：向设施方确认 UPS、DRUPS 和扰动计数方案的整定，例如几次、多长时间窗内转备用，以及是否要人工并网。人工并网的站点，演练从转备用到并网的完整流程并计时，并与电力公司约定重新并网的爬坡速率（第 5.1 节）。
- [ ] **转备用后的运行时长**：负荷转到柴发后超过 1 小时，按 [FAC-02](./02-ups-generator.md) 第 4.3 节核对剩余燃料小时数，低于 24 小时启动补油流程。
- [ ] **需求响应承诺与切流余量**：可承诺的削减量按切流后的负载计算，不超过切流状态下的柔性负载功率；用 $`P = P_{\max} \times [\,i + (1 - i)\,u\,]`$ 把算力削减换成功率削减（第 3.3 节）。协议里写明可靠性事件优先。
- [ ] **窗口后的补跑空间**：需求响应窗口结束后，积压量 $`\Delta P \times T`$ 大于「剩余功率空间 × 当日剩余小时数」时，柔性负载当日 SLO 会违约，提前告警并决定是否把积压迁到其他区域（第 5.3 节）。

## 延伸阅读

- 📎 [FAC-05｜制冷｜风冷与气流组织：冷热通道封闭、ASHRAE 温度区间、旁通与回流、PUE 口径](./05-air-cooling-airflow.md)：PUE 的 Category 0–3 测量类别、pPUE 边界，以及风扇三次方定律带来的「PUE 下降、总电耗上升」。
- 📎 [FAC-01｜供电｜数据中心供电链解剖：市电、中压、变压器、ATS、UPS、PDU 与 PSU 的冗余拓扑](./01-power-chain.md)：ECO 模式的效率收益与切换波形，供电链各级效率。
- 📎 [FAC-02｜供电｜UPS 与柴油发电机：电池放电时长、柴发启动带载、燃料储备与切换失败](./02-ups-generator.md)：IEC 62040-3 分类、`upsOutputSource` 的读法和转柴发后的燃料储备。
- 📎 [FAC-06｜制冷｜冷机、冷却塔与热浪：制冷链冗余、设计湿球温度与极端高温下的制冷失效](./06-chillers-heatwave.md)：蒸发冷却的补水与结垢、风冷冷机的高温降额。
- 📎 [FAC-08｜制冷｜制冷中断后的热时间常数：升温速率、蓄冷、温度告警阈值与有序关机次序](./08-thermal-ride-through.md)：本篇失冷时间算例用到的升温斜率与五级降载阈值。
- 📎 [FAC-19｜AI 设施｜电力容量与供应链：电网接入、交付周期、选址约束与容量规划提前量](./19-power-capacity-supply-chain.md)：电网接入与容量规划。
- 📎 [FAC-21｜索引｜设施排障 Runbook 总表与公开设施事故案例库](./21-facility-runbook-index.md)：全书 Runbook 与公开事故汇总。
- 📎 [CTL-17｜算力与流量护栏｜功率封顶控制环：机柜与机房超额订阅、封顶时延与优先级降频](https://zyaochen.github.io/sre-control/17-power-capping-control/)：需求响应在机柜和集群层的执行手段。
- 📎 [CTL-18｜算力与流量护栏｜GPU 功耗墙与热降频：功率上限、时钟调节与同步训练中的慢节点放大](https://zyaochen.github.io/sre-control/18-gpu-power-thermal-throttling/)：削减机器学习负载功率时，降频对同步训练的影响。
- 📎 [SRE-13｜韧性｜流量调度与故障切换：DNS、Anycast、全局负载均衡与切流](https://zyaochen.github.io/sre-runbook/13-traffic-failover/)：切流余量的规划，对应第 5.3 节的冲突。

## 参考文献

[1] Victor Avelar, Dan Azevedo, Alan French (Eds.). PUE: A Comprehensive Examination of the Metric, White Paper #49 (The Green Grid, 2012) [https://www.thegreengrid.org/system/files/store/WP49-PUE%20A%20Comprehensive%20Examination%20of%20the%20Metric_v6.pdf](https://www.thegreengrid.org/system/files/store/WP49-PUE%20A%20Comprehensive%20Examination%20of%20the%20Metric_v6.pdf)

[2] The Green Grid. Water Usage Effectiveness (WUE): A Green Grid Data Center Sustainability Metric, White Paper #35 (2011，Internet Archive 存档) [https://web.archive.org/web/20110618033852/http://www.thegreengrid.org:80/~/media/WhitePapers/WUE](https://web.archive.org/web/20110618033852/http://www.thegreengrid.org:80/~/media/WhitePapers/WUE)

[3] The Green Grid. Carbon Usage Effectiveness (CUE): A Green Grid Data Center Sustainability Metric, White Paper #32 (2010，Internet Archive 存档) [https://web.archive.org/web/20160509043109/http://www.thegreengrid.org:80/~/media/WhitePapers/Carbon%20Usage%20Effectiveness%20White%20Paper_v3.pdf](https://web.archive.org/web/20160509043109/http://www.thegreengrid.org:80/~/media/WhitePapers/Carbon%20Usage%20Effectiveness%20White%20Paper_v3.pdf)

[4] Steve Solomon. Sustainable by design: Next-generation datacenters consume zero water for cooling (Microsoft Cloud Blog, 2024) [https://www.microsoft.com/en-us/microsoft-cloud/blog/2024/12/09/sustainable-by-design-next-generation-datacenters-consume-zero-water-for-cooling/](https://www.microsoft.com/en-us/microsoft-cloud/blog/2024/12/09/sustainable-by-design-next-generation-datacenters-consume-zero-water-for-cooling/)

[5] Google. Power usage effectiveness: Google data centers efficiency (2026) [https://datacenters.google/efficiency/](https://datacenters.google/efficiency/)

[6] Uptime Institute. Uptime Institute Global Data Center Survey 2026 (2026) [https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/UptimeInstitute.GlobalDataCenterSurvey.2026.pdf](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/UptimeInstitute.GlobalDataCenterSurvey.2026.pdf)

[7] World Resources Institute, WBCSD. GHG Protocol Scope 2 Guidance (2015) [https://ghgprotocol.org/sites/default/files/2023-03/Scope%202%20Guidance.pdf](https://ghgprotocol.org/sites/default/files/2023-03/Scope%202%20Guidance.pdf)

[8] Google. 2025 Environmental Report (2025) [https://www.gstatic.com/gumdrop/sustainability/google-2025-environmental-report.pdf](https://www.gstatic.com/gumdrop/sustainability/google-2025-environmental-report.pdf)

[9] Ana Radovanović, Ross Koningstein, Ian Schneider, et al. Carbon-Aware Computing for Datacenters, IEEE Transactions on Power Systems 38(2): 1270–1280 (2023) [https://doi.org/10.1109/TPWRS.2022.3173250](https://doi.org/10.1109/TPWRS.2022.3173250)

[10] Varun Mehra, Raiden Hasegawa. Supporting power grids with demand response at Google data centers (Google Cloud Blog, 2023) [https://cloud.google.com/blog/products/infrastructure/using-demand-response-to-reduce-data-center-power-consumption](https://cloud.google.com/blog/products/infrastructure/using-demand-response-to-reduce-data-center-power-consumption)

[11] Michael Terrell. How we're making data centers more flexible to benefit power grids (Google, 2025) [https://blog.google/inside-google/infrastructure/how-were-making-data-centers-more-flexible-to-benefit-power-grids/](https://blog.google/inside-google/infrastructure/how-were-making-data-centers-more-flexible-to-benefit-power-grids/)

[12] ASHRAE TC 9.9. 2011 Thermal Guidelines for Data Processing Environments – Expanded Data Center Classes and Usage Guidance (ASHRAE, 2011) [https://ecoinfo.cnrs.fr/wp-content/uploads/2016/08/ashrae_2011_thermal_guidelines_data_center.pdf](https://ecoinfo.cnrs.fr/wp-content/uploads/2016/08/ashrae_2011_thermal_guidelines_data_center.pdf)

[13] Neil Rasmussen. Eco-mode: Benefits and Risks of Energy-saving Modes of UPS Operation, White Paper 157 Rev 0 (Schneider Electric, 2011) [https://www.facilitiesnet.com/whitepapers/pdfs/apc_022812.pdf](https://www.facilitiesnet.com/whitepapers/pdfs/apc_022812.pdf)

[14] NERC. Incident Review: Considering Simultaneous Voltage-Sensitive Load Reductions (2025) [https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf](https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)

[15] ISO/IEC. ISO/IEC 30134-2:2026 Information technology — Data centres key performance indicators — Part 2: Power usage effectiveness (PUE), Edition 2 (2026) [https://www.iso.org/standard/30134-2](https://www.iso.org/standard/30134-2)

[16] European Commission. Energy performance of data centres (2026) [https://energy.ec.europa.eu/topics/energy-efficiency/energy-efficiency-targets-directive-and-rules/energy-efficiency-directive/energy-performance-data-centres_en](https://energy.ec.europa.eu/topics/energy-efficiency/energy-efficiency-targets-directive-and-rules/energy-efficiency-directive/energy-performance-data-centres_en)

[17] Google. 24/7 Carbon-Free Energy: Methodologies and Metrics (2021) [https://www.gstatic.com/gumdrop/sustainability/24x7-carbon-free-energy-methodologies-metrics.pdf](https://www.gstatic.com/gumdrop/sustainability/24x7-carbon-free-energy-methodologies-metrics.pdf)

[18] U.S. Department of Energy. DOE Releases New Report Evaluating Increase in Electricity Demand from Data Centers (2024) [https://www.energy.gov/articles/doe-releases-new-report-evaluating-increase-electricity-demand-data-centers](https://www.energy.gov/articles/doe-releases-new-report-evaluating-increase-electricity-demand-data-centers)

[19] IEA. Energy and AI: Executive summary (2025) [https://www.iea.org/reports/energy-and-ai/executive-summary](https://www.iea.org/reports/energy-and-ai/executive-summary)

[20] Ana Radovanovic. Our data centers now work harder when the sun shines and wind blows (Google, 2020) [https://blog.google/inside-google/infrastructure/data-centers-work-harder-sun-shines-wind-blows/](https://blog.google/inside-google/infrastructure/data-centers-work-harder-sun-shines-wind-blows/)

[21] The Green Grid. Data Center Efficiency and IT Equipment Reliability at Wider Operating Temperature and Humidity Ranges, White Paper #50 (2012，Internet Archive 存档) [https://web.archive.org/web/20160222024549/http://www.thegreengrid.org:80/~/media/WhitePapers/WP50-Data%20Center%20Efficiency%20and%20IT%20Equipment%20Reliability%20at%20Wider%20Operating%20Temperature%20and%20Humidity%20Ranges.pdf](https://web.archive.org/web/20160222024549/http://www.thegreengrid.org:80/~/media/WhitePapers/WP50-Data%20Center%20Efficiency%20and%20IT%20Equipment%20Reliability%20at%20Wider%20Operating%20Temperature%20and%20Humidity%20Ranges.pdf)

[22] Jim Spitaels, Linda Zhang, Paul Lin. The Different Types of UPS Systems, White Paper 1 Version 10 (Schneider Electric, 2024) [https://download.se.com/files?p_Doc_Ref=SPD_SADE-5TNM3Y_EN](https://download.se.com/files?p_Doc_Ref=SPD_SADE-5TNM3Y_EN)

[23] Information Technology Industry Council. ITI (CBEMA) Curve Application Note (2000) [https://portal.itic.org/resources/Oct2000Curve-UPDATED.doc](https://portal.itic.org/resources/Oct2000Curve-UPDATED.doc)

---

上一篇：[FAC-19｜AI 设施｜电力容量与供应链：电网接入、交付周期、选址约束与容量规划提前量](./19-power-capacity-supply-chain.md) · [目录](./README.md) · 下一篇：[FAC-21｜索引｜设施排障 Runbook 总表与公开设施事故案例库](./21-facility-runbook-index.md)
