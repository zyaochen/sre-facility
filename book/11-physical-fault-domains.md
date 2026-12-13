# FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障

> **一句话**：可用区是云厂商对物理隔离的设计承诺。AWS 写明可用区彼此在 100 km 以内，Azure 写的是通常在 100 km 以内，但三家云都没有给出最小距离；可用区之下的楼、园区、变电站和光缆管道，用户通常看不到。按本篇的示意算例，两个故障域只要有 1% 的不可用来自同一个共因，两区同时停机的期望时间就变成独立假设下的 11 倍；三副本里有两个放进同一栋楼，丢失多数派的期望时间变成 334 倍。
>
> 🎯 **这篇文档解决什么问题**：物理故障域有四个反直觉现象。一是一栋楼出事，标着不同 zone 的资源一起停，Google Cloud europe-west9 一栋楼进水、起火后整楼停电，报告称之为多个可用区停机，79% 的区域 Persistent Disk（regional PD）卷在那栋楼里有一个副本；二是两条专线同时断，蒙特利尔两个边缘可用域共用一条管道，而备用路径此前的断纤一直没修；三是同名可用区不在同一个地方，`us-east-1a` 在两个 AWS 账号里可能指向不同的物理位置；四是副本数对了仍然丢多数派，三副本中有两个在同一栋楼。本篇先拆每一层共享什么，再逐字对照云厂商怎么写距离，然后用两组算术说明距离的上下限和共因的代价，最后用三起公开事故对照。
>
> 使用方式：第 1 章讲机柜、机房模块、楼、园区、可用区、区域各自共享什么；第 2 章对照 AWS、Azure、Google Cloud 对可用区的公开表述；第 3 章讲距离的两头，光速给上限，灾害足迹给下限；第 4 章是独立与共因的联合失效算术；第 5 章是 europe-west9、蒙特利尔、Cloudflare 三起公开事故与一个示意场景。值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **故障沿着物理共享件成批出现**：Google 对自家存储集群的统计里，37% 的节点故障属于至少两个节点一起坏的突发；10 个节点以上的突发中，只有 3% 的突发所涉节点全部分散在不同机柜上[[6]](https://www.usenix.org/legacy/event/osdi10/tech/full_papers/Ford.pdf)。Kubernetes 对拓扑标签的说明也承认这一点：同一个 zone 的节点可能共用一台交换机，同一个 region 的节点可能共用 UPS 或发电机[[10]](https://kubernetes.io/docs/reference/labels-annotations-taints/)。
- **可用区距离只有上限**：AWS 写的是可用区之间相距许多公里，彼此都在 100 km（60 英里）以内[[1]](https://aws.amazon.com/about-aws/global-infrastructure/regions_az/)；Azure 写的是通常相距数公里、通常在 100 km 以内，区间往返时延目标约 2 ms 以内[[3]](https://learn.microsoft.com/en-us/azure/reliability/availability-zones-overview)；Google Cloud 不给距离，只写区域有三个以上可用区、放在三个以上物理数据中心，斯德哥尔摩、大阪、蒙特利尔三个区域除外[[4]](https://docs.cloud.google.com/docs/geography-and-regions)。
- **距离的两头都能算**：单模光纤里光每公里往返 9.793 µs，100 km 光纤往返 0.979 ms，这给出同步复制距离的上限；按圆形灾害足迹的示意模型，半径 50 km 的事件击中一站时，有 87.3% 同时击中 10 km 外的另一站，这给出距离的下限。
- **共因比副本数更决定结果**：单区不可用度取 0.1%（示意），共因占比 β 从 0 升到 1%，两区同时停机从每年 0.53 分钟升到 5.77 分钟；β 超过 0.90% 就越过五个九。三副本里两个放进同一栋楼，丢失多数派从每年 1.58 分钟升到 525.6 分钟。
- **公开事故都停在汇合点上**：europe-west9 是一栋楼[[5]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)，蒙特利尔是一条第三方电缆井里的管道加一条没修的备路[[17]](https://status.cloud.google.com/incidents/ZQFpiLgvHB7a7Ua7o26T)，Cloudflare 是一面配线架[[19]](https://blog.cloudflare.com/cloudflare-dashboard-and-api-outage-on-april-15-2020/)。三起事故里，纸面上的两个故障域都在这一点合成了一个。

本篇是全书物理故障域维度的第三篇。[FAC-09](./09-fire-suppression.md) 讲一栋楼怎样被火整体带走，[FAC-10](./10-natural-hazards-siting.md) 讲外部灾害的概率与选址；本篇把视角拉高一层，回答两个机房、两栋楼、两个可用区之间到底隔多远、共享什么，以及共享件让独立性打多少折。供电链上 A/B 两路在哪里汇合见 [FAC-01](./01-power-chain.md) 第 3.3 节，单路检修期间的风险暴露见 [FAC-12](./12-facility-ops-human-error.md)。故障域与相关故障的通用方法在 [SRE-03](https://zyaochen.github.io/sre-runbook/03-failure-domains/)，网络设备层面的故障域在 [NET-06](https://zyaochen.github.io/sre-network/06-clos-topology/)，本篇只讲物理层的事实与算术。

![同一机柜的两台服务器，共享上面每一层的设施](assets/11-physical-fault-domains/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · 每层共享什么 | 两台机器、两个机房、两个可用区共用了哪些会坏的东西 | 机柜电源与交换机、楼的消防断电、园区变电站、区域电网 | 资产拓扑、单线图、Tier 标准 |
| 第 2 章 · 云厂商原文 | 可用区到底隔多远，同名可用区是不是同一个地方 | 距离上限、数据中心数量、逻辑名与物理位置映射 | `describe-availability-zones`、`az account list-locations` |
| 第 3 章 · 距离的两头 | 拉多远时延还能接受，拉多近会被同一场灾害带走 | 光纤群速度、路由系数、圆形灾害足迹 | `calc/11.py`、光缆路由图 |
| 第 4 章 · 共因算术 | 1% 的共因让联合失效变多少，副本摆错代价多大 | β 因子拆分、三楼多数派、光缆共用段 | `calc/11.py` |
| 第 5 章 · 公开事故 | 真实事故里共因藏在哪 | 整楼停电、共用管道、单面配线架 | 官方复盘 |
| 第 6 章 · Runbook | 日常查什么，怎样证明两个故障域真的独立 | 12 项检查与量化阈值 | 云 API、K8s 标签、设施文档 |

## 第 1 章 · 每层共享什么：从机柜到区域，共享件逐层增加

故障域的边界画在共享件上，而共享件的清单比云 API 暴露的标签长得多。同一机柜里的两台服务器共用机柜 PDU 和柜顶交换机，也共用它们上面的机房模块、楼、园区和区域里的一切；往上每走一层，共享件少一批，剩下的才是两个故障域之间真正的耦合。

### 1.1 机柜与机房模块：故障按柜成批出现

Ford 等人统计 Google 数十个存储集群的节点不可用事件，把时间上挨得很近的故障归为一次突发。结果是 37% 的故障属于至少两个节点的突发；对 10 个节点以上的突发，只有 3% 的突发所涉节点全部落在互不相同的机柜上[[6]](https://www.usenix.org/legacy/event/osdi10/tech/full_papers/Ford.pdf)。论文还定义了机柜亲和度（随机突发的期望值为 0.5，越接近 1 越集中在少数机柜），超过 20 个节点的突发亲和度都大于 0.7，超过 40 个节点的至少 0.9；作者的结论是，与机柜、网络交换机和供电域相关的问题是相关故障的常见原因[[6]](https://www.usenix.org/legacy/event/osdi10/tech/full_papers/Ford.pdf)。同一段里有一句常被漏读：一些高亲和度的突发并不覆盖整个机柜，也不是供电或网络引起的，可能来自一批有问题的部件、新版存储程序或内核，它们的安装与机柜只是弱相关[[6]](https://www.usenix.org/legacy/event/osdi10/tech/full_papers/Ford.pdf)。批次与固件这类共因见 [FAC-13](./13-hardware-failure-rates.md) 与 [FAC-16](./16-firmware-bmc-fleet.md)。

云厂商在这一层给用户的抽象是故障域。Azure 可用性集的文档把故障域定义为共用电源和网络交换机的一组虚拟机，一个可用性集最多 3 个故障域；同一页也写明可用性集仍会受某些共享基础设施故障影响，例如数据中心级的网络中断，这类故障可能同时影响多个故障域[[7]](https://learn.microsoft.com/en-us/azure/virtual-machines/availability-set-overview)。Google Cloud 对部分实例公开四级物理拓扑 `physicalHostTopology`：cluster 可跨多个 block，block 是一组主机，subBlock 是 block 内同一个物理机箱里的主机，host 是物理服务器；只有特定 GPU 与 HPC 机型、使用紧凑放置策略或特定托管实例组的实例才返回完整的四级值[[8]](https://docs.cloud.google.com/compute/docs/instances/view-instance-topology)。

机柜往上是机房模块（data hall）。一个模块通常由一套 UPS 系统、一组配电柜、一段冷冻水支路和一个气体灭火分区服务，模块内的 A/B 两路在单线图上常有交汇点（[FAC-01](./01-power-chain.md) 第 3.3 节列了几种）。[FAC-04](./04-tier-availability-math.md) 第 5.2 节的 Google Cloud europe-west3-c 事故里，一台 PDU 电弧同时伤及供电与制冷，就是同一模块内两类设施的耦合。

### 1.2 楼：消防断电、电池室和配线架按楼共享

Uptime Institute 的 Tier 标准到 Tier IV 才要求分隔：互补的系统和配电路径在物理上相互隔离，防止任何单一事件同时影响两套系统或两条路径；承担通信分界点的关键设备在 Tier IV 也要满足分隔要求[[9]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。分隔做得再好，楼本身仍是一个单元，有三样东西按楼共享。

- **消防断电**：消防员射水前要断电，命令下给整栋楼。europe-west9 的 23:04 停电就是消防指挥官对区域三栋楼之一下达的紧急停电命令[[5]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)；OVH 斯特拉斯堡和板桥数据中心的整楼停电过程见 [FAC-09](./09-fire-suppression.md) 第 4.2、5.1、5.2 节。
- **楼上和隔壁的设施**：europe-west9 的漏水起于设施内一处非 Google 的区域，发生在 europe-west9-a 上方的二层，再进入 UPS 室[[5]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)。多租户、多楼层的建筑里，租户看不到楼上管道属于谁。
- **进线室与配线架**：两家运营商的光缆从不同方向进楼，往往在同一个进线室、同一个配线架上端接。第 5.3 节的 Cloudflare 事故就停在这一层。

### 1.3 园区与可用区：变电站、给水、管道与人

Tier 标准把园区外来的服务一律当作市政设施：电力、市政给水、天然气、区域供冷都不被视为可靠供应，不计入 Tier 要求；使用市政设施时，关键系统要能自动发现失去该服务并切到现场系统，现场系统接手供应后，其余系统要能自动重启[[9]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)。按这个口径，同一园区、同一座上级变电站下的几栋楼，在市电层面本来就是一个故障域，靠每栋楼各自的柴发和 UPS 把它拆开。

问题在于，同一个上游事件会同时考验每一栋楼的切换。2016 年 6 月 4 日晚（美国太平洋时间，悉尼当地已是 6 月 5 日），恶劣天气让悉尼一座区域变电站失电，AWS 多座设施同时失去市电；其中一座设施的冗余没有按设计工作，同一可用区内大量实例失电[[11]](https://aws.amazon.com/message/4372T8/)。DRUPS 倒灌耗尽的机制见 [FAC-04](./04-tier-availability-math.md) 第 5.1 节；放在本篇的视角里，这座变电站是多座设施的共同上游，同一次长电压暂降同时考验每座设施的切换；没接上的那一座里是多套 DRUPS 一起失效（复盘称之为相关的供电线路故障），带走了一个可用区的一部分。

AWS 的设计原文针对的正是这一层：可用区之间不共享发电机和冷却设备这类公共故障点，设计上由不同的变电站供电；同一区域内各可用区的服务部署在时间上错开，避免相关故障[[2]](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/availability-zones.html)。Azure 同样写明，目标是每次只在一个可用区内部署服务更新[[3]](https://learn.microsoft.com/en-us/azure/reliability/availability-zones-overview)。后一条说明可用区的边界也画在人和流程上：同一个运维班组、同一份 MOP、同一个变更窗口，同样是共享件，这部分在 [FAC-12](./12-facility-ops-human-error.md) 展开。

自建机房时，zone 标签写的是什么由自己决定。Kubernetes 对 `topology.kubernetes.io/zone` 的说明是：zone 是一个逻辑故障域，常见性质是区内时延很低、区内流量免费、与其他 zone 故障独立，例如同一 zone 的节点可能共用一台交换机，不同 zone 的节点不应如此；region 的例子是同一 region 的节点可能共用供电设施（例如 UPS 或发电机）[[10]](https://kubernetes.io/docs/reference/labels-annotations-taints/)。把两个机房模块分别标成 zone-a 和 zone-b，调度器就会把它们当作独立故障域来分散副本，至于它们是否共用一套冷冻水环路，标签里没有任何信息。

### 1.4 区域：电网和天气

区域这一层的共享件是电网和天气。2025 年 4 月 28 日 12:33（欧洲中部夏令时），西班牙与葡萄牙本土电力系统全部停电，法国西南靠近西班牙边境的一小片区域也有短暂扰动[[12]](https://www.entsoe.eu/publications/blackout/28-april-2025-iberian-blackout/)。在这种事件里，同一电网内所有园区、所有可用区同时转到现场柴发，此时比的是燃料储备、补给路线和每一套切换设备的成功率（[FAC-02](./02-ups-generator.md)）。天气的例子在 [FAC-06](./06-chillers-heatwave.md) 第 5.1 节：2022 年 7 月 19 日伦敦热浪，Google Cloud 与 Oracle Cloud 同一天因冷源失效执行保护性关电。

没有可用区的区域，区域就是一组机房。2018 年 9 月 4 日的雷暴让 Azure South Central US 一带市电出现电压暂降与暂升，冷却系统受到影响，关键硬件进入有序关机，VSTS 在该区域的全部服务单元停机，恢复全部服务用了 21 小时以上，复盘写明该区域当时还没有可用区[[13]](https://devblogs.microsoft.com/devopsservice/postmortem-vsts-4-september-2018/)；完整经过见 [FAC-10](./10-natural-hazards-siting.md) 第 5.2 节。电网层面的另一个例子是同篇第 5.3 节的 2018 年北海道全域停电：石狩数据中心靠自备柴发运行，非常用发电机的启停控制回路故障、发电机没有自动启动，部分 UPS 电池耗尽，石狩第 2 区一部分专用服务器中断约 4 个半小时；燃料补给得到石狩市和经济产业省等协助。

![每一层都有公开事故证明共享件会一起坏](assets/11-physical-fault-domains/fig-02.svg)

上表的六个事例对应六个层级：≥10 节点突发仅 3% 分散在不同机柜来自 Ford 等人的统计，PDU 电弧是 europe-west3-c，一栋楼停电让多个 zone 停机是 europe-west9，变电站失电是 AWS 悉尼，两个边缘可用域共用一条管道是蒙特利尔，2025-04-28 是伊比利亚停电。最右一列是用户能查到的物理标识，楼和园区这两层通常查不到。

## 第 2 章 · 云厂商怎样描述可用区：只给上限，不给下限

三家云的公开文档都没有给出可用区之间的最小距离；AWS 给了 100 km 的上限，Azure 写的是通常在 100 km 以内，Google Cloud 连上限也没给。下面逐家摘原文，避免二手转述把「通常」写成「保证」。

### 2.1 AWS：许多公里，100 km 以内，不同变电站

AWS 全球基础设施页面的原文是：每个区域至少包含三个相互隔离、物理分离的可用区；可用区之间相隔有意义的距离，达许多公里，但彼此都在 100 km（60 英里）以内；每个可用区有独立的供电、冷却和物理安防，可用区之间通过冗余的超低时延网络连接，性能足以做同步复制[[1]](https://aws.amazon.com/about-aws/global-infrastructure/regions_az/)。

故障隔离白皮书写得更具体：可用区是一个或多个独立的数据中心；可用区之间相距有意义的距离，最远约 100 km，用来防止相关故障，同时近到可以用个位数毫秒的时延做同步复制；设计上要避免公用电力、断水、光纤隔离、地震、火灾、龙卷风或洪水这类共同命运场景同时影响多个可用区；发电机和冷却设备不跨可用区共享，并设计为由不同的变电站供电[[2]](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/availability-zones.html)。这段话把第 1 章园区层的共享件逐项排除了，排除的方式是设计目标；文档没有公开每个可用区实际接在哪座变电站上。

### 2.2 Azure：通常数公里，通常 100 km 以内，往返约 2 ms

Azure 的原文用了两个「通常」：可用区通常相隔数公里，通常彼此在 100 km 以内，这样既有低时延连接，又能降低本地停电或天气事件同时影响多个可用区的可能[[3]](https://learn.microsoft.com/en-us/azure/reliability/availability-zones-overview)。同一页写明可用区是一个或多个物理分离的数据中心的逻辑分组，有的可用区只有一个数据中心，有的有多个；选址时按脆弱性风险评估，识别数据中心自身的风险，也考虑可用区之间的共享风险。区间网络的目标是往返时延低于约 2 ms，这个目标指网络链路本身，具体协议和跳数下实测会不同[[3]](https://learn.microsoft.com/en-us/azure/reliability/availability-zones-overview)。

### 2.3 Google Cloud：三个以上数据中心，三个区域例外

Google Cloud 不给距离，给的是数据中心数量：一个区域由三个或更多可用区组成，放在三个或更多物理数据中心里；斯德哥尔摩、大阪和蒙特利尔三个区域的三个可用区放在一到两个物理数据中心里，正在扩展到至少三个[[4]](https://docs.cloud.google.com/docs/geography-and-regions)。同一页建议把一个可用区视为区域内的单一故障域[[4]](https://docs.cloud.google.com/docs/geography-and-regions)。

这句例外可以推出一个确定的结论：三个可用区放进最多两个数据中心，按抽屉原理至少有两个可用区在同一个数据中心里（推断，文档没有写明是哪两个）。在这三个区域，跨三个可用区部署能防住单个集群或单个机房模块的故障，未必能防住一栋楼的消防停电。蒙特利尔也是第 5.2 节 Interconnect 事故所在的城市。

![公开文档只给可用区距离上限，不给下限](assets/11-physical-fault-domains/fig-03.svg)

### 2.4 同名不同址：逻辑名与物理位置的映射

两个团队各自在自己的账号里选了「1a」和「1b」做主备，物理上可能落在同一个可用区。AWS 早年为了避免客户都挤在每个区域的第一个可用区，对每个账号独立映射可用区名称，`us-east-1a` 在两个账号里可能不是同一个物理位置；美东（弗吉尼亚北部）、美西（北加州）、美西（俄勒冈）、新加坡、悉尼、东京、爱尔兰、圣保罗和 GovCloud（美西）这 9 个区域，2025 年 11 月之前创建的账号仍是独立映射。跨账号对齐要用 AZ ID，例如 `use1-az1` 在每个账号里都指同一个物理位置[[14]](https://docs.aws.amazon.com/global-infrastructure/latest/regions/az-ids.html)：

```bash
aws ec2 describe-availability-zones --region us-east-1 \
  --query "AvailabilityZones[].{Name:ZoneName,ID:ZoneId}" --output table
# 两个账号各跑一次，按 ID 列对齐，不按 Name 列
```

Azure 的做法类似：每个数据中心属于一个物理可用区，物理可用区按订阅映射到逻辑编号，映射在订阅创建时自动分配，不同订阅可能不同；查看用 `az account list-locations` 读 `availabilityZoneMappings`，跨订阅对比用 Check Zone Peers API[[3]](https://learn.microsoft.com/en-us/azure/reliability/availability-zones-overview)：

```bash
az account list-locations \
  --query "[?availabilityZoneMappings].{name:name, map:availabilityZoneMappings}" -o json
# 每项是 logicalZone 与 physicalZone 的对应，两个订阅分别导出后比对
```

放在物理故障域里看，这件事只有一个含义：容灾设计文档里写的可用区，写物理标识（AZ ID 或 physicalZone），不写逻辑名。

## 第 3 章 · 距离的两头：近了共因，远了光速

两个故障域拉开距离，是为了让一场灾害、一次停电只覆盖其中一个；距离又不能太远，否则同步复制的时延撑不住。这两头都能算，算出来的区间和云厂商写的数公里到 100 km 大体相容，下限随灾害尺度变化。

### 3.1 光速给出上限

光在单模光纤里的速度由群折射率决定。Corning SMF-28e（符合 ITU-T G.652.D）的产品手册给出有效群折射率在 1310 nm 为 1.4677，1550 nm 为 1.4682[[15]](https://www.tlc.unipr.it/cucinotta/cfa/datasheet_SMF28e.pdf)，本篇取 1.468：

$$v = \frac{c}{n} = \frac{299{,}792.458}{1.468} = 204{,}218.3\ \text{km/s}$$

单程每公里 4.897 µs，往返每公里 9.793 µs，100 km 光纤往返 0.979 ms。光缆不走直线，沿道路、铁路和既有管道敷设，用路由系数 $`k`$ 把直线距离换成光纤长度；再加上光传输设备、交换机和主机协议栈的固定开销（示意取 0.2 ms）：

$$\text{RTT} = 2\,k\,d\,\frac{n}{c} + 0.2\ \text{ms}$$

| 直线距离 | $`k = 1.0`$ | $`k = 1.5`$ | $`k = 2.0`$ |
|---|---|---|---|
| 0 km | 0.20 ms | 0.20 ms | 0.20 ms |
| 10 km | 0.30 ms | 0.35 ms | 0.40 ms |
| 25 km | 0.44 ms | 0.57 ms | 0.69 ms |
| 50 km | 0.69 ms | 0.93 ms | 1.18 ms |
| 75 km | 0.93 ms | 1.30 ms | 1.67 ms |
| 100 km | 1.18 ms | 1.67 ms | 2.16 ms |
| 150 km | 1.67 ms | 2.40 ms | 3.14 ms |

![光缆绕路 1.5 倍时，100 km 的往返时延到 1.67 ms](assets/11-physical-fault-domains/fig-04.svg)

反过来，以 Azure 写的约 2 ms 往返为预算，扣掉 0.2 ms 开销后，路由系数 1.0、1.5、2.0 对应的最大直线距离是 183.8 km、122.5 km、91.9 km；预算收紧到 1 ms、路由系数 1.5 时只剩 54.5 km。100 km 的上限和这组数字是一致的，它给光缆绕路和设备开销留了余量。路由系数与开销都是示意参数，实际值以光缆路由图和实测 RTT 为准；同步复制、多数派写入在这个时延下的吞吐和尾延迟见 [NET-12](https://zyaochen.github.io/sre-network/12-multi-dc-ha/)，光层与专线见 [NET-10](https://zyaochen.github.io/sre-network/10-dci-backbone-srv6/)。

### 3.2 灾害足迹给出下限

下限来自灾害的空间尺度。用一个最简单的几何模型（示意）：一次事件影响一个半径为 $`R`$ 的圆，圆心在大范围内均匀落点；两站相距 $`d`$。事件击中 A 站，等价于圆心落在以 A 为心、半径 $`R`$ 的圆里；同时击中 B 站，等价于圆心落在两个圆的重叠透镜里。击中 A 的事件中同时击中 B 的比例为：

$$q(d, R) = \frac{2}{\pi}\left(\arccos x - x\sqrt{1 - x^2}\right),\qquad x = \frac{d}{2R}$$

$`d \ge 2R`$ 时 $`q = 0`$。三种半径的结果（`python3 calc/11.py` 第 2 段）：

| 两站距离 | $`R = 5`$ km | $`R = 25`$ km | $`R = 50`$ km |
|---|---|---|---|
| 1 km | 87.3% | 97.5% | 98.7% |
| 2 km | 74.7% | 94.9% | 97.5% |
| 5 km | 39.1% | 87.3% | 93.6% |
| 10 km | 0 | 74.7% | 87.3% |
| 20 km | 0 | 50.5% | 74.7% |
| 50 km | 0 | 0 | 39.1% |
| 100 km | 0 | 0 | 0 |

![半径 50 km 的灾害，87.3% 会同时波及 10 km 外的另一站](assets/11-physical-fault-domains/fig-05.svg)

读法有两条。第一，$`q`$ 只取决于 $`d/R`$：对 5 km 尺度的局地事件（一处内涝、一座变电站的供电片区），10 km 就够；对 50 km 尺度的风暴，10 km 外的另一站有 87.3% 的概率一起中招，要拉到 100 km 才分开。第二，$`q`$ 是这一类灾害贡献给两站的共因占比 β 的上界，可以直接代入第 4 章的公式。

这个模型有明显的局限：洪水沿河道走，地震沿断层走，电网事件沿电网拓扑走。伊比利亚停电覆盖的是两国本土整个电力系统[[12]](https://www.entsoe.eu/publications/blackout/28-april-2025-iberian-blackout/)，和两站相距多少公里关系不大。各类外部灾害的重现期与选址取舍在 [FAC-10](./10-natural-hazards-siting.md)，本节只说明一件事：一个距离数字只对一类尺度的灾害有意义。

### 3.3 距离买不到的独立性

有三类共享件不随距离减弱。

- **光缆走廊**：长途光缆沿道路和铁路的路权敷设，不同运营商挤在同一条管道里。InterTubes 研究用运营商光缆图和公共路权记录重建美国长途光纤网，得到 273 个节点、2,411 条链路和 542 条管道，其中 486 条被至少两家运营商共用；按比例，89.67%、63.28% 和 53.50% 的管道分别被至少两家、三家、四家主要运营商共用[[16]](https://conferences.sigcomm.org/sigcomm/2015/pdf/papers/p565.pdf)。两个可用区之间买了两家运营商的专线，物理上可能在同一条沟里。
- **电网**：两个园区接在不同的变电站上，上面仍是同一个电网，第 1.4 节已经说过。
- **人与流程**：同一个设施运维团队、同一份维护规程和同一套监控系统，在距离上没有尺度。AWS 与 Azure 都把分批变更写进可用区的说明里[[2]](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/availability-zones.html)[[3]](https://learn.microsoft.com/en-us/azure/reliability/availability-zones-overview)，原因就在这里。

## 第 4 章 · 相关故障的算术：独立与共因

独立假设下的联合失效概率是单点概率的平方，所以小得惊人；只要拿出一小部分概率给共因，平方项就不再重要，结果由共因那一项决定。

### 4.1 两区主备：β 因子拆分

设每个可用区的不可用度为 $`u`$（示意取 0.1%，即每年 525.6 分钟、8.76 小时）。把它拆成两部分：占比 $`\beta`$ 的部分来自同时打倒两区的共因（同一座变电站、同一个园区、同一条管道），其余 $`(1-\beta)u`$ 各区独立。两类冲击相互独立时，两区同时不可用的概率为：

$$U_{\text{both}} = \beta u + (1 - \beta u)\,\big((1-\beta)u\big)^2$$

$`\beta = 0`$ 时退化为 $`u^2 = 10^{-6}`$，每年 0.53 分钟。

| 共因占比 β | 两区同时停机（分钟/年） | 相对完全独立 | 共因在其中的占比 |
|---|---|---|---|
| 0 | 0.53 | 1.0 倍 | 0 |
| 0.5% | 3.15 | 6.0 倍 | 83.5% |
| 1% | 5.77 | 11.0 倍 | 91.1% |
| 2% | 11.02 | 21.0 倍 | 95.4% |
| 5% | 26.75 | 50.9 倍 | 98.2% |
| 10% | 52.99 | 100.8 倍 | 99.2% |

![共因只占 1%，两区同时停机就变成独立时的 11 倍](assets/11-physical-fault-domains/fig-06.svg)

β 为 1% 时，两区同时停机的 5.77 分钟里有 91.1% 来自共因；β 超过 0.90%，联合不可用度就越过五个九（每年 5.26 分钟）。一个可用区每年 8.76 小时的不可用里，只要有 5 分钟出自和另一区共用的东西，β 就接近 1%。

这组数字说明了第 3 章的用处：拉开距离、换变电站、分开管道，都是在压 β；第二个、第三个副本压的是平方项，而 β 大于 0.5% 以后，平方项只占不到两成。同样的方法在 SRE-RunBook 的 [SRE-03](https://zyaochen.github.io/sre-runbook/03-failure-domains/) 第 2.2 节有一个按副本数展开的算例。

### 4.2 三楼多数派与副本摆放

Raft、Paxos、Spanner 这类多数派系统通常把三个副本放进三个故障域，丢两个才丢多数派。设每栋楼不可用度 $`u = 0.1\%`$（示意），三楼各放一个副本、完全独立时：

$$P_{\text{lose}} = 3u^2 - 2u^3 = 2.998 \times 10^{-6}$$

即每年 1.58 分钟。再加一个占比 1% 的区域共因（例如电网事件同时打倒三栋楼），升到每年 6.80 分钟。

如果三个副本中有两个放在同一栋楼 X，第三个在楼 Y：X 一停就丢两个副本，多数派立即丢失；X 正常时，X 里的两个副本自己就构成多数。丢多数派的概率就等于 X 的不可用度 $`u`$，每年 525.6 分钟，是正确摆放的 334 倍。副本数、协议、仲裁规则都没变，变的只是摆放。

![两个副本放进同一栋楼，多数派停机时间变成 334 倍](assets/11-physical-fault-domains/fig-07.svg)

这个情形在公开事故里出现过。europe-west9 的事故报告写明，区域 Spanner 本应在区域的三栋楼里各有一个副本，实际上三个副本中有两个在被停电的那栋楼里的两个不同集群上[[5]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)。两个集群在调度器看来是两个故障域，在消防指挥官看来是一栋楼。副本摆放怎样写成可检查的规则见 [SRE-14](https://zyaochen.github.io/sre-runbook/14-data-plane-ha/)。

### 4.3 光缆的共用段与未修的备路

光缆是共因最常藏身的地方，算术和 4.1 节相同，只是参数换成断纤率和修复时间。示意参数：一条城域路由每年断纤 2 次、每次修 12 小时，不可用度为 $`2 \times 12 / 8760 = 2.740 \times 10^{-3}`$，每年 1440 分钟；两条完全分离的路由同时中断，每年 3.95 分钟。

如果两条路由在一座桥、一个人井或一个电缆井里共用一小段，这一段的断纤率即使只有单条路由的十分之一（每年 0.2 次、每次 12 小时），它自己就贡献每年 144.0 分钟的同时中断，两条路由合计每年 147.94 分钟，是完全分离时的 37.5 倍。

另一种退化发生在时间上：一条路由断了没修，冗余就降成单路。主路由每年断 2 次时，备路未修期间主路也被切断的概率为 $`1 - e^{-\lambda T}`$：未修 1 天为 0.55%，7 天为 3.76%，30 天为 15.16%，90 天为 38.93%。第 5.2 节的蒙特利尔事故之后，Google 把区域内多个域同时失去冗余列为最高修复优先级，目标是 24 小时恢复[[17]](https://status.cloud.google.com/incidents/ZQFpiLgvHB7a7Ua7o26T)，对应这里 1 天、0.55% 的那一档。

### 4.4 β 从哪里来

上面的 β 都是示意值。实际估计 β 有两个来源：一是自己的事件记录，按「这次同时坏了几个故障域」统计，而不只统计单个故障域的不可用时间，Ford 等人的突发聚类就是这种做法[[6]](https://www.usenix.org/legacy/event/osdi10/tech/full_papers/Ford.pdf)；二是共享件清单，第 1 章每一层列出的共享件，每一项都对应 β 的一部分。前者给出历史上发生过的，后者给出还没发生的。两者都缺时，第 3.2 节的几何模型至少能给出某一类灾害的上界。

## 第 5 章 · 典型故障与公开事故：共因让多个故障域一起坏

三起公开事故分别停在楼、管道和配线架上，对应第 1 章的三个层级。本书其他篇已有完整复盘的事故只在这里点一句：AWS 悉尼 2016 年一座变电站失电波及多座设施（[FAC-04](./04-tier-availability-math.md) 第 5.1 节），Google Cloud europe-west3-c 2024 年一台 PDU 电弧同时伤及供电与制冷（[FAC-04](./04-tier-availability-math.md) 第 5.2 节），OVH 斯特拉斯堡 2021 年的火从 SBG2 蔓延到同园区相邻建筑、板桥数据中心 2022 年的火让同楼的运维工具一起停摆（[FAC-09](./09-fire-suppression.md) 第 5.1、5.2 节）。另有一起共享件直接让两套 UPS 同时离线的事故：Cologix MIN1 2026 年业主控制的共享电气间里，一条遗留的远程 EPO 回路同时接到两套 UPS（[FAC-12](./12-facility-ops-human-error.md) 第 5.3 节）。

### 5.1 【公开事故】Google Cloud europe-west9（2023-04-25）：一栋楼进水起火，整楼停电让多个 zone 停机

背景。europe-west9（巴黎）区域由三栋楼组成，各自有独立的冷却、供电和网络[[5]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)。4 月 27 日的状态更新概括为：一个数据中心进水导致多集群故障，进而导致多个可用区停机[[5]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)。

时间线（美国太平洋时间，括号内为距漏水开始的分钟数，按报告时刻复算）[[5]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)：

- 04-25 16:46：europe-west9-a 上方二层开始漏水，水源在设施内非 Google 的区域，随后进入一间 UPS 室；17:31（+45）工程师收到告警；
- 18:37（+111）：决定预防性关闭 europe-west9-a 一个集群的全部设备，19:42 完成，该区 58% 的计算实例和 55% 的 PD 卷下线；
- 19:14（+148）：楼内发现烟雾，19:45 报警，20:00 消防到场接管现场；20:08 工程师获知电池室进水起火；
- 22:45（+359）：楼内消防系统的供水用尽；
- 23:04（+378）：消防指挥官下令，三栋楼之一开始紧急停电，23:29（+403）完全断电；区域 Spanner 失去多数派，全球扇出类 API 和控制台操作开始失败；
- 恢复阶段：04-26 04:11 电池室火灾报告扑灭；12:47（+1201）区域 Spanner 恢复多数派；20:00 事件结束，受漏水和烟雾波及的集群此后经数日清洁、分批上电后退役。控制台、IAM、Compute Engine 各段的恢复时间拆分见 SRE-RunBook 的 [SRE-11](https://zyaochen.github.io/sre-runbook/11-dr-objectives/)，本篇只看物理层。

![整楼停电 13 小时 43 分后，区域 Spanner 才恢复多数派](assets/11-physical-fault-domains/fig-08.svg)

机制。这栋楼对上层系统是三个不同的东西：对 Compute Engine 是 europe-west9-a 的集群，对区域 Spanner 是三副本中的两个，对区域 PD 是 79% 卷的一个副本所在地[[5]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)。漏水本身只直接影响一个集群，工程师也只关了这一个集群；把范围扩大到整栋楼的是火和消防命令，这一步不在运维方控制之内。从整楼停电到 Spanner 恢复多数派用了 13 小时 43 分。报告还写明扑灭电池室的火用了近 16 小时，拖慢了受影响建筑的恢复；时间线里 04:11 是电池室火灾报告扑灭，同一报告又写明火场直到 4 月 26 日 11:00 仍有复燃风险，从 19:14 发现烟雾算到 11:00 约 15 小时 46 分，与「近 16 小时」相符[[5]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)。

物理层的整改有三条：对所有承载 Google Cloud 的数据中心做进水风险分析；评估在多层建筑中所有 Google 空间加装接水盘；把这次的经验写进火灾与水浸恢复手册[[5]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)。软件层的整改（逐区域审计 Spanner 副本摆放、IAM 在 15 分钟内同步过期策略、PD 启动并行化）以及这次事故的恢复时间拆分，在 SRE-RunBook 的 [SRE-11](https://zyaochen.github.io/sre-runbook/11-dr-objectives/) 与 [SRE-14](https://zyaochen.github.io/sre-runbook/14-data-plane-ha/) 有完整讨论。对物理故障域来说，这起事故给出的口径是：楼是比集群和可用区标签更硬的边界，消防断电按楼执行。

### 5.2 【公开事故】Google Cloud Interconnect 蒙特利尔（2023-08-14）：两个边缘可用域只剩一条共用光缆

背景。Cloud Interconnect 在每个城市有两个独立的维护域，叫边缘可用域（edge availability domain），命名为 zone1 和 zone2；文档写明的隔离是计划维护层面的：同一城市的两个域不会同时停机维护[[18]](https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/terminology)。客户在两个域各拉一条连接，就得到文档意义上的冗余。

事实（美国太平洋时间）[[17]](https://status.cloud.google.com/incidents/ZQFpiLgvHB7a7Ua7o26T)：

- 2023-08-14 16:11 起，蒙特利尔（northamerica-northeast1）的 `yul-zone1-1944` 与 `yul-zone2-1944` 两个边缘可用域同时中断，蒙特利尔使用 Cloud Interconnect 的客户全部不可用；区域本身仍可通过蒙特利尔以外的 Interconnect 访问；
- 两个域按全冗余设计，光纤路径经过核验，全程物理分离；但此前的断纤一直没有修复，原因是系统里的光纤记录按未来的迁移计划提前改掉了，两个域实际上只剩一条可用的物理路径；
- 根因是一个地下、归第三方所有的电缆井起火，烧坏街面下一条较大的租用光缆，这条光缆用于提供可用域间的连通，也是通往两个域仅剩的那条物理路径；
- zone1 在 08-15 01:06 恢复，中断 8 小时 55 分；zone2 在 08-15 11:22 恢复，中断 19 小时 11 分；两域完全恢复冗余在 08-16 14:55，距开始 46 小时 44 分（本篇复算）。

机制。两个域在维护上隔离，设计上也有物理分离的光纤路径；备路断了没修之后，两个域在物理上只剩一条共用的光缆，而这条光缆穿过一个别人的电缆井。第 4.3 节的两种退化在这里叠在一起：未修的备路把冗余降成了单路，仅剩的那一路又由两个域共用。整改项对应这两点：迁移完成之后才允许改光纤记录；区域内多个域同时失去冗余按最高优先级修复，目标 24 小时；把所有域迁到双活链路，使任何单点故障都不能影响一个边缘可用域[[17]](https://status.cloud.google.com/incidents/ZQFpiLgvHB7a7Ua7o26T)。

### 5.3 【公开事故】Cloudflare（2020-04-15）：多家运营商的线路汇于一面配线架

事实（UTC）[[19]](https://blog.cloudflare.com/cloudflare-dashboard-and-api-outage-on-april-15-2020/)：

- 一个核心数据中心计划退役旧设备，技术员按指令拆掉一个机柜里的全部设备；这个机柜里还有一面配线架，承载这个数据中心通往其他 Cloudflare 数据中心的全部外部连接；
- 在约三分钟里，技术员把这面配线架上的线缆也拔掉了；这个数据中心承载 Cloudflare 的主控制面和数据库，失去连接后控制台和 API 立即不可用，边缘网络照常运行；
- 15:31 开始，19:52 控制台与 API 恢复，持续 261 分钟（本篇复算）；20:31 恢复完全冗余的连接；
- 处置期间每 20 分钟决定一次是切到灾备还是继续恢复连接。

机制。复盘的原话是：外部连接用了不同的运营商、通往不同的数据中心，但所有连接都经过同一面配线架，形成了单一物理故障点[[19]](https://blog.cloudflare.com/cloudflare-dashboard-and-api-outage-on-april-15-2020/)。运营商分离、对端分离都做到了，汇合点落在楼内最后几米。整改是把连接分散到设施的不同位置，给关键线缆和配线架加标识，并在技术员的作业指令里写明哪些线不能碰[[19]](https://blog.cloudflare.com/cloudflare-dashboard-and-api-outage-on-april-15-2020/)，后两条属于 [FAC-12](./12-facility-ops-human-error.md) 讲的 MOP 范围。

![两条独立路径，常在一处管道或一面配线架汇合](assets/11-physical-fault-domains/fig-09.svg)

上图把三起事故和第 3.3、4.3 节的数据放在一起：长途管道一支来自 InterTubes 的 542 条管道与 89.67%；电缆井一支是蒙特利尔两个域的 8 h 55 min 与 19 h 11 min；未修备路一支是第 4.3 节的 30 天 15.16% 与 24 小时 0.55%；配线架一支是 Cloudflare 的 261 分钟。

### 5.4 【示意】两个自建「可用区」共用一座上级变电站

以下为按机制构造的示意场景，数字为算例。

一个团队在同城自建两个机房，直线相距 10 km，标成 zone-a 和 zone-b，数据库主备同步复制。按第 3.1 节，路由系数 1.5 时往返 0.35 ms，同步复制几乎无感。两个机房分别向供电公司报装，单线图上看是两路独立市电。

验收时没有核对的是上一级：两个机房的进线来自同一座变电站的两段母线。一次上游线路故障让这座变电站长时间电压暂降，两个机房同时切柴发。zone-a 切换成功；zone-b 一台 ATS 拒动（机制见 [FAC-02](./02-ups-generator.md)），UPS 后备耗尽后半个机房掉电，主库所在的那一列在其中。主库要切到 zone-a，但仲裁节点也放在 zone-b 掉电的那一半里，自动切换缺少多数派，只能等人工确认。

放进第 4.1 节的公式：假设每个机房一年 8.76 小时不可用，其中 5% 来自这座共同的变电站，两区同时停机的期望从每年 0.53 分钟升到 26.75 分钟，是 50.9 倍。整改按 β 的来源排序：先查清两路进线的上级变电站，能换到不同变电站的优先换；换不了，就把这个 β 写进容灾设计，把仲裁节点和第三个副本放到另一个供电片区，即使它离得更远、复制要改成异步。

## 第 6 章 · Runbook：证明两个故障域真的独立

- [ ] **物理可用区标识**：AWS 各账号执行 `aws ec2 describe-availability-zones --query "AvailabilityZones[].{Name:ZoneName,ID:ZoneId}"`，Azure 各订阅执行 `az account list-locations` 导出 `availabilityZoneMappings`；容灾文档里出现逻辑名而没有 AZ ID 或 physicalZone 的条目，逐条补齐[[14]](https://docs.aws.amazon.com/global-infrastructure/latest/regions/az-ids.html)[[3]](https://learn.microsoft.com/en-us/azure/reliability/availability-zones-overview)。
- [ ] **跨账号主备对齐**：两个账号或订阅互为主备时，按物理标识比对；主与备落在同一物理可用区的，按容灾失效处理，当周迁移。
- [ ] **数据中心数量例外**：业务在 Google Cloud 斯德哥尔摩、大阪、蒙特利尔区域时，按「至少两个可用区同处一个数据中心」做容灾设计，跨区域保留一份可用副本[[4]](https://docs.cloud.google.com/docs/geography-and-regions)。
- [ ] **K8s 拓扑标签与分散约束**：`kubectl get nodes -L topology.kubernetes.io/region,topology.kubernetes.io/zone` 核对每个节点都有 zone 标签；有状态工作负载用 `topologySpreadConstraints`，`whenUnsatisfiable: DoNotSchedule`，并把 `minDomains` 设为期望的故障域数，避免 zone 不足时副本挤到一处[[20]](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/)。
- [ ] **自建机房的 zone 定义**：自建环境逐个 zone 写明对应的楼、机房模块、UPS 系统、冷源和上级变电站；两个 zone 在其中任一项上相同的，在标签说明里注明共享件，并把这一项计入 β[[10]](https://kubernetes.io/docs/reference/labels-annotations-taints/)。
- [ ] **多数派副本摆放审计**：对 etcd、Raft、Paxos 类集群导出每个副本所在的楼或物理可用区，任何一栋楼持有半数及以上副本的，列为 P1；扩缩容、迁移之后重跑一次[[5]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)。
- [ ] **故障域内的物理拓扑**：GPU 与 HPC 实例用 `gcloud compute instances describe INSTANCE --zone=ZONE --flatten=resourceStatus.physicalHostTopology` 读 cluster、block、subBlock；Azure 可用性集核对故障域列，主备两台在同一故障域的重建一台[[8]](https://docs.cloud.google.com/compute/docs/instances/view-instance-topology)[[7]](https://learn.microsoft.com/en-us/azure/virtual-machines/availability-set-overview)。
- [ ] **上级变电站与供电片区**：自建或托管机房向运营方索取两路进线的上级变电站名称；两个「独立」站点接在同一座变电站下的，按第 4.1 节以 β 不低于 1%（本篇建议值）重算联合可用性，结果低于目标则调整副本布局。
- [ ] **光缆路由与汇合点**：向运营商索取两条专线的路由图，标出共用的桥梁、人井、电缆井、进线室和配线架；存在任一共用段的，按第 4.3 节算一次共用段不可用度，并要求至少一条改走不同路权。
- [ ] **备路修复时限**：冗余路径中断后记录未修开始时间；区域内多个故障域同时失去冗余的，立即按最高优先级修复，以 24 小时恢复为目标[[17]](https://status.cloud.google.com/incidents/ZQFpiLgvHB7a7Ua7o26T)；超过 24 小时仍未恢复的再升级，未修期间对相关的关键变更加冻结（本篇建议）。
- [ ] **楼内配线架与作业指令**：承载控制面的机房，外部连接分散到至少两面配线架、两个位置；退役、搬迁类作业指令写明禁止触碰的线缆编号，现场有标识[[19]](https://blog.cloudflare.com/cloudflare-dashboard-and-api-outage-on-april-15-2020/)。
- [ ] **整楼与整区演练**：每年至少一次按物理单元摘除，一次摘一整栋楼（或一个物理可用区）的全部服务器、网络和运维工具；演练报告按「同时坏了几个故障域」记录，而不只记录切换是否成功。

## 延伸阅读

- 📎 [FAC-01｜供电｜数据中心供电链解剖：市电、中压、变压器、ATS、UPS、PDU 与 PSU 的冗余拓扑](./01-power-chain.md)：A/B 两路在单线图上的交汇点，是机房模块层共享件的来源。
- 📎 [FAC-04｜供电｜设施等级与可用性算术：Tier I–IV、并行维护与容错、单路径负载与组合可用性](./04-tier-availability-math.md)：AWS 悉尼与 europe-west3-c 两起单可用区事故的完整复盘。
- 📎 [FAC-09｜灾害与故障域｜火灾与灭火：锂电池热失控、气体与水喷淋、早期烟雾探测与整栋楼损毁](./09-fire-suppression.md)：消防断电为什么按楼执行，整栋楼怎样一起消失。
- 📎 [FAC-10｜灾害与故障域｜雷击、洪水、地震与选址：外部灾害的概率、防护等级与选址取舍](./10-natural-hazards-siting.md)：第 3.2 节灾害半径 R 的现实取值与重现期。
- 📎 [FAC-12｜灾害与故障域｜设施运维与人为失误：MOP 与 SOP、维护窗口、单路检修期间的风险暴露](./12-facility-ops-human-error.md)：人与流程这类不随距离减弱的共享件。
- 📎 [SRE-03｜地基｜可用性的乘法、冗余的加法：故障域、相关故障与爆炸半径](https://zyaochen.github.io/sre-runbook/03-failure-domains/)：故障域与共因的通用方法。
- 📎 [SRE-14｜韧性｜数据面高可用：数据库、缓存、KV 的副本、一致性与故障域](https://zyaochen.github.io/sre-runbook/14-data-plane-ha/) 与 [SRE-11｜韧性｜容灾的目标：RTO/RPO、容灾等级与成本](https://zyaochen.github.io/sre-runbook/11-dr-objectives/)：europe-west9 的副本摆放与恢复时间拆分。
- 📎 [NET-06｜数据中心｜数据中心拓扑演进：从三层树到 Clos Spine-Leaf、收敛比与故障域](https://zyaochen.github.io/sre-network/06-clos-topology/)：网络设备层面的故障域。
- 📎 [NET-12｜多数据中心｜多活与跨地域网络：光速时延下限、同城双活、异地单元化与流量逃逸](https://zyaochen.github.io/sre-network/12-multi-dc-ha/)：第 3.1 节时延上限对同步复制和调用链的影响。

## 参考文献

[1] Amazon Web Services. Regions and Availability Zones (n.d.) [https://aws.amazon.com/about-aws/global-infrastructure/regions_az/](https://aws.amazon.com/about-aws/global-infrastructure/regions_az/)

[2] Amazon Web Services. AWS Fault Isolation Boundaries: Availability Zones, AWS Whitepaper (n.d.) [https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/availability-zones.html](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/availability-zones.html)

[3] Microsoft. What Are Azure Availability Zones? (Microsoft Learn, 2026) [https://learn.microsoft.com/en-us/azure/reliability/availability-zones-overview](https://learn.microsoft.com/en-us/azure/reliability/availability-zones-overview)

[4] Google Cloud. Geography and Regions (n.d.) [https://docs.cloud.google.com/docs/geography-and-regions](https://docs.cloud.google.com/docs/geography-and-regions)

[5] Google Cloud. Multiple Google Cloud services in the europe-west9-a zone are impacted, Incident Report dS9ps52MUnxQfyDGPfkY (2023) [https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)

[6] Daniel Ford, François Labelle, Florentina I. Popovici, Murray Stokely, Van-Anh Truong, Luiz Barroso, Carrie Grimes, Sean Quinlan. Availability in Globally Distributed Storage Systems (OSDI, 2010) [https://www.usenix.org/legacy/event/osdi10/tech/full_papers/Ford.pdf](https://www.usenix.org/legacy/event/osdi10/tech/full_papers/Ford.pdf)

[7] Microsoft. Availability Sets Overview (Microsoft Learn, 2024) [https://learn.microsoft.com/en-us/azure/virtual-machines/availability-set-overview](https://learn.microsoft.com/en-us/azure/virtual-machines/availability-set-overview)

[8] Google Cloud. View the Physical Location of a Compute Engine Instance (n.d.) [https://docs.cloud.google.com/compute/docs/instances/view-instance-topology](https://docs.cloud.google.com/compute/docs/instances/view-instance-topology)

[9] Uptime Institute. Data Center Site Infrastructure Tier Standard: Topology (2018) [https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)

[10] Kubernetes. Well-Known Labels, Annotations and Taints (n.d.) [https://kubernetes.io/docs/reference/labels-annotations-taints/](https://kubernetes.io/docs/reference/labels-annotations-taints/)

[11] Amazon Web Services. Summary of the AWS Service Event in the Sydney Region (2016) [https://aws.amazon.com/message/4372T8/](https://aws.amazon.com/message/4372T8/)

[12] ENTSO-E. 28 April 2025 Blackout (2025) [https://www.entsoe.eu/publications/blackout/28-april-2025-iberian-blackout/](https://www.entsoe.eu/publications/blackout/28-april-2025-iberian-blackout/)

[13] Buck Hodges. Postmortem: VSTS 4 September 2018 (Azure DevOps Service Blog, 2018) [https://devblogs.microsoft.com/devopsservice/postmortem-vsts-4-september-2018/](https://devblogs.microsoft.com/devopsservice/postmortem-vsts-4-september-2018/)

[14] Amazon Web Services. AZ IDs, AWS Regions and Availability Zones User Guide (n.d.) [https://docs.aws.amazon.com/global-infrastructure/latest/regions/az-ids.html](https://docs.aws.amazon.com/global-infrastructure/latest/regions/az-ids.html)

[15] Corning. Corning SMF-28e Optical Fiber Product Information, PI1344 (2005) [https://www.tlc.unipr.it/cucinotta/cfa/datasheet_SMF28e.pdf](https://www.tlc.unipr.it/cucinotta/cfa/datasheet_SMF28e.pdf)

[16] Ramakrishnan Durairajan, Paul Barford, Joel Sommers, Walter Willinger. InterTubes: A Study of the US Long-haul Fiber-optic Infrastructure (SIGCOMM, 2015) [https://conferences.sigcomm.org/sigcomm/2015/pdf/papers/p565.pdf](https://conferences.sigcomm.org/sigcomm/2015/pdf/papers/p565.pdf)

[17] Google Cloud. Google Cloud Interconnect in Montreal, Canada is experiencing availability issues, Incident Report ZQFpiLgvHB7a7Ua7o26T (2023) [https://status.cloud.google.com/incidents/ZQFpiLgvHB7a7Ua7o26T](https://status.cloud.google.com/incidents/ZQFpiLgvHB7a7Ua7o26T)

[18] Google Cloud. Cloud Interconnect Key Terms (n.d.) [https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/terminology](https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/terminology)

[19] Cloudflare. Cloudflare Dashboard and API Outage on April 15, 2020 (Cloudflare Blog, 2020) [https://blog.cloudflare.com/cloudflare-dashboard-and-api-outage-on-april-15-2020/](https://blog.cloudflare.com/cloudflare-dashboard-and-api-outage-on-april-15-2020/)

[20] Kubernetes. Pod Topology Spread Constraints (n.d.) [https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/)

---

上一篇：[FAC-10｜灾害与故障域｜雷击、洪水、地震与选址：外部灾害的概率、防护等级与选址取舍](./10-natural-hazards-siting.md) · [目录](./README.md) · 下一篇：[FAC-12｜灾害与故障域｜设施运维与人为失误：MOP 与 SOP、维护窗口、单路检修期间的风险暴露](./12-facility-ops-human-error.md)
