# FAC-12｜灾害与故障域｜设施运维与人为失误：MOP 与 SOP、维护窗口、单路检修期间的风险暴露

> **一句话**：设施侧的人为失误常常发生在计划内的检修窗口里：停下一路以后，2N 只剩 N，而在役那一路上常常早已带着没人发现的隐患。缩短窗口只能压住随机第二故障；压住隐患靠开窗前核查，压住操作失误靠写明每步预期结果的 MOP 和真正独立的第二个人。
>
> 🎯 **这篇文档解决什么问题**：线上常见四个反直觉现象。第一，Uptime 年报里「三分之二到五分之四」「40%」「58%」三组数字口径各不相同，混着引用会把「参与」读成「主因」。第二，按本篇示意参数，2N 机房计划检修时，另一路上潜伏的隐患比随机的第二故障更可能导致停机；检修把潜伏了几十小时到几十天的隐患翻出来的事故，Azure、Google Cloud、Wikimedia 都有官方复盘。第三，两个人站在同一面开关柜前看同一块表，漏看高度相关，双人确认的效果远小于两个 10% 相乘。第四，上锁挂牌（LOTO）保护的是检修人员，不保护在役负载；EPO 这类共享控制回路一个信号就能越过两路冗余。
>
> 使用方式：第 1 章拆解 Uptime 人为失误统计的口径；第 2 章讲 SCP、SOP、MOP、EOP 的分工和一份 MOP 的结构；第 3 章把单路检修窗口的风险拆成三项并逐项计算；第 4 章讲双人核验的依赖、夜间窗口与人手、LOTO 和 EPO；第 5 章复盘 Azure West Europe、Google Compute Engine us-central1-f、Cologix MIN1 三起公开事故和一个示意场景。值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月，算例由 `calc/12.py` 复算。

## 导读 · 先给结论

