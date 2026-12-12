# FAC-15｜硬件机群｜维修闭环：故障判定、RMA、备件池容量与修复时间

> **一句话**：一台机器因硬件故障离开资源池多久，是七段时间之和：检测、判定、隔离、工单、更换或 RMA、验证、回池。换件本身往往只要一小时，长的是排队和等件；有现场备件时，坏件返修在途多少天都不占机器，没有备件时，补货周期直接叠进离池时间。备件池按补货周期内的泊松需求定，按平均值备货，44.1% 的补货周期会缺货；判定环节的误报和「没找到问题」会把需求抬高，同批次失效能让按平均故障率备的池子几天内见底。
>
> 🎯 **这篇文档解决什么问题**：线上常见四个反直觉现象。第一，告警多不等于维修多：Meta 统计的主板告警，每 100 条里有 32.0 条在复查时被判为误报，最后只有 5.2 条变成维修工单。第二，判为误报放回生产的机器并不安全：因过热信号被判误报的服务器，30% 在 30 天内再次报出同一信号；送回厂商的硬盘，厂商检测不出问题的比例可以到 43%。第三，按补货周期内的平均坏件数备货，10 万块盘、AFR 1.5%、补货 14 天时只有 55.9% 的概率不缺货，要 99% 得备 76 块。第四，小站点的备件比例反而高：同样 99% 的满足率，2,000 块盘的单站要备 0.20%，10 万块盘集中一池只要 0.076%。
>
> 使用方式：第 1 章讲故障判定，包括告警漏斗、先软后硬的升级阶梯、瞬态故障与没找到问题（NFF）；第 2 章按时间拆开隔离、工单、更换、验证每一段，并用 Little 定律算在修台数；第 3 章用泊松模型算备件池，讨论补货周期、机群规模、集中与分散和模型失效的条件；第 4 章比较原地修、整机换和弃用不修三种做法的成本落点；第 5 章用 Wikimedia 的三起事件和 Cloudflare 的一起事件说明闭环卡在哪一段，另有一个批次失效耗尽备件池的示意场景。值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月，算例由 `calc/15.py` 复算。

## 导读 · 先给结论

