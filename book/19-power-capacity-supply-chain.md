# FAC-19｜AI 设施｜电力容量与供应链：电网接入、交付周期、选址约束与容量规划提前量

> **一句话**：机房里的供电链可以用 2N 堆出冗余，供电链上游的交付周期却只能靠提前量来吸收。发电项目从申请接入到投运的中位数在 2025 年是 61 个月，变电站主变与发电机升压变压器 2024 年的交期是 80–210 周，大型输电项目常要 5–7 年，而一栋数据中心楼 12–18 个月就能建完。按示意算例，年负载增长 30%、交付周期 5 年时，现有容量用到 26.9% 就要启动下一期。
>
> 🎯 **这篇文档解决什么问题**：电力容量有四个反直觉现象。一是楼先建好、电后到：单栋楼的施工周期比一台大型变压器的交期还短；二是排队里的申请量远大于将来真正的负载，ERCOT 跟踪的大负载申请约 410 GW，是它小时峰值纪录 91.1 GW 的 4.5 倍，发电侧 2000–2020 年申请的容量只有 13% 建成；三是增长越快，立项越要提前，在高增长下按「利用率到 80% 再扩」触发扩容来不及；四是接入以后，大负载自己会成为电网的扰动源，2024 年 7 月一次 230 kV 线路故障让约 1,500 MW 数据中心负载同时离开电网，NERC 随后发出二级警示，建议输电方把穿越能力、建模和爬坡限值写进大负载的接入要求。
>
> 使用方式：第 1 章讲发电侧与负载侧两条接入队列，第 2 章讲变压器、开关柜和柴发的交期以及变压器容量换算，第 3 章讲电网容量、电价、水和本地电源要求怎样约束选址，第 4 章给出容量规划提前量的算法与关键路径；第 5 章是 NERC 事件评审、ERCOT 加密矿场事件、弗吉尼亚 Dominion 暂停接入三起公开事件和一个示意场景。值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **电网接入以年计**：LBNL 的《Queued Up》2026 版统计，2025 年投运的发电项目从提交接入申请到商业运行的中位数是 61 个月，2015 年是 36 个月，2008 年是 22 个月；2000–2020 年提交申请的容量，到 2025 年底只有 13% 建成，75% 已撤回[[1]](https://emp.lbl.gov/sites/default/files/2026-06/Queued%20Up%202026%20Edition.pdf)。
- **负载侧也在排队**：ERCOT 在 2026 年 3 月跟踪着约 410 GW 申请接入的大负载，约 87% 是数据中心[[2]](https://web.archive.org/web/20261022045251/https://www.ercot.com/files/docs/2026/04/09/ERCOTLargeLoadUpdate-April9HouseStateAffairsHearing.pdf)；ERCOT 的小时峰值负荷纪录是 2026 年 7 月 22 日的 91.1 GW[[3]](https://www.eia.gov/todayinenergy/detail.php?id=67906)。弗吉尼亚的 Dominion 在 2024 年 7 月通知客户，今后的大负载接入预计比以往多花 12–36 个月[[4]](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)。
- **变压器交期从不到一年拉长到两年多**：NIAC 2024 年的报告引用 Wood Mackenzie 的数据，变压器平均交期从 2021 年约 50 周拉长到 2024 年的 120 周，变电站主变与发电机升压变压器为 80–210 周[[5]](https://www.cisa.gov/sites/default/files/2024-09/NIAC_Addressing%20the%20Critical%20Shortage%20of%20Power%20Transformers%20to%20Ensure%20Reliability%20of%20the%20U.S.%20Grid_Report_06112024_508c_pdf_0.pdf)；NREL 记录的配电变压器交期最长约 2 年，是 2022 年以前的 4 倍[[6]](https://web.archive.org/web/20250314010120/https://www.nrel.gov/docs/fy24osti/87653.pdf)；DOE 2014 年的报告里，2010 年大型电力变压器的平均交期，国内厂还是 5–12 个月、国外厂 6–16 个月[[7]](https://www.energy.gov/sites/prod/files/2014/04/f15/LPTStudyUpdate-040914.pdf)。开关柜和柴发本篇没有找到政府或行业报告给出的交期数字，只有运营方调查的受影响比例。
- **提前量由增长率和交付周期共同决定**：现有容量用到 $`u^* = 1/(1+g)^L`$ 时启动下一期，下一期恰好在用满时通电。按本篇示意算例，年增长 10%、交付 5 年时 $`u^*`$ 是 62.1%，年增长 30% 时降到 26.9%；研究结论出来再订变压器的方案交付要 55 个月，而建楼链只要 33 个月。
- **接入以后，负载本身成了电网的扰动源**：NERC 的事件评审记录，2024 年 7 月 10 日东部互联电网一次 230 kV 线路故障，约 1,500 MW 数据中心负载因用户侧保护同时转入备用电源，其中约 1,260 MW 几个小时没有回到电网[[8]](https://web.archive.org/web/20251101075708/https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)；NERC 在 2025 年 9 月发出二级警示，建议输电方把穿越性能、高速录波、爬坡限值和单一事故最大失负荷写进大负载接入要求[[9]](https://web.archive.org/web/20261123201403/https://www.nerc.com/globalassets/programs/bpsa/alerts/2025/nerc-alert-level-2--large-loads.pdf)。

本篇是 AI 设施阶段的电力篇，位置在全书供电链的最上游。[FAC-01](./01-power-chain.md) 从市电进线讲到 PSU，假设进线已经在那里；本篇讲进线本身从哪里来、要等多久。它落在两个维度上。电力连续性维度上，本篇处理的是容量够不够和什么时候到，冗余拓扑的算术仍沿用 FAC-01 与 [FAC-04](./04-tier-availability-math.md)。物理故障域维度上，本篇补上电网这一层：同一座变电站的负载上限、同一片电网里多个站点的保护整定，都会让本以为独立的站点一起动作。选址的自然灾害一面见 [FAC-10](./10-natural-hazards-siting.md)，能效、碳与需求响应见 [FAC-20](./20-efficiency-sustainability.md)。

![从电厂到机柜，交付最慢的几段都在园区红线以外](assets/19-power-capacity-supply-chain/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · 电网接入 | 申请接入以后要等多久，申请量能不能当负载用 | 发电接入队列、大负载接入研究、批次研究与重复研究 | Queued Up、ERCOT 与 PJM 文件 |
| 第 2 章 · 长交期设备 | 变压器、开关柜、柴发要提前多久下单，要订几台 | 交期、排产与运输、kW 与 kVA 换算、冗余台数 | DOE、NIAC、NREL 报告，`calc/19.py` |
| 第 3 章 · 选址约束 | 先看电价还是先看电网，水和本地电源要求怎么算 | 单站负载上限、输电工期、电价差、表后电源 | EIA 电价表、JLARC、CRU 决定 |
| 第 4 章 · 规划提前量 | 现有容量用到多少时启动下一期 | 触发利用率、关键路径、延误吸收 | `calc/19.py` 与甘特图 |
| 第 5 章 · 公开事故 | 大负载同时离网和接入受阻是怎样发生的 | 用户侧保护共因、穿越失败、输电约束 | NERC 事件评审、JLARC |
| 第 6 章 · Runbook | 规划与运维各查什么 | 12 项检查与阈值 | 接入文件、采购清单、BMS 与录波 |

## 第 1 章 · 电网接入：发电和负载两条队列，排队以年计

数据中心向电网要容量，要等两条队列。一条是电力公司为这个负载做接入研究，并新建或升级变电站和输电线路；另一条是整个区域为新增负载补充电源，新电厂要在发电接入队列里排队。两条队列的时长都以年计，后一条的数据公开得更完整。

### 1.1 发电侧：从申请到投运的中位数超过 5 年

LBNL 的《Queued Up》系列统计美国发电与储能项目的接入队列，数据来自 7 个 ISO/RTO 和 50 个非 ISO 平衡区，覆盖约 98% 的现有装机。2026 版的数据截至 2025 年底：约 8,200 个项目在排队，合计 1,312 GW 发电和约 749 GW 储能[[1]](https://emp.lbl.gov/sites/default/files/2026-06/Queued%20Up%202026%20Edition.pdf)。

时长方面，报告给出三组中位数[[1]](https://emp.lbl.gov/sites/default/files/2026-06/Queued%20Up%202026%20Edition.pdf)：

- 从接入申请（IR）到商业运行（COD）：2025 年投运的项目是 61 个月，2015 年是 36 个月，2008 年是 22 个月。
- 从接入申请到签订接入协议（IA）：2025 年签约的是 45 个月。
- 从接入协议到商业运行：2025 年是 31 个月，2008 年是 21 个月。报告把这一段的拉长主要归于接入流程之外的因素，例如采购与购电协议、许可和输电工程的完工。

三组中位数来自不同的样本，不能相加。规模越大等得越久：2010 年以来投运的项目里，5 MW 以下的中位数是 20 个月，5–20 MW 是 34 个月，100–200 MW 是 54 个月，200 MW 以上的接近 5 年（59 个月）；20 MW 是 FERC 大、小型发电机接入程序的分界，大型程序的研究时长中位数是小型的 2 倍。不受 FERC 管辖的 ERCOT 较快，2010 年以来从申请到签约平均 24 个月，其他地区按服务类型（ERIS 与 NRIS）平均是 37–41 个月[[1]](https://emp.lbl.gov/sites/default/files/2026-06/Queued%20Up%202026%20Edition.pdf)。

![发电项目从申请到投运的中位数，从 22 个月拉长到 61 个月](assets/19-power-capacity-supply-chain/fig-02.svg)

队列里的大多数项目最后不会建成。2000–2020 年提交申请的容量，到 2025 年底 13% 投运、75% 撤回、10% 仍在排队[[1]](https://emp.lbl.gov/sites/default/files/2026-06/Queued%20Up%202026%20Edition.pdf)。按这个比例，每建成 1 GW，队列里大约要先出现 7.7 GW 的申请。弗吉尼亚议会审计机构 JLARC 2024 年的数据中心报告写道，在最有利的条件下，开发并建成一座新电厂也要 5 年以上，设备采购的长交期是障碍之一[[4]](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)。数据中心的新增负载最终要靠这些新电源来平衡，区域里没有富余电源时，新电源 5 年以上的建设周期会传导到负载接入上；PJM 对没有自带电源的新增负载采取「先接入、再管理」（第 1.2 节），就是电源跟不上时的一种处理方式。

### 1.2 负载侧：多大算大负载，研究怎样排期

负载接入没有像发电那样统一的全国统计，规则散在各电网运营方和电力公司的文件里。NERC 大负载工作组 2025 年 7 月的白皮书整理了几种门槛[[10]](https://web.archive.org/web/20261113062942/https://www.nerc.com/globalassets/who-we-are/standing-committees/rstc/3_doc_white-paper-characteristics-and-risks-of-emerging-large-loads.pdf)：

- ERCOT 把 75 MW 以上定为大负载，到这个规模，输电服务商通常要为全部申请负载建设输电升级；与发电机同址的负载门槛降到 20 MW。ERCOT 2022 年起执行临时的大负载接入流程，输电服务商提交的接入研究要满足 NERC 标准 FAC-002-2。
- NYISO 对 115 kV 及以上电压接入的 10 MW 以上负载、115 kV 以下接入的 80 MW 以上负载做系统影响研究。
- Dominion 以 100 MW 为界：100 MW 以下可以只用隔离开关 T 接到输电线上，100 MW 以上要建环形母线；规划准则把单座变电站的负载上限定为 300 MW，N-1 和 N-1-1 事故下的失负荷都不超过 300 MW。数据中心大多接在 230 kV。
- PJM 董事会在 2026 年 1 月的决定里，提议把单一接入点 50 MW 及以上的新增负载定义为大负载（用于后续拟定的费率与手册条款）[[11]](https://web.archive.org/web/20261201191401/https://www.pjm.com/-/media/DotCom/about-pjm/who-we-are/public-disclosures/2026/20260116-pjm-board-letter-re-results-of-the-cifp-process-large-load-additions.pdf)。

研究怎样排期，ERCOT 2026 年 4 月在德州众议院听证会上的材料讲得最直接[[2]](https://web.archive.org/web/20261022045251/https://www.ercot.com/files/docs/2026/04/09/ERCOTLargeLoadUpdate-April9HouseStateAffairsHearing.pdf)。现行流程是每个项目单独研究；同一输电区域里只要有另一个项目进来，之前的研究结论全部作废，尚未通电的项目要重新研究。没有容量预留时，项目会被新申请反复拖回重新研究，交付周期可能因此延长数年。ERCOT 正在改成批次研究：大约每 6 个月把收到的申请放在一起研究，研究分配出的容量予以保留，不再被后来者推翻。德州公用事业委员会同期提出的接入规则草案，要求签中间协议时提交每 MW 50,000 美元的财务担保，其中 20% 可退[[2]](https://web.archive.org/web/20261022045251/https://www.ercot.com/files/docs/2026/04/09/ERCOTLargeLoadUpdate-April9HouseStateAffairsHearing.pdf)。

JLARC 的报告补上了另一面：电力公司在输电改进完成之前不能接入新的大负载，例如北弗吉尼亚需要一条新输电线时，这条线投运之前新的数据中心负载就接不进来[[4]](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)。PJM 董事会则明确不设立专门的负载接入队列，改为两条路径：负载方自带的新电源可以走加速接入通道（Expedited Interconnection Track），通道针对的是发电项目：处理时限是申请后 10 个月，要求发电项目 3 年内投运、容量大于 250 MW（UCAP）；没有自带电源而区域供给不足的新增负载，按「先接入、再管理」处理，紧急情况下先于紧急前需求响应被削减[[11]](https://web.archive.org/web/20261201191401/https://www.pjm.com/-/media/DotCom/about-pjm/who-we-are/public-disclosures/2026/20260116-pjm-board-letter-re-results-of-the-cifp-process-large-load-additions.pdf)。第 4.4 节会讲这对运维意味着什么。

### 1.3 申请量不等于负载

LBNL 2024 年的《United States Data Center Energy Usage Report》估计，美国数据中心用电在 2014–2016 年稳定在约 60 TWh，2023 年达到 176 TWh，占全国用电的 4.4%；2028 年的情景区间是约 325–580 TWh，占全国用电的 6.7%–12.0%，按平均容量利用率 50% 折算，对应 74–132 GW 的电力需求[[12]](https://web.archive.org/web/20241231170842/https://eta-publications.lbl.gov/sites/default/files/2024-12/lbnl-2024-united-states-data-center-energy-usage-report.pdf)。2023 年的 176 TWh 摊到全年，平均功率约 20.1 GW。

申请量要比这些数字大得多。ERCOT 2026 年 3 月 26 日跟踪的大负载申请约 410 GW，同一份材料里发电接入申请是 453,562 MW（约 453.6 GW）[[2]](https://web.archive.org/web/20261022045251/https://www.ercot.com/files/docs/2026/04/09/ERCOTLargeLoadUpdate-April9HouseStateAffairsHearing.pdf)；EIA 记录 ERCOT 的小时峰值负荷在 2026 年 7 月 22 日创下 91.1 GW 的纪录，比 2023 年 8 月 10 日的上一纪录 85.5 GW 高 6%[[3]](https://www.eia.gov/todayinenergy/detail.php?id=67906)。410 GW 是峰值纪录的 4.5 倍，87% 的数据中心份额折合约 357 GW。

![ERCOT 跟踪的大负载申请是历史峰值负荷的 4.5 倍](assets/19-power-capacity-supply-chain/fig-03.svg)

电网规划方给这些申请打了折扣。PJM 2026 年的长期负荷预测认为，未来 10 年夏季峰值年均增长 3.6%，2036 年达到 222,106 MW，10 年增加 65,733 MW；这一版在 2032 年以前低于 2025 版，原因之一是大负载调整的口径变了：近期年份只计入有确定承诺（电力服务义务或施工承诺）的项目，远期项目视为不确定并打折计入[[13]](https://web.archive.org/web/20261027104947/https://www.pjm.com/-/media/DotCom/library/reports-notices/load-forecast/2026-load-report.pdf)。PJM 董事会的决定把「剔除重复申请」列为负荷预测改进项，并提到 2027/2028 年度容量拍卖的出清结果距目标备用率差 5.6%[[11]](https://web.archive.org/web/20261201191401/https://www.pjm.com/-/media/DotCom/about-pjm/who-we-are/public-disclosures/2026/20260116-pjm-board-letter-re-results-of-the-cifp-process-large-load-additions.pdf)。

对数据中心一方，一份接入申请只是一个排队位置。电网按研究结论、财务担保和输电进度决定什么时候给多少，申请时写的通电日期可以被推迟，第 5.3 节就是一例。

## 第 2 章 · 长交期设备：变压器交期有公开数字，开关柜和柴发只有调查

接入研究定下电压等级和容量以后，园区要采购主变压器、中压开关柜、园区内的配电变压器和柴发。这一章只写有政府或行业公开报告支撑的交期数字；找不到报告的设备，只给调查比例，不补数字。

### 2.1 大型电力变压器：制造几个月，排队一两年

DOE 2014 年的报告把大型电力变压器限定在额定容量 100 MVA 及以上，一台重约 100–400 吨，价格以百万美元计。2010 年的平均交期，国内厂 5–12 个月，国外厂 6–16 个月；需求高时会升到 18–24 个月，在关键原材料或部件（例如高压套管）难以采购、或需要大量新设计时，可能超过 20 个月，极端情况到 5 年；高压套管本身的交期可达 5 个月[[7]](https://www.energy.gov/sites/prod/files/2014/04/f15/LPTStudyUpdate-040914.pdf)。

DOE 2022 年的电网供应链评估把交期拆开：在材料齐全的前提下，制造一台大型电力变压器平均要 12–16 周，测试 1 周，准备发运 1 周；国内运输几天到一周，国际海运最长 6 周；最难的是从运输枢纽到变电站的最后 5–10 英里，平均 1 个月，最长 3 个月；疫情期间国际运输曾长达 6 个月[[14]](https://www.energy.gov/sites/default/files/2022-02/Electric%20Grid%20Supply%20Chain%20Report%20-%20Final.pdf)。国内交付按平均值把这些段加起来约 4–5 个月，国际海运和最后一段都按上限算也只有约 8.5 个月，而 2021 年的平均交期已约 50 周[[5]](https://www.cisa.gov/sites/default/files/2024-09/NIAC_Addressing%20the%20Critical%20Shortage%20of%20Power%20Transformers%20to%20Ensure%20Reliability%20of%20the%20U.S.%20Grid_Report_06112024_508c_pdf_0.pdf)。由此推断，交期的大头是等排产和等材料，不在制造本身。

NIAC 2024 年 6 月的报告给出了近年的数字：电力公司或发电开发商订一台变压器，可能要等 2–4 年，而 2020 年时只要几个月；美国一家大型电力变压器工厂披露，新订单要等 5 年。报告引用 Wood Mackenzie 的数据，变压器交期从 2021 年约 50 周拉长到 2024 年平均 120 周，变电站主变与发电机升压变压器这两类大型变压器在 80–210 周之间；变压器价格比疫情开始时高 80%[[5]](https://www.cisa.gov/sites/default/files/2024-09/NIAC_Addressing%20the%20Critical%20Shortage%20of%20Power%20Transformers%20to%20Ensure%20Reliability%20of%20the%20U.S.%20Grid_Report_06112024_508c_pdf_0.pdf)。按每月 30.44 天折算，120 周约 27.6 个月，80–210 周约 18.4–48.3 个月。

![变压器交期有公开数字，开关柜和柴发只有调查比例](assets/19-power-capacity-supply-chain/fig-04.svg)

### 2.2 配电变压器：数量多，规格分散

把中压降到用电电压的配电变压器，交期同样被拉长。NREL 2024 年的研究写道，电力公司遇到的配电变压器交期最长约 2 年，是 2022 年以前的 4 倍，过去 3 年价格上涨最多到 4–9 倍；原因包括疫情后积压的需求、熟练工人招不到也留不住、部件供应链问题，以及取向电工钢、铝和铜的短缺[[6]](https://web.archive.org/web/20250314010120/https://www.nrel.gov/docs/fy24osti/87653.pdf)。按「2 年是 4 倍」反推，2022 年以前大约 6 个月。

园区里把中压降到 400 V 或 480 V 的变压器承担同样的功能，数量远多于主变。第 2.4 节的算例里，一栋 20 MW IT 负载的楼在 2N 拓扑下要 28 台 2,500 kVA 的变压器。任何一台晚到，那一路就凑不齐，楼也就不能按设计的冗余通电。

### 2.3 开关柜与柴发：只有调查比例

中压开关柜和柴发没有找到政府或行业机构发布的交期数字，本篇不写具体周数。能引用的是 Uptime Institute 2024 年 10–11 月做的供应链调查，453 家数据中心业主或运营方作答[[15]](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2024%20Supply%20Chain%20Survey%203-Pager%20-%20Final.pdf)：

- 过去 18 个月遭遇重大供应链中断的比例，从两年前的 21% 降到 9%。
- 在受扰的运营方中（多选，n=260），受影响最大的设施设备依次是配电单元与部件 38%、柴油发电机组 33%、UPS 30%、机房空调 29%、开关柜 23%。
- 对未来 2–3 年，运营方预计受影响最大的是制冷设备（34%）和柴油发电机组（27%）。
- 供应链问题造成的最大影响，选「扩建或新建工程延误」和「容量规划困难」的各占 24%。

柴发的数量同样可观。JLARC 统计，弗吉尼亚每个数据中心站点平均有 54 台获得排放许可的发电机，单台通常 1–3 MW，全州约 8,000 台[[4]](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)。这些机组受排放许可约束：州环境质量部门限定它们什么时候可以运行、运行多久、年排放上限多少，几乎所有在用的数据中心都使用 Tier 2 柴油机，只允许在紧急情况和例行维护测试时运行[[4]](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)。新增柴发时，排放许可和设备一样是交付链上的一段。

### 2.4 变压器容量与负载的换算

变压器按视在功率 kVA 标定，IT 负载按有功功率 kW 统计，中间隔着 PUE 和功率因数。Schneider Electric 第 15 号白皮书的定义是：VA 额定值总是大于或等于瓦特额定值，两者之比叫功率因数；带功率因数校正（PFC）的电源，瓦特与 VA 基本相等，功率因数 0.99–1.0，约 1996 年以后生产的服务器、交换机和存储阵列都用这种电源[[16]](https://www.datacenterexperts.com/files/dcim/Watts%20and%20Volt-Amps%20Powerful%20Confusion.pdf)。设施负载里还有制冷电机等其他负载，整体功率因数低于 IT 设备，本篇示意取 0.95。PUE 取 Uptime 2024 年全球调查的行业平均值 1.56[[17]](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2024.GlobalDataCenterSurvey.Report.pdf)。

$$S_{\text{kVA}} = \frac{P_{\text{IT}} \times \text{PUE}}{\text{PF}}$$

`python3 calc/19.py` 第 4 节的输出：

```text
== 4. Transformer sizing (illustrative: IT 20 MW, PUE 1.56, PF 0.95) ==
facility 31,200 kW -> 32,842 kVA = 32.8 MVA
  2,500 kVA units, 2N: 28 units, installed 70.0 MVA (213% of load), normal loading 47%
  2,500 kVA units, N+1: 15 units, installed 37.5 MVA (114% of load), normal loading 88%
  40 MVA main units, 2N: 2 units, installed 80 MVA, normal loading 41%
  20 MVA main units, N+1: 3 units, installed 60 MVA, normal loading 55%
300 MW substation cap / PUE 1.56 = 192.3 MW IT
1,000 MW campus at 300 MW per substation: 4 substations
```

![20 MW IT 负载折成 32.8 MVA，2N 要装 28 台 2,500 kVA 变压器](assets/19-power-capacity-supply-chain/fig-05.svg)

读法有三点。第一，20 MW 的 IT 负载在设施入口是 31.2 MW、32.8 MVA；用 2,500 kVA 的低压变压器，2N 每路 14 台、共 28 台，装机 70.0 MVA，是负载的 213%，常态负载率 47%；N+1 共 15 台，常态负载率 88%。2N 与 N+1 的取舍在 [FAC-01](./01-power-chain.md) 第 2.3 节，这里只看它对采购数量的影响：2N 几乎让台数翻倍，交期风险也随之翻倍。第二，主变压器同理，2N 用两台 40 MVA，常态负载率 41%；N+1 用三台 20 MVA，常态负载率 55%。第三，反过来用，单座变电站 300 MW 的负载上限在 PUE 1.56 下只能支撑约 192.3 MW 的 IT 负载，1,000 MW 设施负载的园区至少要接 4 座变电站。

## 第 3 章 · 选址约束：电网容量先于电价

电价决定每年花多少钱，电网容量决定能不能接上、什么时候接上。四类约束里，电网容量和输电工期排在前面。

### 3.1 电网容量与输电工期

JLARC 的报告写道，大型输电项目通常要 5–7 年；PJM 在 2023 年 12 月为弗吉尼亚提出的约 35 亿美元输电项目，大部分为服务数据中心需求，目标是在 2027 年 6 月投运，JLARC 认为这个 3.5 年的工期可能不现实[[4]](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)。如果一个园区的接入依赖一条新线路，那么这条线路的投运日就是园区的最早通电日，第 4.2 节的方案 C 会算出它的代价。

爱尔兰是电网容量直接改写选址规则的例子。爱尔兰公用事业监管委员会（CRU）2025 年 12 月发布的决定写明，数据中心用电占全国用电的比例从 2015 年的 5% 升到 2024 年的 22%，按已签约需求，EirGrid 预计 2034 年升到 31%。新政策继续要求新接入的数据中心在现场或就近配置与其最大进口容量相当的发电或储能，这部分电源要参加批发电力市场；系统运营方要逐个判断申请位置是否处于受限区域，并定期公布电网可用容量[[18]](https://www.cru.ie/about-us/news/the-cru-publishes-its-decision-on-new-electricity-connection-policy-for-data-centres/)。

### 3.2 电价：同样 100 MW，一年差 1.5 亿美元

EIA《Electric Power Monthly》表 5.6.A 给出各州分用户类别的平均电价。2026 年 9 月的工业电价，得州 6.99 美分/kWh，华盛顿州 7.59，弗吉尼亚 9.86，加州 24.17，全国 9.52[[19]](https://www.eia.gov/electricity/monthly/epm_table_grapher.php?t=epmt_5_6_a)。按 100 MW 平均负载全年运行（876,000 MWh）计算：

```text
  Texas 6.99 cents/kWh -> 61.2 M USD per year
  Washington 7.59 cents/kWh -> 66.5 M USD per year
  U.S. total 9.52 cents/kWh -> 83.4 M USD per year
  Virginia 9.86 cents/kWh -> 86.4 M USD per year
  California 24.17 cents/kWh -> 211.7 M USD per year
  California - Texas: 150.5 M USD; ratio 3.5x
```

加州与得州的年电费相差约 1.5 亿美元，是 3.5 倍。这是单月的行业平均价，不是数据中心实际签订的电价；另外，低电价地区往往也是接入申请最多的地区，ERCOT 的 410 GW 申请就是一例。

![电价让年电费差 3.5 倍，先卡住选址的却是电网容量](assets/19-power-capacity-supply-chain/fig-06.svg)

### 3.3 水与气候

LBNL 2024 年的报告估计，美国数据中心直接耗水从 2014 年的 212 亿升增加到 2023 年的 660 亿升，约为 3.1 倍，其中超大规模和托管数据中心占 84%；超大规模数据中心 2028 年预计耗水 600–1,240 亿升[[12]](https://web.archive.org/web/20241231170842/https://eta-publications.lbl.gov/sites/default/files/2024-12/lbnl-2024-united-states-data-center-energy-usage-report.pdf)。JLARC 认为弗吉尼亚整体水资源充足，数据中心目前的用水可持续，但对那些没有大量地表水、又处在地下水管理区的地方，水源要紧得多[[4]](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)。冷却方式决定了站点是更依赖电还是更依赖水，这组取舍和 WUE 的口径见 [FAC-20](./20-efficiency-sustainability.md)；气候对自然冷却小时数和热浪下冷机余量的影响见 [FAC-10](./10-natural-hazards-siting.md) 第 4.3 节和 [FAC-06](./06-chillers-heatwave.md)。

### 3.4 表后电源与自建电源

电网给不了容量时，一个办法是把负载直接接在电厂一侧。FERC 2024 年 11 月 1 日的命令记录了宾夕法尼亚 Susquehanna 核电站的例子：2023 年的接入协议允许在两台机组后面各接最多 150 MW 的同址负载，同时要求装设保护，确保没有电力从电网流向这部分负载，并在现场发电失去时让同址负载与之分离；2024 年 PJM 提交修订，把同址负载从 300 MW 增加到 480 MW，FERC 驳回了这份修订[[20]](https://www.ferc.gov/sites/default/files/2024-11/20241101-3061_ER24-2172-000.pdf)。这条保护要求意味着，接在电厂表后的数据中心和那台机组属于同一个物理故障域，机组跳闸时负载随之断开，由此推断，站内的 UPS 与柴发要按失去全部外部电源来设计。前面提到的爱尔兰新规和 PJM 的自带电源通道[[11]](https://web.archive.org/web/20261201191401/https://www.pjm.com/-/media/DotCom/about-pjm/who-we-are/public-disclosures/2026/20260116-pjm-board-letter-re-results-of-the-cifp-process-large-load-additions.pdf)，走的是同一个方向：让新增负载自己带来电源。

## 第 4 章 · 容量规划提前量：增长率乘以交付周期

这一章把前三章的时长和负载增长放在一起，回答：现有容量用到多少时，下一期就要立项。

### 4.1 触发利用率

设负载以年增长率 $`g`$ 复合增长，下一期容量从立项到通电要 $`L`$ 年。要让下一期恰好在现有容量用满时通电，立项时的利用率要满足：

$$u^* = \frac{1}{(1+g)^{L}}$$

反过来，当前负载为 $`L_0`$、容量为 $`C`$ 时，离用满还剩的年数是 $`T = \ln(C/L_0) / \ln(1+g)`$。`python3 calc/19.py` 第 6 节：

```text
g=10%: L=2y 82.6%, L=3y 75.1%, L=4y 68.3%, L=5y 62.1%, L=6y 56.4%, L=7y 51.3%
g=20%: L=2y 69.4%, L=3y 57.9%, L=4y 48.2%, L=5y 40.2%, L=6y 33.5%, L=7y 27.9%
g=30%: L=2y 59.2%, L=3y 45.5%, L=4y 35.0%, L=5y 26.9%, L=6y 20.7%, L=7y 15.9%
PJM-like g=3.6%, L=5y: 83.8%
headroom: 100 MW at 60 MW, g=30%: 1.95 years
headroom: 100 MW at 35 MW, g=30%: 4.00 years
```

![年增长 30%、交付 5 年，利用率到 26.9% 就要立项](assets/19-power-capacity-supply-chain/fig-07.svg)

增长率是本篇的示意参数，不是任何一家公司的数据。可以对照的是，PJM 预测的区域夏季峰值年增长是 3.6%[[13]](https://web.archive.org/web/20261027104947/https://www.pjm.com/-/media/DotCom/library/reports-notices/load-forecast/2026-load-report.pdf)，按 5 年交付，$`u^*`$ 是 83.8%，传统的「用到八成再扩」在这个增长率下还来得及；单个园区的增长率可以远高于区域平均，本篇示意取到年增长 30%，此时，交付 5 年就要在 26.9% 立项。100 MW 的园区用到 60 MW 时，在 30% 增长下只剩 1.95 年，比第 2 章变压器的平均交期（约 27.6 个月）还短；用到 35 MW 时还剩 4.00 年。

这个公式假设增长率不变、通电后一次给足。现实中两处会改变结论：增长率本身有误差，误差随提前量放大，这部分的缓冲算法见 [CTL-10](https://zyaochen.github.io/sre-control/10-predictive-scaling-headroom/)；大负载常常分期通电、逐年爬升，NERC 的二级警示专门要求对分多年爬升的负载在每一期都做投运验收[[9]](https://web.archive.org/web/20261123201403/https://www.nerc.com/globalassets/programs/bpsa/alerts/2025/nerc-alert-level-2--large-loads.pdf)，计划要按分期的日期逐段计算。

### 4.2 关键路径：并行的几条链取最长

交付周期 $`L`$ 是几条并行链里最长的那一条。下面用公开资料范围内的示意值拼三种方案（单位：月）：选址与土地 6，负载接入研究 18（示意值；Dominion 2024 年通知的 12–36 个月是在以往基础上额外多花的时间，不是研究本身的时长），变压器 28（约 120 周），新输电线路 60（JLARC 5–7 年的下限），设计 6，施工 18（JLARC 12–18 个月的上限），安装调试与通电 3。

```text
building chain alone: 33 months
  A order transformer after study: 55 months = 4.6 years; trigger at g=30% 30.0%, at g=10% 64.6%
  B pre-order transformer at site selection: 37 months = 3.1 years; trigger at g=30% 44.5%, at g=10% 74.5%
  C new transmission line needed: 87 months = 7.3 years; trigger at g=30% 14.9%, at g=10% 50.1%
```

![关键路径在变压器和输电线路，建楼的 33 个月不是瓶颈](assets/19-power-capacity-supply-chain/fig-08.svg)

- **方案 A，研究结论出来再订变压器**：选址 6 + 研究 18 + 变压器 28 + 通电 3 = 55 个月。建楼链 33 个月，楼会空等将近两年。
- **方案 B，选址后立即订变压器**：变压器与接入研究并行，关键路径缩到 37 个月，触发利用率从 30.0% 提到 44.5%。代价是在研究结论出来之前就锁定了电压等级和容量，研究若改了接入电压或分期容量，订单就要改或作废。
- **方案 C，需要新建输电线路**：87 个月，约 7.3 年。年增长 30% 时要在 14.9% 立项，等于刚通电的一期还没装多少负载，就要启动下下期。

三条链里建楼都不是瓶颈，能缩短关键路径的动作都在红线外：提前锁定排产、选已有输电余量的位置、按电网的批次节奏提交申请。

### 4.3 延误怎样吸收

增长率不变时，任何一段晚到 12 个月，通电时的需求就比容量多出 $`(1+g)-1`$。`calc/19.py` 第 7 节按方案 A 计算：

```text
plan A 55 months, start at utilization 30.0% (30.0 MW of 100 MW)
load at planned date 100%, at slipped date 130% -> 30 MW demand without capacity
to absorb a 12-month slip, plan for 67 months and start at 23.1%
```

在 30% 增长下，晚到一年就有 30% 的需求没有容量，这个结论与原计划长短无关。要预先吸收 12 个月的延误，计划要按 67 个月排，在利用率 23.1% 时立项。延误概率无法从公开资料得到；保守的做法是按变压器交期的上沿（210 周，约 48.3 个月）而不是平均值排计划。

### 4.4 通电以后：接入条件变成运行约束

接入协议里的条件，通电后会变成值班要面对的约束。PJM 董事会的决定写明，对「先接入、再管理」的新增负载，电网进入紧急程序时，可以要求包括数据中心在内的某些大负载在一年中有限的小时数里转到备用发电机或削减负荷，以免更大范围停电，削减排在紧急前需求响应之前；具体削减哪些负载由输电方和州决定[[11]](https://web.archive.org/web/20261201191401/https://www.pjm.com/-/media/DotCom/about-pjm/who-we-are/public-disclosures/2026/20260116-pjm-board-letter-re-results-of-the-cifp-process-large-load-additions.pdf)。对 SRE 来说，柴发从极少运行的后备变成了电网可调度的资源，至少有三处要重新核对：燃料储备是否够计划内的运行小时（燃料算术见 [FAC-02](./02-ups-generator.md) 第 4.3 节），排放许可是否允许这类非紧急运行（JLARC 指出 Tier 2 柴油机不能也不宜用于需求响应，天然气机组和 Tier 4 柴油机可以[[4]](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)），以及转备用期间站点处于单一电源的风险暴露。按计划削减负载与需求响应的算术见 [FAC-20](./20-efficiency-sustainability.md) 第 3 章。

NERC 的二级警示从电网一侧提出了配套要求：输电方与平衡机构商定正常和紧急状态下的负载爬坡限值，规定扰动后的电压与频率恢复要求，并建立与大负载之间的实时通信、运行负荷预报和设备状态通知流程[[9]](https://web.archive.org/web/20261123201403/https://www.nerc.com/globalassets/programs/bpsa/alerts/2025/nerc-alert-level-2--large-loads.pdf)。

## 第 5 章 · 典型故障与公开事故：大负载同时离网与接入受阻

本章三起公开事件都来自电网可靠性机构或议会审计机构。NERC 2024 年 7 月 10 日事件的完整经过（6 次故障（1 次初始故障加 5 次重合闸）的时刻、三类 UPS 的行为、频率与电压）已写在 [FAC-20](./20-efficiency-sustainability.md) 第 5.1 节，这里只讲它对容量规划与接入要求的含义。

### 5.1 【公开事故】NERC 事件评审：2024-07-10 东部互联电网约 1,500 MW 数据中心负载同时离网，单站限值管不住多站共因

一次线路永久故障引发的重合闸序列，让同一区域约 1,500 MW 数据中心负载被用户侧的保护与控制转到备用电源，其中约 1,260 MW 几个小时没有回来，主要原因是重合闸序列与数据中心扰动计数保护（典型整定为 1 分钟内 3 次即转备用并保持）的相互作用[[8]](https://web.archive.org/web/20251101075708/https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)。报告没有写明事件地点和涉及的电力公司或数据中心运营方。

本篇关心它和规划准则之间的落差。报告写道，电网历来按大型发电机组的损失做规划，没有按这种规模的同时失负荷做规划[[8]](https://web.archive.org/web/20251101075708/https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)。NERC 白皮书补充，数据中心变电站的断路器都没有跳开，是多个数据中心各自减少了用电[[10]](https://web.archive.org/web/20261113062942/https://www.nerc.com/globalassets/who-we-are/standing-committees/rstc/3_doc_white-paper-characteristics-and-risks-of-emerging-large-loads.pdf)。以第 1.2 节 Dominion 公开的准则作对照（不代表事件发生在 Dominion 区域）：单座变电站的负载上限和 N-1 失负荷上限都是 300 MW，这个限值针对的是 N-1、N-1-1 这类设备停运事故；这次的 1,500 MW 是它的 5 倍，来自多个站点的用户侧保护与控制对同一次线路故障的同时响应，其中几个小时没有回来的约 1,260 MW 主要与扰动计数保护有关。按变电站划分的负载上限管住了设备故障，管不住用户侧保护的共因动作。

![单站 300 MW 的失负荷限值，管不住多站保护同时动作](assets/19-power-capacity-supply-chain/fig-09.svg)

事件之后，NERC 建议把这类保护整定纳入接入流程。NERC 2025 年 9 月 9 日的二级警示建议[[9]](https://web.archive.org/web/20261123201403/https://www.nerc.com/globalassets/programs/bpsa/alerts/2025/nerc-alert-level-2--large-loads.pdf)：

- 输电方在大负载接入要求里写明设施设计和性能标准，并要求装设 PMU 一类高速扰动录波设备；
- 接入研究要拿到大负载的稳态、动态和短路模型，大负载在设计变更或升级时，要提前核实现场整定并向输电方更新模型；
- 规定扰动后的恢复要求，至少要能限制单一可信事故下可能断开的最大负载量；
- 对分多年逐步爬升的大负载，每一期都做投运验收和模型校核，不只在首次通电时做。

NERC 白皮书还提到，Dominion 的负载接入申请表里有数据中心专项，要求提供穿越能力等信息[[10]](https://web.archive.org/web/20261113062942/https://www.nerc.com/globalassets/who-we-are/standing-committees/rstc/3_doc_white-paper-characteristics-and-risks-of-emerging-large-loads.pdf)。对容量规划的直接影响是，站内 UPS 的转换逻辑、扰动计数保护和 DRUPS 的回切方式，从站点自己的可靠性选择变成了接入交付物；改一次整定，可能要先通知电网、更新模型，甚至重新研究。这些工作要排进第 4.2 节的关键路径。DRUPS 在电网长时间电压暂降下的另一种失效见 [FAC-04](./04-tier-availability-math.md) 第 5.1 节。

### 5.2 【公开事故】ERCOT 加密矿场负载：2023 年 1 月至 2025 年 9 月 26 次穿越事件

NERC 的另一份事件评审汇总了 ERCOT 的数据：2023 年 1 月至 2025 年 9 月，ERCOT 识别出 26 次大电子负载穿越事件，每次都有一个或多个加密矿场间接失负荷超过 100 MW，主要发生在德州中部、远西部、狭长地带和北部区域[[21]](https://web.archive.org/web/20261024001538/https://www.nerc.com/globalassets/our-work/reports/event-reports/incident_review_considering_voltage-sensitive_crypto_load_reductions.pdf)。33 个月 26 次，约合每年 9.5 次。各次的负载减少幅度在扰动前用电的约 17% 到 95% 之间，三相接地故障造成的减少最大、平均约 65%，单相接地故障为 17%–40%；有一次单相电压只跌到 0.844 标幺值，负载也减少了 19%[[21]](https://web.archive.org/web/20261024001538/https://www.nerc.com/globalassets/our-work/reports/event-reports/incident_review_considering_voltage-sensitive_crypto_load_reductions.pdf)。

机理和第 5.1 节不同。报告写明，加密矿场通常没有 UPS 和备用发电机，依赖大量恒功率电子电源；电压跌到 0.8 标幺值时电流要升到 1.25 标幺值，矿机在电压低于阈值时几乎立即停机。电压恢复后，矿场要经过电源稳定、系统启动、软件初始化、识别算力板和冷却恢复等多个阶段，恢复时间从几分钟到更长不等，爬升是逐步的[[21]](https://web.archive.org/web/20261024001538/https://www.nerc.com/globalassets/our-work/reports/event-reports/incident_review_considering_voltage-sensitive_crypto_load_reductions.pdf)。数据中心是保护动作后转到自己的备用电源，矿场是电源直接掉线，两者在电网看来都是一片负载同时消失。报告还提到一处对数据中心同样适用的细节：变频驱动的冷却设备欠压跳闸整定过于敏感（例如 0.96 标幺值），一次正常切除的输电故障造成的电压跌落只持续约 50 ms，也让整座设施掉线；报告建议重新评估这些整定，并考虑给冷却控制配 UPS[[21]](https://web.archive.org/web/20261024001538/https://www.nerc.com/globalassets/our-work/reports/event-reports/incident_review_considering_voltage-sensitive_crypto_load_reductions.pdf)。NERC 白皮书还记录，ERCOT 有过一次约 1,500 MW 的电压敏感负载减少，起因是西德州一次保护误动作造成的长时间低电压，涉及多种类型和规模的负载[[10]](https://web.archive.org/web/20261113062942/https://www.nerc.com/globalassets/who-we-are/standing-committees/rstc/3_doc_white-paper-characteristics-and-risks-of-emerging-large-loads.pdf)。

对容量规划的含义有两点。一是同一片电网里已有的大电子负载会改变接入研究的结论和穿越要求，ERCOT 已针对这类负载集中的地区研究最坏情况下的失负荷量。二是报告写道，接入前提交设施数据和模型的新要求，放慢了新矿场接入的速度[[21]](https://web.archive.org/web/20261024001538/https://www.nerc.com/globalassets/our-work/reports/event-reports/incident_review_considering_voltage-sensitive_crypto_load_reductions.pdf)；同样的要求也会落到数据中心的接入流程上。

### 5.3 【公开事件·审计报告】Dominion 暂停劳登县新增数据中心负载（2022）与 2024 年的延期通知

JLARC 2024 年 12 月的报告记录了这件事[[4]](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)：2022 年，Dominion 为解决区域输电约束，暂停在劳登县新增数据中心负载 3 个月；此后分批逐步接入新负载，以免影响输电系统可靠性；Dominion 预计这些约束要到 2025 年才能完全解除。2024 年 7 月，Dominion 致信客户，说明鉴于新负载申请的「创纪录速度」，今后在 Dominion 输电区域内任何地方新增大负载，预计都比以往多花 12–36 个月。JLARC 建议州里明确电力公司在必要时可以推迟接入新的大负载。

报告没有给出受影响的项目数或兆瓦数。这起事件说明两点。一是通电日期由电网一方决定，园区的建设进度不能把它提前；若第 4.2 节方案 A 的接入研究再推迟 36 个月（通知的上沿），交付周期会从 55 个月变成 91 个月。二是同一个电力公司区域内的多个园区共享同一组输电约束，把扩容分散在同一区域的几个站点并不能分散这类风险，跨区域布局才能。

### 5.4 【示意】变压器晚到一年的园区

以下为按机制构造的示意场景，数字为算例。

一个园区的第一期 100 MW 已接近用满，负载年增长 30%。团队按第 4.2 节方案 A 排期，在利用率 30.0% 时立项，计划 55 个月后第二期通电。第 24 个月，接入研究按期完成，主变压器订单的交期确认为 28 个月。第 46 个月，厂家通知因电工钢供应延误，交付推迟 12 个月；此时楼已经建完，低压变压器和柴发也已到货。

按第 4.3 节的算术，原定通电日第一期刚好用满；推迟一年后需求是第一期容量的 130%，有 30 MW 没有容量可用。可选的动作各有代价：暂停新部署或把增量调度到其他区域，代价是业务排队和跨区时延；租用临时发电要先拿到排放许可；把 2N 的两路都加到 50% 以上，失去一路时幸存路会过载，即 [FAC-01](./01-power-chain.md) 第 2.3 节里两路各带 60% 的情形。

这个场景里，任何一项设备的延误都直接变成容量缺口。按第 4.3 节，要预先吸收 12 个月的延误，计划要按 67 个月排，在 23.1% 立项；或者走方案 B 提前订主变，再把研究改变接入电压的风险写进采购合同。

## 第 6 章 · Runbook：电力容量与供应链的检查项

- [ ] **触发利用率**：每季度用 `python3 calc/19.py` 的公式，按各园区最近 4 个季度的实际增长率和当前关键路径计算 $`u^*`$；当前利用率超过 $`u^*`$ 而下一期还没立项的园区，列入容量风险清单并上报。
- [ ] **关键路径登记**：为每个在建期次列出选址、接入研究、主变、低压变压器、开关柜、柴发、输电改造、施工各段的计划与承诺日期，取最长链作为交付周期；任何一段的承诺日期后移超过 3 个月（本篇建议值），重新计算 $`u^*`$ 与缺口兆瓦数[[4]](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)[[5]](https://www.cisa.gov/sites/default/files/2024-09/NIAC_Addressing%20the%20Critical%20Shortage%20of%20Power%20Transformers%20to%20Ensure%20Reliability%20of%20the%20U.S.%20Grid_Report_06112024_508c_pdf_0.pdf)。
- [ ] **变压器交期按上沿计**：主变与升压变的计划交期按 210 周（约 48.3 个月）的上沿而不是 120 周平均值估算，直到厂家给出排产承诺；配电变压器按 2 年估算[[5]](https://www.cisa.gov/sites/default/files/2024-09/NIAC_Addressing%20the%20Critical%20Shortage%20of%20Power%20Transformers%20to%20Ensure%20Reliability%20of%20the%20U.S.%20Grid_Report_06112024_508c_pdf_0.pdf)[[6]](https://web.archive.org/web/20250314010120/https://www.nrel.gov/docs/fy24osti/87653.pdf)。
- [ ] **接入申请状态**：逐个核对接入申请所处阶段（已提交、研究中、研究批准、可通电）和对应电网的批次日历；ERCOT 正在推行的批次研究约每 6 个月一批，错过一批就按 6 个月顺延计划[[2]](https://web.archive.org/web/20261022045251/https://www.ercot.com/files/docs/2026/04/09/ERCOTLargeLoadUpdate-April9HouseStateAffairsHearing.pdf)。
- [ ] **申请量与实际负载分开统计**：容量报表里分列「已通电容量」「已签协议容量」「已申请容量」，只有已通电容量计入可用容量，已签协议容量只进入下一期计划；申请量按发电侧 13% 的历史完成率理解它的不确定性[[1]](https://emp.lbl.gov/sites/default/files/2026-06/Queued%20Up%202026%20Edition.pdf)。
- [ ] **单站负载上限**：核对每座供电变电站的负载上限与 N-1 失负荷限值（Dominion 准则为 300 MW），按 $`P_{IT} = P_{\text{limit}} / \text{PUE}`$ 换算可承载的 IT 负载；规划负载超过换算值的，提前申请第二座变电站[[10]](https://web.archive.org/web/20261113062942/https://www.nerc.com/globalassets/who-we-are/standing-committees/rstc/3_doc_white-paper-characteristics-and-risks-of-emerging-large-loads.pdf)。
- [ ] **变压器负载率**：每月从 BMS 或电力监控取各台变压器的 kVA 与功率因数，2N 拓扑下单台常态负载率超过 50%、N+1 拓扑下超过 $`N/(N+1)`$ 时，判定冗余已被消耗，冻结该路新增负载（阈值算术见 [FAC-01](./01-power-chain.md) 第 2.3 节；kVA 与 kW 的换算见[[16]](https://www.datacenterexperts.com/files/dcim/Watts%20and%20Volt-Amps%20Powerful%20Confusion.pdf)）。
- [ ] **保护整定登记**：列出每个站点 UPS 的转换与回切逻辑、扰动计数保护的整定（例如 1 分钟内 3 次）、DRUPS 是否需要人工回切；任何整定变更先对照接入协议，需要时通知输电方并更新模型[[8]](https://web.archive.org/web/20251101075708/https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)[[9]](https://web.archive.org/web/20261123201403/https://www.nerc.com/globalassets/programs/bpsa/alerts/2025/nerc-alert-level-2--large-loads.pdf)。
- [ ] **扰动录波**：确认站点进线有满足接入要求的高速录波或 PMU 数据，并能在电网扰动后 24 小时内（本篇建议值）导出给输电方[[9]](https://web.archive.org/web/20261123201403/https://www.nerc.com/globalassets/programs/bpsa/alerts/2025/nerc-alert-level-2--large-loads.pdf)。
- [ ] **转备用后的回切**：电网扰动导致站点整体转入备用电源时，按与输电方商定的爬坡限值分批回切，不一次性把全部负载切回电网；记录离网和回切时刻[[8]](https://web.archive.org/web/20251101075708/https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)[[9]](https://web.archive.org/web/20261123201403/https://www.nerc.com/globalassets/programs/bpsa/alerts/2025/nerc-alert-level-2--large-loads.pdf)。
- [ ] **柴发的计划内运行**：接入协议含「先接入、再管理」或需求响应条款的站点，核对燃料储备能否覆盖约定的运行小时，排放许可是否允许非紧急运行；Tier 2 柴油机不能用于需求响应时，按削减负荷处理[[4]](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)[[11]](https://web.archive.org/web/20261201191401/https://www.pjm.com/-/media/DotCom/about-pjm/who-we-are/public-disclosures/2026/20260116-pjm-board-letter-re-results-of-the-cifp-process-large-load-additions.pdf)。
- [ ] **表后与本地电源**：接在电厂表后或配有本地电源的站点，确认电厂机组跳闸时的分离保护与站内 UPS、柴发的配合，并把电厂机组列为站点的物理故障域[[18]](https://www.cru.ie/about-us/news/the-cru-publishes-its-decision-on-new-electricity-connection-policy-for-data-centres/)[[20]](https://www.ferc.gov/sites/default/files/2024-11/20241101-3061_ER24-2172-000.pdf)。

## 延伸阅读

- 📎 [FAC-01｜供电｜数据中心供电链解剖：市电、中压、变压器、ATS、UPS、PDU 与 PSU 的冗余拓扑](./01-power-chain.md)：进线以下的供电链，以及 2N、N+1 的负载上限。
- 📎 [FAC-02｜供电｜UPS 与柴油发电机：电池放电时长、柴发启动带载、燃料储备与切换失败](./02-ups-generator.md)：转入备用电源以后，柴发和燃料能撑多久。
- 📎 [FAC-04｜供电｜设施等级与可用性算术：Tier I–IV、并行维护与容错、单路径负载与组合可用性](./04-tier-availability-math.md)：DRUPS 在电网长时间电压暂降下的失效。
- 📎 [FAC-10｜灾害与故障域｜雷击、洪水、地震与选址：外部灾害的概率、防护等级与选址取舍](./10-natural-hazards-siting.md)：选址的灾害与气候一面。
- 📎 [FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障](./11-physical-fault-domains.md)：共享变电站与共享输电约束怎样进入故障域清单。
- 📎 [FAC-20｜AI 设施｜能效与可持续：PUE、WUE、碳强度口径与需求响应](./20-efficiency-sustainability.md)：NERC 2024-07-10 事件的完整经过，以及需求响应的算术。
- 📎 [CTL-10｜伸缩与编排｜预测式扩缩与容量缓冲：预测误差、提前量、缓冲量算术与预测失效时的回退](https://zyaochen.github.io/sre-control/10-predictive-scaling-headroom/)：提前量越长、预测误差越大时，缓冲量怎样算。
- 📎 [CTL-17｜算力与流量护栏｜功率封顶控制环：机柜与机房超额订阅、封顶时延与优先级降频](https://zyaochen.github.io/sre-control/17-power-capping-control/)：容量不够时，站内怎样用功率封顶守住上限。
- 📎 [SRE-03｜地基｜可用性的乘法、冗余的加法：故障域、相关故障与爆炸半径](https://zyaochen.github.io/sre-runbook/03-failure-domains/)：多站点共因动作的方法论。
- 📎 [SRE-10｜地基｜容量与过载：排队论、利用率与压测](https://zyaochen.github.io/sre-runbook/10-capacity-overload/)：服务层的容量规划与利用率。

## 参考文献

[1] Joseph Rand, Anna Cheyette, Chris Talley, Steven Zhang, Will Gorman, Ryan H. Wiser, Joachim Seel, Seongeun Jeong, Fredrich Kahrl (Lawrence Berkeley National Laboratory; Talley and Zhang: Interconnection.fyi). Queued Up: 2026 Edition, Characteristics of Power Plants Seeking Transmission Interconnection As of the End of 2025 (2026) [https://emp.lbl.gov/sites/default/files/2026-06/Queued%20Up%202026%20Edition.pdf](https://emp.lbl.gov/sites/default/files/2026-06/Queued%20Up%202026%20Edition.pdf)

[2] ERCOT (Pablo Vegas). ERCOT Update, House Committee on State Affairs, April 9, 2026, Wayback Machine snapshot (2026) [https://web.archive.org/web/20261022045251/https://www.ercot.com/files/docs/2026/04/09/ERCOTLargeLoadUpdate-April9HouseStateAffairsHearing.pdf](https://web.archive.org/web/20261022045251/https://www.ercot.com/files/docs/2026/04/09/ERCOTLargeLoadUpdate-April9HouseStateAffairsHearing.pdf)

[3] U.S. Energy Information Administration. Hourly peak load in ERCOT set a new record, exceeding 91 GW on July 22, Today in Energy (2026) [https://www.eia.gov/todayinenergy/detail.php?id=67906](https://www.eia.gov/todayinenergy/detail.php?id=67906)

[4] Joint Legislative Audit and Review Commission. Data Centers in Virginia, JLARC Report 598 (2024) [https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)

[5] President's National Infrastructure Advisory Council. Addressing the Critical Shortage of Power Transformers to Ensure Reliability of the U.S. Grid (2024) [https://www.cisa.gov/sites/default/files/2024-09/NIAC_Addressing%20the%20Critical%20Shortage%20of%20Power%20Transformers%20to%20Ensure%20Reliability%20of%20the%20U.S.%20Grid_Report_06112024_508c_pdf_0.pdf](https://www.cisa.gov/sites/default/files/2024-09/NIAC_Addressing%20the%20Critical%20Shortage%20of%20Power%20Transformers%20to%20Ensure%20Reliability%20of%20the%20U.S.%20Grid_Report_06112024_508c_pdf_0.pdf)

[6] Killian McKenna, Sherin Ann Abraham, Wenbo Wang (National Renewable Energy Laboratory). Major Drivers of Long-Term Distribution Transformer Demand, NREL/TP-6A40-87653, Wayback Machine snapshot (2024) [https://web.archive.org/web/20250314010120/https://www.nrel.gov/docs/fy24osti/87653.pdf](https://web.archive.org/web/20250314010120/https://www.nrel.gov/docs/fy24osti/87653.pdf)

[7] U.S. Department of Energy, Office of Electricity Delivery and Energy Reliability. Large Power Transformers and the U.S. Electric Grid, April 2014 Update (2014) [https://www.energy.gov/sites/prod/files/2014/04/f15/LPTStudyUpdate-040914.pdf](https://www.energy.gov/sites/prod/files/2014/04/f15/LPTStudyUpdate-040914.pdf)

[8] North American Electric Reliability Corporation. Incident Review: Considering Simultaneous Voltage-Sensitive Load Reductions, Wayback Machine snapshot (2025) [https://web.archive.org/web/20251101075708/https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf](https://web.archive.org/web/20251101075708/https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)

[9] North American Electric Reliability Corporation. Level 2 Alert, Industry Recommendation: Large Load Interconnection, Study, Commissioning, and Operations, Wayback Machine snapshot (2025) [https://web.archive.org/web/20261123201403/https://www.nerc.com/globalassets/programs/bpsa/alerts/2025/nerc-alert-level-2--large-loads.pdf](https://web.archive.org/web/20261123201403/https://www.nerc.com/globalassets/programs/bpsa/alerts/2025/nerc-alert-level-2--large-loads.pdf)

[10] North American Electric Reliability Corporation, Large Loads Task Force. Characteristics and Risks of Emerging Large Loads, White Paper, Wayback Machine snapshot (2025) [https://web.archive.org/web/20261113062942/https://www.nerc.com/globalassets/who-we-are/standing-committees/rstc/3_doc_white-paper-characteristics-and-risks-of-emerging-large-loads.pdf](https://web.archive.org/web/20261113062942/https://www.nerc.com/globalassets/who-we-are/standing-committees/rstc/3_doc_white-paper-characteristics-and-risks-of-emerging-large-loads.pdf)

[11] PJM Interconnection Board of Managers. Board Decisional Letter on Critical Issue Fast Path – Large Load Additions, January 16, 2026, Wayback Machine snapshot (2026) [https://web.archive.org/web/20261201191401/https://www.pjm.com/-/media/DotCom/about-pjm/who-we-are/public-disclosures/2026/20260116-pjm-board-letter-re-results-of-the-cifp-process-large-load-additions.pdf](https://web.archive.org/web/20261201191401/https://www.pjm.com/-/media/DotCom/about-pjm/who-we-are/public-disclosures/2026/20260116-pjm-board-letter-re-results-of-the-cifp-process-large-load-additions.pdf)

[12] Arman Shehabi, Sarah J. Smith, Alex Hubbard, Alex Newkirk, Nuoa Lei, Md Abu Bakar Siddik, Billie Holecek, Jonathan Koomey, Eric Masanet, Dale Sartor (Lawrence Berkeley National Laboratory). 2024 United States Data Center Energy Usage Report, Wayback Machine snapshot (2024) [https://web.archive.org/web/20241231170842/https://eta-publications.lbl.gov/sites/default/files/2024-12/lbnl-2024-united-states-data-center-energy-usage-report.pdf](https://web.archive.org/web/20241231170842/https://eta-publications.lbl.gov/sites/default/files/2024-12/lbnl-2024-united-states-data-center-energy-usage-report.pdf)

[13] PJM Interconnection. 2026 PJM Load Forecast Report, Wayback Machine snapshot (2026) [https://web.archive.org/web/20261027104947/https://www.pjm.com/-/media/DotCom/library/reports-notices/load-forecast/2026-load-report.pdf](https://web.archive.org/web/20261027104947/https://www.pjm.com/-/media/DotCom/library/reports-notices/load-forecast/2026-load-report.pdf)

[14] U.S. Department of Energy. Electric Grid Supply Chain Review: Large Power Transformers and High Voltage Direct Current Systems, Supply Chain Deep Dive Assessment (2022) [https://www.energy.gov/sites/default/files/2022-02/Electric%20Grid%20Supply%20Chain%20Report%20-%20Final.pdf](https://www.energy.gov/sites/default/files/2022-02/Electric%20Grid%20Supply%20Chain%20Report%20-%20Final.pdf)

[15] Uptime Institute. Uptime Institute Supply Chain Survey, January 2025 (2025) [https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2024%20Supply%20Chain%20Survey%203-Pager%20-%20Final.pdf](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2024%20Supply%20Chain%20Survey%203-Pager%20-%20Final.pdf)

[16] Neil Rasmussen (Schneider Electric). Watts and Volt-Amps: Powerful Confusion, White Paper 15 Rev 1, copy hosted by datacenterexperts.com (n.d.) [https://www.datacenterexperts.com/files/dcim/Watts%20and%20Volt-Amps%20Powerful%20Confusion.pdf](https://www.datacenterexperts.com/files/dcim/Watts%20and%20Volt-Amps%20Powerful%20Confusion.pdf)

[17] Uptime Institute. Uptime Institute Global Data Center Survey 2024, UII Keynote Report 146M (2024) [https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2024.GlobalDataCenterSurvey.Report.pdf](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2024.GlobalDataCenterSurvey.Report.pdf)

[18] Commission for Regulation of Utilities. The CRU Publishes its Decision on New Electricity Connection Policy for Data Centres (2025) [https://www.cru.ie/about-us/news/the-cru-publishes-its-decision-on-new-electricity-connection-policy-for-data-centres/](https://www.cru.ie/about-us/news/the-cru-publishes-its-decision-on-new-electricity-connection-policy-for-data-centres/)

[19] U.S. Energy Information Administration. Electric Power Monthly, Table 5.6.A: Average Price of Electricity to Ultimate Customers by End-Use Sector, by State (2026) [https://www.eia.gov/electricity/monthly/epm_table_grapher.php?t=epmt_5_6_a](https://www.eia.gov/electricity/monthly/epm_table_grapher.php?t=epmt_5_6_a)

[20] Federal Energy Regulatory Commission. Order Rejecting Amendments to Interconnection Service Agreement, PJM Interconnection, L.L.C., Docket Nos. ER24-2172-000 and ER24-2172-001 (2024) [https://www.ferc.gov/sites/default/files/2024-11/20241101-3061_ER24-2172-000.pdf](https://www.ferc.gov/sites/default/files/2024-11/20241101-3061_ER24-2172-000.pdf)

[21] North American Electric Reliability Corporation. Incident Review: Voltage-Sensitive Crypto Load Reductions, Wayback Machine snapshot (2026) [https://web.archive.org/web/20261024001538/https://www.nerc.com/globalassets/our-work/reports/event-reports/incident_review_considering_voltage-sensitive_crypto_load_reductions.pdf](https://web.archive.org/web/20261024001538/https://www.nerc.com/globalassets/our-work/reports/event-reports/incident_review_considering_voltage-sensitive_crypto_load_reductions.pdf)

---

上一篇：[FAC-18｜AI 设施｜GPU 机群硬件故障统计：公开训练报告中的中断来源、故障率与备机比例](./18-gpu-fleet-hardware-failures.md) · [目录](./README.md) · 下一篇：[FAC-20｜AI 设施｜能效与可持续：PUE、WUE、碳强度口径与需求响应](./20-efficiency-sustainability.md)