- **人为失误的三组数字口径不同**：Uptime 年报估计，人为失误直接或间接参与了三分之二到五分之四的重大停机，这是「参与」口径 [[1]](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2025.AnnualOutageAnalysis.pdf)。同一份年报的韧性调查里，40% 的受访组织说近三年遇到过人为失误造成的重大停机；在这些组织里，选「员工未遵循规程」的占 58%，比 2024 年高 10 个百分点，选「规程或流程本身有误」的占 45% [[1]](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2025.AnnualOutageAnalysis.pdf)；两项合计覆盖 85% [[2]](https://uptimeinstitute.com/about-ui/press-releases/uptime-announces-annual-outage-analysis-report-2025)。
- **单路检修窗口的停机有三条来路**：Uptime Tier 标准写明，冗余组件或一条配电路径停下检修时，剩余路径一旦故障，关键环境面临更高的中断风险 [[5]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。沿用 [FAC-04](./04-tier-availability-math.md) 的示意参数，8 h 窗口里在役路随机故障的概率是 0.090%；在役路距上次全面核查已过 30 天时，带着隐性故障的概率是 0.819%，为前者的 9.1 倍；10 个关键操作步、每步 0.05% 的操作失误合计 0.50%。
- **公开复盘里，检修多半是把隐患翻出来**：Google Compute Engine 2016 年 us-central1-f 断网，起因是 35 天前一次 UPS 测试让路由设备一侧的电源模块被静默禁用 [[6]](https://status.cloud.google.com/incident/compute/16017)；Wikimedia eqsin 2018 年有一个机柜的上半部分在 A 路恢复后仍未来电，35 小时后 B 路按计划检修，站点全黑 [[7]](https://wikitech.wikimedia.org/wiki/Incidents/2018-10-15_eqsin-power)；Azure West Europe 2023 年两台 PDU 断路器的整定值停留在热负载测试时的 160 A，设计值是 380 A [[8]](https://azure.status.microsoft/en-us/status/history/?trackingId=6S_Q-JT8)。三家复盘的改进方向都指向同一件事：另一路停电之前先确认在役路真的健康。Azure 改为每次维护前预核断路器整定值，Google 用监控补上维护前人工巡检漏掉的电源模块状态，Wikimedia 在结论里写明重新放入流量之前先清告警（复盘的行动项一节为空）。
- **双人确认的价值取决于独立性**：Uptime 的 MOP 要求每步写明预期结果并签字，建议同时记录时间，双人执行时一人读 MOP 并监护、另一人核对并操作，以电流是否真的转移判定完成 [[9]](https://journal.uptimeinstitute.com/the-making-of-a-good-method-of-procedure/)[[10]](https://journal.uptimeinstitute.com/data-driven-approach-reduce-failures/)；美国能源部的人因手册指出，并肩进行的同步核验做不到真正独立 [[11]](https://www.energy.gov/sites/default/files/2026-04/1028-2009_Volume%202.pdf)。按本篇示意参数，同场核验只把关键步失误降到原来的 1/1.8，时间和地点分开的独立核验降到 1/6.9。
- **LOTO 保护检修人员，冗余要另防共享控制回路**：OSHA 29 CFR 1910.147 规定了从停机准备到验证隔离的六步顺序 [[12]](https://www.law.cornell.edu/cfr/text/29/1910.147)，目的是保护检修人员不被意外送电或储能释放伤害。EPO 按设计可以越过数据中心全部冗余与容错 [[13]](https://download.se.com/files?p_Doc_Ref=SPD_ASTE-5T3TTT_EN)；Cologix MIN1 2026 年 8 月 6 日两套 UPS 同时收到一条遗留远程 EPO 回路的信号，55 分钟后供电恢复 [[14]](https://lists.micemn.net/hyperkitty/list/mice-discuss@lists.micemn.net/message/UHV7GX3J47EQJEHYDBRR44ZMBITSQMDU/attachment/12/2026.08.10MINFacilityUPSIssue.pdf)。

本篇落在全书的物理故障域维度。[FAC-11](./11-physical-fault-domains.md) 讲空间上的共享：同楼、同园区、同一条光缆路由。本篇讲时间上的共享：检修窗口把两路冗余临时变成一路，同一批人、同一份规程、同一条 EPO 回路成了两路共同的故障点。电力连续性维度的单路算术接 [FAC-04](./04-tier-availability-math.md) 第 3 章；热余量维度里，冷源检修与 EOP 的时间约束接 [FAC-06](./06-chillers-heatwave.md) 与 [FAC-08](./08-thermal-ride-through.md)；硬件可靠性维度里，固件分批升级的变更纪律放在 [FAC-16](./16-firmware-bmc-fleet.md)。

![单路检修窗口里的停机有三条来路，各有各的拦截点](assets/12-facility-ops-human-error/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · 统计口径 | 「七成停机是人为失误」能不能直接引用 | 参与口径、受访组织比例、多选原因 | Uptime 年报原图与样本量 |
| 第 2 章 · 规程分层 | 一份 MOP 缺了什么会出事 | SCP 基线、每步预期结果、回退点、以电流判定完成 | MOP 模板、维护旁路柜手册 |
| 第 3 章 · 窗口暴露 | 2N 机房为什么偏偏在检修时掉电 | 隐患项、随机第二故障、操作失误三项相加 | 窗前核查清单、`calc/12.py` |
| 第 4 章 · 人的那一项 | 双人确认、夜间窗口、LOTO 各能挡住什么 | 核验依赖、时段乘子、隔离与验电、共享 EPO | DOE 人因手册、OSHA 1910.147 / 1910.333 |
| 第 5 章 · 公开事故 | 云厂商的单路检修事故是怎么发生的 | 遗留整定值、静默电源模块、遗留远程 EPO | Azure、Google Cloud、Cologix 复盘 |
| 第 6 章 · Runbook | 开窗前、窗口中、收尾后逐项核对什么 | 12 项可量化检查 | BMS / DCIM 读数、整定表、锁箱登记 |

## 第 1 章 · 人为失误有多常见：Uptime 三组数字的口径

「七成停机是人为失误」在设施行业流传很广，但 Uptime 年报里其实有三组口径不同的数字。直接混用，会把「参与」读成「主因」，把「受访组织比例」读成「停机比例」。

### 1.1 「三分之二到五分之四」是参与口径

Uptime 2023、2024、2025 三年的年度停机分析都有一节专门讲人为因素，措辞基本一致：Uptime 把人为失误看作促成因素，很少把它当作单一根因；按 25 年的数据估计，人为失误在三分之二到五分之四的停机中起了作用 [[3]](https://uptimeinstitute.com/uptime_assets/5f40588be8d57272f91e4526dc8f821521950b7bec7148f815b6612651d5a9b3-annual-outages-analysis-2023.pdf)[[4]](https://uptimeinstitute.com/uptime_assets/2564c126499732e5fb721dd333bc7daade3c4f6dff9875b2763a3051578518bf-GA-2024-03-annual-outage-analysis-2024.pdf)。2025 年的版本写成「三分之二到五分之四的重大 IT 与数据中心停机含有人为失误的成分」[[1]](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2025.AnnualOutageAnalysis.pdf)。

这个区间有两点限制。第一，它是参与口径：一次停机里只要有人的因素，例如规程写漏了一步、告警被静音、整定值没复原，就算一次；同一次停机往往同时被归入供电或制冷类别，所以它和「供电占多少」这类分类比例不能相加。第二，年报自己承认定义有争议，例如工厂里的软件缺陷导致设备故障算不算人为失误。引用这个区间时，写清楚是「参与」，不写成「由人为失误造成」。

### 1.2 40% 与 58%：受访组织比例和多选原因

第二组数字来自 Uptime 每年的韧性调查，分两问。第一问：贵组织近三年是否经历过由人为失误造成的重大停机？第二问：如果有，最常见的原因是什么，最多选三项。

第一问的样本量，2023 年为 `n=378`（其中回答第二问的 `n=146`），2024 年为 `n=418`，2025 年为 `n=397`；回答「是」的比例依次为 39%、39%、40%。第二问的结果如下：

| 原因（多选，最多 3 项） | 2023 | 2024 | 2025 |
|---|---|---|---|
| 员工未遵循规程 | 47% | 48% | 58% |
| 规程或流程本身有误 | 40% | 45% | 45% |
| 运行中的设备问题 | 27% | 23% | 24% |
| 安装问题 | 20% | 20% | 19% |
| 人手不足 | 14% | 15% | 18% |
| 预防性维护频率问题 | 12% | 14% | 16% |
| 设计缺陷或遗漏 | 12% | 10% | 14% |

数据分别取自三年年报的人为失误原因图 [[3]](https://uptimeinstitute.com/uptime_assets/5f40588be8d57272f91e4526dc8f821521950b7bec7148f815b6612651d5a9b3-annual-outages-analysis-2023.pdf)[[4]](https://uptimeinstitute.com/uptime_assets/2564c126499732e5fb721dd333bc7daade3c4f6dff9875b2763a3051578518bf-GA-2024-03-annual-outage-analysis-2024.pdf)[[1]](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2025.AnnualOutageAnalysis.pdf)。读这张表要注意三处口径：

- 2023 年问的是 major outage，2024 与 2025 年改成 significant, serious, or severe IT service outage，严重度门槛的写法变了；
- 第二问是多选，2024 年报注明各项之和超过 100%；
- 百分比的分母是回答「是」的组织，不是全部停机事件，更不是停机分钟数。

![未遵循规程三年从 47% 升到 58%，规程本身有误占 40%–45%](assets/12-facility-ops-human-error/fig-02.svg)

2025 年报对「未遵循规程」上升 10 个百分点的解释是原因不明，可能与行业快速扩张、多个地区人手短缺有关，并建议把更多力气放在培训和实时的现场支持上 [[1]](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2025.AnnualOutageAnalysis.pdf)。同年新闻稿给出两项合计覆盖 85% [[2]](https://uptimeinstitute.com/about-ui/press-releases/uptime-announces-annual-outage-analysis-report-2025)。若把 85% 理解为两项的并集，按容斥可以推算同时选了两项的组织比例（推断，前提是两组百分比同一分母）：

$$58\% + 45\% - 85\% = 18\%$$

也就是说，大约每 5 家里有 1 家既认为规程本身有问题，又认为员工没照规程做。这两种原因经常同时出现：规程写得含糊，现场就会按经验补；现场习惯偏离，写规程的人也就失去了反馈。第 2 章的 MOP 结构针对前者，第 4 章的核验针对后者。

### 1.3 「可以预防」的比例与这些数字的边界

第三组数字是「最近一次影响较大的停机，若管理和流程更好，能否避免」。2023 年报汇总 2019–2022 年的全球调查，回答「能」的比例依次为 60%（`n=187`）、75%（`n=150`）、76%（`n=187`）、78%（`n=137`）[[3]](https://uptimeinstitute.com/uptime_assets/5f40588be8d57272f91e4526dc8f821521950b7bec7148f815b6612651d5a9b3-annual-outages-analysis-2023.pdf)；2025 年报引用 2024 年调查，比例为 80%（`n=97`）[[1]](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2025.AnnualOutageAnalysis.pdf)。

```text
$ python3 calc/12.py
== 1. Uptime human-error survey (choose up to three)
  2023: yes=39%, failing to follow procedure=47%, incorrect procedures=40%
  2024: yes=39%, failing to follow procedure=48%, incorrect procedures=45%
  2025: yes=40%, failing to follow procedure=58%, incorrect procedures=45%
  2025 follow - 2024 follow = 10 percentage points
  2025 union 85% -> both selected = 58 + 45 - 85 = 18%
```

三组数字都是自报的组织级调查，能说明方向：多数停机有人的成分，多数人的成分落在规程上。它们回答不了一个运维团队真正要排期的问题：今晚这次单路检修，掉电概率是多少，哪一项最大。第 3 章用一个参数显式的模型回答这个问题，参数是示意值，结构可以换成自己站点的数据。

## 第 2 章 · 规程分层：SCP、SOP、MOP、EOP 各管什么

规程出错与不照规程做，在 Uptime 2025 年的调查里合计覆盖 85% 的人为失误停机。先把规程本身写对，再谈执行。

### 2.1 四类规程的分工

Uptime Institute Journal 2015 年的文章把设施规程分成四类 [[9]](https://journal.uptimeinstitute.com/the-making-of-a-good-method-of-procedure/)：

- **SCP（站点配置规程）**：由设计与调试文档、图纸、表格和研究报告组成，记录站点的正常配置，是执行任何 SOP 或 MOP 的初始条件；
- **SOP（标准操作规程）**：正常运行期间控制变更怎么做的总纲；
- **MOP（方法说明书）**：维护或运行人员逐步执行的动作序列，用于改变关键设备状态的操作，目的是让动作得到预期结果；
- **EOP（应急操作规程）**：由异常事件触发、按顺序执行的详细书面指令。

Schneider Electric 第 4 号白皮书的划分可以互相印证 [[15]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8RNGL7_EN)：SOP 分功能类和管理类，前者例如通过楼宇管理系统（BMS）轮换设备，后者（ASOP）例如开一张工单；凡是在能直接或间接影响关键负载的设备上或附近作业，都用 MOP，计划维护、纠正性维护和安装都要有；EOP 针对预测到的或经历过的故障模式，内容是先到安全状态、恢复冗余、隔离故障。

![四类规程分工：SCP 定基线，SOP 管日常，MOP 管变更，EOP 管异常](assets/12-facility-ops-human-error/fig-03.svg)

四类里最容易被忽视的是 SCP。它不描述动作，只描述「正常」长什么样：哪些开关常开、哪些常闭、每台断路器的整定值是多少。一次 MOP 做完，现场要回到 SCP 描述的状态；一次测试做完也一样。Azure West Europe 2023 年那次事故（第 5.1 节）的两台断路器，整定值停留在热负载测试时的设定，没有回到站点设计值 [[8]](https://azure.status.microsoft/en-us/status/history/?trackingId=6S_Q-JT8)。用本章的分类说，这是调试活动结束时 SCP 没有复原，问题在出事那次检修之前就已埋下。

### 2.2 一份 MOP 的骨架

同一篇 Uptime 文章列出了 MOP 的组成 [[9]](https://journal.uptimeinstitute.com/the-making-of-a-good-method-of-procedure/)：基本信息（标题、说明、作者、批准人签字、日期、唯一编号、版本控制）；前提条件，即开工前要完成的动作；安全要求，包括 LOTO 及其验证；每一步写明预期结果，例如哪个告警会响、哪盏指示灯会变；每一行留出执行人签名栏，并建议记录时间；回退计划逐步写明怎样回到初始状态，放在核验步骤或 Go/No-Go 检查点之后；MOP 至少每年复审一次，基础设施变更后也要复审。Schneider 第 4 号白皮书补充了一项：每份 MOP 带一个反馈栏，记录实际执行和书面步骤之间的偏差，改进写进新版本 [[15]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8RNGL7_EN)。

下面是一份 UPS 转外部维护旁路的 MOP 片段。动作序列取自 ABB DPA 500 外部维护旁路柜（MBC）用户手册第 6.2 节，柜内三台断路器为 UPS 输入断路器 UIB、维护旁路断路器 MBB、维护隔离断路器 MIB，由钥匙联锁控制，手册步骤中用到钥匙 A-1 与 B-1 [[16]](https://library.e.abb.com/public/4c57ded9ad3d4297b9c4b75819b8feb6/94-1100-00002852_MBC%20user%20manual_091621.pdf)。前提条件和预期结果两栏是示意写法：

```text
MOP-UPS2B-MBP  UPS-2B 转外部维护旁路（示意）        版本 v3  批准人 ____
前提  P1 A 路 UPS-2A 当前负载 + UPS-2B 当前负载 <= UPS-2A 降额容量
      P2 A 路各级断路器整定值已与 SCP 整定表逐台核对（24 h 内）
      P3 BMS / DCIM 无未清告警；A 路所有机柜 PDU 有电
      P4 检修路 LOTO 计划、锁箱编号、回退负责人已登记
步骤  动作                               预期结果                         读/操 签字 时间
 1    UPS-2B 转静态旁路                  面板显示 Bypass，PB1 灯亮
 2    按住 PB1，取出钥匙 A-1              电磁锁释放
 3    A-1 插入 MBB 联锁并解锁
 4    合 MBB                             MBB 支路出现电流，A-1 被锁住
 5    分 MIB                             负载电流全部在 MBB 支路，负载侧电压不变
 6    钥匙 B-1 把 MIB 锁在分位            B-1 可取出，放回钥匙释放器
GO/NO-GO  第 5 步实测电流与预期偏差 > 10% 或任一告警新出现 -> 执行回退 R1-R6
```

手册里另有一条提示值得照抄进 MOP：返回正常运行之前，UPS 要先处于旁路模式，否则开关顺序不对会损坏设备；返回序列共 9 步 [[16]](https://library.e.abb.com/public/4c57ded9ad3d4297b9c4b75819b8feb6/94-1100-00002852_MBC%20user%20manual_091621.pdf)。

钥匙联锁把一部分顺序错误变成物理上做不到的事。Staco Energy 的技术说明把维护旁路的保护分成三级 [[17]](https://www.stacoenergy.com/images/staco/literature_finder/english/ups/firstlinep/white-paper/Technical%20Paper%20TP-001%20UPS.P.Pl%20MBP%20Interlocks.pdf)：第一级是 UL 认证要求的防倒送保护，防止按错顺序时把 UPS 输出电压倒送回市电（Staco 自家的电子联锁同时防止误操作损坏 UPS），但挡不住有人按错顺序切断负载；第二级是钥匙授权，只有持钥匙的人能操作，顺序仍可能错；第三级是完整的授权加顺序控制，用 Kirk 钥匙锁和其他装置让操作人只能按正确顺序走，同时防倒送和防甩负载，代价最高。验收维护旁路柜时，先问清楚它属于哪一级，MOP 里写明哪些顺序靠联锁保证、哪些只靠人。

### 2.3 以电流判定完成：跟着负载走

Uptime 的事故报告库（AIRs）收录了二十年间超过 5,000 起数据中心事件和差错 [[10]](https://journal.uptimeinstitute.com/data-driven-approach-reduce-failures/)。2016 年一篇基于这个库的文章讲了两个与 MOP 有关的例子。第一个是文章演示怎样检索这个库时用的案例研究，文章注明 AIRs 报告受保密协议约束，这段案例研究是假设的（hypothetical）：UPS 厂商技术员在模块转旁路之前先分了输出断路器，负载失电；案例里提交报告的站点事后改了整套做法，每次操作要两名技术员到场，一人读 MOP 并监护，另一人核对、执行并确认，两人都在完成的步骤上签字。第二个是作者自己的经历：夜间做预防性维护时把 UPS 转到维护旁路，MOP 要求目视确认旁路断路器已合，再分 UPS 输出断路器；团队完全按书面步骤操作，负载还是掉了。事后分析发现旁路断路器内部故障，手柄在合位，触头其实没有闭合，而这台断路器一年内刚通过一次侧注入试验（primary injection testing），上面还贴着测试合格的标签。文章的结论是，团队在切换过程中没有跟着负载走，没有确认电流已经转移到旁路断路器上；如果做了这一步，就能看到问题并启动回退。

双人规则管的是动作有没有做对，跟着负载走管的是动作有没有生效。美国能源部《人因绩效改进手册》第 2 卷把这些动作拆成可训练的工具 [[11]](https://www.energy.gov/sites/default/files/2026-04/1028-2009_Volume%202.pdf)：STAR 自检（停、想、做、复核）；三方沟通，即下令、复诵、确认；位置保持，例如把当前步骤号圈起来表示进行中，完成后在圈上划一道斜线，防止漏步和重复。

![双人执行的关键一步：读票、复诵、操作，再看电流是否真的转过去](assets/12-facility-ops-human-error/fig-04.svg)

这三条做法有一个共同点：判定一步完成的依据，从「我做了这个动作」换成「设备读数到了预期状态」。手柄位置、指示灯、面板文字都是间接信号，电流是直接信号。MOP 的预期结果栏写电流和电压读数，就是为了让这一换手发生在每一步上。

## 第 3 章 · 单路检修窗口的风险暴露：三项相加

窗口长度只决定三项风险里最小的那一项。更大的两项，一项在开窗之前就已经埋下，一项取决于窗口里的人怎么做。

### 3.1 从 FAC-04 的随机第二故障出发

[FAC-04](./04-tier-availability-math.md) 第 3.1 节算过 2N 系统单路检修时的随机第二故障：单条供电路径的示意参数为 MTBF + MTTR 约 8,891 h、故障率 $`\lambda \approx 0.985`$ 次/年；每路每年 4 次、每次 8 h 停电维护，全年 8 个窗口共 64 h 单路运行。单个窗口里在役路随机故障的概率是：

$$p_{\text{rand}} = 1 - e^{-\lambda w / 8760} = 1 - e^{-0.985 \times 8 / 8760} \approx 0.090\%$$

按每次 2 h 撤回检修、恢复送电计算，全年期望停机 0.86 分钟，是正常双路同时故障（0.43 分钟/年）的 2 倍。[FAC-01](./01-power-chain.md) 第 2.5 节列出了各种拓扑在维护时怎样退化：N+1 检修一台退化为 N，2N 检修一路退化为 N，只有 2(N+1) 检修一路时另一路仍有 N+1。冷源同理，N+1 的冷机组停一台检修，就没有余量吸收第二台跳机（见 [FAC-06](./06-chillers-heatwave.md)）。

FAC-04 的模型只有这一项。现场的单路窗口还有另外两项，三项近似相加（各项都很小时）：

$$P_{\text{win}} \approx q_{\text{latent}} + p_{\text{rand}} + p_{\text{op}}$$

其中 $`q_{\text{latent}}`$ 是开窗那一刻在役路已经带着隐性故障的概率，$`p_{\text{op}}`$ 是窗口内操作失误导致在役路失电的概率。

### 3.2 隐患项：在役路在开窗前就已经坏了

隐性故障指已经发生、但没有告警或告警没人处理的故障。双路供电时它不影响负载，所以可以一直潜伏；停下另一路的那一刻，它才变成停机。公开资料里有四类：

- 设备自己把一侧电源静默关掉。Google 2016 年复盘写道，一次 UPS 测试中断了一路供电，路由设备随即静默禁用了这一侧的电源模块，这是此前没见过的行为，监控也没有通知网络工程师 [[6]](https://status.cloud.google.com/incident/compute/16017)；
- 整定值没有复原。Azure 2023 年两台 PDU 断路器停在热负载测试的 160 A [[8]](https://azure.status.microsoft/en-us/status/history/?trackingId=6S_Q-JT8)；
- 告警还挂着就恢复了业务。Wikimedia 2018 年 A 路检修后把站点放回服务时，还有多条告警未清除，机柜 0603 上半部分（包括全部网络设备）并未来电 [[7]](https://wikitech.wikimedia.org/wiki/Incidents/2018-10-15_eqsin-power)；
- 备用电源早已不能用。一篇 IEEE 电气司法鉴定论文记录了一个小型机房：市电中断时，柴发已因燃油系统失去引油（loss of prime）停用了 14 天，告警面板据信被静音过 [[20]](http://www.clarknexsen.com/wp-content/uploads/2015/01/IEEE-article-NovDec2014-Transactions-on-Industry-Applications.pdf)。

设每条路径每年发生 $`\lambda_s`$ 次隐性故障，上次全面核查距开窗已过 $`\tau`$，则开窗时隐患已在的概率为：

$$q(\tau) = 1 - e^{-\lambda_s \tau}$$

取示意参数 $`\lambda_s = 0.1`$ 次/年，即每路大约十年一次。运行 `calc/12.py` 第 2 节：

```text
== 2. Single-path window: random second fault vs latent silent fault (illustrative)
  FAC-04 path: MTBF+MTTR=8,891 h, lambda=0.985 /yr
  random second fault in one 8 h window = 0.090%
  silent-fault rate lambda_s = 0.1 /yr per path
  last full verification   1 d ago: latent q = 0.027%  (0.3x random)
  last full verification   7 d ago: latent q = 0.192%  (2.1x random)
  last full verification  30 d ago: latent q = 0.819%  (9.1x random)
  last full verification  35 d ago: latent q = 0.954%  (10.6x random)
  last full verification  90 d ago: latent q = 2.436%  (27.1x random)
  last full verification 365 d ago: latent q = 9.516%  (105.8x random)
  crossover tau* = lambda*w/lambda_s = 78.8 h = 3.3 d
  sensitivity lambda_s = 0.2 /yr: tau* = 39.4 h = 1.6 d
  pre-check coverage 80% (30 d full, 1 d pre): q = 0.186%
```

两项相等的位置在 $`\tau^* = \lambda w / \lambda_s`$，按上面的参数是 78.8 h，约 3.3 天。上次全面核查超过 3.3 天，隐患项就大于随机第二故障；7 天时为 0.19%，30 天时为 0.82%，是后者的 9.1 倍；90 天时为 2.44%；一年才核查一次，为 9.52%，是 105.8 倍。

![上次全面核查超过 3.3 天，隐患项就压过随机第二故障](assets/12-facility-ops-human-error/fig-05.svg)

$`\lambda_s`$ 的取值没有公开统计，换一个值，交叉点按比例移动：$`\lambda_s`$ 取 0.2 次/年，交叉点缩到 39.4 h，约 1.6 天。结论的方向不依赖具体数值：把窗口从 8 h 缩到 4 h，只能让 0.090% 减半；把全面核查挪到开窗前 24 h 内，被核查覆盖的那部分隐患从 0.819% 降到 0.027%。

窗前核查有覆盖率问题。Google 那次，变更前后都做了沿线巡检，依然没有发现被禁用的电源模块 [[6]](https://status.cloud.google.com/incident/compute/16017)；断路器整定值也不会显示在面板指示灯上。设窗前核查能看到 80% 的隐患类型，其余 20% 仍停留在 30 天前的状态，隐患项为：

$$q = 0.2 \times q(30\text{ d}) + 0.8 \times q(1\text{ d}) \approx 0.186\%$$

覆盖率靠核查清单里读的是什么。巡检时看指示灯，只能发现会亮灯的隐患；从设备管理接口读每个电源模块的状态，从保护装置读实际整定值并与 SCP 整定表比对，确认 BMS 和 DCIM 上没有未清告警，才能把那 20% 往下压。Wikimedia 的复盘结论之一，就是重新放入流量之前先做一次监控健康检查，所有告警清除或能给出合理解释 [[7]](https://wikitech.wikimedia.org/wiki/Incidents/2018-10-15_eqsin-power)；这条同样适用于开窗之前。

### 3.3 三项合在一起：四个场景

操作失误项用第 4.1 节的示意参数：每个窗口有 10 个会触及在役路的关键操作步，白天单人执行时每步失误 0.05%，整个窗口 0.50%，与 FAC-04 第 3.3 节取的每窗口 0.5% 误跳闸一致。四个场景对比如下：

```text
== 4. Per-window decomposition (8 windows/yr, 2 h restore)
  A no pre-check, day, single performer: latent 0.819% + random 0.090% + procedure 0.499% = 1.41% -> 0.113 /yr, 13.5 min/yr
  B pre-check 80% coverage, day: latent 0.186% + random 0.090% + procedure 0.499% = 0.77% -> 0.062 /yr, 7.4 min/yr
  C pre-check, window at 03:00: latent 0.186% + random 0.090% + procedure 1.194% = 1.47% -> 0.118 /yr, 14.1 min/yr
  D pre-check, day, independent verification: latent 0.186% + random 0.090% + procedure 0.072% = 0.35% -> 0.028 /yr, 3.3 min/yr
  FAC-04 reference: both paths down in normal 2N operation = 0.43 min/yr
```

![窗前核查加独立核验，单窗停机概率从 1.41% 最低降到 0.35%](assets/12-facility-ops-human-error/fig-06.svg)

场景 A 没有窗前核查、白天单人操作，单窗 1.41%，全年 13.5 分钟，其中随机第二故障只占 0.090 个百分点。场景 B 加上覆盖 80% 的窗前核查，降到 0.77%、7.4 分钟。场景 C 与 B 相同，只是把窗口挪到凌晨 03:00 业务低谷，操作失误按第 4.2 节的时段系数升到 1.194%，全年 14.1 分钟，比完全不做窗前核查的 A 还多。场景 D 在 B 的基础上对关键步做时间和地点分开的独立核验，单窗 0.35%，全年 3.3 分钟。这是假设窗口内 10 个关键步都能做到独立核验的结果；第 4.1 节会讲到窗口内连续倒闸很难在时间上分开，只能做到并肩核验时，操作失误项是 0.275%，不是 0.072%，单窗 0.55%，全年 5.3 分钟。

即使是场景 D，全年也比正常双路运行的 0.43 分钟多出数倍。检修窗口是 2N 系统一年里风险最集中的几十个小时，这个结论和 FAC-04 一致；本节补充的是，窗口内的大头来自开窗前的状态和窗口里的人，可控的手段也主要在这两处。

## 第 4 章 · 人的那一项：双人核验、夜间窗口、LOTO 与共享控制回路

双人确认、夜间作业和上锁挂牌在设施规程里都很常见，但每一项能挡住的东西有限：双人确认受依赖拖累，夜间窗口让失误率升高，LOTO 只保护检修中的人和设备。

### 4.1 双人核验为什么常常不到 10 倍

一份 MOP 有 $`m`$ 个关键步，每步失误概率为 $`p`$，整份至少错一步的概率为：

$$P_{\text{MOP}} = 1 - (1 - p)^m$$

按每步 0.05%（示意），10 步 0.50%，20 步 1.00%，40 步 1.98%。步骤越多，越需要第二个人。

DOE 手册区分了几种第二人核验 [[11]](https://www.energy.gov/sites/default/files/2026-04/1028-2009_Volume%202.pdf)。同行检查（peer-checking）是两人同时同地，在动作之前防止执行人出错；同步核验（concurrent verification）也是两人同时同地，在动作前、中、后分别确认部件状态，手册明说，由于两人并肩工作，做不到真正的独立；独立核验（independent verification）由另一个人在时间和距离上与执行动作分开，不依赖执行人的口头确认，自己去查部件状态，手册认为它发现差错的概率高于前两者。距离上分开的标准是，两人彼此听不到、看不到。

两个人的漏看为什么会相关？他们看同一块表、读同一份写错的步骤、共享同一个「刚才应当做对了」的预期。用 [FAC-04](./04-tier-availability-math.md) 第 4.1 节 $`\beta`$ 因子的形式描述这种依赖：核验人有比例 $`\beta`$ 的漏看与执行人同源，其余部分独立，独立漏看概率为 $`p_2`$，则：

$$P(\text{漏看} \mid \text{出错}) = \beta + (1 - \beta)\, p_2$$

```text
== 3. Procedure errors (illustrative p_step = 0.05% per critical step)
  10 steps: day 0.50%, 03:00 x2.4 1.19%
  20 steps: day 1.00%, 03:00 x2.4 2.37%
  40 steps: day 1.98%, 03:00 x2.4 4.69%
  peer check side by side: beta=0.5, p2=0.1 -> P(miss|error)=0.550, error reduced 1.8x; 10-step window 0.275%
  independent verification: beta=0.05, p2=0.1 -> P(miss|error)=0.145, error reduced 6.9x; 10-step window 0.072%
  naive independent assumption: P(miss|error)=0.10 -> 10x
  9-step return from maintenance bypass: day 0.45%, 03:00 1.07%
```

取 $`p_2 = 10\%`$。若按完全独立计算，第二个人能把失误降到 1/10；并肩核验取 $`\beta = 0.5`$（示意），只降到 1/1.8，10 步窗口从 0.50% 降到 0.275%；独立核验取 $`\beta = 0.05`$（示意），降到 1/6.9，10 步窗口为 0.072%。$`\beta`$ 没有设施行业的公开统计，这里取值只为说明量级：核验的效果主要由独立程度决定，增加第三个并肩站着的人帮助不大。

落到现场，独立核验适合放在两类步骤上：一是开窗前对在役路状态的确认，由没有参与本次检修准备的人对照 SCP 去读设备；二是收尾时的状态复原，由另一班次的人在事后逐项核对开关位置、整定值和告警。窗口内连续的倒闸操作很难做到时间上分开，靠的是第 2 章的预期读数和钥匙联锁。

### 4.2 夜间窗口与人手

设施检修常放在凌晨业务低谷，这样即使掉电，影响的请求也少。代价是人的可靠性在这个时段最低。HEART 人因可靠性方法的 2016 年整合研究给出了几组诱错条件的乘子 [[18]](https://www.icheme.org/media/11796/hazards-26-paper-59-consolidation-of-the-heart-human-reliability-assessment-principles.pdf)：

- 时段：一天中可靠性最高约在 16:00，最低约在 03:00，两者相差约 2.4 倍；
- 干扰与打断：使失误增加 2 到 4 倍，评估时上限取 4；
- 时间压力：约 11 倍；对任务不熟悉：约 17 倍；
- 睡眠不足：每缺 24 小时睡眠，乘子按 1.2 复合增长。

HEART 把乘子当作上限，按该条件在任务中适用的比例折算。本篇的场景 C 直接把 2.4 乘在每步失误上，是偏保守的上限算法：10 步窗口从 0.50% 升到 1.19%，20 步从 1.00% 升到 2.37%，40 步从 1.98% 升到 4.69%。业务流量低带来的收益，要和这部分上升放在一起比较；对于需要多步倒闸、恢复时间以小时计的电气操作，白天窗口加上提前迁走无状态流量，往往比凌晨窗口划算。

人手与 EOP 的顺序也属于这一项。Uptime 2025 年的调查里，选「人手不足」的从 2023 年的 14% 升到 18% [[1]](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2025.AnnualOutageAnalysis.pdf)。Azure Australia East 2023 年 8 月 30 日的事故在 [FAC-06](./06-chillers-heatwave.md) 第 5.2 节有完整复盘，这里只看它的规程一面 [[21]](https://status.azure.com/en-us/status/history/?trackingId=VVTQ-J98)：08:41 UTC（当地 18:41）电压暂降后，13 台冷机没能自动重启，现场团队上屋顶按「相邻」顺序逐栋手动复位，09:45 抵达最后一组时，距暂降已过 64 分钟，回路水温高到冷机自保护禁止重启。终版复盘写明，EOP 已从相邻顺序改为按机房负载排序，先让每个受影响的机房都恢复部分制冷；事后作为临时措施增加了技术人员；并且认定，若当时按负载排序，现有人手就足以避免影响。复盘还更正，初版公布的现场人数只计入了关键环境人员。人手和 EOP 顺序在这里是同一个问题的两面，加人之前先看规程的顺序是否与热时间常数（[FAC-08](./08-thermal-ride-through.md)）对齐。

### 4.3 上锁挂牌：保护检修人员的六步

OSHA 29 CFR 1910.147 是美国关于危险能量控制（LOTO）的通用工业标准 [[12]](https://www.law.cornell.edu/cfr/text/29/1910.147)。它的 (d) 款规定了六步顺序：停机准备，授权人员先弄清能量的类型、大小和控制方法；按既定程序停机；操作全部能量隔离装置，把设备与能量源隔开；授权人员在每个隔离装置上加锁或挂牌；释放、断开或约束残余储能；开工前由授权人员验证隔离和断电已经完成。

其余几款在数据中心场景里同样常用：

- 隔离装置能上锁的，用上锁而不是只挂牌，除非雇主能证明挂牌提供同等保护（(c)(2)(ii)）；
- 每个锁或牌由挂上它的人摘下，本人不在时按专门程序处理（(e)(3)）；
- 班组作业用集体锁或挂牌程序，保护水平要与个人锁相当（(f)(3)）；
- 交接班和人员变动时，要有专门程序保证锁挂保护连续，包括离班与接班人员之间的有序移交（(f)(4)）；
- 能量控制程序至少每年检查一次，由使用该程序之外的授权人员执行（(c)(6)）。

1910.147 的适用范围排除了在用电设施的导体或设备上、附近作业时的电气危害，这部分由 Subpart S 管辖 [[12]](https://www.law.cornell.edu/cfr/text/29/1910.147)。对应条款 1910.333(b)(2)(iv) 对验证断电写得更具体：由合格人员操作控制装置或以其他方式确认设备不能重新启动；用测试仪器检测将要接触的电路部件确实无电，并检查是否有感应电压或无关电源倒送；电路标称电压超过 600 V 时，测试仪器在检测前后都要校验一次 [[19]](https://www.law.cornell.edu/cfr/text/29/1910.333)。

![上锁挂牌六步以验电收尾，锁保护的是检修人，不是在役负载](assets/12-facility-ops-human-error/fig-07.svg)

LOTO 锁住的是检修那一路的隔离点，它让检修人员不会被意外送电伤害，对在役那一路没有任何约束。在役路上的断路器有人误分、在役路上的隐患在开窗那一刻暴露，LOTO 都挡不住。挡这两类事的是第 2 章的顺序联锁与预期读数、第 3 章的窗前核查。LOTO 与业务可用性的交点在收尾：(f)(4) 的交接班程序和 (e)(3) 的摘锁规则决定了恢复送电由谁、按什么状态来做，第 5.4 节的示意场景就发生在这里。

### 4.4 EPO 与共享控制回路：一个信号越过两路冗余

紧急断电（EPO）是为消防救援设计的：一个按钮切断整个机房的电源，包括 UPS 的输出。Schneider Electric 第 22 号白皮书写得很直接：EPO 是专门设计来越过数据中心物理基础设施全部冗余和容错的子系统；白皮书写道，据估计 25% 到 50% 的非计划数据中心停机由 EPO 动作造成，同时说明这类事件没有正式的统计机制，只有零散证据显示其中九成以上是非有意触发，常见原因包括误触、按错按钮、接线错误和维护中的意外短路 [[13]](https://download.se.com/files?p_Doc_Ref=SPD_ASTE-5T3TTT_EN)。25%–50% 这个区间是估计值，引用时宜注明。

两个有据可查的例子说明 EPO 回路怎样在维护中被触发。Backblaze 2014 年 2 月 5 日的复盘：施工人员在地板下拆除旧线缆时，意外剥出并碰在一起两根以上现用系统的带电导线，EPO 系统把它当成火警自动动作；没有起火，停机从 09:08 持续到 10:51（PST），共 1 小时 43 分钟；事后拆旧线的工作被放弃，并计划升级 EPO 硬件，要求第二个触发条件才动作 [[22]](https://www.backblaze.com/blog/data-center-outage/)。前面提到的 IEEE 论文里，小型机房的 EPO 控制回路安装时偏离了施工图，市电一断就向 UPS 发出全系统关断信号，UPS 已经正常转到电池后又被这个信号关掉 [[20]](http://www.clarknexsen.com/wp-content/uploads/2015/01/IEEE-article-NovDec2014-Transactions-on-Industry-Applications.pdf)。

这类回路是 2N 系统里少见的真正单点：两套 UPS 可以各自独立，但如果它们的 EPO 输入接到同一个按钮、同一个火警联动或同一段控制线，冗余就只剩一半。审图时把所有能让 UPS 停机或转旁路的控制输入列出来，逐条看它接到哪里、谁能碰到、施工时会不会被扰动。第 5.3 节的 Cologix 事故就是一条遗留的远程 EPO 回路，另一端在业主控制的共享电气间里。

## 第 5 章 · 典型故障与公开事故：遗留整定值、静默电源模块与共享 EPO 回路

三起公开事故分别对应第 3 章的隐患项（遗留整定值、静默电源模块）和第 4.4 节的共享控制回路；第 5.4 节是一个关于交接班的示意场景。

### 5.1 【公开事故】Azure West Europe，2023-01-18：单路检修撞上 160 A 遗留整定值

Microsoft 的事后复盘（PIR，追踪号 6S_Q-JT8）记录 [[8]](https://azure.status.microsoft/en-us/status/history/?trackingId=6S_Q-JT8)：2023 年 1 月 18 日 09:44 至 13:10 UTC，West Europe 区域部分存储客户遇到高于预期的延迟、超时或 HTTP 500 错误，依赖这批存储的 SQL Database、虚拟机、Container Registry 等服务也受到影响。

复盘写明的经过：所有服务器机柜都有冗余双路供电；计划电力维护时一路被停下，另一路出现故障，受影响机柜断电。直接原因是为这些机柜供电的两台 PDU 断路器跳闸，它们的整定值是 160 A，低于应设的 380 A；这个低值是此前热负载测试遗留的，测试结束后本该恢复到站点设计值。一路停电后，负载全部转到另一路，断路器过载跳闸。影响范围是一个可用区里一个数据中心的部分存储和网络设备。

![单路检修撞上 160 A 遗留整定值，首个存储单元 16 分钟恢复，第二个拖到 206 分钟](assets/12-facility-ops-human-error/fig-08.svg)

从复盘的两个数字可以推出负载的大致范围（推断）。双路运行时断路器没有跳，说明每路分到的电流低于 160 A；按两路均分，机柜组总负载低于 320 A。单路运行时跳了，说明总负载高于 160 A。160 A 只是设计值 380 A 的 42.1%，而总负载处在 160 A 到 320 A 之间时，按设计值整定的断路器能扛住单路运行。断路器的长延时脱扣与过载倍数有关，这个推断只给量级。

恢复过程分两段。现场检修团队发现问题后立即执行维护回退程序，恢复了机柜供电，多数资源自动恢复。有两个存储单元没有自动上线，节点因网络不通起不来：受影响的 20 台机架顶交换机（ToR）中有 3 台（15%）的 BGP 没有自动恢复，网络工程师手工恢复 BGP 会话；一个存储单元在 10:00 UTC 完全恢复，距开始 16 分钟，另一个到 13:10 UTC 才完全恢复，总计 206 分钟。复盘没有写供电恢复的时刻，既然 10:00 已有存储单元完全恢复，可推断供电在 16 分钟内恢复（推断），后面三个多小时花在网络设备掉电后的恢复上。

整改项有四条：全设施所有 PDU 断路器已核查并按站点设计修正；所有数据中心站点的操作规程更新为每次维护前预先核查断路器整定值；全面复查热负载测试相关的调试规程，确保测试后系统回到站点设计；长期改进网络硬件自动化，区分硬件故障与电源故障，使恢复更顺畅。

对应到本篇的模型，这是一次隐患项事故，隐患埋在调试阶段，SCP 没有复原；回退程序写得好，供电恢复很快；整改的第二条就是把整定值核对加进窗前核查，提高覆盖率。

### 5.2 【公开事故】Google Compute Engine us-central1-f，2016-08-22：35 天前的测试留下静默隐患

Google Cloud 状态页的 #16017 事故报告 [[6]](https://status.cloud.google.com/incident/compute/16017)：2016 年 8 月 22 日 07:05 至 07:30（太平洋时间），us-central1-f 可用区与区外的网络连接中断 25 分钟，区内流量不受影响，同区域其他可用区不受影响。

根因有两段。7 月 18 日，Google 做了一次计划维护，检查和测试某可用区一路供电上的 UPS；这次维护中断了控制 us-central1-f 进出路由的网络设备的一路供电。当时没有造成服务中断，但这些设备出乎意料地静默禁用了受影响的电源模块，这是此前没见过的行为；监控没有通知网络工程师，维护结束后这些电源模块也就没有被重新启用。8 月 22 日，工程师进行另一次计划维护，停掉这些设备的第二路供电，设备把另一侧电源模块也禁用，完全关机。复盘特别写道：按标准流程，维护前后都对所有关键设备做了详细的沿线巡检，这一次没有发现被禁用的电源模块。

从 7 月 18 日到 8 月 22 日，隐患潜伏了 35 天，即 840 h。第 3.2 节的示意模型里，距上次全面核查 35 天时隐患项为 0.954%，是随机第二故障的 10.6 倍；这起事故里，窗前巡检的覆盖率对这类隐患为零。

![三起事故的隐患潜伏了 35 小时到 35 天，另一路一失电就暴露出来](assets/12-facility-ops-human-error/fig-09.svg)

影响按服务分列：Compute Engine 该可用区所有实例在事故期间从区外不可达，其中 9% 又多不可达一小时；App Engine 柔性环境部署在该可用区的应用全部不可用，其中 4.5% 在之后最多 5 小时里仍有不同程度的不可用；工程师在 07:14 收到告警，比事故开始晚 9 分钟，07:30 恢复设备供电后网络自行恢复。

整改包括：立即审计机群里同型号的全部网络设备，确认没有被禁用的电源模块；增强监控，检测电源模块被禁用的情况，补上人工巡检漏掉的部分；修改设备配置，使供电中断不再导致电源模块被禁用；让数据面在控制面故障时继续转发。前两条分别对应窗前核查的一次性清零和覆盖率提升，第三条直接消除了这一类隐性故障的来源，即把 $`\lambda_s`$ 降下来。

图中另外两起：Wikimedia eqsin 2018 年那次在 [FAC-03](./03-rack-power-budget.md) 第 5.2 节有完整复盘，从 10 月 13 日 03:07 带着未清告警重新放入流量，到 10 月 14 日 14:15 B 路按计划失电，隐患至少潜伏了 35 小时 8 分钟（35.1 h；A 路恢复送电时机柜内断路器就已跳开，确切起点复盘没有写），站点离线约 130 分钟 [[7]](https://wikitech.wikimedia.org/wiki/Incidents/2018-10-15_eqsin-power)；IEEE 论文里的小型机房，柴发在市电中断前已经 14 天（336 h）不可用 [[20]](http://www.clarknexsen.com/wp-content/uploads/2015/01/IEEE-article-NovDec2014-Transactions-on-Industry-Applications.pdf)，该案例没有公开机构名称，只作为机制佐证。

### 5.3 【公开事故】Cologix MIN1，2026-08-06：共享电气间里的遗留远程 EPO 回路

Cologix 在 2026 年 8 月 10 日向明尼阿波利斯（MIN）客户发出事故报告（工单 1879022），8 月 21 日由一家客户的网络运营人员作为 RFO 附件转发到 MICE 公开邮件列表 mice-discuss 存档。本篇没有找到 Cologix 在官网或状态页公开发布的版本，也没有监管报告，下文依据的是这份经客户转发的运营方客户通报 [[14]](https://lists.micemn.net/hyperkitty/list/mice-discuss@lists.micemn.net/message/UHV7GX3J47EQJEHYDBRR44ZMBITSQMDU/attachment/12/2026.08.10MINFacilityUPSIssue.pdf)。报告摘要：为 MIN1 供电的两套 UPS 收到紧急断电（EPO）信号后同时转为离线，MIN1 断电，其他 MIN 机房里依赖 MIN1 互联的部分客户也受到连接影响。

时间线（美国中部时间）：

| 时间 | 事件 | 距开始 |
|---|---|---|
| 08-06 13:53 | 两套 UPS 转为离线 | 0 |
| 14:00 / 14:02 | 开出事件通知，向客户发出首条通报 | 7 / 9 分钟 |
| 14:30 | 现场团队复位 UPS，按上电程序恢复 | 37 分钟 |
| 14:48 | 供电恢复正常，受影响系统稳定 | 55 分钟 |
| 15:36 | 有工单的客户开始反馈业务恢复 | 103 分钟 |
| 08-07 10:05 | 日志与现场检查确认是遗留远程 EPO 回路动作 | 约 20 小时 |
| 08-07 12:39 | 远程 EPO 线从两套 UPS 上拆除，退回最近的接线盒 | 1,366 分钟（22 小时 46 分钟） |

根因：UPS 事件日志和现场检查显示，UPS 按设计响应了一个非计划、未经授权的 EPO 信号，信号来自非 Cologix 员工或承包商。这条遗留远程 EPO 控制回路从一个共享的楼宇电气间里的面板接到两套 UPS 上，该电气间由业主控制；调查认为，楼宇电气作业或排查时碰到了面板内部，接通了 EPO 回路。整改：UPS 厂商检查两套 UPS 运行正常，收集日志、SD 卡数据和电能质量读数复核；远程 EPO 回路已改造，EPO 信号只受 Cologix 独占控制。

这起事故把第 4.4 节的机制完整走了一遍：两套 UPS 同时为 MIN1 供电，却接在同一条遗留远程 EPO 控制回路上；这条回路的另一端在一个运营方控制不了的房间里，房间里的施工不受运营方的 MOP 和 LOTO 约束。本篇的窗前核查与双人核验都覆盖不到这里，能覆盖它的是审图时的控制输入清单，以及对第三方区域里所有能接触到本站控制线的作业做变更通知。报告没有写这条回路接入的年代和此前是否有记录，本篇不做推断。

### 5.4 【示意】跨班次的维护窗口：恢复送电落在凌晨

以下为按机制构造的示意场景，数字为算例。

某机房白班 14:00 开始对 B 路 UPS 做年度保养：按第 2.2 节的 MOP 把 UPS 转到外部维护旁路，检修人员在 UIB 和电池开关上挂个人锁，钥匙 B-1 放进钥匙释放器。保养比计划多用了 5 小时，交接时白班把锁箱移交给夜班，但交接记录只写了「保养完成，待恢复」，没有写当前停在哪一步、哪些告警是预期内的。

夜班两人在 03:00 开始执行返回序列。按手册，返回正常运行共 9 步，第 1 步是确认 UPS 处于旁路模式 [[16]](https://library.e.abb.com/public/4c57ded9ad3d4297b9c4b75819b8feb6/94-1100-00002852_MBC%20user%20manual_091621.pdf)。按本篇示意参数，白天执行这 9 步，至少错一步的概率为 0.45%；凌晨按 2.4 倍时段系数为 1.07%；若其中一人对这个型号不熟悉，HEART 对不熟悉的乘子上限约为 17 倍 [[18]](https://www.icheme.org/media/11796/hazards-26-paper-59-consolidation-of-the-heart-human-reliability-assessment-principles.pdf)，失误概率还会成倍增加。

这个场景里能起作用的控制点按顺序是：交接记录写到步骤号与预期状态，满足 1910.147(f)(4) 对交接连续性的要求 [[12]](https://www.law.cornell.edu/cfr/text/29/1910.147)；恢复送电的 MOP 由同一班组完成，做不到时推迟到白天；返回序列的关键步由钥匙联锁保证顺序；恢复后由另一班次独立核对开关位置、整定值和告警，即第 4.1 节的独立核验。

## 第 6 章 · Runbook：单路检修窗口前、中、后的检查项

以下 12 项按「开窗前、窗口中、收尾后、日常治理」排列，阈值可用 `python3 calc/12.py` 按本站参数复算。

- [ ] **核对在役路的合并负载与实际整定值**：从保护装置读出在役路每台断路器的实际整定值，与 SCP 整定表逐台比对；合并负载（两路电流之和）超过实际整定值的 80%（北美连续负载规则，见 [FAC-03](./03-rack-power-budget.md)）则不开窗。
- [ ] **开窗前 24 h 内完成在役路全面核查**：距上次全面核查超过 $`\tau^* = \lambda w / \lambda_s`$（示意参数下 3.3 天）则重做；核查表写明每项读的是什么数据，从管理接口读电源模块状态，不只看指示灯。
- [ ] **清零告警再开窗**：BMS、DCIM 与网络监控上的未清告警数为 0，或每条都有书面解释；有一条说不清就推迟开窗（Wikimedia 复盘对重新放入流量提出过同样的要求，这里移到开窗前使用）。
- [ ] **核对双电源设备的冗余状态**：对将受影响的机柜，统计电源模块冗余丢失的设备数；单电源设备数大于 0 时，先迁走负载或接入 ATS，再开窗。
- [ ] **MOP 每步有可测的预期结果**：抽查 MOP，关键倒闸步缺少电流或电压预期值的比例大于 0 则退回修改；Go/No-Go 检查点后紧跟回退步骤，回退能在 2 h 内完成。
- [ ] **确认维护旁路柜的联锁等级**：对照 Staco 的三级划分确认现场是防倒送、钥匙授权还是完整顺序控制；只有前两级时，在 MOP 中把顺序敏感的步骤标为双人执行。
- [ ] **以电流判定每步完成**：每次合分闸后读支路电流，转移后目标支路电流与预期偏差大于 10% 则停在当前步，按回退执行。
- [ ] **开窗前与收尾后安排独立核验**：由未参与本次检修准备的人，在时间和地点上分开，对照 SCP 核对在役路状态（开窗前）和开关位置、整定值、告警（收尾后）。
- [ ] **评估窗口时段**：关键步数大于 10 且恢复时间以小时计的电气操作，凌晨窗口的操作失误按 2.4 倍估算；若高于白天窗口加迁走流量的影响，改到白天。
- [ ] **锁箱与交接记录写到步骤号**：交接班时锁箱登记、当前步骤号、预期内告警清单三项齐全；缺一项，接班人员不执行恢复送电。
- [ ] **盘点所有能让 UPS 停机的控制输入**：列出 EPO 按钮、火警联动、远程 EPO 面板、楼宇控制线，逐条标明物理位置和控制方；位于第三方控制区域的输入数大于 0 时，推动拆除或加第二触发条件。
- [ ] **每年复审 MOP 与能量控制程序**：MOP 至少每年复审一次，设施变更后补审；LOTO 程序每年由使用者以外的授权人员检查一次；把 MOP 反馈栏里记录的偏差数作为下一版修改的输入。

## 延伸阅读

- 📎 [FAC-03｜供电｜机柜配电与功率预算：三相平衡、断路器跳闸曲线、铭牌功率与超额订阅](./03-rack-power-budget.md)：Wikimedia eqsin 的完整复盘，以及单路检修时按相电流与降额核对余量的方法。
- 📎 [FAC-04｜供电｜设施等级与可用性算术：Tier I–IV、并行维护与容错、单路径负载与组合可用性](./04-tier-availability-math.md)：64 h 单路窗口与随机第二故障的基础算术，$`\beta`$ 因子模型的出处。
- 📎 [FAC-06｜制冷｜冷机、冷却塔与热浪：制冷链冗余、设计湿球温度与极端高温下的制冷失效](./06-chillers-heatwave.md)：Azure Australia East 冷机重启闭锁的完整经过。
- 📎 [FAC-08｜制冷｜制冷中断后的热时间常数：升温速率、蓄冷、温度告警阈值与有序关机次序](./08-thermal-ride-through.md)：EOP 的手动动作要在多少分钟内完成。
- 📎 [FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障](./11-physical-fault-domains.md)：空间上的共享基础设施，与本篇时间上的共享互为补充。
- 📎 [FAC-16｜硬件机群｜固件与 BMC 机群管理：Redfish 与 IPMI、固件分批升级、固件缺陷与带外管理安全](./16-firmware-bmc-fleet.md)：固件变更的分批与回退纪律。
- 📎 [SRE-09｜地基｜变更是头号故障源：发布、灰度、回滚与冻结](https://zyaochen.github.io/sre-runbook/09-change-management/)：软件变更的评审、灰度与冻结，可与设施 MOP 对照。
- 📎 [SRE-08｜地基｜复盘与组织学习：无责复盘、行动项闭环、怎么读公开事故](https://zyaochen.github.io/sre-runbook/08-postmortem/)：读公开复盘时怎样区分写明的事实和推断。
- 📎 [SRE-03｜地基｜可用性的乘法、冗余的加法：故障域、相关故障与爆炸半径](https://zyaochen.github.io/sre-runbook/03-failure-domains/)：相关故障与共因的通用方法。
- 📎 [SRE-25｜AI 时代｜Runbook 变成可执行知识：知识库、上下文工程、人签字与证据闭环](https://zyaochen.github.io/sre-runbook/25-executable-runbooks/)：把规程做成可执行、带签字与证据的形式。
- 📎 [CTL-12｜伸缩与编排｜协调循环与自动化爆炸半径：选主、reconcile 风暴、级联驱逐与速率护栏](https://zyaochen.github.io/sre-control/12-reconcile-automation-blast-radius/)：软件自动化里的「过快或过广」护栏，对应设施侧的顺序联锁。
- 📎 [OBS-05｜信号与采集｜观测系统自身的独立故障域：Dead Man's Switch 心跳、带外控制面解耦、断网逃生通道与公开监控失明复盘](https://zyaochen.github.io/sre-observability/05-meta-monitoring-plane/)：告警被静音或监控失明时怎样被发现，对应本篇的隐患项。

## 参考文献

[1] Douglas Donnellan, Andy Lawrence, Rose Weinschenk. Annual Outage Analysis 2025 (Uptime Institute, 2025) [https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2025.AnnualOutageAnalysis.pdf](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2025.AnnualOutageAnalysis.pdf)

[2] Uptime Institute. Uptime Announces Annual Outage Analysis Report 2025, press release (2025) [https://uptimeinstitute.com/about-ui/press-releases/uptime-announces-annual-outage-analysis-report-2025](https://uptimeinstitute.com/about-ui/press-releases/uptime-announces-annual-outage-analysis-report-2025)

[3] Andy Lawrence, Lenny Simon. Annual Outage Analysis 2023 (Uptime Institute, 2023) [https://uptimeinstitute.com/uptime_assets/5f40588be8d57272f91e4526dc8f821521950b7bec7148f815b6612651d5a9b3-annual-outages-analysis-2023.pdf](https://uptimeinstitute.com/uptime_assets/5f40588be8d57272f91e4526dc8f821521950b7bec7148f815b6612651d5a9b3-annual-outages-analysis-2023.pdf)

[4] Uptime Institute. Annual Outage Analysis 2024, executive summary (2024) [https://uptimeinstitute.com/uptime_assets/2564c126499732e5fb721dd333bc7daade3c4f6dff9875b2763a3051578518bf-GA-2024-03-annual-outage-analysis-2024.pdf](https://uptimeinstitute.com/uptime_assets/2564c126499732e5fb721dd333bc7daade3c4f6dff9875b2763a3051578518bf-GA-2024-03-annual-outage-analysis-2024.pdf)

[5] Uptime Institute. Data Center Site Infrastructure Tier Standard: Topology (2018) [https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)

[6] Google Cloud. Google Compute Engine Incident #16017: Networking issue with Google Compute Engine services (2016) [https://status.cloud.google.com/incident/compute/16017](https://status.cloud.google.com/incident/compute/16017)

[7] Wikimedia Foundation. Incidents/2018-10-15 eqsin-power (Wikitech, 2018) [https://wikitech.wikimedia.org/wiki/Incidents/2018-10-15_eqsin-power](https://wikitech.wikimedia.org/wiki/Incidents/2018-10-15_eqsin-power)

[8] Microsoft Azure. Post Incident Review: Single zone power event – West Europe, Tracking ID 6S_Q-JT8 (2023) [https://azure.status.microsoft/en-us/status/history/?trackingId=6S_Q-JT8](https://azure.status.microsoft/en-us/status/history/?trackingId=6S_Q-JT8)

[9] Alfonso Aranda, Lee Kirby. The Making of a Good Method of Procedure (Uptime Institute Journal, 2015) [https://journal.uptimeinstitute.com/the-making-of-a-good-method-of-procedure/](https://journal.uptimeinstitute.com/the-making-of-a-good-method-of-procedure/)

[10] Ron Davis. Data-Driven Approach to Reduce Failures (Uptime Institute Journal, 2016) [https://journal.uptimeinstitute.com/data-driven-approach-reduce-failures/](https://journal.uptimeinstitute.com/data-driven-approach-reduce-failures/)

[11] U.S. Department of Energy. DOE-HDBK-1028-2009 Human Performance Improvement Handbook, Volume 2: Human Performance Tools for Individuals, Work Teams, and Management (2009) [https://www.energy.gov/sites/default/files/2026-04/1028-2009_Volume%202.pdf](https://www.energy.gov/sites/default/files/2026-04/1028-2009_Volume%202.pdf)

[12] U.S. Occupational Safety and Health Administration. 29 CFR 1910.147 The control of hazardous energy (lockout/tagout) (Cornell LII text) [https://www.law.cornell.edu/cfr/text/29/1910.147](https://www.law.cornell.edu/cfr/text/29/1910.147)

[13] Stephen McCluer. Understanding EPO and Its Downtime Risks, White Paper 22 Rev 5 (Schneider Electric) [https://download.se.com/files?p_Doc_Ref=SPD_ASTE-5T3TTT_EN](https://download.se.com/files?p_Doc_Ref=SPD_ASTE-5T3TTT_EN)

[14] Cologix. Customer incident notice to MIN customers, Ticket 1879022, dated 2026-08-10 (customer-forwarded RFO, archived as an attachment on the mice-discuss mailing list, 2026-08-21; not published by Cologix) [https://lists.micemn.net/hyperkitty/list/mice-discuss@lists.micemn.net/message/UHV7GX3J47EQJEHYDBRR44ZMBITSQMDU/attachment/12/2026.08.10MINFacilityUPSIssue.pdf](https://lists.micemn.net/hyperkitty/list/mice-discuss@lists.micemn.net/message/UHV7GX3J47EQJEHYDBRR44ZMBITSQMDU/attachment/12/2026.08.10MINFacilityUPSIssue.pdf)

[15] Bob Woolley. The Importance of Critical Site Documentation and Training, White Paper 4 Rev 0 (Schneider Electric) [https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8RNGL7_EN](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8RNGL7_EN)

[16] ABB. DPA 500 External Maintenance Bypass Cabinet (MBC) User Manual, document 94-1100-00002852 (2021) [https://library.e.abb.com/public/4c57ded9ad3d4297b9c4b75819b8feb6/94-1100-00002852_MBC%20user%20manual_091621.pdf](https://library.e.abb.com/public/4c57ded9ad3d4297b9c4b75819b8feb6/94-1100-00002852_MBC%20user%20manual_091621.pdf)

[17] Staco Energy Products. Technical Paper TP-001: Maintenance Bypass Interlocks (2013) [https://www.stacoenergy.com/images/staco/literature_finder/english/ups/firstlinep/white-paper/Technical%20Paper%20TP-001%20UPS.P.Pl%20MBP%20Interlocks.pdf](https://www.stacoenergy.com/images/staco/literature_finder/english/ups/firstlinep/white-paper/Technical%20Paper%20TP-001%20UPS.P.Pl%20MBP%20Interlocks.pdf)

[18] J. Bell, J. C. Williams. Consolidation of the HEART Human Reliability Assessment Principles, IChemE Hazards 26 Symposium Series No. 161 (2016) [https://www.icheme.org/media/11796/hazards-26-paper-59-consolidation-of-the-heart-human-reliability-assessment-principles.pdf](https://www.icheme.org/media/11796/hazards-26-paper-59-consolidation-of-the-heart-human-reliability-assessment-principles.pdf)

[19] U.S. Occupational Safety and Health Administration. 29 CFR 1910.333 Selection and use of work practices (Cornell LII text) [https://www.law.cornell.edu/cfr/text/29/1910.333](https://www.law.cornell.edu/cfr/text/29/1910.333)

[20] Kurt Clemente, Erling Hesla. Two Electrical Forensic Engineering Case Studies, IEEE Transactions on Industry Applications 50(6) (2014) [http://www.clarknexsen.com/wp-content/uploads/2015/01/IEEE-article-NovDec2014-Transactions-on-Industry-Applications.pdf](http://www.clarknexsen.com/wp-content/uploads/2015/01/IEEE-article-NovDec2014-Transactions-on-Industry-Applications.pdf)

[21] Microsoft Azure. Post Incident Review: Services impacted after power/cooling issue – Australia East, Tracking ID VVTQ-J98 (2023) [https://status.azure.com/en-us/status/history/?trackingId=VVTQ-J98](https://status.azure.com/en-us/status/history/?trackingId=VVTQ-J98)

[22] Backblaze. Get More Information on the Backblaze Data Center Outage February 2014 (Backblaze Blog, 2014) [https://www.backblaze.com/blog/data-center-outage/](https://www.backblaze.com/blog/data-center-outage/)

---

上一篇：[FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障](./11-physical-fault-domains.md) · [目录](./README.md) · 下一篇：[FAC-13｜硬件机群｜硬件故障率：磁盘 AFR、DRAM 错误、浴缸曲线与故障率统计口径](./13-hardware-failure-rates.md)