- **多数告警在有人动手之前就结束了**：Meta 2017 年两周的主板告警里，自动修复系统 FBAR 修好 38.6%，判为误报 32.0%，转给下一级 18.5%；下一级用固件更新和重装系统又修好其中 45.6%，最终只有约 5% 成为维修工单 [[1]](https://research.facebook.com/publications/hardware-remediation-at-scale/)。Microsoft 的 Autopilot 只给机器三种处置：重启、重装、更换，按机器近期的维修历史逐级升级 [[2]](https://doi.org/10.1145/1243418.1243426)。
- **离池时间里最长的是等**：Barroso 等写道，大规模机群可以把技术员的工作安排成每天巡检一遍待修机器，在修复时延可接受的前提下提高修复速率 [[3]](https://doi.org/10.2200/S00874ED3V01Y201809CAC046)；Autopilot 的技术员每一到两周巡检一次，把坏机换成备机 [[2]](https://doi.org/10.1145/1243418.1243426)。按本篇的示意参数，有现场备件时一台机器离池 29 小时，没有备件、等返修件到货时是 77 小时。
- **NFF 的比例不小**：一家硬盘厂商报告，客户退回的盘有 43% 检测不出问题 [[4]](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)；Google 的 Pinheiro 等引用的另两项研究里，这一比例分别是 15%–60% 和 20%–30% [[5]](https://www.usenix.org/conference/fast-07/failure-trends-large-disk-drive-population)。NFF 为 43% 时，真实 AFR 1.5% 的机群每年要拉下 2.63% 的盘，备件按拉下的数量消耗。
- **备件数取泊松分位数**：补货周期内的期望需求 $`\lambda = N \times \text{AFR} \times L / 365`$，在途件数服从泊松分布，与返修时长的分布形状无关 [[6]](https://en.wikipedia.org/wiki/M/M/%E2%88%9E_queue)。10 万块盘、AFR 1.5%、补货 14 天，$`\lambda = 57.53`$，99% 不缺货要 76 块；补货周期拉到 60 天要 284 块。
- **集中备件省一半以上**：50 个各有 2,000 块盘的站点各备 4 块，合计 200 块；集中成一个池，补货周期即使因运输多出 3 天（17 天），也只要 90 块。省下的库存换来的是站点等件的运输时间，这段时间加在机器的离池时间上。

本篇是全书硬件可靠性维度的第三篇。[FAC-13](./13-hardware-failure-rates.md) 回答部件按什么速率坏，本篇直接引用它的每日期望失效数和 AFR 1.5% 的示意值；[FAC-14](./14-burn-in-acceptance.md) 回答上线前能挡住哪些问题；本篇回答挡不住的那部分在机群里坏了以后，机器离开多久、要备多少件；固件缺陷与分批升级放在 [FAC-16](./16-firmware-bmc-fleet.md)，GPU 机群的故障统计与备机比例放在 [FAC-18](./18-gpu-fleet-hardware-failures.md)。物理故障域维度里，备件池本身是一个被所有机器共享的资源，第 3.5 节会看到同批次失效怎样让它与机群同时失效。单机上 GPU 节点的 Xid 判定与自愈软件见 [SYS-20](https://zyaochen.github.io/sre-system/20-gpu-cluster-sre/)，自动化修复的速率护栏见 [CTL-12](https://zyaochen.github.io/sre-control/12-reconcile-automation-blast-radius/)。

![离池时间是七段之和，备件决定最长的那段](assets/15-repair-rma-spares/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · 故障判定 | 告警这么多，为什么维修工单这么少，误报放回去会怎样 | 告警漏斗、升级阶梯、瞬态故障、NFF | 机器检查项、加压复现、`calc/15.py` |
| 第 2 章 · 每一段的时间 | 一台坏机器离池多久，卡在哪一段 | 排空与限速、巡检节奏、等件、观察期、Little 定律 | `kubectl drain`、`ipmi-sel`、维修工单 |
| 第 3 章 · 备件池容量 | 备多少件才够，集中还是分散 | 补货周期内的泊松需求、99% 分位、合池效应 | `calc/15.py` |
| 第 4 章 · 修还是换 | 原地修、整机换、弃用不修怎么选 | 人工、备件与冗余三种成本 | 维修成本与机龄统计 |
| 第 5 章 · 公开事故 | 闭环在真实事件里卡在哪 | 工单无人处理、备件覆盖缺口、检查全绿的退化、共因失效 | Wikimedia 事件报告、Cloudflare 复盘 |
| 第 6 章 · Runbook | 维修闭环与备件池怎么盯 | 12 项可量化检查 | `fio`、`smartctl`、`calc/15.py` |

## 第 1 章 · 故障判定：告警、误报与没找到问题

维修闭环的入口宽、出口窄：大多数硬件告警在没有人碰机器之前就被关掉了，而关掉的方式里有一部分是判错。

### 1.1 一条告警的去向

Meta 在 DSN 2018 的工作坊论文里描述了自己的硬件修复流程 [[1]](https://research.facebook.com/publications/hardware-remediation-at-scale/)。每台服务器上周期性运行一个叫 MachineChecker 的检查程序，检查项包括主机 ping、带外管理口 ping、电源状态、内存错误、传感器、SSH 可达、网卡速率、dmesg、SMART 和电源模块。任一项失败就生成告警，FBAR（Facebook Auto-Remediation）接手，执行重启或服务方自己写的修复脚本；FBAR 修不好，交给下一级的 Cyborg，尝试固件更新、重装系统这类更底层的软件修复；Cyborg 也修不好，才生成维修工单，由机房技术员动手。FBAR 和 Cyborg 在处理过程中都会再跑一遍 MachineChecker，确认故障是否还在。

论文给出了 2017 年两周内主板告警的去向。把它折算成每 100 条：

```text
$ python3 calc/15.py
== 1. Remediation funnel: Meta motherboard alerts per 100 (DSN-W 2018)
  FBAR: cleared 38.6, false alarm 32.0, other 10.9, sent to repair 18.5  (sum 100.0)
  Cyborg on 18.5: fixed 8.4, ticket 5.2, other 4.8
  hands-on repair tickets = 5.2 per 100 alerts (paper: 'only 5%'); auto-resolved = 47.0
  one ticket per 19.2 alerts
```

![100 条主板告警，只有 5.2 条变成维修工单](assets/15-repair-rma-spares/fig-02.svg)

FBAR 一级：38.6 条自动修好，32.0 条在复查时看不到故障信号、按误报关闭，10.9 条落入其他类别，18.5 条送往 Cyborg。其他类别包括被服务方的修复限速挡住（为保证服务有足够的机器在跑）、机器上已有维修工单、人工操作引发的异常。Cyborg 一级对这 18.5 条修好 45.6%，28.2% 生成工单，26.2% 落入其他类别。合计每 100 条告警生成 5.2 张维修工单，约每 19.2 条告警一张，论文的表述是只有 5%。

这套流程的前身是 2011 年博客里的 FBAR：从告警、确认硬件损坏、摘下生产流量，到换件后验证并重新启用，唯一需要人的一步是换盘 [[7]](https://engineering.fb.com/2011/09/15/data-center-engineering/making-facebook-self-healing/)；完整流程和「两名工程师做约 200 人的活」的口径见 SRE-RunBook 的 [SRE-24](https://zyaochen.github.io/sre-runbook/24-aiops-to-agents/) 第 5.1 节。

### 1.2 先软后硬：重启、重装、换件

Microsoft 2007 年发表的 Autopilot 把故障单位定为一台计算机或一台网络交换机，处置只有三种：重启（Reboot）、重装（ReImage）、更换（Replace）[[2]](https://doi.org/10.1145/1243418.1243426)。这样系统就不需要判断是哪个进程或哪个部件出了问题。一台机器被任一看门狗报错后进入 Failure 状态，分配的动作取决于报错类型和这台机器最近的维修历史：

- 连续几天到几周没有报错、只出现一次应用故障的机器，分配 DoNothing，赌它是孤立的瞬态故障；
- BIOS 报告致命磁盘错误，直接标记为更换；
- 短时间内反复出现非致命错误，从重启升级到重装（格式化磁盘、重装操作系统），最终标记为更换。

所有维修决策集中在一个状态机里，因此可以限制同时处于维修中的机器数，论文举的例子是防止一个出错的看门狗让整个集群的机器同时重启。看门狗从发现故障到状态机采取动作，可能有几分钟的延迟。

Azure 2020 年在 OSDI 发表的 Narya 把这条阶梯往前推了一步：在主机真正故障之前，按预测结果选择动作 [[8]](https://www.usenix.org/conference/osdi20/presentation/levy)。可选的基本动作包括降低新虚拟机分配的优先级、禁止新分配、热迁移、断开虚拟机并在健康节点上重建、只重载宿主机内核的软重启，以及关机送诊断。Narya 用在线实验和强化学习选择组合动作，生产运行 15 个月，虚拟机中断平均比原来的静态策略少 26%。

先软后硬的阶梯有一个代价，Barroso 等在《The Datacenter as a Computer》第 3 版里写得很直接：一次错误的故障预测会带来常规硬件维修的全部开销，包括部件、技术员工时和停机时间；软件层本来就能容忍常见故障，让故障发生的代价相对低，所以预测模型的准确率要高得多才划算 [[3]](https://doi.org/10.2200/S00874ED3V01Y201809CAC046)。

### 1.3 瞬态故障：排空以后信号就消失

FBAR 那 32.0% 的误报，Meta 进一步查了 [[1]](https://research.facebook.com/publications/hardware-remediation-at-scale/)。很多误报是只在重载下出现的故障：机器被排空、不再接生产负载，故障信号随之消失，FBAR 复查时看不到，就按误报关闭，把机器放回生产，过不久故障再次出现。论文的典型例子是 PROCHOT，一个本来用于指示处理器或内存过热并触发降频的信号，论文推测，导热材料随时间老化的机器在重载时会触发它。被判为误报的 PROCHOT 机器，30% 在 30 天内再次检测到 PROCHOT。内存可纠正与不可纠正错误、网络 CRC 错误也有同样的特点。

Meta 的办法是在修复流程里加压复现：用 CoreMark、stream-scaling、MPrime、stressapptest、SPEC CPU2006 和 iperf3 制造合成负载。256 GB 内存的机器，stressapptest 在 3 小时内能复现全部已检测到的内存错误，内存越大需要的时间越长；iperf3 能复现全部 CRC 错误；PROCHOT 只能复现约 65%，因为并非所有 PROCHOT 都由重载引起 [[1]](https://research.facebook.com/publications/hardware-remediation-at-scale/)。论文还提到一个检测手段本身的副作用：事件写入系统事件日志（SEL）会触发系统管理中断，期间除一个核外所有处理器核暂停，所以他们正在把内存可纠正错误的监控改用 EDAC。

Microsoft 的 Vishwanath 与 Nagappan 在 SoCC 2010 分析了 10 万台以上服务器 14 个月的维修记录，从另一个角度说明了同一件事：出过一次硬件故障的机器，后续的可靠性与从未出过故障的机器完全不同；重复故障里 20% 发生在第一次故障后的一天之内，50% 发生在两周之内 [[9]](https://doi.org/10.1145/1807128.1807161)。一台刚修完、或刚被判为误报的机器，正处在最容易再坏的时段。

### 1.4 没找到问题（NFF）

NFF 指拉下来送修或送测的部件，检测下来没有故障。硬盘有三组公开数字：Schroeder 与 Gibson 在 FAST 2007 写道，一家硬盘厂商报告，客户退回的盘有 43% 找不到问题 [[4]](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)；Pinheiro 等在同年的 FAST 论文里引用 Elerath 与 Shah 的研究，用户现场判为失效的盘返厂后有 15%–60% 没有缺陷，Hughes 等对 3,477 块盘的研究里有 20%–30% 属于 no problem found [[5]](https://www.usenix.org/conference/fast-07/failure-trends-large-disk-drive-population)。

两篇论文给出的原因相同：用户和厂商对坏盘的定义不同。用户常按读完所有扇区、看是否有操作超时来判，阈值怎么定决定了结果，很多站点抱着宁可错换的心态，测试比这更严 [[4]](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)。Pinheiro 等还指出，失效有时是盘、控制器、线缆的组合问题，一块在某个用户环境里失效的盘，换个测试环境可能完全正常；他们也见过测试仪一直放行、在现场却每次都失效的盘，所以那篇论文把失效定义为「作为维修流程的一部分被换下」[[5]](https://www.usenix.org/conference/fast-07/failure-trends-large-disk-drive-population)。

NFF 对备件池的影响可以直接算出来。备件按拉下来的件数消耗，不按真正坏了的件数：

$$\text{拉下率} = \frac{\text{真实 AFR}}{1 - f_{\text{NFF}}}$$

```text
== 2. No fault found inflates the pull rate (pulled = true / (1 - NFF))
  true AFR 1.5%, NFF 15%: pulled 1.76% per year, x1.18
  true AFR 1.5%, NFF 20%: pulled 1.88% per year, x1.25
  true AFR 1.5%, NFF 30%: pulled 2.14% per year, x1.43
  true AFR 1.5%, NFF 43%: pulled 2.63% per year, x1.75
  true AFR 1.5%, NFF 60%: pulled 3.75% per year, x2.50
```

真实 AFR 1.5% 时，NFF 20% 让拉下率变成 1.88%，43% 时变成 2.63%，备件消耗是真实失效的 1.75 倍。这些盘在 RMA 流程里还会占用运输和检测时间，厂商判为无故障退回时，它们能回到备件库，但前面已经消耗了一个补货周期。降低 NFF 的手段在判定环节：第 1.3 节的加压复现，以及第 5.3 节会看到的同型号横向比较。

## 第 2 章 · 隔离、工单、更换与验证：每一段的时间

从硬件坏掉到机器重新接负载，最短的一段是换件本身，最长的是排队和等件。

### 2.1 【公开事故】Azure 一个生产节点的时间线

Narya 论文的表 1 记录了 Azure 一个生产节点的事件时间 [[8]](https://www.usenix.org/conference/osdi20/presentation/levy)。以节点代理崩溃为零点换算：

```text
== 3. Narya Table 1: one node, offsets from the crash
    -31h09m12s  predicted to fail (p=0.7)
     +0h00m00s  node agent crashed, 17 VMs offline
     +0h21m48s  controller marks node unhealthy
     +0h58m25s  controller tries restart
     +1h13m50s  no reboot success signal
     +1h14m21s  VMs recreated on another node
     +3h31m05s  node sent out for repair
     +5h04m09s  offline diagnosis: disk fault suspected
```

![预测提前 31 小时到达，节点仍在崩溃后才送修](assets/15-repair-rma-spares/fig-03.svg)

节点在崩溃前 31 小时 09 分已被预测会以 0.7 的概率失效，但没有采取任何动作，原有和新分配的虚拟机都还在上面。崩溃后 17 台虚拟机离线；控制器探测超时、重试，约 22 分钟后把节点标为不健康，58 分钟时尝试重启，没收到重启成功的信号，1 小时 14 分时在另一个节点上重建虚拟机，客户的中断到这里结束。节点在 3 小时 31 分时被送修，5 小时 04 分时离线诊断怀疑是磁盘故障。

这条时间线说明两件事。第一，客户感知的中断（1 小时 14 分）几乎全部花在判定上：探测、重试、尝试软修复，失败后才把负载移走。第二，客户的中断结束不等于节点回池：送修在崩溃后 3 小时 31 分，之后还有诊断、换件和验证，节点离池的时间远长于客户感知的中断。论文描述的旧静态策略是：禁止新分配，尝试热迁移，等 7 天让短生命周期的虚拟机被客户自己删除，强制迁移剩下的，最后把节点标为下线送修 [[8]](https://www.usenix.org/conference/osdi20/presentation/levy)。

### 2.2 隔离：先排空，再动手

隔离的目标是在动手之前把负载移走，又不让剩余容量跌破服务的冗余线。几家云厂商的公开文档给出了不同的做法：

- **热迁移**：Compute Engine 在检测到内存、CPU、网卡、磁盘的硬件故障、且服务器尚未完全失效时，执行预防性热迁移；硬件完全失效或无法热迁移时，实例终止并自动重启 [[10]](https://cloud.google.com/compute/docs/instances/live-migration-process)。
- **退役通知**：EC2 在检测到承载实例的底层硬件出现无法修复的故障时，安排实例退役，并在事件之前发邮件通知；根卷为 EBS 的实例被停止，重新启动即迁到新硬件；根卷为实例存储的实例被终止，不能再用 [[11]](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/instance-retirement.html)。
- **排空节点**：Kubernetes 文档建议在内核升级、硬件维护等操作之前用 `kubectl drain` 驱逐节点上的 Pod，驱逐会遵守用户设置的 PodDisruptionBudget [[12]](https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/)。

只靠单机排空还不够。Meta 2016 年的博客写道，FBAR 能逐台禁用和启用主机，但串行执行太慢、可能一台一台地把服务的容量耗尽，并行执行又容易出现竞态，把容量耗尽得更快；他们在 FBAR 之上加了聚合维护处理器，第一步是预检：检查不受影响的服务器上是否还有足够的容量，不够就停止自动维护 [[13]](https://engineering.fb.com/2016/07/11/production-engineering/making-facebook-self-healing-automating-proactive-rack-maintenance/)。第 1.1 节里 FBAR 被服务方限速挡住的修复，Autopilot 对同时维修机器数的限制，都是同一条护栏。速率护栏的控制机制见 [CTL-12](https://zyaochen.github.io/sre-control/12-reconcile-automation-blast-radius/)。

排空本身的人工成本也会决定隔离的快慢。第 5.1 节的 Wikimedia 事件里，团队估算手工排空两台虚拟化宿主机要 3 名工程师干一整天，于是推迟了排空的决定 [[14]](https://wikitech.wikimedia.org/wiki/Incidents/2019-02-13_cloudvps)。

### 2.3 工单与现场：巡检节奏与等件

工单生成以后，机器进入现场队列。Barroso 等的判断是：机群里有大量相对低端的服务器，又有软件容错层，单个维修工单的响应速度没那么关键，机房可以把技术员的时间安排成每天巡检一遍所有待修机器，在时延可接受的前提下提高修复速率 [[3]](https://doi.org/10.2200/S00874ED3V01Y201809CAC046)。Autopilot 的技术员每一到两周巡检一次，拆走坏机、换上备机，备机开机后被系统自动发现并部署 [[2]](https://doi.org/10.1145/1243418.1243426)。

Wikimedia 把自己机房团队的硬件排障手册公开在 Wikitech 上，里面能读到几个时间常数 [[15]](https://wikitech.wikimedia.org/wiki/SRE/Dc-operations/Hardware_Troubleshooting_Runbook)：

- 先查机器是否在保修期内。保修期内的部件由厂商更换，在现场人员完成厂商要求的步骤后，厂商需要一个工作日发货；
- 超过 5 年的机器安排整机替换，3 到 5 年的在故障时再评估是否替换；
- 内存、主板这类故障要多次排查、会停机，机器先进入 5 个工作日的维护窗口，算上周末通常是 7 个日历日；
- 电源模块故障多数是电源线在服务器或机柜 PDU 一侧松脱，硬盘和 SSD 故障多数可以不停机处理。

另一份 Wikimedia 事件报告记录了一个现场约束：阿姆斯特丹站点的核心路由器线卡故障后，厂商建议走 RMA，而那里的线卡没法直接拔插更换，因为 PDU 挡在前面 [[16]](https://wikitech.wikimedia.org/wiki/Incidents/2020-02-24_esams)。机柜里的布线和设备摆放会让一次本来可以直接拔插的换件做不成。

把这些时间放到同一根轴上（示意参数）：

```text
  illustrative stages: detect 1 h + sweep 24 h + swap 1 h + validate 3 h = 29 h with a spare; + part wait 48 h = 77 h without (2.7x)
```

![有备件离池 29 小时，等返修件要 77 小时](assets/15-repair-rma-spares/fig-04.svg)

检测与自动修复取 1 小时；等每日巡检最长 24 小时；换件 1 小时，与 Barroso 等估算技术员工时时的假设相同 [[3]](https://doi.org/10.2200/S00874ED3V01Y201809CAC046)；验证 3 小时，取 Meta 用 stressapptest 复现 256 GB 内存错误所需的时间 [[1]](https://research.facebook.com/publications/hardware-remediation-at-scale/)。现场有备件时，机器离池 29 小时，坏件随后寄回厂商，在途 14 天也不占机器。现场没有备件时，要先等返修件到货，这里取 48 小时（厂商一个工作日发货加上运输），机器离池变成 77 小时，是前者的 2.7 倍。所以备件池的作用是把 RMA 周期从机器的关键路径上拿掉，第 3 章计算它要多大。

### 2.4 验证与回池

Autopilot 的状态机里有一个 Probation 状态：维修动作完成后，机器先进入观察期，期间预计会有看门狗报错；连续无错足够长时间才回到 Healthy，在观察期里待得太久就退回 Failure，触发下一次维修 [[2]](https://doi.org/10.1145/1243418.1243426)。FBAR 在技术员标记已修复后，同样先验证再重新启用 [[7]](https://engineering.fb.com/2011/09/15/data-center-engineering/making-facebook-self-healing/)。第 1.3 节的教训也适用于这里：验证阶段如果不加负载，只在重载下出现的故障会通过验证。

修完回池的机器占全部重启事件的比例很小。Barroso 等给出了 Google 全部机器六个月的重启与停机分布：约 55% 的重启在 3 分钟内结束，25% 在 3 到 30 分钟之间，剩下的多数在约一天内结束，对应物理维修与文件系统恢复的组合；约 1% 的重启超过一天，通常是进入了维修流程；平均机器可用性为 99.93% [[3]](https://doi.org/10.2200/S00874ED3V01Y201809CAC046)。书里还给了一个对比：Google 机群的平均硬件维修间隔超过 6 年，而平均机器崩溃间隔在 6 个月以内，这也是软件引起的崩溃远多于硬件的间接证据。

### 2.5 在修的机器有多少台

在修台数可以用 Little 定律算：系统中的平均数量等于平均到达率乘以每个对象在系统中的平均停留时间，这个关系与到达和服务时间的分布无关 [[17]](https://en.wikipedia.org/wiki/Little%27s_law)。以 1 万台服务器、每年 8% 的服务器出现至少一次硬件事件为例（8% 来自 Vishwanath 与 Nagappan 的统计 [[9]](https://doi.org/10.1145/1807128.1807161)，这里按每台每年最多进一次维修近似，重复故障会让实际数字更高）：

```text
== 4. Machines in the repair pipeline (Little's law), illustrative 10,000 servers, AFR 8%
  2.19 per day x  1 days in pipeline = 2.2 machines (0.02% of fleet)
  2.19 per day x  3 days in pipeline = 6.6 machines (0.07% of fleet)
  2.19 per day x  7 days in pipeline = 15.3 machines (0.15% of fleet)
  2.19 per day x 21 days in pipeline = 46.0 machines (0.46% of fleet)
```

![每天坏 2.19 台，在修 21 天就有 46.0 台离池](assets/15-repair-rma-spares/fig-05.svg)

每天进入维修 2.19 台。当天换好，任一时刻约 2.2 台在修；走 5 个工作日的维护窗口（7 天），15.3 台；没有现场备件、厂商也不先行发货，要等坏件返修回来（取第 2.3 节的 RMA 在途 14 天）再加 7 天窗口（21 天），46.0 台，占机群 0.46%。在修台数与停留时间成正比，第 2.3 节里从 29 小时到 77 小时的差别，放大到机群上就是在修台数差 2.7 倍。

Barroso 等用同一个思路估算过服务需要多少备机 [[3]](https://doi.org/10.2200/S00874ED3V01Y201809CAC046)：成熟服务器每年崩溃 1.2 到 2 次，一个 2,000 台服务器的服务大约每 2.5 小时遇到一次机器崩溃，即每天约 10 台；99% 的重启在 2 天内恢复，所以只要 20 台备机就能让服务保持满配。按书中的参数复算：

```text
  Barroso: 2,000 servers x 1.2-2 crashes/yr = 6.6-11.0 per day, one every 2.2-3.7 h; book spares 10/day x 2 days = 20
  if every crash stayed out 2 days: Poisson mean 20.0, 99% needs 31 spares; P(<= 20) = 55.9%
  upper bound 2 crashes/yr: Poisson mean 21.9, 99% needs 33 spares; P(<= 20) = 39.4%
```

20 台是每天 10 台乘以 2 天的均值估算，它成立的前提是大部分重启只有几分钟（第 2.4 节的 55% 在 3 分钟内）。如果每台崩溃的机器都离开整整 2 天，在修台数是均值 20 的泊松分布，20 台备机只有 55.9% 的时间够用，99% 要 31 台；按每年 2 次崩溃的上限算，均值 21.9，只有 39.4%，99% 要 33 台。书里也写了，加载大量状态才能服务的机器需要更大的余量。均值估算与分位数估算的差距，是第 3 章的主题。

## 第 3 章 · 备件池容量：补货周期内的泊松需求

备件池回答的问题是：下一个坏件到来的时候，库里有没有货。

### 3.1 模型：在途件数服从泊松分布

最简单的备件策略是用一补一：每拉下一个坏件，就发起一次补货（RMA 返修或采购），库存目标固定为 $`S`$。设机群有 $`N`$ 个同型号部件，拉下率为每年 AFR，补货周期平均 $`L`$ 天，则补货周期内的期望需求是：

$$\lambda = \frac{N \times \text{AFR} \times L}{365}$$

失效相互独立时，需求服从泊松分布。任一时刻处于补货途中的件数，等价于一个无限服务台的排队系统里正在服务的数量，它的稳态分布是均值为到达率乘以平均服务时间的泊松分布，与服务时间的分布形状无关 [[6]](https://en.wikipedia.org/wiki/M/M/%E2%88%9E_queue)。所以只要知道补货周期的均值，不必知道它的方差。在途件数不超过库存目标、即没有欠货的概率是：

$$P(\text{不缺货}) = P(D \le S) = \sum_{k=0}^{S} \frac{e^{-\lambda}\lambda^{k}}{k!}$$

这就是 NIST/SEMATECH 工程统计手册里的泊松累积分布函数 [[18]](https://www.itl.nist.gov/div898/handbook/eda/section3/eda366j.htm)。可修复件的多级库存模型在 1966 年就有了，RAND 的 METRIC 模型面向的可修复件，占当时美国空军备件投资的 78% [[19]](https://www.rand.org/pubs/research_memoranda/RM5078.html)；机群备件是它最简单的单级情形。

### 3.2 算例：10 万块盘、补货 14 天

取 FAC-13 用过的示意机群：10 万块盘，AFR 1.5%，RMA 补货周期 14 天：

```text
== 5. Spare pool for a 99% no-stockout target (Poisson demand over lead time)
  N=100,000, AFR 1.5%, L=14 d: lam = 57.53; S99 = 76 (0.076% of fleet); covers 18.5 days of mean demand
    S= 40: P(D <= S) = 0.9%
    S= 50: P(D <= S) = 17.8%
    S= 58: P(D <= S) = 55.9%
    S= 65: P(D <= S) = 85.3%
    S= 70: P(D <= S) = 95.3%
    S= 76: P(D <= S) = 99.2%
    S= 80: P(D <= S) = 99.8%
    S= 85: P(D <= S) = 100.0%
  safety stock above mean = 18.5 = 2.43 sqrt(lam); S99 covers 4.5 days beyond the 14-day lead time
  stocking the mean (58): stockout in 44.1% of cycles
  higher target (N=100,000, AFR 1.5%, L=14):
    target 90.0%: S 67
    target 95.0%: S 70
    target 99.0%: S 76
    target 99.9%: S 82
```

![按均值备 58 件只有 55.9% 不缺货，99% 要 76 件](assets/15-repair-rma-spares/fig-06.svg)

补货周期内平均要用 57.53 块。备 58 块，只有 55.9% 的概率撑过一个补货周期；备 70 块是 95.3%；要 99%，备 76 块，比均值多 18.5 块，约 2.43 个标准差（泊松分布的标准差是 $`\sqrt{\lambda}`$）。从 99% 提到 99.9% 只多 6 块。曲线在均值附近最陡：50 块和 65 块之间，满足率从 17.8% 升到 85.3%。

76 块占机群的 0.076%。按每天平均拉下 4.11 块算（FAC-13 的同一组参数），它能撑 18.5 天的平均消耗，比 14 天的补货周期多 4.5 天，这 4.5 天就是应对坏日子的余量。

### 3.3 补货周期与机群规模

λ 与补货周期成正比，备件数随之增长；机群越小，安全库存在总需求里的占比越大，因为它按 $`\sqrt{\lambda}`$ 增长：

```text
  lead-time sensitivity (N=100,000, AFR 1.5%):
    L= 3 d: lam  12.33, S99  21, ratio 0.021%
    L= 7 d: lam  28.77, S99  42, ratio 0.042%
    L=14 d: lam  57.53, S99  76, ratio 0.076%
    L=30 d: lam 123.29, S99 150, ratio 0.150%
    L=60 d: lam 246.58, S99 284, ratio 0.284%
    60 d / 3 d spares: x13.5
  fleet-size sensitivity (AFR 1.5%, L=14 d):
    N=    500: lam   0.29, S99   2, ratio 0.40%
    N=  2,000: lam   1.15, S99   4, ratio 0.20%
    N= 10,000: lam   5.75, S99  12, ratio 0.12%
    N=100,000: lam  57.53, S99  76, ratio 0.08%
```

![补货周期从 3 天拉到 60 天，备件从 21 件涨到 284 件](assets/15-repair-rma-spares/fig-07.svg)

补货周期 3 天要 21 块，60 天要 284 块，是 13.5 倍；同样 14 天，500 块盘的小集群要 2 块（0.40%），10 万块的机群只要 0.08%。两点在实践中常被忽略。第一，补货周期取合同写的值还是实测的值，差别直接进入 λ：合同写下一工作日，实际到货还取决于日志收集、厂商排查和运输，第 5.3 节的 pc1008 就因为拿不出日志而难以发起 RMA。第二，备件比例不能按机群大小线性缩放，从大机群抄一个 0.1% 的比例给小站点，会让小站点长期缺货。

### 3.4 集中还是分散

同样 10 万块盘分在 50 个站点，每站 2,000 块：

```text
== 6. Pooled versus per-site (illustrative 50 sites x 2,000 drives)
  per site L=14: lam 1.15, S99 4; 50 sites = 200
  one pool L=17: lam 69.86, S99 90; saves 110 (55%)
  one pool L=14 (no transport penalty): S99 76
```

每站各备 4 块，合计 200 块；集中成一个池，假设因运输多出 3 天、补货周期变成 17 天，99% 只要 90 块，少 55%。合池省下的是各站各自的安全库存，代价是站点要等件从中心运过来：在第 2.3 节的时间线里，这段运输时间加在机器的离池时间上。所以常见的折中是两级：站点只放少量高频件，用来把最常见的换件留在当天完成；中心池承担剩下的需求和补货。

Wikimedia 的一份事件报告给了这个取舍的一个真实注脚：团队在复盘里写道，厂商 24 小时更换的服务协议在他们的情况下可能不够，应考虑在现场放备用硬盘，后续行动项之一就是为该机房订购备用 SSD [[14]](https://wikitech.wikimedia.org/wiki/Incidents/2019-02-13_cloudvps)。

### 3.5 模型在哪里失效

泊松模型有三个前提：失效相互独立、速率恒定、需求按拉下的件数计。三条都可能在现场被打破。

```text
  NFF inflation: pulled rate 2.63% (NFF 43%) at N=100,000, L=14:
    lam 100.94, S99 125
== 7. Batch failure against a pool sized for the average (illustrative)
  pool S99 = 76; 20,000 of 100,000 drives jump to AFR 47.2%: 29.15 per day, lam(14 d) = 408.1
  pool lasts 2.6 days; P(D <= 76) over 14 d = 9.84e-91
  fleet-wide AFR on the dashboard: 10.6%
  normal daily demand 4.11 -> x7.1
```

第一条是 NFF。按真实 AFR 1.5% 备了 76 块，若 NFF 是 43%，拉下率是 2.63%，λ 变成 100.94，99% 要 125 块。第二条是批次。Backblaze 2012 年起部署的 4,829 块 Seagate 3TB 盘，年失效率在 2012、2013、2014 年分别是 2.7%、5.4%、47.2% [[20]](https://www.backblaze.com/blog/3tb-hard-drive-failure/)，完整经过见 [FAC-13](./13-hardware-failure-rates.md) 第 5.1 节。若 10 万块盘里有 2 万块是这样一个批次，每天的需求从 4.11 块变成 29.15 块，是 7.1 倍，76 块的池子 2.6 天见底，而补货要 14 天。第三条是共因事件：一次电气故障可能同时损坏一批同类部件，需求一次性超过库存；第 5 章的 Cloudflare 事件里，坏掉的断路器比现场库存还多，不过复盘写明不清楚它们是被这次事件损坏还是之前就已损坏 [[21]](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)。

对这三种情况，模型本身给不出答案，能做的是监控模型的输入：按型号和批次看拉下率，按实测看补货周期，按 FRU 类型看备件覆盖。拉下率超过基线若干倍时，池子的大小要按新的 λ 重算，而不是等它见底。

## 第 4 章 · 不修只换还是原地修

修与换的选择，决定成本落在人工、整机备件还是预先买下的冗余上。

### 4.1 修一次多少钱

Barroso 等给过一组量级 [[3]](https://doi.org/10.2200/S00874ED3V01Y201809CAC046)：提供 24 小时内上门维修的 IT 设备服务合同，年费通常是设备价值的 5%–15%，4 小时响应大约翻倍。大规模机群自己修便宜得多：假设每次维修 1 小时、年故障率 5%，4 万台服务器就足够让一名全职技术员有活干；技术员每小时 100 美元，每次维修的部件费用取系统价格的 10%，服务器单价 2,000 美元，每台服务器每年的维修成本是 $`5\% \times (\$100 + 10\% \times \$2{,}000) = \$15`$，即每年 0.75%。

Vishwanath 与 Nagappan 沿用这组参数估算 [[9]](https://doi.org/10.1145/1807128.1807161)：每次维修 300 美元，年故障率 8% 时，10 万台服务器每年的维修费用接近 250 万美元；按 300 美元一次，修 6 次的花费就接近买一台新服务器。

```text
== 8. Repair versus replace
  Vishwanath: $300 per repair; 100,000 x 8% x $300 = $2.4M per year; 6 repairs = $1,800 vs $2,000 server
  Barroso contracts: 24 h on-site 5-15% of value per year; 4 h roughly doubles -> 10-30%
  technician: 40,000 x 5% = 2,000 repairs x 1 h = 2,000 h/yr; cost per server $15 = 0.75% of $2,000
```

同一篇论文还给出了按部件的分解：78% 的更换是硬盘，5% 是 RAID 控制器，3% 是内存，13% 来自其他部件，其中没有哪一种占主导；按部件数折算，硬盘每年更换 2.7%，RAID 控制器 0.7%，内存 0.1%，其他部件合计 2.4% [[9]](https://doi.org/10.1145/1807128.1807161)。第 3 章的备件池按部件类型分别计算时，这组比例给出了量级：硬盘的池子最大，其他部件各自的需求都很小，正是第 3.3 节里安全库存占比最高的那一类。

### 4.2 三种做法

![三种做法的成本分别落在人工、整机备件和预先冗余上](assets/15-repair-rma-spares/fig-08.svg)

- **原地修**：在机位上换故障部件。离池时间取决于判定准确度和部件是否在现场，成本主要是技术员工时和部件；第 1.4 节的 NFF 在这里直接变成白换的部件和白跑的 RMA。
- **整机换**：把坏机整台换下，换上备机，坏机集中送修或批量处理。Autopilot 是这种做法：技术员每一到两周巡检一次，备机开机后自动部署 [[2]](https://doi.org/10.1145/1243418.1243426)。现场只需要判定到整机一级，代价是要备整机。
- **弃用不修**：坏了就下线，寿命期内不进场，到期整体退役。Vishwanath 与 Nagappan 讨论过把服务器装进不可维修的集装箱模块，模块内置冗余部件来承受硬件故障 [[9]](https://doi.org/10.1145/1807128.1807161)。Microsoft 的 Natick 项目把 864 台服务器封进海底的钢罐，运行两年；项目成员 Ben Cutler 说水下的故障率是陆上的八分之一，团队的假设是氮气环境腐蚀性更低、没有人来碰撞部件；文章设想，在无人值守的数据中心里，服务器大约每五年整体更换一次，早期坏掉的少数服务器直接下线 [[22]](https://news.microsoft.com/source/features/sustainability/project-natick-underwater-datacenter/)。

弃用不修的代价是预先多买容量。失效率恒定时，T 年后仍在工作的比例是 $`e^{-\text{AFR} \times T}`$：

```text
  fail in place 5 years at 8%/yr: 67.0% still working; buy x1.49 up front
  fail in place 5 years at 1%/yr (one-eighth): 95.1% still working; buy x1.05 up front
```

按每年 8% 计，5 年后只剩 67.0% 在工作，要在第 5 年保持原有容量，一开始就得多买到 1.49 倍；如果故障率是它的八分之一（1%/年），5 年后剩 95.1%，多买 1.05 倍就够。Natick 只公布了相对比例，把八分之一套在 8% 上是本篇的示意，不是项目的数据。这组数说明，弃用不修只在故障率本身很低、而进场维修很贵的环境里划算。

### 4.3 什么时候换整机

几个可以量化的判断点：

- 部件能否不停机更换。Wikimedia 的手册里，硬盘、SSD 和电源模块多数可以不停机处理，内存和主板要进 5 个工作日的维护窗口 [[15]](https://wikitech.wikimedia.org/wiki/SRE/Dc-operations/Hardware_Troubleshooting_Runbook)。前一类适合原地修，后一类的离池时间接近整机换。
- 机器的机龄与维修次数。Wikimedia 对超过 5 年的机器直接安排替换 [[15]](https://wikitech.wikimedia.org/wiki/SRE/Dc-operations/Hardware_Troubleshooting_Runbook)；修 6 次接近一台新机器的价格 [[9]](https://doi.org/10.1145/1807128.1807161)；出过故障的机器两周内再坏的比例高 [[9]](https://doi.org/10.1145/1807128.1807161)。
- 机器上的状态。Barroso 等提醒，要先加载大量状态才能服务的机器，备机余量要更大 [[3]](https://doi.org/10.2200/S00874ED3V01Y201809CAC046)。这类机器换整机的代价不只是硬件，还有数据重建的时间与带宽，重建算术见 [DATA-18](https://zyaochen.github.io/sre-data/18-object-storage-ec-cache/)。

## 第 5 章 · 典型故障与公开事故：闭环卡在哪一段

下面三起 Wikimedia 事件的报告和工单都公开在 Wikitech 与 Phabricator 上，Cloudflare 的一起见其官方复盘。它们分别卡在工单、更换与备件、判定三个环节。

![四起公开事故分别卡在判定、工单和备件上](assets/15-repair-rma-spares/fig-09.svg)

```text
== 8a. Case numbers
  pc1008 degradation 18:00 -> 19:24 = 84 min
  pc1008 randread 58.0% of pc1007, randwrite 25.7%; after RAID rebuild randread 97.0%
  labstore1001 outage 3:04:00; cloudvirt1024 alert to notice 3 days, 3:13:00; cloudvirt1018 first alert to both drained 17:39:00
```

### 5.1 【公开事故】Wikimedia Cloud VPS，2019-02-10 至 02-14：RAID 告警 3 天无人处理，两台宿主机同时出问题

Wikimedia 的事件报告记录如下 [[14]](https://wikitech.wikimedia.org/wiki/Incidents/2019-02-13_cloudvps)（时间为 UTC）。2 月 10 日 09:47，监控报告虚拟化宿主机 cloudvirt1024 的硬件 RAID 有问题，负责云平台的团队没有处理。2 月 13 日 12:10，另一台宿主机 cloudvirt1018 也报出 RAID 问题；12:20 确认存储有故障，尝试排空、迁移上面的虚拟机，没有成功；12:30 决定重启，12:37 机器因 RAID 问题无法启动，上面 64 台虚拟机全部不可达，存在严重丢数据的风险。13:00，团队经别人提醒才知道 cloudvirt1024 也有硬件问题，此前团队里没有人知道。13:37 cloudvirt1018 恢复，团队怀疑 RAID 控制器过于保守；14:05 估算排空这两台宿主机要 3 名工程师干一整天；14:10，cloudvirt1024 的替换硬盘正在路上，机器仍在带着坏盘运行，团队决定暂不排空。此后 cloudvirt1018 上的部分虚拟机本地存储出现损坏，团队手工修复，18:47 决定排空 cloudvirt1018，19:52 决定排空 cloudvirt1024，到 2 月 14 日 05:49 两台全部排空。

报告的结论有四条与维修闭环直接相关。第一，cloudvirt1024 的问题被忽略了 3 天，尽管监控已经自动创建了工单，硬件问题叠在一起时工作量突然增大。第二，虚拟机存储除了宿主机自身的 RAID 没有其他冗余或备份。第三，排空要大量手工操作，所以排空的决定被拖了很久。第四，与厂商的 24 小时更换协议可能不够，应考虑在现场放备用盘。行动项包括提高 RAID 错误自动工单的可见度、订购备用 SSD、升级 RAID 控制器固件、测试用 Ceph 做虚拟机存储。

按第 2 章的分段，从 cloudvirt1024 第一次告警到团队知情是 3 天 3 小时 13 分，这段时间全部花在工单环节；从 cloudvirt1018 第一次告警到两台全部排空是 17 小时 39 分，花在隔离环节。两段都比换盘本身长得多。

### 5.2 【公开事故】Wikimedia labstore1001，2014-11-06：逐件替换定位、宕机 3 小时 04 分，磁盘柜没有备件

事件报告记录 [[23]](https://wikitech.wikimedia.org/wiki/Incidents/20141106-Labstore)：11 月 6 日 16:22（UTC），实验环境的主存储服务器 labstore1001 宕机，共享文件系统不可用，用户登录和大量进程卡住。16:36 开始初步诊断，机器需要断电重启；16:43 诊断显示服务器看不到其中两个磁盘柜，怀疑是硬件问题；16:54 现场工程师到场协助；18:53，在多次更换硬件之后，故障被定位到线缆；19:08 换掉线缆，磁盘柜重新可见，分阶段重启以观察是否有数据损坏；19:26 服务恢复，宕机共 3 小时 04 分。

复盘写了两点。第一，硬件做了镜像，所以可以自己逐件替换来定位故障，不必等厂商支持；确认磁盘柜本身正常之后，还可以选择拉起备份服务器。第二，排查中发现有一种硬件在现场没有备件：磁盘柜。磁盘柜有冗余电源、冗余控制器和冗余数据通路，整体失效的可能性不大，但如果故障恰好在磁盘柜上，就没有柜子可以把盘挪过去，只能等厂商更换。行动项之一是订购一台备用磁盘柜。另一条是监控告警没有呼叫到值班人员，这次因为发生在北美工作时间才没有造成后果。

这起事件的定位方式是替换法：每换一个件，看故障是否消失。替换法的前提是每一类可更换单元（FRU）都有备件，备件池按件数满足了 99%，按种类却可能有缺口。替换过程中被换下的好件，也是第 1.4 节 NFF 的一个来源。

### 5.3 【公开事故】Wikimedia parsercache pc1008，2020-03-16：检查全绿的性能退化

这起事件的报告页标题日期是 2020-03-19，对应的排查工单创建于 3 月 16 日 19:38（UTC），与报告里 19:24 降级结束的时间衔接，本篇按 3 月 16 日记 [[24]](https://wikitech.wikimedia.org/wiki/Incidents/2020-03-19_parsercache)[[25]](https://phabricator.wikimedia.org/T247787)。报告记录：18:00 起，解析缓存数据库 pc1008 性能变差，磁盘时延上升，连接在它上面堆积；报告引用的另一张工单 T247788 里的说明解释了原因：每次写解析缓存会设置两个键，通常分到两台服务器上，连接保持到请求结束，所以其他两台同组主机的空闲连接也随之增加，应用服务器的响应时间上升。18:43 告警呼叫，几名 SRE 和数据库管理员开始排查；19:11，数据库管理员把 pc1008 换成 pc1010，这是一台为另一组准备的备机，并且只有三分之一的键；19:12 各项指标开始好转，19:24 降级结束。

复盘写道，这种硬件性能退化用常规检查很难发现：电池备份单元、RAID 降级、出错但未踢出阵列的盘、内存问题，各项都看不出异常，所以数据库管理员一开始没有把 pc1008 当作问题的核心；退化是在一天之后经过大量测试才确认的。做得好的一点是，一年前规划这批主机时特意多买了一台作备机。

排查工单里的记录更具体 [[25]](https://phabricator.wikimedia.org/T247787)：pc1008 与同批主机的 MySQL 配置、RAID 配置、内核、运行时长都相同，所有盘的介质错误、其他错误、预测失效计数都是 0，没有盘报 SMART 告警，控制器状态为 Optimal。用 fio 直接比较，空载的 pc1008 随机读只有正在服务流量的 pc1007 的 58.0%（36,145 对 62,342 IOPS），随机写只有 25.7%（890 对 3,460 IOPS）。工程师写道，不确定原因，可能是 RAID 控制器坏了；机房团队回复可以试着走 RMA，但「Dell 可能会为难我们」；此前工程师已说明，找不到任何显示控制器故障的日志，判断只是猜测。最后的处理是销毁并重建 RAID、重装系统；阵列还在初始化时随机读已回到 60,495 IOPS，是 pc1007 的 97.0%，初始化完成、开始复制后再测为 73,316 IOPS。

这起事件把判定环节的三个问题放在一起。故障计数全为 0，只有和同批机器横向比较性能才看得出来；没有日志，RMA 很难发起；最后的修复没有换任何部件，如果当时把控制器送修，很可能被厂商判为无故障（推断）。现场有一台备机，是把这次降级控制在 84 分钟（18:00 到 19:24）内的关键，尽管当时换上它只是抱着试试看的想法。

### 5.4 【示意】按平均故障率备的池子遇上批次失效

以下为按机制构造的示意场景，数字为算例。

一个 10 万块盘的机群按第 3.2 节的参数备了 76 块，满足率 99%。其中 2 万块是同一季度采购的同一型号。上线第三年，这个型号的失效率变成每年 47.2%，与 Backblaze 那批 Seagate 3TB 盘 2014 年的数字相同 [[20]](https://www.backblaze.com/blog/3tb-hard-drive-failure/)。每天的需求从 4.11 块变成 29.15 块，76 块 2.6 天用完，RMA 补货要 14 天。看板上的全机群 AFR 只是从 1.5% 升到 10.6%（推断：$`(80{,}000 \times 1.5\% + 20{,}000 \times 47.2\%) / 100{,}000`$），而备件池的缺口在第三天就出现了。

真实事件里，一次性坏件多于现场库存的例子见 Cloudflare 2023 年 11 月的 PDX-04 事故：设施恢复供电、逐路合闸时发现 Cloudflare 机柜的断路器有故障，坏掉的数量超过了设施现场的库存，只能另行调货；复盘写明不清楚这些断路器是被接地故障或随后的浪涌损坏，还是断电前就已损坏、断电后才被发现，直到 22:48（UTC）才更换完毕、恢复两路市电 [[21]](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)。完整经过见 [FAC-01](./01-power-chain.md) 第 5.3 节。

在这个场景里起作用的做法有三条：按型号和采购批次分别计算拉下率，单一型号的 7 天拉下率超过基线 3 倍就按新的 λ 重算池子；为高集中度的型号准备紧急采购渠道，而不是只靠 RMA 补货；同一冗余组避免全部使用同一批次的部件，批次问题的上线前拦截见 [FAC-14](./14-burn-in-acceptance.md)。

## 第 6 章 · Runbook：维修闭环与备件池的检查项

以下 12 项按判定、隔离、工单、更换与验证、备件池的顺序排列，备件数可用 `python3 calc/15.py` 按本机群参数复算。

- [ ] **告警漏斗分层统计**：按自动修复、判为误报、其他、生成工单四类统计每周的硬件告警；判为误报的比例周环比上升超过 10 个百分点时，先查最近上线的检查项和阈值，Meta 论文举的异常例子正是新增检查项之后误报比例突增 [[1]](https://research.facebook.com/publications/hardware-remediation-at-scale/)。
- [ ] **误报回池前加压复现**：对按误报关闭的机器，回池前跑与故障类型对应的负载，例如内存类 `stressapptest -s 10800 -M <可用内存 MB>`（3 小时），网络 CRC 类 `iperf3 -c <对端> -t 600`；同一信号 30 天内复发的比例超过 10% 时，把加压复现设为该类告警的必经步骤。
- [ ] **重复故障机器单独处理**：同一台机器 14 天内第二次进入维修，标记为重复故障，换整机而不是再修一次；累计维修达到 3 次或机龄超过 5 年，进入退役评估 [[15]](https://wikitech.wikimedia.org/wiki/SRE/Dc-operations/Hardware_Troubleshooting_Runbook)。
- [ ] **隔离前做容量预检**：自动排空之前计算剩余容量，剩余容量低于服务的 N+1 时停止自动排空、转人工；Kubernetes 节点用 `kubectl drain <node> --ignore-daemonsets --delete-emptydir-data`，并确认相关工作负载都设置了 PodDisruptionBudget [[12]](https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/)。
- [ ] **自动工单设认领时限**：监控自动创建的硬件工单超过 24 小时无人认领，自动升级到值班；同一团队名下同时有 2 张以上未处理的硬件工单时，提高优先级，避免 Cloud VPS 那样的问题叠加 [[14]](https://wikitech.wikimedia.org/wiki/Incidents/2019-02-13_cloudvps)。
- [ ] **故障日志随工单附上**：建工单时自动采集 `ipmi-sel`（或带外口的 `racadm getsel`）和 RAID 控制器的事件日志（如 `megacli -AdpEventLog -GetEvents -f events.log -aALL`）[[15]]，盘类故障再附 `smartctl -x /dev/sdX`、`nvme smart-log /dev/nvmeX` 的输出(https://wikitech.wikimedia.org/wiki/SRE/Dc-operations/Hardware_Troubleshooting_Runbook)；缺日志时 RMA 难以发起，见第 5.3 节。
- [ ] **同型号横向性能比较**：计数器全为 0 但服务指标异常的机器，用相同参数对比同批机器，例如 `fio --name=randread --rw=randread --direct=1 --ioengine=libaio --bs=8k --numjobs=16 --size=1G --runtime=600 --group_reporting`；低于同批中位数 70% 时按硬件退化处理，即使没有任何告警（pc1008 是 58.0%）[[25]](https://phabricator.wikimedia.org/T247787)。
- [ ] **在修台数与离池时间**：每天计算进入维修的台数乘以平均在修天数；在修台数超过服务冗余余量的一半时，把巡检从每天一次改为每班一次，或临时启用整机换。
- [ ] **统计 NFF 率**：每月统计拉下送修件中自测或厂商判为无故障的比例；超过 20% 时收紧判定条件或加复测，备件计算一律用拉下率 = 真实 AFR ÷（1 − NFF），例如 43% 时为 1.75 倍 [[4]](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)。
- [ ] **备件水位按泊松分位数**：每种部件按 $`\lambda = N \times \text{拉下率} \times L / 365`$ 计算 99% 分位数作为目标库存；当前库存低于目标时触发补货，低于 λ 时升级处理，例如 10 万块盘、1.5%、14 天时目标 76 块、λ 为 57.53。
- [ ] **补货周期用实测值**：记录每次 RMA 从寄出到收货的天数；实测均值比合同值长 30% 以上时，用实测值重算目标库存；单一型号 7 天拉下率超过基线 3 倍时，按新的 λ 重算并启动紧急采购。
- [ ] **按 FRU 种类核对备件覆盖**：列出冗余链路上每一类可更换单元（盘、控制器、磁盘柜、线缆、电源模块、交换机线卡），每类在现场或约定时间内可达处至少有 1 件；有缺口的种类在风险清单里单列 [[23]](https://wikitech.wikimedia.org/wiki/Incidents/20141106-Labstore)。

## 延伸阅读

- 📎 [FAC-13｜硬件机群｜硬件故障率：磁盘 AFR、DRAM 错误、浴缸曲线与故障率统计口径](./13-hardware-failure-rates.md)：本篇 AFR 与每日期望失效数的出处。
- 📎 [FAC-14｜硬件机群｜上线前老化与验收测试：早期失效、压力测试矩阵与批次问题拦截](./14-burn-in-acceptance.md)：批次问题在上线前能拦住多少，返修件回池前的固件基线核对。
- 📎 [FAC-16｜硬件机群｜固件与 BMC 机群管理：Redfish 与 IPMI、固件分批升级、固件缺陷与带外管理安全](./16-firmware-bmc-fleet.md)：带外管理与固件升级，Cyborg 一级的软件修复手段。
- 📎 [FAC-18｜AI 设施｜GPU 机群硬件故障统计：公开训练报告中的中断来源、故障率与备机比例](./18-gpu-fleet-hardware-failures.md)：GPU 机群的备机比例，与本篇的备件算术同源。
- 📎 [FAC-01｜供电｜数据中心供电链解剖：市电、中压、变压器、ATS、UPS、PDU 与 PSU 的冗余拓扑](./01-power-chain.md)：Cloudflare PDX-04 事故的完整经过。
- 📎 [FAC-04｜供电｜设施等级与可用性算术：Tier I–IV、并行维护与容错、单路径负载与组合可用性](./04-tier-availability-math.md)：MTBF、MTTR 与组合可用性的基础算术。
- 📎 [FAC-12｜灾害与故障域｜设施运维与人为失误：MOP 与 SOP、维护窗口、单路检修期间的风险暴露](./12-facility-ops-human-error.md)：维护窗口与现场操作的风险。
- 📎 [SYS-20｜AI 系统｜异构调度与万卡节点 SRE：DRA/MIG、DCGM 遥测、Xid/ECC 自愈、降频与静默损坏](https://zyaochen.github.io/sre-system/20-gpu-cluster-sre/)：GPU 节点的故障判定与自愈软件。
- 📎 [CTL-12｜伸缩与编排｜协调循环与自动化爆炸半径：选主、reconcile 风暴、级联驱逐与速率护栏](https://zyaochen.github.io/sre-control/12-reconcile-automation-blast-radius/)：自动修复的速率护栏与爆炸半径。
- 📎 [DATA-18｜AI 数据底座｜超大规模对象存储与缓存加速：纠删码重建带宽、强一致元数据、前缀限流与 JuiceFS/Alluxio 预热](https://zyaochen.github.io/sre-data/18-object-storage-ec-cache/)：换盘之后的重建带宽与重建窗口。
- 📎 [SRE-03｜地基｜可用性的乘法、冗余的加法：故障域、相关故障与爆炸半径](https://zyaochen.github.io/sre-runbook/03-failure-domains/)：相关故障与共因的通用方法。
- 📎 [SRE-10｜地基｜容量与过载：排队论、利用率与压测](https://zyaochen.github.io/sre-runbook/10-capacity-overload/)：Little 定律与排队论的通用讨论。

## 参考文献

[1] Fan (Fred) Lin, Matt Beadon, Harish Dattatraya Dixit, Gautham Vunnam, Amol Desai, Sriram Sankar. Hardware Remediation at Scale (IEEE/IFIP DSN Workshops, 2018) [https://research.facebook.com/publications/hardware-remediation-at-scale/](https://research.facebook.com/publications/hardware-remediation-at-scale/)

[2] Michael Isard. Autopilot: Automatic Data Center Management (ACM SIGOPS Operating Systems Review, 2007) [https://doi.org/10.1145/1243418.1243426](https://doi.org/10.1145/1243418.1243426)

[3] Luiz André Barroso, Urs Hölzle, Parthasarathy Ranganathan. The Datacenter as a Computer: Designing Warehouse-Scale Machines, Third Edition (Morgan & Claypool, 2018) [https://doi.org/10.2200/S00874ED3V01Y201809CAC046](https://doi.org/10.2200/S00874ED3V01Y201809CAC046)

[4] Bianca Schroeder, Garth A. Gibson. Disk Failures in the Real World: What Does an MTTF of 1,000,000 Hours Mean to You? (USENIX FAST, 2007) [https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)

[5] Eduardo Pinheiro, Wolf-Dietrich Weber, Luiz André Barroso. Failure Trends in a Large Disk Drive Population (USENIX FAST, 2007) [https://www.usenix.org/conference/fast-07/failure-trends-large-disk-drive-population](https://www.usenix.org/conference/fast-07/failure-trends-large-disk-drive-population)

[6] Wikipedia. M/M/∞ queue (accessed 2026) [https://en.wikipedia.org/wiki/M/M/%E2%88%9E_queue](https://en.wikipedia.org/wiki/M/M/%E2%88%9E_queue)

[7] Patrick Power. Making Facebook Self-Healing (Engineering at Meta, 2011) [https://engineering.fb.com/2011/09/15/data-center-engineering/making-facebook-self-healing/](https://engineering.fb.com/2011/09/15/data-center-engineering/making-facebook-self-healing/)

[8] Sebastien Levy, Randolph Yao, Youjiang Wu, Yingnong Dang, Peng Huang, et al. Predictive and Adaptive Failure Mitigation to Avert Production Cloud VM Interruptions (USENIX OSDI, 2020) [https://www.usenix.org/conference/osdi20/presentation/levy](https://www.usenix.org/conference/osdi20/presentation/levy)

[9] Kashi Venkatesh Vishwanath, Nachiappan Nagappan. Characterizing Cloud Computing Hardware Reliability (ACM SoCC, 2010) [https://doi.org/10.1145/1807128.1807161](https://doi.org/10.1145/1807128.1807161)

[10] Google Cloud. Live migration process during maintenance events (Compute Engine documentation) [https://cloud.google.com/compute/docs/instances/live-migration-process](https://cloud.google.com/compute/docs/instances/live-migration-process)

[11] Amazon Web Services. Instance retirement (Amazon EC2 User Guide) [https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/instance-retirement.html](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/instance-retirement.html)

[12] The Kubernetes Authors. Safely Drain a Node (Kubernetes documentation) [https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/](https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/)

[13] Romain Komorn. Making Facebook self-healing: Automating proactive rack maintenance (Engineering at Meta, 2016) [https://engineering.fb.com/2016/07/11/production-engineering/making-facebook-self-healing-automating-proactive-rack-maintenance/](https://engineering.fb.com/2016/07/11/production-engineering/making-facebook-self-healing-automating-proactive-rack-maintenance/)

[14] Wikimedia Foundation. Incidents/2019-02-13 cloudvps (Wikitech incident report, 2019) [https://wikitech.wikimedia.org/wiki/Incidents/2019-02-13_cloudvps](https://wikitech.wikimedia.org/wiki/Incidents/2019-02-13_cloudvps)

[15] Wikimedia Foundation. SRE/Dc-operations/Hardware Troubleshooting Runbook (Wikitech) [https://wikitech.wikimedia.org/wiki/SRE/Dc-operations/Hardware_Troubleshooting_Runbook](https://wikitech.wikimedia.org/wiki/SRE/Dc-operations/Hardware_Troubleshooting_Runbook)

[16] Wikimedia Foundation. Incidents/2020-02-24 esams (Wikitech incident report, 2020) [https://wikitech.wikimedia.org/wiki/Incidents/2020-02-24_esams](https://wikitech.wikimedia.org/wiki/Incidents/2020-02-24_esams)

[17] Wikipedia. Little's law (accessed 2026) [https://en.wikipedia.org/wiki/Little%27s_law](https://en.wikipedia.org/wiki/Little%27s_law)

[18] NIST/SEMATECH. e-Handbook of Statistical Methods, 1.3.6.6.19 Poisson Distribution [https://www.itl.nist.gov/div898/handbook/eda/section3/eda366j.htm](https://www.itl.nist.gov/div898/handbook/eda/section3/eda366j.htm)

[19] Craig C. Sherbrooke. METRIC: A Multi-Echelon Technique for Recoverable Item Control (RAND RM-5078-PR, 1966) [https://www.rand.org/pubs/research_memoranda/RM5078.html](https://www.rand.org/pubs/research_memoranda/RM5078.html)

[20] Andy Klein. CSI: Backblaze—Dissecting 3TB Drive Failure (Backblaze Blog, 2015-04-15) [https://www.backblaze.com/blog/3tb-hard-drive-failure/](https://www.backblaze.com/blog/3tb-hard-drive-failure/)

[21] Matthew Prince. Post mortem on the Cloudflare Control Plane and Analytics Outage (Cloudflare Blog, 2023-11-04) [https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)

[22] John Roach. Microsoft finds underwater datacenters are reliable, practical and use energy sustainably (Microsoft Source, 2020-09-14) [https://news.microsoft.com/source/features/sustainability/project-natick-underwater-datacenter/](https://news.microsoft.com/source/features/sustainability/project-natick-underwater-datacenter/)

[23] Wikimedia Foundation. Incidents/20141106-Labstore (Wikitech incident report, 2014) [https://wikitech.wikimedia.org/wiki/Incidents/20141106-Labstore](https://wikitech.wikimedia.org/wiki/Incidents/20141106-Labstore)

[24] Wikimedia Foundation. Incidents/2020-03-19 parsercache (Wikitech incident report, 2020) [https://wikitech.wikimedia.org/wiki/Incidents/2020-03-19_parsercache](https://wikitech.wikimedia.org/wiki/Incidents/2020-03-19_parsercache)

[25] Wikimedia Phabricator. T247787: investigate pc1008 for possible hardware issues / performance under high load (2020) [https://phabricator.wikimedia.org/T247787](https://phabricator.wikimedia.org/T247787)

---

上一篇：[FAC-14｜硬件机群｜上线前老化与验收测试：早期失效、压力测试矩阵与批次问题拦截](./14-burn-in-acceptance.md) · [目录](./README.md) · 下一篇：[FAC-16｜硬件机群｜固件与 BMC 机群管理：Redfish 与 IPMI、固件分批升级、固件缺陷与带外管理安全](./16-firmware-bmc-fleet.md)
