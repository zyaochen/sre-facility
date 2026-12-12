# FAC-18｜AI 设施｜GPU 机群硬件故障统计：公开训练报告中的中断来源、故障率与备机比例

> **一句话**：通用计算集群坏一块网卡只损失千分之一的吞吐，而 16,384 张 GPU 跑同步预训练时，任意一张卡掉出总线、一颗 HBM3 堆栈发生不可纠正错误或一条无冗余 400G 光链路断连超时都会迫使整场作业回滚重跑；机群容量工程既要拆解单器件现场失效率，也要把 1.2%–1.7% 柠檬节点的复发放大与网络拓扑锁死的搁浅备机一起算进热备池。
>
> 🎯 **这篇文档解决什么问题**：
> - 公开万卡训练报告与国家实验室超算日志里，GPU 核心、HBM 显存、板内 NVLink、跨机光模块与宿主机各自占多少中断份额，为什么不同报告给出的百分比相差数倍？
> - 为什么 A100/H100 的硬件行重映射（Row Remapping）在现场能拦截逾 99% 的显存重映射事件，HBM 与片上 SRAM 却仍然占据大规模训练意外中断的第二与第六大来源？
> - 节点故障率只有每千节点天 2.34–6.50 次时，为什么作业跨过 4,096 张卡后连续 24 小时无中断完跑的概率就会逼近零，而不到 2% 的柠檬节点又能吃掉逾四成故障预算？
> - 同样为 2,048 台 8 卡服务器配置 99% 不缺机的热备池，为什么轨优化分域网络与 GB200 NVL72 铜背板机柜会让所需备机比例从全局池的 2.34% 膨胀到 6.25% 乃至 38.16%，工程上又如何靠双层换件把它压回 3.44%？
>
> 使用方式：第 1 章横向对账六组公开大规模 GPU 集群的中断构成与统计分母；第 2 章自下而上解剖 GPU 封装、HBM/SRAM、NVLink 背板、400G/800G 光模块与宿主机的物理失效模式；第 3 章推导串联作业级平均无故障时间（MTBF）反比坍缩、威布尔早期失效放大与柠檬节点两总体混合模型；第 4 章核算轨优化分域搁浅备机（Stranded Spares）与 GB200 铜背板超节点的双层备件池算术；第 5 章复盘两起超算与万卡交付公开事件及两个分域备机算例；现场验收与值班直接对照第 6 章的 12 条量化检查项。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **公开万卡预训练的意外中断近八成落在硬件与物理基础设施**：Meta Llama 3 405B 在 16,384 张 H100（2,048 台 8 卡服务器）上连续观测 54 天，共记录 466 次中断，含 47 次计划内维护与 419 次意外中断；严格计入 GPU、网络与宿主机硬件的意外中断共 324 次（77.3%，加 32 次计划外单机维护为 356 次即 85.0%，原报告概括为约 78%），其中 GPU 相关 6 个子类合计 268 次（精确占比 64.0%，原表因首行印为 30.1% 而汇总为 58.7%）[[1]](https://arxiv.org/abs/2407.21783)。
- **不同集群报告的百分比差异首先来自统计分子与分母错位**：按报错次数统计时，软件异常与单台超犯节点主导计数——橡树岭国家实验室（OLCF）Summit 超算 2020 年 251,859 次 Xid 中前三大用户态异常占 95.88%，单台超犯节点包揽了 96.9% 的 NVLink 错 [[8]](https://www.osti.gov/biblio/1833956)；按失败作业数对损失卡时对账时，Acme 集群（Seren 与 Kalos 共 4,704 张 A100）基础设施故障仅占失败数的 11%，却吞噬了 82.06% 的失败卡时，仅 NVLink 错误就占损失卡时的 30.25% [[3]](https://www.usenix.org/conference/nsdi24/presentation/hu)。
- **可插拔光模块与尾纤脏污是跨机网络中断的头号耗材**：Alibaba HPN 实测 NIC-ToR 链路月失效率为 0.057%（年化 0.68%，约 780 FIT/链路），ToR 交换机月崩溃率为 0.051%（年化 0.61%），全网日均发生 5,000–60,000 次链路闪断 [[6]](https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf)；Microsoft 对 350,000 条交换机间光链路的拆解表明，端面污染（17%–57%）与光纤弯折损伤（14%–48%）占主导，缺乏光功率辅助定位时单次抢修仅约 50% 一次修好 [[15]](https://people.csail.mit.edu/ghobadi/papers/corropt_sigcomm_2017.pdf)。
- **串联规模定律叠加柠檬节点与早期失效，把万卡作业稳定窗口压进小时级**：Meta RSC-2（视觉轻载集群，$`r_f = 2.34`$ 次/千节点天）与 RSC-1（大模型重载集群，$`r_f = 6.50`$ 次/千节点天）在 16,384 卡规模下的作业级理论 MTBF 仅 5.01 h 与 1.80 h，24 小时完跑率仅剩 0.8% 与接近 0.0% [[2]](https://arxiv.org/abs/2410.21680)；若 2,048 台节点中潜伏 1.5%（31 台）复发倍率为 $`50\times`$ 的柠檬节点，这 31 台机器会制造 43.2% 的中断，把全群有效故障率推高 73.5%。
- **拓扑边界改写了备机池算术，搁浅备机迫使容量规划解耦整域恢复与返厂周转**：维持 2,048 台 8 卡节点（$`r_f = 2.34`$、周转 7 天）99% 联合满配率，全局池仅需 48 台备机（2.34%）；切成 16 个轨优化段（128 台/段）需每段 8 台共 128 台（6.25%，与 Alibaba HPN 实配 `8/128` 完全一致）；切成 64 个可扩展单元（32 台/SU）需 320 台（15.62%）。到了单柜 72 卡铜背板互联的 GB200 NVL72（228 柜共 16,416 卡），整柜等 14 天 RMA 需 87 柜热备（38.16%）；改用现场 4 小时盲插快换 4 卡托盘承接整柜恢复、另备 87 个散装托盘吸收 14 天 RMA 后，总备机回落至 3 整柜加 87 托盘（两层独立 99% 口径共 564 张卡，占 3.44%，缩减至 1/11.1 即节省 91.0%）。

落回全书四个核心维度：在硬件可靠性上，本篇将 [FAC-13](./13-hardware-failure-rates.md) 的通用 AFR、[FAC-14](./14-burn-in-acceptance.md) 的烤机筛查与 [FAC-15](./15-repair-rma-spares.md) 的单池泊松备件模型推进到紧耦合加速机群；在热余量上，700–1,400 W 芯片热流与架顶光模块超 70 ℃ 热风回流直接把温升转化为双比特翻转、导热硅脂干涸与端口闪断（机柜级液风配比见 [FAC-17](./17-gpu-rack-power-density.md)，单卡热降频慢节点见 [CTL-18](https://zyaochen.github.io/sre-control/18-gpu-power-thermal-throttling/)）；在物理故障域上，轨优化叶脊段与机柜内逾 5,000 根铜缆把原本可跨柜借用的备机切成孤岛（通用故障域见 [FAC-11](./11-physical-fault-domains.md)）；在电力连续性上，板级电压调节模块（VRM）、电源模块（PSU）与盲插水嘴成为批量掉卡诱因。单机内核 Xid 自愈见 [SYS-20](https://zyaochen.github.io/sre-system/20-gpu-cluster-sre/)，万卡光网络演进见 [NET-20](https://zyaochen.github.io/sre-network/20-gpu-fabric-sre/)，检查点间隔与重启预算见 [CTL-19](https://zyaochen.github.io/sre-control/19-training-job-control/)。

| 章节 | 回答的工程问题 | 核心机制与算术 | 现场核查数据源 |
| --- | --- | --- | --- |
| 第 1 章 | 公开万卡集群里什么硬件坏得最多，各家口径怎么换算？ | Llama 3 表 5 复算、RSC 千节点天故障率 $`r_f`$、作业数对卡时偏斜 | 调度器作业失败表、DCGM/BMC 日志 |
| 第 2 章 | GPU、HBM、NVLink、光模块与宿主机按什么物理机理失效？ | 单 Bank 8 行重映射上限、SRAM 无重映射、光模块脏污与热回流闪断 | `nvidia-smi -q` InfoROM、交换机 DOM |
| 第 3 章 | 单机故障率不高时，万卡 MTBF 为何掉到几小时且偏离指数分布？ | 串联反比定律、威布尔 $`\beta=0.55`$ 首日 14.22 倍风险、柠檬机混合分布 | 节点历史剔除计数、工单复发率 |
| 第 4 章 | 轨优化网络与 GB200 铜背板下，备机池配多少才不会搁浅断粮？ | 联合满足率 $`[P(D\le s)]^K`$、搁浅备机期望值、整柜与托盘双层泊松池 | UFM/BGP 端口拓扑表、备件周转记录表 |
| 第 5 章 | 真实超算与万卡集群踩过哪些批次腐蚀与热回流事故？ | Titan 硫化银腐蚀换卡 58.9%、Imbue 4,088 卡交付排障与两个分域算例 | RMA 失效分析报告、盲板与误码巡检 |
| 第 6 章 | 新集群验收、日常值班与备件复盘按什么量化阈值动作？ | 12 条可核验检查项（口径分离、柠檬机摘除、DOM 裕度、双层备件水位） | DCGM、UFM、Redfish 与容量看板 |

---

## 第 1 章 · 公开大规模训练与超算机群的硬件中断对账

讨论 GPU 机群故障率之前，先要把统计口径的分子和分母拆开。同样一批硬件异常，站在单场万卡预训练视角看是每隔几小时断一次的意外中断数，站在多租户调度平台视角看是每千节点天的节点故障率 $`r_f`$，站在网络与硬件团队视角看又是每年触发多少次 Xid 或每月坏千分之几的光链路。不同分母直接横向拼表，容易把高频无害的用户态越界误判成硬件危机，或因基础设施故障占总提交作业不到 1% 而低估其算力损耗。

### 1.1 口径分母：单作业中断、千节点天故障率与损失卡时

在 [FAC-13](./13-hardware-failure-rates.md) 的通用 AFR 与 FIT 之外，公开大模型与超算文献主要采用四种口径：

1. **单场长周期大作业意外中断数（Interruptions per Run）**：固定观察一场横跨数千至上万张卡的同步训练（如 Llama 3 405B 的 54 天窗口），把每次迫使作业回滚检查点的事件记入分子。它直接决定有效训练时间占比，但混入了软件缺陷与看门狗超时。
2. **千节点天硬件故障率（$`r_f`$，Failures per 1,000 Node-Days）**：Meta 分析 RSC-1（2,000 台 8 卡 A100，16,000 张卡）与 RSC-2（1,000 台 8 卡 A100，8,000 张卡）跨 11 个月、400 万个作业、逾 1.5 亿 GPU 小时的轨迹时，将分子定义为大于 128 卡的 `NODE_FAIL` 作业及结束前 10 分钟至后 5 分钟内触发关键健康检查告警的 `FAILED` 作业，分母为分配节点运行天数总和 [[2]](https://arxiv.org/abs/2410.21680)。将 $`r_f \times 365 / 1000`$ 即可换算为单节点年均致败硬件事件数。
3. **失败作业占比对损失 GPU 卡时占比**：多租户研发集群充斥短小调试任务。上海人工智能实验室对 Acme 两套 A100 集群（Seren 2,288 卡、Kalos 2,416 卡，共 4,704 张 A100）6 个月轨迹的对账显示：底层基础设施故障虽仅占失败任务数的 11%（281 次），却因集中击中百卡至千卡预训练作业，吞噬了失败任务总卡时的 82.06% [[3]](https://www.usenix.org/conference/nsdi24/presentation/hu)。Meta RSC 中硬件故障同样仅命中 0.2% 的作业，却吃掉全集群 18.7% 的 GPU 运行时长 [[2]](https://arxiv.org/abs/2410.21680)。
4. **全机平均中断间隔（MTTI）与非计划宕机间隔（MTTF）**：OLCF 在年报中用 MTTI 含计划维护、MTTF 仅计全机非计划停服 [[11]](https://www.osti.gov/biblio/2575298)。在 9,408 节点、37,632 张 AMD MI250X 组成的 Frontier 超算上 [[10]](https://www.osti.gov/biblio/2429796)，全机 MTTI 从 2023 年 397 h 升至 2024 年 665 h，全机非计划 MTTF 从 1,621 h 升至 2,192 h [[11]](https://www.osti.gov/biblio/2575298)。注意超算全机 MTTF 统计的是整机全局停服，单节点坏掉被 Slurm 摘除不计入全机宕机，与单场同步训练「坏单卡即停整场作业」的作业级 MTTF 分母完全不同。

### 1.2 Llama 3 405B 预训练 54 天 419 次意外中断逐项核对

公开工业界报告中颗粒度最细的现场账单来自 Meta Llama 3 405B（`arXiv:2407.21783` 第 3.3.4 节表 5）[[1]](https://arxiv.org/abs/2407.21783)。作业跑在 16,384 张 700 W H100（2,048 台 8 卡 Grand Teton 服务器）上，机间采用三层 400 Gbps RoCE 织网（单柜 2 台主机 16 卡入架顶 Minipack2，3,072 卡组成无阻塞 Pod，跨 Pod 汇聚层 1:7 超额订阅）。连续 54 天内共发生 466 次中断：47 次为自动化固件升级等计划维护，419 次为意外中断，对应总 MTTI 为 2.78 h、意外中断作业级 MTTF 为 3.09 h（日均 7.76 次意外中断，仅 3 次需大量人工干预，有效训练时间占比仍超 90%）[[1]](https://arxiv.org/abs/2407.21783)。

![Llama 3 意外中断近八成源于硬件与基础设施](assets/18-gpu-fleet-hardware-failures/fig-01.svg)

逐行核查原表全部 18 项分类，可发现一处常被转引忽略的分母细节（复算见 `calc/18.py` 第 1 节）：

| 原始组件名称（Component） | 原始归类 | 次数 | 原表印刷占比 | 按 419 次精确占比 |
| --- | --- | --- | --- | --- |
| `Faulty GPU`（坏卡/掉总线） | `GPU` | 148 | 30.1% | 35.3% |
| `GPU HBM3 Memory`（HBM3 显存） | `GPU` | 72 | 17.2% | 17.2% |
| `Software Bug`（软件缺陷） | `Dependency` | 54 | 12.9% | 12.9% |
| `Network Switch/Cable`（交换机与线缆） | `Network` | 35 | 8.4% | 8.4% |
| `Host Maintenance`（计划外宿主机维护） | `Unplanned Maintenance` | 32 | 7.6% | 7.6% |
| `GPU SRAM Memory`（GPU 片上 SRAM） | `GPU` | 19 | 4.5% | 4.5% |
| `GPU System Processor`（GSP 协处理器） | `GPU` | 17 | 4.1% | 4.1% |
| `NIC`（宿主机网卡） | `Host` | 7 | 1.7% | 1.7% |
| `NCCL Watchdog Timeouts`（通信超时） | `Unknown` | 7 | 1.7% | 1.7% |
| `Silent Data Corruption`（静默数据损坏） | `GPU` | 6 | 1.4% | 1.4% |
| `GPU Thermal Interface + Sensor`（导热界面与传感器） | `GPU` | 6 | 1.4% | 1.4% |
| `SSD` / `Power Supply`（各 3 次） | `Host` | 3 + 3 | 0.7% × 2 | 0.7% × 2 |
| `Chassis` / `IO Board` / `CPU` / `System Memory`（各 2 次） | `Host` | 2 × 4 | 0.5% × 4 | 0.5% × 4 |
| `Dependency`（外部服务依赖） | `Dependency` | 2 | 0.5% | 0.5% |
| 合计（18 项相加） | — | 419 | 94.9% | 100.0% |

从表中可读出四条定量事实：
- **首行印刷百分比差了 5.2 个百分点**：18 行次数之和精确为 419 次，第 2 至 18 行印刷占比均等于「次数 $`\div 419`$」，唯独首行 `Faulty GPU` 的 $`148 / 419 = 35.3\%`$ 在原表中印成 30.1%，致使整列印刷和停在 94.9%，原正文汇总的 GPU 占比 58.7% 也是把 6 行印刷值相加所得；按真实次数 $`268 / 419`$ 计，GPU 子类精确占比为 64.0%。
- **确认与疑似硬件基础设施故障占 77.3%–85.0%**：扣除软件与外部依赖（`54 + 2 = 56` 次，13.4%）及未知通信超时（7 次，1.7%），确认归属 GPU（268 次）、交换机线缆（35 次）与宿主机其他硬件（7 项合计 21 次，5.0%，含 7 次 NIC）的硬中断共 324 次（77.3%，硬件口径作业 MTTF 为 4.00 h）；加上 32 次计划外宿主机维护（7.6%）则达 356 次（85.0%），对应原报告概括的约 78% 硬件相关中断 [[1]](https://arxiv.org/abs/2407.21783)。
- **折算回单节点与单卡口径并不高**：2,048 台节点跑 54 天共 110,592 节点天。419 次意外中断折合 $`r_f = 3.79`$ 次/千节点天，324 次确认硬件中断折合 $`r_f = 2.93`$ 次/千节点天（含维护为 3.22）。268 次 GPU 中断分摊到 16,384 张卡上，年化中断触发率为 11.06%/卡年（含瞬态重置与行重映射），但在万卡串联下每 4.84 h（日均 4.96 次）就会断一次。
- **跨机网络与网卡占满一成**：交换机线缆（35 次）加 NIC（7 次）共 42 次（10.0%），是仅次于 GPU 封装与 HBM3 的第三大中断源。

### 1.3 横向对账：Meta RSC、Acme、Fire-Flyer 2、Alibaba HPN 与超算现场

将六组披露内部故障统计的大型 GPU 集群拉齐对比，可以分离架构共性与运维代际差异：

![六组公开 GPU 机群的统计分母与主故障源迥异](assets/18-gpu-fleet-hardware-failures/fig-02.svg)

第一，同代硬件在不同负载强度与磨合阶段下，节点故障率可相差近 3 倍至 7 倍。Meta RSC-1 与 RSC-2 同为 DGX A100 节点，RSC-1 均值为 $`r_f = 6.50`$ 次/千节点天，是 RSC-2（$`2.34`$）的 2.78 倍，物理换卡率也约为 3 倍；单集群月度滚动 $`r_f`$ 更在 2.5 至 17.5 次/千节点天之间宽幅波动 [[2]](https://arxiv.org/abs/2410.21680)。万卡生产预训练系统 MegaScale 同样记录到长达数周的百亿至千亿参数训练需从检查点自动恢复逾 100 次，依赖 10 分钟内自检摘除坏机与 15 分钟内追赶维持高于 90% 的有效训练时间 [[4]](https://www.usenix.org/conference/nsdi24/presentation/jiang-ziheng)。

第二，去噪前后的首要故障源截然不同。High-Flyer 的 Fire-Flyer 2（10,000 张 PCIe A100，靠机械压接式 NVLink Bridge 互联）一年录得 12,970 次 Xid：表层计数里桥接器松动触发的 `xid_74` 占 42.57%（5,521 次），用户代码越界或杀任务引发的软件态 Xid（`xid_43/31/45/13` 共 7,114 次）占 54.85%；剔除这两类噪声后，其单独统计的半年 292 次硬件事件中，排前三的变成 `xid_63` 显存行重映射（120 次，41.1%）、IB 网络链路闪断（89 次，30.5%；全年统计单日最高 10 次）与宿主机主内存故障（54 次，18.5%），掉总线 `xid_79` 为 15 次（5.1%），`xid_94/95/64` 共 14 次（4.8%）[[5]](https://arxiv.org/abs/2408.14158)。

第三，网络与未明硬件故障的单次排障拖尾远超计算错误。Acme 统计中，54 次 `NVLink Error` 吃掉 30.25% 失败卡时（平均重启耗时 95.6 分钟），而 12 次底层 `Network Error` 虽只占 4.53% 失败卡时，平均重启等待耗时却达 592.1 分钟（9.87 h），超过了故障前平均运行时长（549.6 分钟）[[3]](https://www.usenix.org/conference/nsdi24/presentation/hu)。

---

## 第 2 章 · GPU 机群物理故障构成解剖：从硅片封装到跨机光链路

沿着机柜物理结构拆开，高密计算节点的故障源分布在四层：承受 700–1,400 W 热流与千安培级瞬态电流的 GPU 封装及宿主机底座、80–192 GB HBM 堆栈与片上 SRAM、板内或整柜 NVLink 铜互联，以及机柜外成千上万只 400G/800G 光模块与交换机。单机 Xid 状态机已在 [SYS-20](https://zyaochen.github.io/sre-system/20-gpu-cluster-sre/) 展开，本章聚焦器件物理退化机理、硬件自愈耗尽边界与 RMA 触发线。

![GPU 机群四层物理硬件的失效机理与波及半径](assets/18-gpu-fleet-hardware-failures/fig-03.svg)

### 2.1 GPU 核心封装、供电链路、导热界面与静默数据损坏

Llama 3 的 419 次意外中断中，`Faulty GPU` 独占 148 次居首（精确 35.3%），另有 17 次 GSP 协处理器异常（`Xid 119/120`）、6 次导热界面与传感器异常及 6 次静默数据损坏（SDC）[[1]](https://arxiv.org/abs/2407.21783)。固态裸片成为头号故障源，根源在力、热、电三重应力：

- **瞬态电流阶跃与掉出总线（`Xid 79`）**：700 W H100 在不足 1 V 核心电压下需数百安培电流，且随集合通信屏障以毫秒级跳变（见 [FAC-17](./17-gpu-rack-power-density.md)）。当板载 VRM、去耦电容或 SXM 连接器触点存在微虚焊或阻抗漂移时，欠压或锁相环失锁使 GPU 从 PCIe 根复合体消失并抛出 `Xid 79`。Meta RSC 共现统计显示，RSC-1 与 RSC-2 发生宿主机 PCI 错误时分别有 43% 与 63% 伴随 `Xid 79`，21% 与 49% 同时出现 PCI 错误、`Xid 79` 与主板 IPMI 硬件严重中断三类事件 [[2]](https://arxiv.org/abs/2410.21680)，通常需断电冷启（AC Cycle）或换卡。
- **热循环泵出效应（Pump-out）与导热界面退化**：频繁功率摆动在大尺寸硅中介层与冷板间产生热膨胀剪切，使导热膏被挤出热点或干涸，引发单卡过温锁频（慢节点机制见 [CTL-18](https://zyaochen.github.io/sre-control/18-gpu-power-thermal-throttling/)）乃至硬中断（Llama 3 中占 6 次）[[1]](https://arxiv.org/abs/2407.21783)。Acme Kalos 集群在夏季机房升温约 5 ℃ 时同样集中爆发 `NVLinkError` 与 `ECCError`，补强制冷后方才回落 [[3]](https://www.usenix.org/conference/nsdi24/presentation/hu)。
- **静默数据损坏（SDC）**：电压裕度收窄命中无 ECC 覆盖的计算通路时，张量核不报任何 Xid 却输出错误梯度或 `NaN`。Llama 3 捕获 6 次致断 SDC（1.4%）[[1]](https://arxiv.org/abs/2407.21783)；OLCF Frontier 在 190 万次周期性回填节点筛查中也检出 11 起数值不稳定案例并下线复检维修 [[10]](https://www.osti.gov/biblio/2429796)。

### 2.2 HBM 显存与片上 SRAM：行重映射 99.19% 拦截率背后的 RMA 边界

Llama 3 意外中断第二位是 `GPU HBM3 Memory`（72 次，17.2%），第六位是 `GPU SRAM Memory`（19 次，4.5%）[[1]](https://arxiv.org/abs/2407.21783)。从备件消耗视角需区分三条硬件防线：

1. **从 64 页退役到 512 行硬件重映射**：V100 动态页面退役全卡上限仅 64 页，Summit（27,756 张 V100）一年即出现 851 次退役与 210 次退役失败（单缺陷节点占 89 次即 42.4%）[[8]](https://www.osti.gov/biblio/1833956)。A100/H100 改为在每个 HBM Bank 预留物理备用行，故障行写入 InfoROM（报 `Xid 63`）并在下次 GPU 复位时物理切行，全卡上限提至 512 次 [[13]](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/latest/row-remapping.html)。
2. **现场拦截 99.19% 换卡，但拦不住当次作业重启**：Fire-Flyer 2 全年录得 `xid_63` 成功重映射 245 次，对 `xid_64` 重映射失败仅 2 次，自愈成功率达 $`245 / 247 = 99.19\%`$ [[5]](https://arxiv.org/abs/2408.14158)。但未屏蔽显存错发生时仍会抛 `Xid 94`（遏制错误，终止当前进程）或 `Xid 95`（非遏制错误，排空重置 GPU），且物理切行需复位 GPU 才能生效 [[12]](https://docs.nvidia.com/deploy/xid-errors/latest/analyzing-xid-catalog.html) [[13]](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/latest/row-remapping.html)，所以 HBM3 仍在 Llama 3 中造成 72 次训练中断。
3. **触发 RMA 的真正瓶颈是单 Bank 满 8 行**：按 NVIDIA RMA 阈值手册，同一 HBM Bank 累计重映射满 8 行不可纠正错误后再遇新错、或已重映射行再次出错，即便远未到全卡 512 次上限，也会立即置位 `Row-Remapping Failure` 触发 RMA（Blackwell 新增同 Bank 第 3 次 UCE 时优先启用备用通道修复）[[14]](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/rma-policy-thresholds-for-row-remapping.html)。Summit 2.5 年数据证实显存错高度聚集：295 次双比特错误集中在 112 张卡上，33 张复发卡两次报错的中位间隔仅 20 h [[9]](https://www.osti.gov/biblio/2378092)。
4. **片上 SRAM 无行重映射冗余**：L2 缓存与寄存器 SRAM 没有备用行，奇偶校验 SRAM 同 Bank 超 4 次唯一 UCE 或 SECDED SRAM 同 Bank 超 2 次唯一 UCE 即达 RMA 阈值 [[14]](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/rma-policy-thresholds-for-row-remapping.html)，因此占去 Llama 3 中断的 4.5%。

### 2.3 板内与柜内高速互联：PCIe 线缆、NVLink 与逾 5,000 根铜背板

柜内与板内互联运行在 900–1,800 GB/s 带宽与严苛插损预算下，呈现三类现场形态：
- **PCIe 线缆松动降宽至 x4**：8 卡机箱维护拉拽极易碰松内部高速线束。Imbue 点亮 511 台 H100 主机时发现部分内部高速线缆报 `limited width: x4 < x16`，更新 PCIe 交换总线固件后全集群仍有约 1/4（约 128 台）主机需重插内部 PCIe 线缆 [[18]](https://imbue.com/research/70b-infrastructure/)；Meta RSC 柠檬节点中 `PCIE` 亦占 15.4% 居第三位 [[2]](https://arxiv.org/abs/2410.21680)。
- **HGX 板载 NVLink / NVSwitch 卡死与长尾集中**：CUDA 核函数直接对 NVLink 发 Load/Store 时，远端链路异常常令读写指令静默挂起直至看门狗超时 [[1]](https://arxiv.org/abs/2407.21783)；而在 Summit 全年 8,736 次 NVLink 错误中，单超犯节点一台机器就占了 96.9%（8,462 次）[[8]](https://www.osti.gov/biblio/1833956)。
- **GB200 NVL72 逾 5,000 根铜缆锁死单柜 72 卡域**：GB200 NVL72 将 18 个 1U 4 卡液冷计算托盘与 9 个 NVSwitch 交换托盘装入同柜，背部 4 个线缆盒用逾 5,000 根同轴铜缆实现单卡 1.8 TB/s 全互连，盲插啮合力达 6,000 磅、母排电流 1,400 A [[17]](https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project/)。省掉数百只光模块的同时，铜背板把不可拆分的最小 Scale-Up 物理故障域从 8 卡放大了 9 倍至单柜 72 卡。

### 2.4 跨机光模块、尾纤污染与架顶交换机：单次抢修仅约 50% 一次修好

跨机柜 400G/800G 织网的现场数据揭示了光互连的高失效率与高返工率：
- **NIC-ToR 月失效 0.057% 与 ToR 交换机月崩溃 0.051%**：Alibaba HPN 生产网统计显示，每月 0.057% 的接入链路硬失效（16,384 条单上联链路月均断 9.34 根），每月 0.051% 的 ToR 交换机严重崩溃，全网日均发生 5,000–60,000 次链路闪断；且多芯片框式交换机的严重故障总数是在网数量多 32.6 倍的单芯片交换机的 3.77 倍，推动训练网转向单芯片双平面双上联架构 [[6]](https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf)。
- **脏污占 17%–57%，单次抢修仅约 50% 一次修好**：Microsoft CorrOpt 监控 15 座数据中心 350,000 条交换机间光链路，对逾 300 张排障工单的根因拆解指出，端面污染占 17%–57%、光纤弯折损伤占 14%–48%、坏光模块或松动占 6%–45%、分支线缆或背板共享件占 10%–26%，激光器老化不足 1%（另据 3,400 张工单统计平均每单耗时 2 天）；技术员盲目插拔擦纤时单次抢修仅约 50% 一次修好，上线基于 DOM 光功率阈值的定位建议后升至 80%（完整算法还包含邻口相关性）[[15]](https://people.csail.mit.edu/ghobadi/papers/corropt_sigcomm_2017.pdf)。
- **热回流超 70 ℃ 闪断与非对称丢包**：高速光模块与交换机端口极怕热风回流，Imbue 就因机柜内交换机间留有空隙，尚未跑流量便出现端口温度超 70 ℃ 的大批高温告警 [[18]](https://imbue.com/research/70b-infrastructure/)；MegaScale 亦指出 AOC 信号裕度劣化会引发频繁秒级闪断打崩默认超时的集合通信 [[4]](https://www.usenix.org/conference/nsdi24/presentation/jiang-ziheng)；HPN 还记录到单向光衰时网卡因固件缺陷忽略链路故障信令（LFS）而持续向坏口黑洞灌包 [[6]](https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf)（网络侧自愈详见 [NET-20](https://zyaochen.github.io/sre-network/20-gpu-fabric-sre/)）。

### 2.5 宿主机底座：DIMM、PSU、NVMe 锁死与盲插水嘴

在 120 kW 机柜与 8 卡主机中，廉价宿主机件握有一票否决权：Meta RSC 的 40 台柠檬节点根因中，宿主机 `DIMM` 占 20.5% 仅次于 GPU（28.2%），`PSU` 占 5.1% [[2]](https://arxiv.org/abs/2410.21680)；Fire-Flyer 2 半年硬件事件中主内存同样占 18.5% [[5]](https://arxiv.org/abs/2408.14158)。Imbue 遇到过未报故障但一访问就锁死整机 CPU 的 NVMe 盘（后由 Dell 通过固件升级修复）[[18]](https://imbue.com/research/70b-infrastructure/)；OLCF Frontier 针对引发供电故障的特定部件开展靶向更换后，HACC 研究阶段供电故障下降了 75% [[10]](https://www.osti.gov/biblio/2429796)；液冷托盘尾部的盲插水嘴若未推到位半开或密封微渗，也会在数秒内诱发托盘热节流或母排短路（见 [FAC-07](./07-liquid-cooling.md)）。

---

## 第 3 章 · 串联规模定律与非均匀失效率算术：为什么大作业偏离指数假设

拿到节点故障率 $`r_f`$ 后，容量工程需要定量回答：动用 $`N`$ 张卡的同步训练平均能连续跑几小时？未烤透的返修件与 1.5% 的柠檬节点会把真实中断率放大多少？检查点最优间隔已在 [CTL-19](https://zyaochen.github.io/sre-control/19-training-job-control/) 推导，本章专门算清硬件底座向作业层传递失效率的三条放大链。

### 3.1 串联系统作业级 MTBF 的反比坍缩与 24 小时存活率

批量同步并行（BSP）训练把 $`N`$ 张 GPU（$`N_{\text{node}} = N / g`$ 台 $`g`$ 卡主机，主流 $`g = 8`$）绑成逻辑串联系统：任意 1 台节点发生未屏蔽硬故障，整场作业即停步回滚。设单节点恒定故障率为 $`r_f`$ 次/千节点天（每小时 $`r_f / 24{,}000`$），则 $`N_{\text{node}}`$ 台独立节点串联的作业级平均无故障时间（MTBF，单次运行视角等同于作业级 MTTF）与连续 $`t`$ 小时零故障存活率分别为：

$$M(N) = \frac{24{,}000}{N_{\text{node}} \cdot r_f} = \frac{24{,}000 \cdot g}{N \cdot r_f} \quad (\text{小时}), \qquad R(t; N) = \exp\left(-\frac{t}{M(N)}\right)$$

这正是 Meta RSC 论文（`arXiv:2410.21680` 第 III-B 节）外推万卡与十万卡 MTTF 的公式 [[2]](https://arxiv.org/abs/2410.21680)。将 RSC-2 轻载集群（$`r_f = 2.34`$）、Llama 3 意外中断折算口径（$`r_f = 3.79`$）、RSC-1 重载集群（$`r_f = 6.50`$）与 RSC-1 月度波峰（$`r_f = 17.50`$）代入不同规模，复算结果如下（见 `calc/18.py` 第 3A 节）：

![串联规模越过万卡后作业级 MTBF 压入小时级](assets/18-gpu-fleet-hardware-failures/fig-04.svg)

| 同步规模 $`N`$ | 节点数 $`N_{\text{node}}`$ | RSC-2 轻载 MTBF / 24h 完跑率（$`r_f=2.34`$） | Llama 3 口径 MTBF / 24h 完跑率（$`r_f=3.79`$） | RSC-1 重载 MTBF / 24h 完跑率（$`r_f=6.50`$） | RSC-1 波峰 MTBF（$`r_f=17.50`$） |
| --- | --- | --- | --- | --- | --- |
| 64 卡 | 8 | 1,282.05 h（98.1%） | 791.83 h（97.0%） | 461.54 h（94.9%） | 171.43 h |
| 256 卡 | 32 | 320.51 h（92.8%） | 197.96 h（88.6%） | 115.38 h（81.2%） | 42.86 h |
| 1,024 卡 | 128 | 80.13 h（74.1%） | 49.49 h（61.6%） | 28.85 h（43.5%） | 10.71 h |
| 4,096 卡 | 512 | 20.03 h（30.2%） | 12.37 h（14.4%） | 7.21 h（3.6%） | 2.68 h |
| 16,384 卡 | 2,048 | 5.01 h（0.8%） | 3.09 h（0.0%） | 1.80 h（0.0%） | 0.67 h |
| 32,768 卡 | 4,096 | 2.50 h（0.0%） | 1.55 h（0.0%） | 0.90 h（0.0%） | 0.33 h |
| 65,536 卡 | 8,192 | 1.25 h（0.0%） | 0.77 h（0.0%） | 0.45 h（0.0%） | 0.17 h |
| 131,072 卡 | 16,384 | 0.63 h（0.0%） | 0.39 h（0.0%） | 0.23 h（0.0%） | 0.08 h |

规模分水岭一目了然（注：论文图 7 报告 1,024 卡作业的实测 MTTF 为 7.9 h，原文仅说明训练失败综合来自用户程序、系统软件与硬件故障，未单独剔除软硬件交叉因素 [[2]](https://arxiv.org/abs/2410.21680)）：256 卡及以下作业 MTBF 达 115.38–1,282.05 h，24 小时完跑率超八成；跨过 4,096 卡（512 节点）后跌破 24 小时红线（20.03 h 至 7.21 h）；到了 16,384 卡，RSC-2 轻载口径每 5.01 h 撞上一次硬件故障（24 小时完跑率仅 0.8%），RSC-1 重载口径仅 1.80 h；外推至 131,072 卡十万卡规模，作业 MTBF 压缩到 0.63 h、0.39 h 乃至 0.23 h（波峰期仅 0.08 h 即约 5.0 分钟），分钟级异步检查点与秒级热备切机成为刚需。

### 3.2 威布尔早期失效（$`\beta < 1`$）：未烤透的新卡与返修件如何放大首周风险

新交付或刚走完 RMA 换件的板卡普遍服从威布尔（Weibull）早期失效分布（见 [FAC-13](./13-hardware-failure-rates.md)），累积失效概率 $`F(t) = 1 - \exp[-(t/\eta)^\beta]`$，瞬时风险率为 [[19]](https://www.itl.nist.gov/div898/handbook/apr/section1/apr162.htm)：

$$h(t) = \frac{\beta}{\eta}\left(\frac{t}{\eta}\right)^{\beta - 1}$$

当存在微裂纹、冷焊或装配应力时形状参数 $`\beta < 1`$，刚上电头几天的风险率远高于全年均值。取示意算例（复算见 `calc/18.py` 第 3C 节）：设某批返修节点 1 年累积失效概率 $`F(365\ \text{d}) = 8.00\%`$。若按指数分布（$`\beta = 1`$）平摊，日均故障率为 0.228 次/千节点天，首日失效仅 0.02%、首周仅 0.16%。若真实服从早期失效参数 $`\beta = 0.55`$（对应 $`\eta = 33{,}418.2`$ 天），同样 8.00% 的年失效率下：
- **通电第 1 天**：累积失效 0.32%，首日窗口平均故障率为恒定基线的 14.22 倍（第 1 天末瞬时风险率 7.82 倍）；
- **通电前 3 天**：累积失效 0.59%，窗口平均故障率放大 8.68 倍；
- **通电首周（7 天）**：累积失效 0.94%，首周均率放大 5.93 倍（14 天与 30 天仍放大 4.34 倍与 3.08 倍）。

若把 4 台未经烤机的 RMA 备件直接切进万卡训练，它们在首日的故障风险抵得上 57 台成熟节点（分级烤机时长见 [FAC-14](./14-burn-in-acceptance.md)）。

### 3.3 柠檬节点（Lemon Nodes）两总体混合模型：1.5% 坏机吃掉四成预算

成熟集群偏离均匀泊松分布的另一根源是反复杀死多机作业却能混过常规短检的柠檬节点。Meta RSC-1 与 RSC-2 筛出的柠檬节点仅占 1.2%（24 台）与 1.7%（16 台），其中 RSC-1 的 24 台坏机每天波及 13% 的作业；上线主动摘除后，512 卡以上大作业失败率从 14% 降至 4%，完跑率提升超 30% [[2]](https://arxiv.org/abs/2410.21680)。OLCF Frontier 也曾通过与健康节点交叉对调硬件（A/B Shuffling）才抓出单机测试全过、跑 MPI 却有 10% 概率崩溃的顽固节点 [[10]](https://www.osti.gov/biblio/2429796)；Imbue 同样指出每周约 3% 的待修率高度集中在少数反复报错的主机上 [[18]](https://imbue.com/research/70b-infrastructure/)。

用两总体混合模型定量刻画：设全群 $`N_{\text{node}}`$ 台节点中，占比 $`1 - p_{\text{lemon}}`$ 的健康主体故障率为 $`r_0`$，占比 $`p_{\text{lemon}}`$ 的柠檬亚群故障率为 $`\kappa r_0`$（$`\kappa \ge 1`$），则未隔离时的混合有效故障率 $`r_{\text{eff}}`$ 与柠檬节点占总中断的份额 $`S_{\text{lemon}}`$ 为：

$$r_{\text{eff}} = r_0 \bigl[1 + p_{\text{lemon}}(\kappa - 1)\bigr], \qquad S_{\text{lemon}} = \frac{p_{\text{lemon}} \kappa}{1 + p_{\text{lemon}}(\kappa - 1)}$$

取锚定 RSC 区间的示意参数（$`N_{\text{node}} = 2{,}048`$，健康主体 98.5% 故障率 $`r_0 = 2.00`$ 次/千节点天，柠檬节点 $`p_{\text{lemon}} = 1.5\%`$ 即 31 台，见 `calc/18.py` 第 3B 节）：

![仅占 1.5% 的柠檬节点可制造逾四成机群中断](assets/18-gpu-fleet-hardware-failures/fig-05.svg)

- $`\kappa = 1\times`$（均匀无分化）：$`r_{\text{eff}} = 2.00`$（增幅 0.0%），31 台占中断 1.5%，16,384 卡作业 MTBF 为 5.86 h；
- $`\kappa = 10\times`$：$`r_{\text{eff}} = 2.27`$（增幅 +13.5%），占中断 13.2%，作业 MTBF 降至 5.16 h；
- $`\kappa = 20\times`$：$`r_{\text{eff}} = 2.57`$（增幅 +28.5%），占中断 23.3%，作业 MTBF 降至 4.56 h；
- $`\kappa = 35\times`$：$`r_{\text{eff}} = 3.02`$（增幅 +51.0%），占中断 34.8%，作业 MTBF 降至 3.88 h；
- $`\kappa = 50\times`$（顽固未隔离坏机）：$`r_{\text{eff}} = 3.47`$（全群故障率增幅 +73.5%），仅 31 台机器包揽全群 43.2% 的中断，把作业 MTBF 从 5.86 h 压到 3.38 h。

牺牲 1.5% 容量把这 31 台柠檬机隔离进压测池，即可削掉两至四成线上硬中断（坏机未拉黑引发重抽连环崩的调度防线见 [CTL-19](https://zyaochen.github.io/sre-control/19-training-job-control/)）。

---

## 第 4 章 · GPU 备机池与拓扑约束容量算术：搁浅备机与超节点解耦

摘除坏机后，同步训练需要立即补入等量热备机以维持并行切分不变。[FAC-15](./15-repair-rma-spares.md) 已用帕尔姆定理（$`\mathrm{M/G/\infty}`$ 稳态分布）给出通用单池备件公式：故障独立以速率 $`\lambda`$ 到达、平均离池周转期为 $`T_{\text{repair}}`$ 时，在修机器数严格服从均值 $`\lambda T_{\text{repair}}`$ 的泊松分布，与维修时间分布形状无关 [[20]](https://www.columbia.edu/~ww2040/physics.pdf)。但把单池公式搬进万卡 GPU 机房会撞上物理拓扑硬墙——光纤轨段与铜背板不允许跨域借机。

### 4.1 基准线：无拓扑约束全局热备池与维修周转期 $`T_{\text{repair}}`$

先算理想大扁平网下的全局共享池基准：对 $`N_{\text{active}} = 2{,}048`$ 台 8 卡节点（16,384 张 GPU），在修均值为 $`\lambda_{\text{global}} = N_{\text{active}} (r_f / 1000) T_{\text{repair}}`$，取泊松累积概率 $`\ge 99\%`$ 的最小整数 $`S_{\text{global}}`$（复算见 `calc/18.py` 第 4A 节）：
- **轻载基准（RSC-2，$`r_f = 2.34`$）**：周转 2 天（均值 9.58 台）需 17 台备机（0.83%）；周转 7 天（均值 33.55 台）需 48 台（2.34%）；周转 14 天（均值 67.09 台）需 87 台（4.25%）；周转 30 天（均值 143.77 台）需 172 台（8.40%）。
- **重载基准（RSC-1，$`r_f = 6.50`$）**：周转 2、7、14、30 天分别需 39 台（1.90%）、116 台（5.66%）、219 台（10.69%）与 447 台（21.83%）。

### 4.2 轨优化叶脊段与 SuperPOD 单元：分域搁浅备机算术

主流万卡训练网普遍采用分域轨优化物理连线：Alibaba HPN 每个 Tier-1 段含 128 台活跃 8 卡主机（1,024 卡），并在同段接入交换机预留 8 台备份主机端口（`8/128 = 6.25%`）[[6]](https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf)；NVIDIA DGX H100 SuperPOD 以 32 台节点（256 卡）组成 1 个轨对齐可扩展单元（SU），16,384 卡对应 64 个 SU [[16]](https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/planning.html)；Llama 3 则以 3,072 卡无阻塞 Pod 拼装，跨 Pod 为 1:7 超额订阅 [[1]](https://arxiv.org/abs/2407.21783)。

当满配大作业要求全部 $`K`$ 个拓扑域同时凑齐额定活跃节点以避免跨段阻塞时，第 3 号段里的空闲备机无法在物理端口上替代第 11 号段坏掉的第 4 台机器，沦为搁浅备机（Stranded Spares）。设每域预置 $`s`$ 台本地备机（总备机 $`S_{\text{topo}} = K \cdot s`$，单域在修均值 $`\lambda_{\text{dom}} = \lambda_{\text{global}} / K`$），全集群 $`K`$ 个域联合满配概率与期望闲置搁浅备机数分别为：

$$P_{\text{joint}}(s; K) = \left[\sum_{i=0}^{s} \frac{e^{-\lambda_{\text{dom}}} \lambda_{\text{dom}}^i}{i!}\right]^K \ge 0.99, \qquad \mathbb{E}[\text{Unused}] = K \sum_{i=0}^{s} (s - i) \frac{e^{-\lambda_{\text{dom}}} \lambda_{\text{dom}}^i}{i!}$$

要令 $`P_{\text{joint}} \ge 99\%`$，单域自身满足率需抬高到 $`0.99^{1/K}`$（$`K = 16`$ 时为 99.937%，$`K = 64`$ 时为 99.984%）。将 2,048 台节点、$`r_f = 2.34`$ 代入三种池化粒度对比如下（见 `calc/18.py` 第 4A 节）：

![拓扑分域越细，99% 满配所需备机比例成倍放大](assets/18-gpu-fleet-hardware-failures/fig-06.svg)

| 维修周转期 $`T_{\text{repair}}`$ | 全局均值 | 全局共享池（$`K=1`$） | 16 段轨优化池（128 台/段） | 64 单元隔离池（32 台/SU） |
| --- | --- | --- | --- | --- |
| 2 天 | 9.58 台 | 17 台（0.83%） | 4 台/段 = 64 台（3.12%，3.76×） | 3 台/SU = 192 台（9.38%，11.29×） |
| 7 天 | 33.55 台 | 48 台（2.34%） | 8 台/段 = 128 台（6.25%，2.67×） | 5 台/SU = 320 台（15.62%，6.67×） |
| 14 天 | 67.09 台 | 87 台（4.25%） | 12 台/段 = 192 台（9.38%，2.21×） | 6 台/SU = 384 台（18.75%，4.41×） |
| 30 天 | 143.77 台 | 172 台（8.40%） | 20 台/段 = 320 台（15.62%，1.86×） | 9 台/SU = 576 台（28.12%，3.35×） |

核对周转 7 天那一行：纯由 16 段联合泊松公式算出的备机恰好为每段 8 台（`8/128 = 6.25%`，共 128 台，全局池的 2.67 倍），与 Alibaba HPN 硬件实配的 `128 活跃 + 8 备份` 分毫不差 [[6]](https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf)；若切成 64 个严格隔离 SU 则涨至 15.62%（RSC-1 高压故障率下更达 21.88%，印证了 Imbue 预留 10%–20% 热备机的实战比例 [[18]](https://imbue.com/research/70b-infrastructure/)）。

若规划时误把全局池算出的 48 台备机平分进 16 个段（每段 $`s = 3`$ 台，单段均值 $`\lambda_{\text{seg}} = 2.10`$ 台），扫描 $`s = 1 \dots 8`$ 台/段可见严重的搁浅效应（见 `calc/18.py` 第 4B 节）：

![按全局池配 48 台分域备机时联合满配率仅 6.1%](assets/18-gpu-fleet-hardware-failures/fig-07.svg)

每段配 1 至 8 台备机（总备机 16、32、48、64、80、96、112、128 台）时，单段不缺机率为 38.0%、65.1%、83.9%、93.8%、98.0%、99.4%、99.9%、100.0%，而 16 段联合满配率却依次只有 0.0%、0.1%、6.1%、36.0%、72.0%、91.1%、97.7%、99.5%。在每段 3 台（共 48 台）点位上，93.9% 的时间里满配作业因某个段坏超 3 台而卡死，全群其余段里却平均闲置搁浅着 18.5 台完好热备机。常见工程化解途径主要有三条：按段粒度配足 6.25%（8 台/段）备份端口、把现场换件与烤机周转期压进 2 天以内（见上表，16 段仅需 4 台/段即 3.12%），或在并行编排器实现跨段借调与弹性缩容（如将低带宽流水线并行 PP 切分点对齐在跨段借用节点上）。

### 4.3 GB200 NVL72 铜背板超节点：整柜故障域与双层备件解耦

以 228 台活跃 GB200 NVL72 机柜（共 16,416 张卡、4,104 个 4 卡计算托盘，每柜 18 托盘与逾 5,000 根背板铜缆）为例：保持与 RSC-2 相同的单卡可靠度不变，仅因不可拆分的铜背板域从 8 卡扩大 9 倍至 72 卡，整柜故障率即放大至 $`r_{\text{rack}} = 9 \times 2.34 = 21.06`$ 次/千柜天（单柜 1 张卡坏即搁浅柜内其余 71 张好卡，见 `calc/18.py` 第 4C 节）：

![GB200 铜背板超节点靠双层换件把备机压回 3.44%](assets/18-gpu-fleet-hardware-failures/fig-08.svg)

1. **反面模式（整柜直接等 14 天或 7 天周转）**：若无现场备用托盘，坏单盘迫使 72 卡整柜下线等 14 天板卡 RMA，平均在修高达 67.22 柜（4,840 张卡），99% 不缺柜需额外配 87 台整柜热备（6,264 张卡，占 38.16%）；即便缩至 7 天周转，平均在修仍达 33.61 柜（2,420 张卡），需 48 台整柜热备（3,456 张卡，占 21.05%）。
2. **推荐架构（盲插滑轨 4 小时快换托盘 + 托盘级 14 天 RMA 双层解耦）**：利用 OCP 贡献版盲插滑轨与浮动液冷快插接头 [[17]](https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project/)，将恢复拆成两级独立泊松池：
   - **第一层（整柜热备池，承接 4 小时换盘窗口）**：驻场工程师用预烤合格的 4 卡备用托盘在 4 h 内完成盲插更换与单柜自检，228 柜同时在修均值压低至 0.80 柜，99% 不缺柜仅需 3 台整柜热备（216 张卡，1.32%）；
   - **第二层（现场散装托盘池，承接 14 天返厂 RMA）**：拔下的坏托盘单独发厂走 14 天 RMA，全群 4,104 个托盘在途均值 67.22 盘（每盘仅占 4 卡），99% 不断粮仅需备 87 个 4 卡计算托盘（348 张卡，2.12%）。

两层各自按 99% 分位数独立定容时合计需 `216 + 348 = 564` 张备用卡（占总卡数 3.44%，两池欠货卷积后的整柜联合满足率为 98.7%；若要求严格联合满足率 ≥ 99% 需增至 4 整柜加 87 托盘共 636 张卡即 3.87%），相对整柜直接走 RMA（6,264 张卡）缩减至 1/11.1（节省 91.0%）。

---

## 第 5 章 · 典型故障与公开案例复盘

### 5.1 【公开事故】橡树岭 Titan 超算 18,688 张 GPU 贴片电阻硫化银腐蚀与热梯度分化（2016–2018）

原始材料来自橡树岭国家实验室（OLCF）发表于 SC20 的 7 年生存分析报告 `OSTI 1771896`，具体单日排障时刻表与商务索赔细节未公开，本文不作推测 [[7]](https://www.osti.gov/biblio/1771896)。Titan 超算共部署 18,688 台单卡节点（18,688 张 K20X GPU），分装于 200 台机柜（每柜下中上 3 层 Cage），自 2013 年初服役至 2019 年退役跨度近 7 年。2014 年前完成两轮 GPU 子卡至主板 PCIe 连接器机械装配返工后，`2015-Q4` 之前全机系统级 GPU MTBF 总体稳定高于 33 h。然而自 `2015-Q2` 起全机 MTBF 持续下滑，`2015-Q4` 已跌至 7.7 h，2016 年下半年故障进一步激增——根因追溯到第二轮返工换入的该批次 GPU 电路板上一颗电阻发生硫化银（$`\mathrm{Ag_2S}`$）空气腐蚀，在累积至临界腐蚀量后集中引发双比特错误（DBE）与掉出总线（OTB）：`2016-Q4` 单季故障冲上 813 次峰值，全机 GPU MTBF 跌至 2.7 h，坏机摘除还在 3D Torus 环网里留下通信空洞。

![Titan 贴片电阻硫化银腐蚀迫使更换 58.9% GPU](assets/18-gpu-fleet-hardware-failures/fig-09.svg)

OLCF 展开逾一年的滚动换卡，累计更换约 11,000 张老批次 GPU（占总量 58.9%）。受控队列对照呈现两项关键结论：第一，老批次累计触发 5,320 次 DBE/OTB，新批次仅 127 次；至 `2018-Q4`，在场老批次群体 MTBF 为 7.9 h，新批次达 96 h，相差 12.2 倍。第二，Titan 机柜采用垂直下送风，每往上一层 Cage 进风升温约 4 ℃，顶层高温显著加速了老批次电阻的硫化腐蚀失效率，而更换后的新批次 GPU 对这 8 ℃ 温差不显著敏感 [[7]](https://www.osti.gov/biblio/1771896)。

### 5.2 【公开事故】Imbue 4,088 卡 H100 集群开荒期批量停机、PCIe 降宽与热回流闪断（2024 年披露）

原始材料来自 Imbue 公开披露的 70B 基础设施报告（合作与硬件供应方具名为 Voltage Park、Dell、H5 与 NVIDIA，具体交付月份未公开，本文不作推测）[[18]](https://imbue.com/research/70b-infrastructure/)。该集群含 4,088 张 H100（511 台 Dell 8 卡主机）、320 台 IB 交换机与 10,000 条链路，点亮交付期连遇三波冲击：首次裸机 PXE 加电约 10%（约 51 台）主机因物理硬件与接线问题（网线未接或接错、iDRAC 故障、坏 PSU、坏 NVMe 盘、内部缺线及网卡或 GPU 未识别）无法启动；部分内部线缆报 `limited width: x4 < x16`，更新 PCIe 交换总线固件后全集群约 1/4（约 128 台）主机仍需重插内部 PCIe 线缆；网络机柜内交换机之间留有空隙引发热风回流，未跑流量即几乎全部交换机端口报高温（部分超 70 ℃）、触发约 10,000 条高温告警；端口开始承载实际流量后又暴露出约 1,800 条高误码与闪断告警，当约 10% 织网出现异常时自适应路由难以稳定绕障。团队在数据中心合作方协助下处置回流热风、重插线束，并随后设计发起使大多数端口超理论容量 97% 的全网 IB 压测以筛除故障端口与线缆，并建立黄金节点池与 10%–20%（约 51–102 台）热备冗余后方才转入稳态训练 [[18]](https://imbue.com/research/70b-infrastructure/)。

### 5.3 【示意】按全局池配置 48 台分域备机导致的万卡作业搁浅断粮

以下为对齐 `calc/18.py` 第 4B 节的可复算示意算例。某 16,384 卡集群（2,048 台节点）切为 16 个 128 节点轨优化段，稳态 $`r_f = 2.34`$ 次/千节点天，维修周转 7 天。规划时误按全局泊松均值 33.55 台配了 48 台备机（每段 3 台）。第三周第 9 段发生第 4 台坏机（`Xid 74`）耗尽本段 3 台配额，导致 16,384 卡满配训练无法拉起；此时全群在修仅 34 台，其余 15 个段里躺着 15 台完好备机（各段均未超 3 台配额；该参数下全群理论期望闲置备机为 18.5 台，16 段联合满配率仅 6.1%）却因光纤焊死在其他段叶交换机上无法借用。短期靠编排器开放跨段 PP 边界借调解围，二期补足至每段 8 台备机（6.25%，共 128 台）后联合满配率恢复至 99.5%。

### 5.4 【示意】未烤机返修卡混入与单 Bank 8 行重映射耗尽引发的连环回滚

以下为对齐第 2.2 节与第 3.2 节的可复算示意算例。某 8,192 卡集群夜间抢修后，将 4 台刚换完 GPU 未跑 24 h 烤机的返修机直接并池，并把一台总重映射行数仅 `Uncorrectable = 8`（恰好集中于同一 HBM Bank）的 `Xid 63` 节点重启放回。大作业拉起后 2.5 h，未烤机节点因插座边缘虚接报 `Xid 79` 掉卡（$`\beta = 0.55`$ 首日风险放大 14.22 倍）；重拉后第 5.8 h，前述 `Xid 63` 节点在该 HBM Bank 撞上第 9 次不可纠正错，因单 Bank 8 条备用行早已耗尽而报 `Row Remapping Failure` 硬锁死 [[13]](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/latest/row-remapping.html) [[14]](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/rma-policy-thresholds-for-row-remapping.html)。此后团队在 Epilog 强拦 `DCGM_FI_DEV_ROW_REMAP_FAILURE == 1` 与单 Bank 低余量，并对所有换件节点执行 24 h 隔离烤机。

---

## 第 6 章 · Runbook：GPU 机群硬件验收、柠檬机隔离与备机池核查清单

- [ ] **中断记录双口径分离记表**：拆分计划内维护与意外中断，细分为确认硬件换件、硬件自愈重置、软件脚本异常与设施联动四类；每周核算千节点天故障率 $`r_f`$（成熟线 `≤ 2.5`，超 `5.0` 启动批次排查）。
- [ ] **Xid 软硬件分流拦截**：对 `Xid 13/31/43/45/68` 归入用户态异常免封机；对 `Xid 48/64/74/79/94/95` 及 GSP 异常 `Xid 119/120` 自动打污点（Cordon）摘除节点并转储日志。
- [ ] **HBM 行重映射与单 Bank 余量核查**：作业结束执行 `nvidia-smi -q -d ROW_REMAPPER` 或采集 `DCGM_FI_DEV_ROW_REMAP_PENDING` 与 `FAILURE`；`Pending == 1` 自动重置生效，`Failure == 1` 或单 Bank 8 行配额耗尽（`Availability = None`）立即下线走 RMA。
- [ ] **PCIe 链路宽度与速率强校验**：交付、挪柜与冷启后核验全部 GPU 与网卡 `LnkSta`（H100/B200 核对 `Gen5 x16`），出现 `x8/x4` 降宽一律拦在池外重查内部线束。
- [ ] **光模块壳温、盲板与 >97% 线速验收**：封堵全部空 U 盲板，确保光模块壳温 `< 60 °C`（清零 `≥ 70 °C` 告警）；上线前逐口跑满 `> 97%` 双向线速且闪断为零，线上 24 h 闪断 `≥ 2` 次结合双向 DOM 光功率定位端面脏污或弯折。
- [ ] **静默数据损坏（SDC）黄金负载巡检**：每日空闲窗口及返修回池前运行 5–10 分钟确定性张量核哈希与固定种子前反向对账，数值偏差非零立即拉黑复检。
- [ ] **返修件与新卡 24 小时隔离烤机**：拒绝将刚换完 GPU、主板、PSU 或光模块的节点直接并入活跃池；先在隔离池跑满 `≥ 24 h` 满载热循环与全轨通信，滤除首日 `14×` 早期失效（见 [FAC-14](./14-burn-in-acceptance.md)）。
- [ ] **柠檬节点滚动评分与 A/B 换件排查**：聚合 14 天关联多机崩溃次数、唯一 Xid 数与端口闪断斜率，将尾部 `1%–2%` 嫌疑节点移入压测池做交叉换件（A/B Shuffling）。
- [ ] **序列号批次与机柜三维热场关联建档**：打通 GPU/PSU/光模块生产批次号与机柜 U 位高度、进风进液温度，某批次月失效率超基线 `2×` 时排查高温层加速腐蚀。
- [ ] **按拓扑分域公式核算备机配额**：确认最小不可借用拓扑域数 $`K`$；128 节点轨优化段在 $`r_f \approx 2.34`$、7 天周转、99% 联合满配下配齐 8 台/段（6.25%），不误套全局池的 2.34%。
- [ ] **分域最低剩余备机水位告警**：看板同时监控全群总备机与单域最低剩余备机 $`\min_k(s - D_k)`$；任一段剩余 `≤ 1` 台立即升级驻场最高优抢修，防止搁浅断粮。
- [ ] **铜背板超节点落实双层换件解耦**：GB200 NVL72 等 72 卡机柜不在整柜层空等 14 天 RMA；现场储备约 `2.1%` 预烤合格的 4 卡计算托盘，演练盲插滑轨与快插水嘴 `≤ 4 h` 换盘闭环，把总备卡压在 `3.5%–4.5%` 内。

---

## 延伸阅读

- 📎 [FAC-13｜硬件机群｜硬件故障率：磁盘 AFR、DRAM 错误、浴缸曲线与故障率统计口径](./13-hardware-failure-rates.md)：第 1.1 节与第 3.2 节 FIT/AFR 换算及威布尔浴缸曲线的统计底座。
- 📎 [FAC-14｜硬件机群｜上线前老化与验收测试：早期失效、压力测试矩阵与批次问题拦截](./14-burn-in-acceptance.md)：承接第 3.2 节与第 5.2 节，给出拦截早期失效与装配松动的分级烤机矩阵。
- 📎 [FAC-15｜硬件机群｜维修闭环：故障判定、RMA、备件池容量与修复时间](./15-repair-rma-spares.md)：第 4 章帕尔姆定理单池备件模型的上游推导及 RMA 物流闭环。
- 📎 [FAC-17｜AI 设施｜GPU 机柜功率密度：从十几 kW 到 100 kW 以上的供配电与制冷改造](./17-gpu-rack-power-density.md)：承接第 2.3 节与第 4.3 节，拆解高密机柜母排、液冷歧管与盲插水嘴设计。
- 📎 [FAC-19｜AI 设施｜电力容量与供应链：电网接入、交付周期、选址约束与容量规划提前量](./19-power-capacity-supply-chain.md)：将万卡至十万卡的备机机柜进一步纳入兆瓦级电力与变压器提前量。
- 📎 [SYS-20｜AI 系统｜异构调度与万卡节点 SRE：DRA/MIG、DCGM 遥测、Xid/ECC 自愈、降频与静默损坏](https://zyaochen.github.io/sre-system/20-gpu-cluster-sre/)：单机驱动与内核层 Xid 分类分流、Row Remapper 重置与 SDC 巡检实现。
- 📎 [NET-20｜AI 基础设施｜万卡集群网络演进与运维：包喷洒、UEC、PD 分离 KV 网络、光模块闪断与慢节点定位](https://zyaochen.github.io/sre-network/20-gpu-fabric-sre/)：承接第 2.4 节，深入 400G/800G 光模块 FEC 悬崖、双平面切换与网络慢节点定位。
- 📎 [CTL-18｜算力与流量护栏｜GPU 功耗墙与热降频：功率上限、时钟调节与同步训练中的慢节点放大](https://zyaochen.github.io/sre-control/18-gpu-power-thermal-throttling/)：导热退化与局部热点触发单卡热节流后对同步屏障的慢节点放大。
- 📎 [CTL-19｜算力与流量护栏｜训练作业控制：慢节点检测、Checkpoint 间隔的 Young/Daly 公式与自动重启预算](https://zyaochen.github.io/sre-control/19-training-job-control/)：将本章输出的作业级 MTBF 与恢复耗时代入 Young/Daly 公式核算有效算力。

---

## 参考文献

[1] Aaron Grattafiori, Abhimanyu Dubey, Abhinav Jauhri et al. (Meta Llama Team). *The Llama 3 Herd of Models* (2024) [https://arxiv.org/abs/2407.21783](https://arxiv.org/abs/2407.21783)

[2] Apostolos Kokolis, Michael Kuchnik, John Hoffman et al. (Meta). *Revisiting Reliability in Large-Scale Machine Learning Research Clusters* (2024) [https://arxiv.org/abs/2410.21680](https://arxiv.org/abs/2410.21680)

[3] Qinghao Hu, Zhisheng Ye, Zerui Wang et al. *Characterization of Large Language Model Development in the Datacenter* (USENIX NSDI 2024) [https://www.usenix.org/conference/nsdi24/presentation/hu](https://www.usenix.org/conference/nsdi24/presentation/hu)

[4] Ziheng Jiang, Haibin Lin, Yinmin Zhong et al. *MegaScale: Scaling Large Language Model Training to More Than 10,000 GPUs* (USENIX NSDI 2024) [https://www.usenix.org/conference/nsdi24/presentation/jiang-ziheng](https://www.usenix.org/conference/nsdi24/presentation/jiang-ziheng)

[5] Wei An, Xiao Bi, Guanting Chen et al. (DeepSeek-AI). *Fire-Flyer AI-HPC: A Cost-Effective Software-Hardware Co-Design for Deep Learning* (SC24, 2024) [https://arxiv.org/abs/2408.14158](https://arxiv.org/abs/2408.14158)

[6] Kun Qian, Yongqing Xi, Jiamin Cao et al. (Alibaba Cloud). *Alibaba HPN: A Data Center Network for Large Language Model Training* (ACM SIGCOMM 2024) [https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf](https://www-cs.stanford.edu/~keithw/sigcomm2024/sigcomm24-final878-acmpaginated.pdf)

[7] George Ostrouchov, Don Maxwell, Rizwan A. Ashraf et al. (ORNL). *GPU Lifetimes on Titan Supercomputer: Survival Analysis and Reliability* (SC20, 2020) [https://www.osti.gov/biblio/1771896](https://www.osti.gov/biblio/1771896)

[8] Woong Shin, Vladyslav Oles, Ahmad Maroof Karimi et al. (ORNL). *Revealing Power, Energy and Thermal Dynamics of a 200PF Pre-Exascale Supercomputer* (SC21, 2021) [https://www.osti.gov/biblio/1833956](https://www.osti.gov/biblio/1833956)

[9] Vladyslav Oles, Anna Schmedding, George Ostrouchov et al. (ORNL & William and Mary). *Understanding GPU Memory Corruption at Extreme Scale: The Summit Case Study* (ACM ICS 2024) [https://www.osti.gov/biblio/2378092](https://www.osti.gov/biblio/2378092)

[10] Nick Hagerty, Andy Warner, and Jordan Webb (ORNL & HPE). *Multi-stage Approach for Identifying Defective Hardware in Frontier* (CUG 2024) [https://www.osti.gov/biblio/2429796](https://www.osti.gov/biblio/2429796)

[11] Oak Ridge Leadership Computing Facility. *High-Performance Computing Facility 2024 Operational Assessment* (ORNL/SPR-2025/3841, 2025) [https://www.osti.gov/biblio/2575298](https://www.osti.gov/biblio/2575298)

[12] NVIDIA Corporation. *XID Errors: Analyzing Xid Errors with the Xid Catalog* (2026) [https://docs.nvidia.com/deploy/xid-errors/latest/analyzing-xid-catalog.html](https://docs.nvidia.com/deploy/xid-errors/latest/analyzing-xid-catalog.html)

[13] NVIDIA Corporation. *NVIDIA GPU Memory Error Management: Row Remapping* (2026) [https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/latest/row-remapping.html](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/latest/row-remapping.html)

[14] NVIDIA Corporation. *NVIDIA GPU Memory Error Management: RMA Policy* (2026) [https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/rma-policy-thresholds-for-row-remapping.html](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/rma-policy-thresholds-for-row-remapping.html)

[15] Danyang Zhuo, Monia Ghobadi, Ratul Mahajan et al. (UW & Microsoft). *Understanding and Mitigating Packet Corruption in Data Center Networks* (ACM SIGCOMM 2017) [https://people.csail.mit.edu/ghobadi/papers/corropt_sigcomm_2017.pdf](https://people.csail.mit.edu/ghobadi/papers/corropt_sigcomm_2017.pdf)

[16] NVIDIA Corporation. *NVIDIA DGX SuperPOD: Data Center Design Featuring NVIDIA DGX H100 Systems — Planning a Data Center Deployment* (2025) [https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/planning.html](https://docs.nvidia.com/dgx-superpod/design-guides/dgx-superpod-data-center-design-h100/latest/planning.html)

[17] Amr Elmeleegy (NVIDIA). *NVIDIA Contributes NVIDIA GB200 NVL72 Designs to Open Compute Project* (2024) [https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project/](https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project/)

[18] Imbue Team. *From bare metal to a 70B model: infrastructure set-up and scripts* (2024) [https://imbue.com/research/70b-infrastructure/](https://imbue.com/research/70b-infrastructure/)

[19] NIST/SEMATECH. *e-Handbook of Statistical Methods, Section 8.1.6.2: Weibull* (2012) [https://www.itl.nist.gov/div898/handbook/apr/section1/apr162.htm](https://www.itl.nist.gov/div898/handbook/apr/section1/apr162.htm)

[20] Stephen G. Eick, William A. Massey, and Ward Whitt (AT&T Bell Laboratories). *The Physics of the M_t/G/∞ Queue* (Operations Research, 41(4):731–742, 1993) [https://www.columbia.edu/~ww2040/physics.pdf](https://www.columbia.edu/~ww2040/physics.pdf)

---

上一篇：[FAC-17｜AI 设施｜GPU 机柜功率密度：从十几 kW 到 100 kW 以上的供配电与制冷改造](./17-gpu-rack-power-density.md) · [目录](./README.md) · 下一篇：[FAC-19｜AI 设施｜电力容量与供应链：电网接入、交付周期、选址约束与容量规划提前量](./19-power-capacity-supply-chain.md)
