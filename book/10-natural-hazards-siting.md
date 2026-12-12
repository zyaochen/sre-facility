# FAC-10｜灾害与故障域｜雷击、洪水、地震与选址：外部灾害的概率、防护等级与选址取舍

> **一句话**：外部灾害很少直接砸穿机房，多半是沿着红线外的电网、油路和管线进来。Google europe-west1 和 Azure South Central US 的雷都打在电网上，Sandy 的海水淹的是曼哈顿下城地下室里的油泵，北海道地震引发全域停电，约 45 小时后才恢复对大部分地区供电。重现期写的是每年的概率，放到机房 20–30 年的寿命里要按 $`1-(1-1/T)^N`$ 换算：百年一遇洪水线上的机房，30 年里遇上一次的概率是 26.0%。选址能压低概率，防护能缩小损伤，剩下的部分只能由另一个故障域里的副本接住。
>
> 🎯 **这篇文档解决什么问题**：外部灾害有四个反直觉现象。一是「百年一遇」在机房寿命期内并不罕见，10 个各自站在 500 年洪水线上的站点，20 年里至少一个被淹的概率是 33.0%；二是雷击伤机房，多数不靠直击楼顶，按 IEC 62305-2 的频率公式算一个示意机房，电源线附近的雷击在线路上产生浪涌的年次数约是直击楼体的 27 倍；三是柴发摆在高处也会停，只要油罐和油泵在地下室；四是地震过后楼体完好，服务也可能中断，北海道一座数据中心从地震到停下柴发隔了 58 小时 57 分，停电之初那次服务中断的原因是柴发控制回路没有自动启动。本篇把概率、防护等级和选址条件拆开讲，再用三起公开事故逐项对照。
>
> 使用方式：第 1 章讲重现期与寿命期概率，第 2 章讲洪水与燃油链，第 3 章讲雷击频率、防雷等级与浪涌，第 4 章讲地震力与选址取舍；第 5 章是 Google、Azure、さくらインターネット三起公开事故和一个示意场景。值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **重现期是年概率，不是间隔**：USGS 说明「100 年一遇洪水」指任一年发生概率为 1% 的洪水，连续两年都发生也有可能[[1]](https://www.usgs.gov/water-science-school/science/100-year-flood)；USGS 的洪水频率报告给出换算公式，并算出 1% 年概率的洪水在 30 年内发生的概率是 26%[[2]](https://pubs.usgs.gov/sir/2024/5031/sir20245031.pdf)。按同一公式，500 年一遇的洪水 30 年概率是 5.8%，想把 30 年概率压到 5% 以下，重现期要到约 585 年。
- **选址标准把线画在 500 年**：FM Global 的数据中心防损规范 DS 5-32 要求场地高于 0.2% 年超越概率（500 年一遇）洪水位，再加 1–2 ft（0.3–0.6 m）超高[[3]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)；ASCE 24-14 对第 4 类应急必需设施要求取「基准洪水位加 2 ft」与「500 年洪水位」中较高者[[4]](https://www.fema.gov/sites/default/files/2020-07/asce24-14_highlights_jan2015.pdf)。
- **雷多半从电网进来**：Google 2015 年的事件起于当地电网上四次连续雷击[[5]](https://status.cloud.google.com/incident/compute/15056)；Azure 2018 年 South Central US 的雷击在市电上造成电压骤升，在装有浪涌抑制器的情况下仍让机械制冷停机，47 分钟后存储服务器开始过温关机[[6]](https://web.archive.org/web/20180911143420/https://azure.microsoft.com/en-us/status/history/)。按 IEC 62305-2 的频率公式[[7]](https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf)，本篇示意机房电源线附近的雷击约是直击楼体的 27 倍。
- **地震先打断的是电网和燃料**：北海道 2018 年 9 月 6 日 3:07 地震，3:25 全道停电，到恢复对大部分地区供电用了约 45 小时[[8]](https://www.occto.or.jp/assets/iinkai/hokkaido_kensho/files/181219_hokkaido_saishu_gaiyou.pdf)；石狩的一座数据中心备有可供柴发连续运行 48 小时的重油，从地震到停下柴发共 58 小时 57 分，其间第二天就恢复了约一半所需电量的市电，燃料在国家和经济产业省等支持下补充[[9]](https://support.sakura.ad.jp/mainte/mainteentry.php?id=24776)。
- **防护只能缩小损伤，跨故障域才能兜底**：Google 在复盘里提醒，一个可用区的实例和持久盘位于同一个数据中心，无法避开数据中心级的灾害[[5]](https://status.cloud.google.com/incident/compute/15056)；AWS 的说法是同一区域内的可用区彼此相距最远约 100 km，用来避开市电、洪水、地震这类共同命运[[10]](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/availability-zones.html)。

本篇是全书物理故障域维度的第二篇。[FAC-09](./09-fire-suppression.md) 讲的火灾从机房内部起，本篇讲的灾害从外部来，作用的却多是同一批设施：市电进线、柴发燃油、电池和冷机。它们的冗余算术在 [FAC-01](./01-power-chain.md) 和 [FAC-02](./02-ups-generator.md) 里讲过，外部灾害打破的是那些算术的独立性假设：同一场雷暴可以同时扰动两路市电，同一场风暴潮可以同时淹掉主油罐和油泵，同一次地震可以让全区域电网停摆，并让补油卡车进不了城。楼、园区与可用区之间到底隔多远、共享什么，留给 [FAC-11](./11-physical-fault-domains.md)。

![外部灾害多经电网和油路进来，在机电层变成停机](assets/10-natural-hazards-siting/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · 重现期与概率 | 百年一遇在机房寿命期里有多大概率碰上 | 年超越概率、寿命期累积、站点数放大 | USGS 公式、FEMA 洪泛区 |
| 第 2 章 · 洪水 | 洪水最先打掉哪一环，设计标高怎么定 | 500 年水位加超高、地下室燃油链 | FM DS 5-32、ASCE 24 |
| 第 3 章 · 雷击 | 一年被雷打几次，防雷做到哪一级还会出事 | 收集面积、线路浪涌、地电位抬升、写缓存 | IEC 62305、SPD |
| 第 4 章 · 地震与选址 | 设备地震力有多大，选址先排除什么 | 楼层放大、重要性系数、生命线多样性 | ASCE 7-22、TIA-942 |
| 第 5 章 · 公开事故 | 真实灾害里设施和存储怎样一步步失守 | 电网雷击、电压骤升停冷、地震停电 | 官方复盘与通报 |
| 第 6 章 · Runbook | 日常查什么，预警来了先做什么 | 12 项检查与处置阈值 | BMS、UPS 与 RAID 工具、灾害图 |

## 第 1 章 · 重现期与概率：百年一遇在机房寿命期里并不罕见

机房选址文件里常见「避开百年一遇洪泛区」这类条款，它说的是一条年概率为 1% 的水位线。把这条线放到一座要运行 20–30 年的机房上，得到的是一个两位数的百分比。

### 1.1 重现期是年超越概率的倒数

USGS 的水文科普页面专门澄清过这个术语：「100 年一遇洪水」是为了简化表述，指一场在任一年发生概率为 1% 的洪水；水文学家更愿意称之为「重现期为 100 年的洪水」，它可以连续两年发生[[1]](https://www.usgs.gov/water-science-school/science/100-year-flood)。美国联邦应急管理署（FEMA）的洪泛区定义沿用同一口径：特别洪水危险区（SFHA）是会被 1% 年概率洪水淹没的区域，这场洪水也叫基准洪水或 100 年一遇洪水；基准洪水与 0.2% 年概率洪水（500 年一遇）之间的区域标为中等风险，记作 Zone B 或带阴影的 Zone X[[11]](https://www.fema.gov/about/glossary/flood-zones)。

寿命期内至少遇上一次的概率，按各年独立的二项分布计算：

$$P = 1 - \left(1 - \frac{1}{T}\right)^{N}$$

USGS 2024 年发布的路易斯安那州洪水频率报告用的就是这个式子，并给出例子：年超越概率 0.01 的洪水，在 30 年内发生的概率是 26%[[2]](https://pubs.usgs.gov/sir/2024/5031/sir20245031.pdf)。图 2 是三条重现期曲线：

![百年一遇的洪水，30 年里遇上的概率是 26.0%](assets/10-natural-hazards-siting/fig-02.svg)

| 重现期 T | 10 年 | 15 年 | 20 年 | 25 年 | 30 年 | 50 年 |
|---|---|---|---|---|---|---|
| 50 年一遇（年概率 2%） | 18.3% | 26.1% | 33.2% | 39.7% | 45.5% | 63.6% |
| 100 年一遇（年概率 1%） | 9.6% | 14.0% | 18.2% | 22.2% | 26.0% | 39.5% |
| 500 年一遇（年概率 0.2%） | 2.0% | 3.0% | 3.9% | 4.9% | 5.8% | 9.5% |

到 30 年，50 年一遇的洪水已经接近一半（45.5%），100 年一遇是 26.0%，500 年一遇是 5.8%。一座按 25 年折旧的机房，如果站在 100 年一遇的洪水线上，它的寿命期里有 22.2% 的概率遇到设计水位；50 年一遇的线在 50 年里是 63.6%。

### 1.2 寿命期、站点数和目标概率

反过来用这个公式，可以从「能接受的寿命期概率」倒推需要的重现期：

$$T = \frac{1}{1 - (1 - p)^{1/N}}$$

要让 30 年内遇上设计洪水的概率不超过 5%，重现期要约 585 年；要不超过 1%，要约 2,985 年。500 年一遇这条线对应的 30 年概率是 5.8%，比 5% 略高。FM 把数据中心的场地标高定在 500 年一遇洪水位以上，再加 0.3–0.6 m 超高[[3]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)，可以理解为在这个概率上再加一段裕量。

单个站点的概率小，运营方面对的却是一组站点。假设 10 个站点分布在互不相干的流域，各自都恰好站在 500 年一遇洪水线上，20 年里至少一个站点遇到设计洪水的概率是：

$$P_{\text{fleet}} = 1 - \left(1 - \frac{1}{500}\right)^{10 \times 20} = 33.0\%$$

如果它们都站在 100 年一遇的线上，这个数是 86.6%。所以在机群尺度上，外部灾害导致的整站中断更适合按「一定会发生、只是不知道在哪」来规划。独立性假设在这里偏乐观：同一场风暴会同时影响多个站点，Availability Digest 汇编的报道统计，Sandy 路径上有约 150 个数据中心[[12]](https://availabilitydigest.com/public_articles/0712/hurricane_sandy.pdf)。

### 1.3 纪录会被刷新，超高不负责兜底

重现期来自历史序列的统计外推，序列本身会被新的极端事件改写。美国国家飓风中心（NHC）的 Sandy 热带气旋报告记录：曼哈顿南端 Battery 潮位站（记录始于 1920 年）的风暴潮位达到平均低低潮面（MLLW）以上 14.06 ft，比 1992 年 12 月创下的前纪录高 4.36 ft[[13]](https://www.nhc.noaa.gov/data/tcr/AL182012_Sandy.pdf)。换成公制，峰值约 4.29 m，比前纪录（2.96 m）高 1.33 m，是 FM 超高上限 0.6 m（2 ft）的 2.2 倍。

超高（freeboard）吸收的是洪水位估算和施工误差，覆盖不了「新纪录比旧纪录高出一截」这种情形。FM 在同一份规范里另有两条与此对应：对 500 年一遇洪水会淹到场地的站点，要编制书面的洪水应急预案；对地震，规范按 FM 自己的 50 年至 500 年一遇地震分区来决定是否执行抗震条款[[3]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。也就是说，同一套重现期语言既用于划线，也用于决定线外还要准备什么。

## 第 2 章 · 洪水：最先进水的是地下室里的油泵和配电

洪水对机房的伤害通常不在机房楼层。服务器多在楼上，油罐、油泵、配电和排水泵往往在地下室或首层，而这些恰好是市电中断以后维持运行的那一半系统。

### 2.1 设计标高和排水

FM DS 5-32 第 2.2.12 节的洪水条款有四层意思[[3]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)：

- 场地高于 500 年一遇洪水位，并加 1–2 ft（0.3–0.6 m）超高；距离受波浪直接冲击或洪水流速超过 7 ft/s（2 m/s）的区域至少 500 ft（152 m）；
- 按 FM 的洪水规范保护数据中心及关键系统不受暴雨径流影响；
- 所有可能被暴雨径流或下水道倒灌淹到的地下区域设专用排水，配逆止阀防止极端降雨时倒流；
- 集水坑水泵自动启动、告警送到有人值守的位置，电动水泵接在后备电源上。

最后一条容易被忽略：洪水往往与市电中断同时发生，排水泵如果只接市电，会在最需要它的时候停转。同一份规范还写道，位于地下的数据中心容易受地表水、暴雨和洪水进水影响[[3]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。

ASCE 24-14 是美国建筑规范引用的防洪设计标准，它按洪水设计类别（Flood Design Class）定最低楼层标高和超高。FEMA 发布的要点说明列出：大多数商业建筑属于第 2 类；电信设施等一旦中断会严重影响日常生活的公用设施属于第 3 类；第 4 类是应急响应必需设施，要抬高或防护到「基准洪水位加 2 ft」与「500 年一遇洪水位」中较高者[[4]](https://www.fema.gov/sites/default/files/2020-07/asce24-14_highlights_jan2015.pdf)。FM 对数据中心的标高要求与第 4 类处在同一量级，而建筑规范对一般商业建筑的要求低得多，两者之间的差距就是选址时要自己决定的部分。

数据中心通信布线标准 ANSI/TIA-942 的 2005 版在附录里给过更直接的选址建议：建筑不宜位于 100 年一遇洪泛区、地震断层附近、有滑坡风险的山坡，或水坝、水塔的下游；不宜在河流、海岸线、水坝 0.4 km 范围内[[14]](http://wpage.unina.it/rcanonic/didattica/dcn/docs/TIA-942.pdf)。本篇引用的是 2005 年版，后续修订版未核对，这里只用它说明选址条款的形态。

### 2.2 燃油链：四个环节，标高各不相同

市电断开以后，柴发要连续运行，靠的是一条燃油链：主油罐储油，油泵把油送到柴发旁的日用油箱或高位油箱，柴发从油箱取油；油罐还要能从外面补油。FM 对燃料的要求是二选一：现场燃料够 24 小时，或者有一份书面的中断计划，约定按能维持 24 小时连续运行的速度补油[[3]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。

这四个环节在同一栋楼里的标高可能完全不同。柴发因为噪声和排烟常放在屋顶或高层，主油罐因为重量和消防常放在地下室，油泵自然跟着油罐。只要其中一环低于洪水位，柴发的位置再高也没用。燃油储备的小时数和柴发带载的算法见 [FAC-02](./02-ups-generator.md)。

![柴发放在高处不够，油罐和油泵在地下室照样断油](assets/10-natural-hazards-siting/fig-03.svg)

### 2.3 【公开事故·媒体报道】Sandy 2012 年的曼哈顿下城：没有官方复盘的媒体记录

Sandy 期间托管机房的经过没有运营方发布的正式复盘，以下事实来自 Availability Digest 2012 年 12 月对当时媒体报道的汇编[[12]](https://availabilitydigest.com/public_articles/0712/hurricane_sandy.pdf)，以及 GigaOm 的现场报道[[15]](https://www.squarespace.com/press-coverage/2012-10-31-how-good-prep-and-a-bucket-brigade-kept-peer-1-online-during-hurricane-sandy)，两者在细节上并不完全一致（例如 Peer 1 的柴发所在楼层，一份写 17 层、一份写 18 层），这里只作简述。

据 Availability Digest 汇编，最受影响的是曼哈顿下城 Battery Park 附近属于 Zone A 的区域：街道积水数英尺，水流进地下室，毁掉了放在那里的柴发、油罐、油泵等后备电源设施；联合爱迪生公司因变电站进水切断下城供电后，这些机房随之停机。33 Whitehall Street 的托管商 Datagram 柴发在屋顶，油罐和油泵却在被淹的两层地下室。75 Broad Street 的 Internap 把 10,000 gal 的油罐和油泵放在地下室，柴发在夹层，服务器在 14 楼；大堂进水约 3 ft，油泵被淹，海水还从外部通气管灌进了地下油罐。夹层上一个 1,200 gal 的高位油箱让机房多撑了约 12 小时，折合每小时约 100 gal（378.5 L）。之后 Internap 从巴尔的摩调来两辆油罐车和临时油泵，自制油管把街上的油罐车接到夹层柴发，靠这种方式运行了 10 天，烧掉 20,000 gal 燃油，平均每小时约 83.3 gal[[12]](https://availabilitydigest.com/public_articles/0712/hurricane_sandy.pdf)。

同一栋楼里的 Peer 1 Hosting，GigaOm 记录的是另一条路：楼里有给地下油罐注油的接口，却没有把柴油送到 17 层另一台柴发的管路，员工和客户只好用桶把柴油沿楼梯提上去，持续了两天以上；GigaOm 记录的耗油是每小时 40 gal，约 151.4 L[[15]](https://www.squarespace.com/press-coverage/2012-10-31-how-good-prep-and-a-bucket-brigade-kept-peer-1-online-during-hurricane-sandy)。按这个耗油率，两天就是 1,920 gal、约 7,268 L 柴油，全靠人力搬上 17 层。

两份材料指向同一个机制：放在高处的柴发能不能转下去，取决于地下室里的油泵、油罐和它们的补油路径；GigaOm 还提到这栋楼地下室里的柴发被淹。Availability Digest 在汇编结尾提出的教训之一，是关键设施不要放在会被淹的地下室[[12]](https://availabilitydigest.com/public_articles/0712/hurricane_sandy.pdf)。

## 第 3 章 · 雷击：直击楼顶的少，从线路进来的多

数据中心几乎都装了防雷，公开事故里的雷击却照样造成停机。原因在于防雷针对的主要是直击楼体，而按 IEC 62305-2 的频率模型，在乡村架空进线、线长按最坏 1,000 m 计的示意参数下，通过进线进来的浪涌次数要多出一个数量级。

### 3.1 防雷等级：滚球、网格和雷电流

IEC 62305 系列把防雷分成四个等级（LPL I–IV），每级规定一组最大和最小雷电流参数：最大值用于设计防雷元件和浪涌保护器，最小值用来推出滚球半径[[16]](https://library.e.abb.com/public/ee4d371685e544e09e8d9712fbd716c9/IEC%20BS%20EN%2062305%201%20-%204.pdf)。DEHN 的防雷手册给出了这两组数值对应的概率，以及雷电流峰值 I 与最终击距（即滚球半径）r 的关系[[7]](https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf)：

$$r = 10 \cdot I^{0.65} \quad (r\ \text{单位 m},\ I\ \text{单位 kA})$$

代入四个等级的最小雷电流 3、5、10、16 kA，得到 20.4、28.5、44.7、60.6 m，标准取整为 20、30、45、60 m。滚球越小，能「滚」进接闪器之间的空隙越少，能被拦截的雷电流下限也越低。按滚球法布置的接闪器拦截电流大于该下限的雷，这类雷在四个等级下分别占 99%、97%、91% 和 84%[[7]](https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf)。网格法的最大网格尺寸从 LPL I 的 5 × 5 m 到 LPL IV 的 20 × 20 m，引下线间距对应为 10、10、15、20 m[[16]](https://library.e.abb.com/public/ee4d371685e544e09e8d9712fbd716c9/IEC%20BS%20EN%2062305%201%20-%204.pdf)。

![防雷等级越高，滚球越小、网格越密](assets/10-natural-hazards-siting/fig-04.svg)

最大雷电流那一列（200、150、100、100 kA）决定了浪涌保护器和导体要扛多大的电流，DEHN 给出实际电流小于这些值的概率分别是 99%、98%、95%、95%[[7]](https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf)。选哪个等级由 IEC 62305-2 的风险评估决定[[7]](https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf)。

### 3.2 一年会被打几次：楼体与线路

IEC 62305-2 附录 A 给出各类危险事件的年发生次数。直击楼体的次数是地闪密度、等效收集面积和位置系数的乘积[[7]](https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf)：

$$N_D = N_G \cdot A_D \cdot C_D \cdot 10^{-6}$$

孤立矩形建筑的等效收集面积，是把楼的轮廓向外扩 3 倍楼高后得到的面积：

$$A_D = L W + 2 (3H)(L + W) + \pi (3H)^2$$

示意参数取一座 120 × 60 × 15 m 的机房楼：占地 7,200 m²，$`A_D`$ 为 29,762 m²，是占地的 4.1 倍。地闪密度 $`N_G`$ 取 3.0 次/km²·年，这是 DEHN 手册所附德国地闪密度图的最高一档[[7]](https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf)；孤立建筑 $`C_D = 1`$。结果是每年 0.0893 次，约 11.2 年一次，按泊松过程计，20 年内至少被直击一次的概率为 83.2%。周围有同高建筑时 $`C_D = 0.5`$，次数减半为 0.0446。

进线上的浪涌用另外两个式子。直击线路的收集面积是 $`A_L = 40 L_L`$，雷击落在线路附近、在线上感应出 1 kV 以上浪涌的收集面积是 $`A_I = 4000 L_L`$；线路长度未知时，手册建议按最坏情况 $`L_L = 1000`$ m 计。修正系数包括安装方式 $`C_I`$（架空 1，埋地 0.5）、环境 $`C_E`$（乡村 1，城市 0.1）和线路类型 $`C_T`$（经高/低压变压器接入的中高压线路为 0.2，低压线路为 1）[[7]](https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf)：

$$N_I = N_G \cdot A_I \cdot C_I \cdot C_E \cdot C_T \cdot 10^{-6}$$

同一个场地，一条 1,000 m 的乡村中压架空进线：直击线路 $`N_L`$ 为每年 0.024 次，线路附近雷击引起的浪涌 $`N_I`$ 为每年 2.4 次；改成埋地，$`N_I`$ 降到 1.2 次；如果是低压架空线，$`N_I`$ 为 12.0 次。中压架空线附近的浪涌次数是直击楼体的 26.9 倍，约 27 倍：

![电源线附近的雷击，次数约是直击楼体的 27 倍](assets/10-natural-hazards-siting/fig-05.svg)

这个算例的结论与公开事故一致：第 5 章两起雷击事故的雷都落在电网上。TIA-942-2005 的选址附录因此建议，市电进线优先埋地，以减少雷击、树木、交通事故和人为破坏的暴露[[14]](http://wpage.unina.it/rcanonic/didattica/dcn/docs/TIA-942.pdf)；FM 要求数据中心至少有两路来自不同变电站的独立市电进线，并对每一路按 FM DS 5-11 做防雷和浪涌保护[[3]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。

### 3.3 地电位抬升与浪涌保护

雷电流经接地网入地时，接地电阻上的压降会把整栋楼的地电位相对远方大地抬高。DEHN 手册的示例是 100 kA 雷电流流过 10 Ω 接地电阻，楼内设施相对远方变压器的工作接地抬高 1,000 kV，这个电位差会击穿电气装置和所连设备的绝缘[[7]](https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf)。

$$U_E = I \cdot R_E = 100\ \text{kA} \times 10\ \Omega = 1000\ \text{kV}$$

把接地电阻做到 1 Ω，同样的雷电流仍有 100 kV；LPL I 的 200 kA 上限对应 200 kV。降低接地电阻有用，但单靠它不够，所以 IEC 62305-3 要求的是一致的防雷等电位连接：所有进入建筑的金属管线接到总等电位连接排，带电导体（电源、数据、通信线）经浪涌保护器（SPD）接入[[16]](https://library.e.abb.com/public/ee4d371685e544e09e8d9712fbd716c9/IEC%20BS%20EN%2062305%201%20-%204.pdf)。DEHN 手册写明，由于等电位连接是强制要求，标准对接地电阻不规定具体数值，一般建议不超过 10 Ω[[7]](https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf)。

浪涌保护器按雷电防护区（LPZ）逐级配置：建筑入口处用 Type 1 防雷电流，配电盘用 Type 2，终端设备前用 Type 3。DEHN 手册引用 IEC 60364-5-53 指出，230/400 V 低压用户装置的最低电压保护水平是 1.5 kV，对应过电压类别 I 的敏感设备，可以用 Type 1 与 Type 2 组合或一台 Type 1 组合型避雷器达到[[7]](https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf)。

### 3.4 浪涌保护器挡不住的部分

浪涌保护器限制的是瞬时过电压，它不能消除电压暂降、电压骤升和反复的短时失电。Azure 2018 年的初步 RCA 写明，冷却系统是在「已装有浪涌抑制器」的情况下被电压骤升停掉的[[6]](https://web.archive.org/web/20180911143420/https://azure.microsoft.com/en-us/status/history/)；同类机制在 [FAC-06](./06-chillers-heatwave.md) 和 [FAC-08](./08-thermal-ride-through.md) 里有更多例子，冷机和水泵控制器在毫秒级的电压扰动下就会复位。

另一个薄弱点在存储。带电池保护的写缓存在掉电后靠电池维持 DRAM 内容，等上电后再写回磁盘。HP 的 Smart Array 技术简报写道，若电池在系统重新上电前耗尽，缓存中已确认的写入数据会丢失；电池在系统有电后自动充电，充满需要 30 分钟到 2 小时，取决于剩余电量[[17]](https://community.hpe.com/hpeb/attachments/hpeb/itrc-275/11210/3/HP%20Smart%20Array-c00687518.pdf)。Dell 的白皮书指出，电池保护缓存的保持时间受电池容量和缓存大小限制，业界目标是 72 小时，Dell 承诺 24 小时；电池越大充电越久，充电期间不宜启用回写缓存，后来的方案改为掉电时把缓存转存到闪存[[18]](https://i.dell.com/sites/csdocuments/shared-content_data-sheets_documents/en/nv-cache-for-host-based-raid-controllers.pdf)。

这两条说明合在一起，意味着雷暴中的反复失电有一种额外风险：如果控制器在电池充电期间仍保持回写，第二次失电发生在电池充满之前，可用的保持时间就短于标称值。HP 的同一份简报也写明，电量低于标称保持时间所需水平时，电池微控制器会自动关闭电池保护缓存功能，充电完成后再恢复[[17]](https://community.hpe.com/hpeb/attachments/hpeb/itrc-275/11210/3/HP%20Smart%20Array-c00687518.pdf)，所以这个风险取决于控制器的实现和配置。Google 2015 年事件的根因表述正是「更容易受长时间或反复电池放电影响的存储系统」，整改项是升级硬件、提高瞬时断电期间缓存数据的保持能力[[5]](https://status.cloud.google.com/incident/compute/15056)。Google 没有公开具体的存储硬件，上面两份厂商文档只用来说明这类机制，不代表它就是 Google 所用的设备。

## 第 4 章 · 地震与选址：设备的地震力随楼层放大，选址要看四条线

地震对数据中心的伤害有两条路径：一条是地面运动通过结构传到设备、管线和电池架上；另一条是地震打断区域电网、道路和燃料供应。前者靠抗震设计，后者只能靠选址和跨区域冗余。

### 4.1 非结构构件的设计地震力

ASCE 7-22 第 13 章规定建筑内设备、管线等非结构构件的抗震设计。美国国防部 UFC 3-301-01 的配套设计指南按 ASCE 7-22 公式 13.3-1 给出水平设计地震力[[19]](https://www.wbdg.org/FFC/DOD/UFC/UFC_3-301-01_NONSTRUCTURAL_COMPONENT_DESIGN_RC_I_TO_IV.pdf)：

$$0.3\,S_{DS} I_p W_p \le F_p = 0.4\,S_{DS} I_p W_p \left[\frac{H_f}{R_\mu}\right]\left[\frac{C_{AR}}{R_{po}}\right] \le 1.6\,S_{DS} I_p W_p$$

几个参数决定了结果。构件重要性系数 $`I_p`$ 一般为 1.0，若构件位于风险类别 IV 的建筑内、且是维持应急必需设施继续运行所需，取 1.5；楼层放大系数 $`H_f`$ 在地面及以下为 1.0，地面以上可取 $`1 + 2.5(z/h)`$，z 是构件安装高度，h 是屋顶平均高度；结构延性折减 $`R_\mu`$ 在地面及以下取 1.0，结构体系未知时可取 1.3[[19]](https://www.wbdg.org/FFC/DOD/UFC/UFC_3-301-01_NONSTRUCTURAL_COMPONENT_DESIGN_RC_I_TO_IV.pdf)。

示意参数取一台 2,000 kg（重力 19.61 kN）的电池柜，设计谱加速度 $`S_{DS} = 1.0`$ g，构件系数 $`C_{AR}/R_{po}`$ 取 1.0（实际取值查 ASCE 7-22 表 13.6-1，这里只为比较位置的影响）：

![放到屋顶、按应急设施取 I_p = 1.5，电池柜的设计地震力约是地面普通情况的 4 倍](assets/10-natural-hazards-siting/fig-06.svg)

地面、$`I_p = 1.0`$ 时设计力是 7.85 kN（0.40 $`W_p`$），$`I_p = 1.5`$ 时是 11.77 kN（0.60 $`W_p`$）；放到半高（z/h = 0.5）且 $`I_p = 1.5`$，升到 20.37 kN（1.04 $`W_p`$）；放到屋顶，$`I_p = 1.0`$ 是 21.12 kN（1.08 $`W_p`$），$`I_p = 1.5`$ 是 31.68 kN（1.62 $`W_p`$），为地面普通情况的 4.04 倍，比电池柜自重还大。屋顶上常见的冷却塔、干冷器和柴发，地震力都要按这个量级考虑。

FM DS 5-32 的抗震条款落在同一批设备上：消防管道与气瓶组、服务器机柜、大型机与自动磁带库、防静电地板（基座用机械锚固到结构楼板并加斜撑）、空调机组与冷冻水管、跨越机房上方的水管、大于一定尺寸的线槽，以及 UPS 电池架和电池在架上的固定；在做过场地抗震分析的前提下，设备下方的隔震垫可以替代锚固[[3]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。TIA-942-2005 建议所有设施按重要性系数 I = 1.5 设计，位于地震分区 3、4 区的设备机柜底部固定、顶部加撑[[14]](http://wpage.unina.it/rcanonic/didattica/dcn/docs/TIA-942.pdf)。

### 4.2 震后的设施：管线、余震和燃料

日本机械学会（JSME）对 2011 年东日本大地震的调查报告覆盖的是一般工业设施，不专门针对数据中心，但几条发现对机房同样适用[[20]](https://www.jsme.or.jp/jsme/uploads/2016/08/Chapter-3-final.pdf)：

- 地面运动造成的损伤中，管道支架失效、储罐屈曲、设备基础损坏分布很广；
- 管道多在支架处或与其他设备的连接处破坏，漏出的水常造成二次损害，包括让电气设备出问题，报告建议在规划阶段就考虑设施布局；
- 主震后的大余震（4 月 7 日和 4 月 11 日）造成了额外损伤，有的设施在余震里受损比主震还重；
- 电力、供水和燃料的中断与短缺拖慢了恢复，计划停电打乱了通勤，报告建议为应急发电机储备燃料。

2018 年北海道胆振东部地震给出了更直接的电网数据。电力广域运营推进机关（OCCTO）的检证委员会最终报告写明：9 月 6 日 3:07 发生地震，3:25 北海道全域停电，相隔 18 分钟；起因是苫东厚真电厂 1、2、4 号机组停机，叠加地震造成的 4 回输电线路故障导致水电停机；从全域停电到恢复对大部分地区供电，用了约 45 小时[[8]](https://www.occto.or.jp/assets/iinkai/hokkaido_kensho/files/181219_hokkaido_saishu_gaiyou.pdf)。对一座数据中心来说，这意味着区域内的站点同时失去市电，最长近两天，柴发燃料和补油成为主要限制，第 5.3 节的石狩数据中心就是这种处境。

### 4.3 选址：灾害、生命线、气候与距离

选址时可以放在一起比较的条件有四组，图 7 把它们列成一棵检查树。

![选址要同时看灾害、生命线、气候和距离四条线](assets/10-natural-hazards-siting/fig-07.svg)

- **灾害暴露**：洪水看 500 年一遇水位和 0.3–0.6 m 超高[[3]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)，地震看断层和 FM 地震分区，雷暴看当地地闪密度。三者都可以用第 1 章的公式换算成寿命期概率。
- **生命线**：FM 要求至少两路市电进线来自不同变电站，变电站之间在电气上尽量独立，一路故障不会让另一路跳闸，任何单一事件（变电站火灾、车辆撞击、山火、开挖）都不能同时影响两路，单路即可带满全部负载[[3]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)；燃料按第 2.2 节的 24 小时要求。通信线路方面，TIA-942-2005 提醒，只找多家运营商并不能保证连续性，因为它们常共享局房和路权；建议服务来自不同运营商局端，到局端的路径异路由，全程至少间隔 20 m，两个入局人孔和引入管道位于建筑两侧、相距至少 20 m[[14]](http://wpage.unina.it/rcanonic/didattica/dcn/docs/TIA-942.pdf)。
- **气候**：气候决定自然冷却能用多少小时，也决定热浪时冷机的余量。The Green Grid 的白皮书按 ASHRAE 2011 区间重算了自然冷却地图：在 A2 允许区间（短时允许到 35 ℃）下，北美 75%、欧洲 97% 的地区全年每小时都可用风侧节能器，日本只有 14%；设备能在 A3 区间（短时 40 ℃）运行时，91% 到 99% 的地区全年可用，包括日本[[21]](https://datacenters.lbl.gov/sites/default/files/WP46UpdatedAirsideFreeCoolingMapsTheImpactofASHRAE2011AllowableRanges.pdf)。设计湿球温度和热浪下的冷机失效见 [FAC-06](./06-chillers-heatwave.md)。
- **距离**：两个站点离得越远，共享同一场风暴、同一个电网的可能越小，同步复制的时延也越大。AWS 的表述是同一区域内的可用区彼此相距最远约 100 km（60 英里），既能避开市电、断水、光缆中断、地震、火灾、龙卷风和洪水这类共同命运，又能以个位数毫秒的时延做同步复制[[10]](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/availability-zones.html)。Availability Digest 在 Sandy 汇编里则提出疑问：Sandy 的风场跨度上千英里时，主备站点相距 100 英里是否足够[[12]](https://availabilitydigest.com/public_articles/0712/hurricane_sandy.pdf)；NHC 的报告记录，Sandy 登陆前热带风暴级风区的直径约 870 n mi（约 1,000 英里）[[13]](https://www.nhc.noaa.gov/data/tcr/AL182012_Sandy.pdf)。距离与时延的算术见 [NET-12](https://zyaochen.github.io/sre-network/12-multi-dc-ha/)，可用区之间共享什么见 [FAC-11](./11-physical-fault-domains.md)。

四组条件之间有取舍。地闪密度低、离河远的场地，可能离变电站和光缆骨干也远；气候凉爽、自然冷却小时数多的地区，可能处在地震带上。选址的结果通常是接受其中一两项风险偏高，再用防护等级和跨站点冗余补上，关键是把接受了哪些风险写下来，并让它出现在后面的容量和容灾规划里。

## 第 5 章 · 典型故障与公开事故：雷击、电压骤升与地震停电

三起公开事故分别对应三种外部灾害进入机房的路径。Google 2015 年这起事件在 [FAC-02](./02-ups-generator.md) 第 5.4 节作为电池放电问题简述过，这里补全它的经过，侧重雷击与存储；Azure 2018 年和さくらインターネット 2018 年两起未在本书其他篇展开。

### 5.1 【公开事故】Google Compute Engine europe-west1-b（2015-08-13）：电网四次雷击与写缓存

europe-west1-b 可用区位于比利时圣吉斯兰（St. Ghislain）[[22]](https://cloud.google.com/compute/docs/regions-zones)。Google 发布在状态页上的事后分析写道，太平洋夏令时 8 月 13 日 09:19，为这座欧洲数据中心供电的当地电网遭到四次连续雷击，承载 GCE 持久盘容量的存储系统短暂失电[[5]](https://status.cloud.google.com/incident/compute/15056)。

![电网四次雷击之后，持久盘的零星报错持续到 8 月 17 日](assets/10-natural-hazards-siting/fig-08.svg)

复盘里的经过可以按时间排开[[5]](https://status.cloud.google.com/incident/compute/15056)：

- 自动辅助系统很快恢复了供电，存储系统也设计了电池后备；但一部分最近写入的数据所在的存储系统，更容易受长时间或反复电池放电的影响。
- 状态页把事件开始记为 09:25，11:14 发布第一条公告（距雷击 1 小时 55 分），提示该区实例可能遇到读错误。
- 13:00 的更新说，易受影响的持久盘不到该区的 1%，服务部分恢复，建议受影响客户从快照恢复。
- 8 月 14 日 13:52，出现部分块读失败的持久盘降到 0.1% 以下；16:53 降到 0.05% 以下，此后降低更新频率。
- 8 月 16 日 09:35 发布最后一次状态更新，状态页窗口共 72 小时 10 分，约三天；事后分析的摘要则写明，部分持久盘的零星 I/O 错误从 8 月 13 日一直持续到 8 月 17 日（周一）。8 月 18 日 02:18 发布事后分析。
- 整个事件期间，约 5% 的标准持久盘至少出现过一次读或写失败；只有 09:19 时已经存在的标准持久盘受影响，SSD 持久盘、快照和本地 SSD 都没有受影响，任何时候都可以从已有快照重建持久盘。
- 绝大多数情况下数据最终写入了稳定存储，但需要人工介入才能让系统恢复正常服务；极少数最近的写入无法恢复，永久丢失的数据不到该区已分配持久盘空间的 0.000001%。

0.000001% 是 $`10^{-8}`$，折算到每 1 PB 已分配空间，丢失量不到 10 MB。数量很小，性质却很重：丢的是已经写入的最近数据，而且无法恢复。

复盘列出的整改有三项：继续升级硬件，提高瞬时断电期间缓存数据的保持能力（多数持久盘已经运行在不易受这种失电模式影响的硬件上）；实施多种相互独立的机制提高持久盘的数据持久性；改进工程师在类似事件中的响应流程。复盘同时写明，这次中断完全由 Google 负责，并提醒客户：一个可用区的实例和持久盘位于同一个 Google 数据中心，无法避开数据中心级的灾害，需要最高可用性的客户要准备好切换到另一个可用区，需要最高持久性的数据可以用快照和地理复制的 Cloud Storage 保存[[5]](https://status.cloud.google.com/incident/compute/15056)。

对本篇的意义有三点。第一，雷没有打在机房上，而是打在电网上，四次连续雷击让存储系统短暂失电，复盘把风险落在长时间或反复的电池放电上，第 3.2 节的频率算例说明这是更常见的路径。第二，供电「很快恢复」并不等于没有损失，损失发生在存储系统的缓存保持这一环，它的时间常数（电池能撑多久、多久充满）比柴发接力的秒级更长，第 3.4 节讲过机制。第三，持久性的兜底来自另一个故障域：快照在这起事件里没有受影响，任何时候都能用来重建持久盘。

### 5.2 【公开事故】Azure South Central US（2018-09-04）：雷击电压骤升停掉制冷

Azure 状态页当时发布的初步 RCA 写明[[6]](https://web.archive.org/web/20180911143420/https://azure.microsoft.com/en-us/status/history/)：9 月 4 日凌晨，强雷暴经过得克萨斯州南部 South Central US 区域附近，区域内多座数据中心的市电出现电压暂降和骤升。UTC 08:42，雷击在市电上造成大幅电压骤升，使一座数据中心的一部分从市电切到柴发；这些电压骤升还让这座数据中心的机械制冷系统停机，尽管现场装有浪涌抑制器。

![雷击引起的电压骤升停掉制冷，47 分钟后存储开始过温关机](assets/10-natural-hazards-siting/fig-09.svg)

接下来的过程[[6]](https://web.archive.org/web/20180911143420/https://azure.microsoft.com/en-us/status/history/)：

- 起初，数据中心靠冷却系统设计中一段随负载变化的热缓冲维持温度；热缓冲耗尽后，温度越过安全运行阈值，设备的自动关机机制启动。
- 部分区域温度上升太快，一些硬件在关机之前已经损坏，其中大量是存储服务器，另有少量网络设备和电源单元。
- UTC 09:29，存储服务器因温度不安全开始关机，客户影响开始。从 08:42 的电压骤升到这里是 47 分钟。
- 雷暴仍在持续时，现场把整座数据中心转到柴发以稳定供电；恢复的第一步是恢复存储单元的软件负载均衡，第二步是更换损坏部件、把数据从损坏的服务器迁到健康服务器，并验证恢复的数据没有损坏。
- 团队决定原地恢复数据，不切到其他数据中心，因为异地复制是异步的，切换会造成有限的数据丢失。
- 大部分受影响服务在 9 月 5 日 UTC 11:00 缓解，距影响开始 25 小时 31 分；全部缓解在 9 月 7 日 UTC 08:40 左右，共 71 小时 11 分。

影响也越出了这个区域。经典资源的管理服务（ASM）主站点在 South Central US 且不支持自动故障转移；北美的一个 Azure AD 站点就在这座数据中心里，认证流量转到其他站点后触发了限流[[6]](https://web.archive.org/web/20180911143420/https://azure.microsoft.com/en-us/status/history/)。Azure DevOps 团队的复盘补充说，VSTS 在该区域的服务从 UTC 09:45 起全部不可用，恢复依赖 Azure 恢复数据中心，用了 21 小时以上；整个 VSTS 事件到 9 月 6 日 UTC 00:05 结束，共 38 小时 20 分。他们没有切到其他区域，原因同样是不愿接受数据丢失；与配对区域 North Central US 之间的往返时延约 70 ms，跨区域同步复制对部分关键服务太慢。复盘写道，可用区正是为防护这次影响 South Central US 的雷击这类事件而设计的，而当时 South Central US 还没有可用区[[23]](https://devblogs.microsoft.com/devopsservice/postmortem-vsts-4-september-2018/)。

对本篇的意义：浪涌保护器装了，雷击照样通过电压骤升停掉了制冷，失效链条是电网扰动、制冷停机、热缓冲耗尽、过温关机，最后才是硬件损坏；RCA 没有提到 IT 供电中断，问题出在制冷。这条链与 [FAC-08](./08-thermal-ride-through.md) 讲的热时间常数直接相关。推断：从电压骤升到存储开始过温关机的 47 分钟，大致是热缓冲加升温的总时长；复盘没有给出制冷停机的精确时刻，也没有给出热缓冲的设计值。初步 RCA 的后续工作项之一，是评估存储单元的硬件设计，提高对环境因素的耐受能力[[6]](https://web.archive.org/web/20180911143420/https://azure.microsoft.com/en-us/status/history/)。

### 5.3 【公开事故】さくらインターネット石狩数据中心（2018-09-06）：全域停电与柴发控制回路故障

さくらインターネット在官方支持站发布了两份通告。地震影响通告写明[[9]](https://support.sakura.ad.jp/mainte/mainteentry.php?id=24776)：

- 9 月 6 日 3:08 前后地震发生，北海道电力对石狩数据中心的特高压供电中断，数据中心靠自备发电设备继续运行；
- 7:00 的更新说，数据中心备有可供非常用发电机连续运行 48 小时的重油；
- 9 月 7 日 0:26，北海道电力恢复了约 50% 所需电量的供电，发电设备因此可以运行更久；燃料的确保得到国家和经济产业省的支持；12:45 的更新说，即使不补油也能运行到周一傍晚，并在石狩市政府和经济产业省等协助下安排了约一周的燃料，部分预计当天开始补油；如因燃料耗尽需要停止服务，至少提前 24 小时通知；
- 9 月 8 日 11:15，补油后的余量可以运行到 9 月 13 日上午；14:30 的更新说，12:30 开始恢复市电，14:05 停止非常用发电设备，并表示全道电力仍然紧张，会配合轮流停电并保持随时重启发电设备的体制。

从 3:08 地震到 9 月 8 日 14:05 停下发电设备，窗口是 58 小时 57 分，比现场储备的 48 小时多出 10 小时 57 分。这段窗口里发电设备并非一直满载：9 月 7 日 0:26 起北海道电力恢复了约 50% 所需电量的供电；同日 12:45 的更新估计，即使不补油也能运行到周一（9 月 10 日）傍晚，晚于 9 月 8 日 12:30 开始恢复市电的时刻。补油则把余量延到了 9 月 13 日上午。

第二份通告是同一天的障害通知[[24]](https://support.sakura.ad.jp/mainte/mainteentry.php?id=24775)：石狩第 2 区的一部分专用服务器从 3:08 到 7:44 无法连接。通告最初把原因写成 UPS 在停电切换时动作异常；9 月 12 日更正为：用于启停非常用发电机的控制回路故障，发电机没有自动启动；3:54 前后手动启动了发电机，但部分 UPS 已经耗尽电池而关机，由这些 UPS 供电的网络设备随之停止，这是服务中断的原因；UPS 重启需要维保厂商到场，因此恢复花了时间。7:44 UPS 恢复供电，8:04 确认服务恢复。通告还写明，受影响客户的服务器本身没有断电，控制回路已经整改为能自动启动，最初认定有问题的 UPS 并无异常。

把两份通告的时间放在一起：从 3:08 到手动启动是 46 分钟，从手动启动到 UPS 恢复供电又用了 3 小时 50 分，通告记录的中断时段（3:08–7:44）合计 4 小时 36 分；到 8:04 确认服务恢复，距 3:08 为 4 小时 56 分。推断：OCCTO 记录的全域停电时刻是 3:25[[8]](https://www.occto.or.jp/assets/iinkai/hokkaido_kensho/files/181219_hokkaido_saishu_gaiyou.pdf)，如果石狩的特高压供电在 3:08 到 3:25 之间的某个时刻中断，而这些 UPS 在 3:54 手动启动前已经关机，它们的电池最多撑了约 29 到 46 分钟；通告没有给出精确的断电时刻，也没有给出 UPS 关机的时刻。

对本篇的意义有两点。第一，地震没有伤到这座数据中心本身，它带来的是一次持续两天多的全域停电，考验的是燃料储备和补油：可供柴发连续运行 48 小时的储备之所以够用，部分是因为第二天就恢复了约一半所需电量的市电；石狩市、经济产业省等协调的补油又把余量延到了 9 月 13 日上午。第二，真正造成服务中断的，是柴发控制回路这一个点，与 [FAC-02](./02-ups-generator.md) 里多起「柴发没有接上、UPS 电池放完」的事故同一类型，外部灾害只是让它在最不能出错的时候暴露出来。

### 5.4 【示意】河边园区的地下油泵

以下为按机制构造的示意场景，数字为算例。

一个园区建在河边，场地标高按 100 年一遇洪水位加 0.3 m 设计，已运行 12 年。机房在二层以上，柴发在室外高台上，主油罐和输油泵在主楼地下室，日用油箱在柴发旁，满箱够 4 小时，液位低告警设在剩余 1 小时。运维团队每年做一次柴发带载测试，从未演练过地下室进水。

一场持续三天的降雨让河水越过设计水位 0.5 m。市电在第二天凌晨因上游变电站进水中断，柴发正常启动带载。地下室排水泵只接在市电上，随之停转，积水在柴发运行 2 小时后漫过输油泵，输油泵停转。日用油箱此时是满的，液位低告警在柴发运行约 5 小时后才出现，值班人员这时才发现输油泵已经停了，离油箱见底只剩约 1 小时。

如果这个园区按第 1 章的口径评估过（设计水位按 100 年一遇近似），它在 12 年里遇到设计洪水的概率是 $`1-(0.99)^{12}`$，即 11.4%；按 FM 的 500 年线加超高设计，同一个位置就需要更高的场地标高，或者把油泵和配电移出地下室。事后复盘列出的问题包括：排水泵没有接后备电源；输油泵与油罐同在地下室，柴发的高度没有起作用；日用油箱的液位告警阈值按「补油失败」而不是「油泵失效」设定，留给人的时间太短；没有像 Peer 1 那样的手工补油路径，也没有从街面直接给日用油箱补油的接口。

## 第 6 章 · Runbook：外部灾害的日常检查与预警后的处置

- [ ] **洪水暴露复核**：用当地洪水图（美国为 FEMA 洪泛区图）核对每个站点的场地标高与 100 年、500 年一遇洪水位的差值；低于 500 年水位加 0.3 m 的站点列入风险清单，并编制洪水应急预案[[3]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)[[11]](https://www.fema.gov/about/glossary/flood-zones)。
- [ ] **寿命期概率表**：对每个站点按 $`1-(1-1/T)^N`$ 计算剩余寿命期内遇到设计洪水的概率，`python3 calc/10.py` 可复算；30 年概率超过 5%（即重现期低于约 585 年）的站点，在容灾规划里按会整站中断处理。
- [ ] **燃油链标高**：逐项列出主油罐、输油泵、油泵配电、日用油箱、注油口的楼层与标高，任何一项低于设计洪水位，柴发的续航按日用油箱容量计算，不按主油罐计算[[12]](https://availabilitydigest.com/public_articles/0712/hurricane_sandy.pdf)。
- [ ] **燃料小时数与补油**：现场燃料不够柴发运行 24 小时的，要有书面补油计划，写明供应商、道路中断时的替代路线和政府协调联系人；每年核对一次实际耗油率[[3]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)[[9]](https://support.sakura.ad.jp/mainte/mainteentry.php?id=24776)。
- [ ] **排水泵后备电源**：确认地下室集水坑水泵接在柴发后备回路上，告警送到有人值守的位置；逆止阀每年检查一次[[3]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。
- [ ] **柴发自动启动回路**：每季度做一次断开市电的真实切换测试，记录从失电到柴发带载的秒数；控制回路故障告警接入值班系统。超过 UPS 后备时间的一半仍未带载，则把手动启动流程写进值班手册并演练（季度频率与「一半」阈值为本篇建议值）[[24]](https://support.sakura.ad.jp/mainte/mainteentry.php?id=24775)。
- [ ] **UPS 电池与反复失电**：雷暴季节用 `upsc <ups>@<host>` 查看 `ups.status`（OL 为市电、OB 为电池）、`battery.charge` 和 `battery.runtime`；一次放电后电池未必充满（UPS 电池的充电时间以厂商规格为准；RAID 缓存电池按 HP 的说法需要 30 分钟到 2 小时），这段时间再失电的风险在值班交接里写明[[17]](https://community.hpe.com/hpeb/attachments/hpeb/itrc-275/11210/3/HP%20Smart%20Array-c00687518.pdf)。
- [ ] **RAID 写缓存保护**：用 `storcli /c0/bbu show` 或 `storcli /c0/cv show` 查看电池或闪存保护模块状态；Dell 白皮书指出充电期间不宜使用回写缓存，发现充电时仍在回写的，改为直写或换成闪存保护[[18]](https://i.dell.com/sites/csdocuments/shared-content_data-sheets_documents/en/nv-cache-for-host-based-raid-controllers.pdf)。
- [ ] **浪涌保护器状态**：按 Type 1、Type 2、Type 3 分级列出每台 SPD 的位置[[7]](https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf)，巡检状态窗口或遥信，出现劣化指示即更换；每次雷暴后检查一次。
- [ ] **接地与等电位**：每年测一次接地电阻，超过 10 Ω 或比上次升高 50% 以上（50% 为本篇建议值）则排查；新增进线、光缆金属护套、管道都要接到总等电位连接排[[7]](https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf)[[16]](https://library.e.abb.com/public/ee4d371685e544e09e8d9712fbd716c9/IEC%20BS%20EN%2062305%201%20-%204.pdf)。
- [ ] **抗震锚固**：位于地震区的站点，核对 UPS 电池架、屋顶设备、防静电地板基座和跨机房水管的锚固与支撑，屋顶设备按楼层放大后的设计力校核（本篇示意参数下，I_p 相同时屋顶约是地面的 2.7 倍；屋顶取 I_p = 1.5 时约是地面 I_p = 1.0 的 4 倍）[[19]](https://www.wbdg.org/FFC/DOD/UFC/UFC_3-301-01_NONSTRUCTURAL_COMPONENT_DESIGN_RC_I_TO_IV.pdf)[[3]](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)。
- [ ] **灾害预警后的动作**：收到强雷暴、洪水或台风预警时，提前把站点切到柴发或确认柴发可用、补满燃料（Sandy 登陆前 Telx 提前转到柴发供电，Equinix 为各机房备足 48 小时燃料[[12]](https://availabilitydigest.com/public_articles/0712/hurricane_sandy.pdf)），确认跨可用区副本健康和快照时间点[[5]](https://status.cloud.google.com/incident/compute/15056)；预警期间暂停该站点上的变更（本篇建议）。

## 延伸阅读

- 📎 [FAC-01｜供电｜数据中心供电链解剖：市电、中压、变压器、ATS、UPS、PDU 与 PSU 的冗余拓扑](./01-power-chain.md)：AWS 2012 年北弗吉尼亚雷暴断电与 2011 年都柏林变压器故障的完整经过。
- 📎 [FAC-02｜供电｜UPS 与柴油发电机：电池放电时长、柴发启动带载、燃料储备与切换失败](./02-ups-generator.md)：本篇第 5.1、5.3 节里电池后备时长与柴发切换失败的机制。
- 📎 [FAC-06｜制冷｜冷机、冷却塔与热浪：制冷链冗余、设计湿球温度与极端高温下的制冷失效](./06-chillers-heatwave.md)：雷击电压暂降导致冷机跳机，以及气候对选址的另一面。
- 📎 [FAC-08｜制冷｜制冷中断后的热时间常数：升温速率、蓄冷、温度告警阈值与有序关机次序](./08-thermal-ride-through.md)：第 5.2 节 47 分钟热缓冲背后的升温算术。
- 📎 [FAC-09｜灾害与故障域｜火灾与灭火：锂电池热失控、气体与水喷淋、早期烟雾探测与整栋楼损毁](./09-fire-suppression.md)：另一类会带走整栋楼的灾害。
- 📎 [FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障](./11-physical-fault-domains.md)：可用区之间的距离与共享设施。
- 📎 [SRE-03｜地基｜可用性的乘法、冗余的加法：故障域、相关故障与爆炸半径](https://zyaochen.github.io/sre-runbook/03-failure-domains/)：相关故障让冗余打折的方法论。
- 📎 [SRE-11｜韧性｜容灾的目标：RTO/RPO、容灾等级与成本](https://zyaochen.github.io/sre-runbook/11-dr-objectives/)：Azure 选择原地恢复数据而不切到其他数据中心，背后是 RPO 的取舍；Google 的复盘则提醒客户自己准备切换到另一个可用区。
- 📎 [NET-12｜多数据中心｜多活与跨地域网络：光速时延下限、同城双活、异地单元化与流量逃逸](https://zyaochen.github.io/sre-network/12-multi-dc-ha/)：站点距离与同步复制时延的算术。
- 📎 [DATA-05｜存储引擎｜静默损坏、逻辑误删与 PITR 恢复：端到端校验和、物理快照、日志回放速度与恢复演练算术](https://zyaochen.github.io/sre-data/05-corruption-backup-pitr/)：已确认写入丢失之后，快照与恢复演练怎样兜底。

## 参考文献

[1] U.S. Geological Survey. Floods: Recurrence Intervals and 100-Year Floods, USGS Water Science School (n.d.) [https://www.usgs.gov/water-science-school/science/100-year-flood](https://www.usgs.gov/water-science-school/science/100-year-flood)

[2] Paul A. Ensminger, Daniel M. Wagner, Amanda Whaling. Magnitude and Frequency of Floods in the Coastal Plain Region of Louisiana, 2016, USGS Scientific Investigations Report 2024–5031 (2024) [https://pubs.usgs.gov/sir/2024/5031/sir20245031.pdf](https://pubs.usgs.gov/sir/2024/5031/sir20245031.pdf)

[3] FM Global. Property Loss Prevention Data Sheet 5-32: Data Centers and Related Facilities, Interim Revision January 2024 (2024) [https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf](https://fireprotectionsupport.nl/wp-content/uploads/2024/03/FMDS0532-2024-01.pdf)

[4] FEMA. Highlights of ASCE 24-14 Flood Resistant Design and Construction (2015) [https://www.fema.gov/sites/default/files/2020-07/asce24-14_highlights_jan2015.pdf](https://www.fema.gov/sites/default/files/2020-07/asce24-14_highlights_jan2015.pdf)

[5] Google Cloud. Google Compute Engine Incident #15056: Persistent Disk issue in europe-west1-b (2015) [https://status.cloud.google.com/incident/compute/15056](https://status.cloud.google.com/incident/compute/15056)

[6] Microsoft Azure. South Central US – Preliminary RCA, Azure Status History, Wayback Machine snapshot of 2018-09-11 (2018) [https://web.archive.org/web/20180911143420/https://azure.microsoft.com/en-us/status/history/](https://web.archive.org/web/20180911143420/https://azure.microsoft.com/en-us/status/history/)

[7] DEHN SE. Lightning Protection Guide, 3rd updated edition, Publication No. DS702/E/2014 (2014) [https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf](https://www.dehn-international.com/sites/default/files/media/files/lpg_en_complete.pdf)

[8] 電力広域的運営推進機関（OCCTO）. 平成30年北海道胆振東部地震に伴う大規模停電に関する検証委員会 最終報告 概要 (2018) [https://www.occto.or.jp/assets/iinkai/hokkaido_kensho/files/181219_hokkaido_saishu_gaiyou.pdf](https://www.occto.or.jp/assets/iinkai/hokkaido_kensho/files/181219_hokkaido_saishu_gaiyou.pdf)

[9] さくらインターネット. 9月06日03時08分頃に発生した地震による弊社サービスへの影響について (2018) [https://support.sakura.ad.jp/mainte/mainteentry.php?id=24776](https://support.sakura.ad.jp/mainte/mainteentry.php?id=24776)

[10] Amazon Web Services. AWS Fault Isolation Boundaries: Availability Zones, AWS Whitepaper (n.d.) [https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/availability-zones.html](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/availability-zones.html)

[11] FEMA. Flood Zones, FEMA Glossary (n.d.) [https://www.fema.gov/about/glossary/flood-zones](https://www.fema.gov/about/glossary/flood-zones)

[12] W. H. Highleyman. Hurricane Sandy, The Availability Digest (2012) [https://availabilitydigest.com/public_articles/0712/hurricane_sandy.pdf](https://availabilitydigest.com/public_articles/0712/hurricane_sandy.pdf)

[13] Eric S. Blake, Todd B. Kimberlain, Robert J. Berg, John P. Cangialosi, John L. Beven II. Tropical Cyclone Report: Hurricane Sandy (AL182012), National Hurricane Center (2013) [https://www.nhc.noaa.gov/data/tcr/AL182012_Sandy.pdf](https://www.nhc.noaa.gov/data/tcr/AL182012_Sandy.pdf)

[14] Telecommunications Industry Association. ANSI/TIA-942-2005 Telecommunications Infrastructure Standard for Data Centers (2005) [http://wpage.unina.it/rcanonic/didattica/dcn/docs/TIA-942.pdf](http://wpage.unina.it/rcanonic/didattica/dcn/docs/TIA-942.pdf)

[15] Barb Darrow. How Good Prep and a Bucket Brigade Kept Peer 1 Online During Hurricane Sandy (GigaOm, reposted by Squarespace, 2012) [https://www.squarespace.com/press-coverage/2012-10-31-how-good-prep-and-a-bucket-brigade-kept-peer-1-online-during-hurricane-sandy](https://www.squarespace.com/press-coverage/2012-10-31-how-good-prep-and-a-bucket-brigade-kept-peer-1-online-during-hurricane-sandy)

[16] ABB Furse. Technical Reference: IEC/BS EN 62305-1 to -4, Total Solution to Earthing & Lightning Protection (2015) [https://library.e.abb.com/public/ee4d371685e544e09e8d9712fbd716c9/IEC%20BS%20EN%2062305%201%20-%204.pdf](https://library.e.abb.com/public/ee4d371685e544e09e8d9712fbd716c9/IEC%20BS%20EN%2062305%201%20-%204.pdf)

[17] Hewlett-Packard. HP Smart Array Controller Technology, Technology Brief, 4th edition (2011) [https://community.hpe.com/hpeb/attachments/hpeb/itrc-275/11210/3/HP%20Smart%20Array-c00687518.pdf](https://community.hpe.com/hpeb/attachments/hpeb/itrc-275/11210/3/HP%20Smart%20Array-c00687518.pdf)

[18] Dell Inc. Non-Volatile Cache for Host-Based RAID Controllers, White Paper Revision 2 (2011) [https://i.dell.com/sites/csdocuments/shared-content_data-sheets_documents/en/nv-cache-for-host-based-raid-controllers.pdf](https://i.dell.com/sites/csdocuments/shared-content_data-sheets_documents/en/nv-cache-for-host-based-raid-controllers.pdf)

[19] U.S. Department of Defense. Seismic Design Guide for Architectural, Mechanical, and Electrical Components for RC I to IV Structures, UFC 3-301-01 (2024) [https://www.wbdg.org/FFC/DOD/UFC/UFC_3-301-01_NONSTRUCTURAL_COMPONENT_DESIGN_RC_I_TO_IV.pdf](https://www.wbdg.org/FFC/DOD/UFC/UFC_3-301-01_NONSTRUCTURAL_COMPONENT_DESIGN_RC_I_TO_IV.pdf)

[20] Satoshi Fujita, Izumi Nakamura, Osamu Furuya, Keisuke Minagawa, Tetsuya Watanabe, Takayoshi Kamada. Chapter 3: Damage to Machines and Equipment, and Good Practices for Seismic Countermeasures, Report of the JSME Research Committee on the Great East Japan Earthquake Disaster (2014) [https://www.jsme.or.jp/jsme/uploads/2016/08/Chapter-3-final.pdf](https://www.jsme.or.jp/jsme/uploads/2016/08/Chapter-3-final.pdf)

[21] The Green Grid (Tom Harvey, Michael Patterson, John Bean, eds.). White Paper #46: Updated Air-Side Free Cooling Maps: The Impact of ASHRAE 2011 Allowable Ranges (2012) [https://datacenters.lbl.gov/sites/default/files/WP46UpdatedAirsideFreeCoolingMapsTheImpactofASHRAE2011AllowableRanges.pdf](https://datacenters.lbl.gov/sites/default/files/WP46UpdatedAirsideFreeCoolingMapsTheImpactofASHRAE2011AllowableRanges.pdf)

[22] Google Cloud. Regions and Zones, Compute Engine Documentation (2026) [https://cloud.google.com/compute/docs/regions-zones](https://cloud.google.com/compute/docs/regions-zones)

[23] Azure DevOps SRE. Postmortem: VSTS 4 September 2018 (Azure DevOps Service Blog, 2018) [https://devblogs.microsoft.com/devopsservice/postmortem-vsts-4-september-2018/](https://devblogs.microsoft.com/devopsservice/postmortem-vsts-4-september-2018/)

[24] さくらインターネット. 障害発生のお知らせ：さくらの専用サーバ 石狩リージョン 第2ゾーンの一部 (2018) [https://support.sakura.ad.jp/mainte/mainteentry.php?id=24775](https://support.sakura.ad.jp/mainte/mainteentry.php?id=24775)

---

上一篇：[FAC-09｜灾害与故障域｜火灾与灭火：锂电池热失控、气体与水喷淋、早期烟雾探测与整栋楼损毁](./09-fire-suppression.md) · [目录](./README.md) · 下一篇：[FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障](./11-physical-fault-domains.md)
