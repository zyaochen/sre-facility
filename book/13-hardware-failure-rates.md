# FAC-13｜硬件机群｜硬件故障率：磁盘 AFR、DRAM 错误、浴缸曲线与故障率统计口径

> **一句话**：机群里的硬件故障率是一个带口径的统计量：分子是谁判定的失效，分母是盘日还是盘数，样本有多少盘日，三样不写清楚，两份报告里的数字没法放在一起比。数据手册的 MTBF 只给出一个总体速率，现场 AFR 常是它的几倍；浴缸曲线在现场很少完整出现；DRAM 错误集中在少数机器上；同批次、同固件的盘会一起坏，冗余算术里的独立假设在这里失效。
>
> 🎯 **这篇文档解决什么问题**：线上常见四个反直觉现象。第一，厂商标称 MTBF 250 万小时、AFR 0.35%，机群里实际每年坏掉的比例常常是它的几倍，没有人违约。第二，某个新型号上架一个季度 AFR 是 0%，换算成置信区间，上界可以超过 10%。第三，教科书里的浴缸曲线，在 FAST 2007 约 10 万块盘的更换记录里看不到平坦的谷底，SSD 的早期失效期长到一年以上。第四，「三分之一的机器每年都有内存可纠正错误」和「1% 的服务器占了 97.8% 的错误」可以同时成立，按平均值做的告警阈值会同时漏掉坏机器、误伤好机器。
>
> 使用方式：第 1 章讲 AFR 的分子、分母、置信区间和一个机群每天坏几块；第 2 章讲 MTBF 标称值与现场 AFR 的换算和差距；第 3 章检验浴缸曲线在磁盘和 SSD 上是否成立；第 4 章讲 DRAM 的 CE、UE 口径与集中度；第 5 章用 Backblaze 3TB 硬盘批次这起公开事件与 HPE SSD 固件计时缺陷的厂商公告说明独立假设怎样失效。值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月，算例由 `calc/13.py` 复算。

## 导读 · 先给结论

- **AFR 的分母是盘日**：Backblaze 的年化失效率按「失效数 ÷（盘日 ÷ 365）× 100」计算 [[1]](https://www.backblaze.com/blog/hard-drive-failure-rates-q3-2016/)。2026 年第二季度，354,415 块数据盘累计 31,553,350 盘日、失效 1,498 块，季度 AFR 为 1.73%；建档以来累计 558,148,607 盘日、21,609 块失效，终身 AFR 为 1.41% [[2]](https://www.backblaze.com/blog/backblaze-drive-stats-for-q2-2026/)。按 95% 置信区间算，同一季度全机群的 AFR 在 1.65% 到 1.82% 之间；只有 1 万盘日的型号坏 1 块，区间是 0.09% 到 20.34%。
- **标称与现场差几倍**：Schroeder 与 Gibson 在 FAST 2007 分析了约 10 万块盘的更换记录，数据手册的 MTTF 对应的年失效率最多 0.88%，现场年更换率常见 2%–4%，个别系统达到 13% [[3]](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)。今天的数据中心盘标称 MTBF 250 万小时、AFR 0.35%，数据手册注明这是在 220 TB/年、40℃ 下的总体估计，不预测单块盘 [[4]](https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/product/data-center-drives/ultrastar-dc-hc500-series/data-sheet-ultrastar-dc-hc550.pdf)。
- **浴缸曲线在现场不完整**：FAST 2007 的数据里看不到显著的早期失效，更换率从第二年起逐年上升 [[3]](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)；Backblaze 三次按盘龄重算，失效率峰值从 2013 年数据的 13.73%（3 年 3 个月）推迟到 2025 年数据的 4.25%（10 年 3 个月）[[5]](https://www.backblaze.com/blog/are-hard-drives-getting-better-lets-revisit-the-bathtub-curve/)。NetApp 的 140 万块企业级 SSD 里，3D-TLC 和 eMLC 盘的失效率先上升 12–15 个月、再下降 6–12 个月才稳定 [[6]](https://www.usenix.org/conference/fast20/presentation/maneas)。
- **DRAM 错误常见而集中**：Google 2009 年的机群里约三分之一的机器每年至少有 1 次可纠正错误（CE），每年有 1.3% 的机器遇到不可纠正错误（UE）[[7]](https://doi.org/10.1145/1555349.1555372)；Meta 2015 年的数据里，CE 最多的 1% 服务器占全部 CE 的 97.8% 以上 [[8]](https://doi.org/10.1109/DSN.2015.57)。出现 CE 的内存条，同月或下个月出 UE 的概率升高 9–400 倍（同月 27–400 倍，下个月 9–47 倍），绝对值仍只有每月 0.1%–2.3% [[7]](https://doi.org/10.1145/1555349.1555372)。
- **独立假设会整批失效**：HPE 2019 年 11 月的客户公告写明，部分 SAS SSD 固件在通电满 32,768 小时时失效，数据不可恢复，同时上线的盘很可能几乎同时失效 [[9]](https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us)。Backblaze 2012 年起上架的 4,829 块 Seagate 3TB 盘，2014 年当年失效 47.2% [[10]](https://www.backblaze.com/blog/3tb-hard-drive-failure/)。

本篇是全书硬件可靠性维度的第一篇，回答部件按什么速率坏，后面三篇接着回答坏了以后怎么办：[FAC-14](./14-burn-in-acceptance.md) 用上线前老化拦截早期失效和问题批次，[FAC-15](./15-repair-rma-spares.md) 用本篇的每日期望失效数决定备件池，[FAC-16](./16-firmware-bmc-fleet.md) 讲固件分批升级，防止第 5 章那种同固件同时失效。物理故障域维度里，[FAC-11](./11-physical-fault-domains.md) 讲空间上的共享设施，本篇第 5 章讲的是部件层面的共享：同一批次和同一版固件。

![同叫故障率，分子和分母可以完全不同](assets/13-hardware-failure-rates/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · 统计口径 | 看板上的 AFR 怎么来的，能不能拿来排序，每天坏几块 | 盘日分母、失效判定、卡方置信区间、泊松日失效数 | Backblaze 公开数据集、`calc/13.py` |
| 第 2 章 · 标称与现场 | MTBF 250 万小时为什么每年还坏 1% 以上 | MTBF 与 AFR 换算、试验工况、更换与失效的定义差 | 数据手册脚注、现场更换记录 |
| 第 3 章 · 浴缸曲线 | 新盘和老盘谁更容易坏 | 早期失效、磨损提前、Weibull 形状参数 | 按盘龄分桶的 AFR、更换间隔分布 |
| 第 4 章 · DRAM 错误 | 有 CE 的内存条要不要换 | CE/UE 定义、FIT/Mbit、集中度、CE 预示 UE | EDAC 计数器、页面下线 |
| 第 5 章 · 公开事故 | 冗余为什么会同时失效 | 同批次缺陷、固件通电时长计数 | Backblaze 分析、HPE 客户公告 |
| 第 6 章 · Runbook | 机群故障率怎么盯、阈值怎么定 | 12 项可量化检查 | `smartctl`、`nvme smart-log`、EDAC sysfs |

## 第 1 章 · 统计口径：AFR 的分子、分母与样本量

同一批盘，按盘数算和按盘日算，年失效率可以差三倍；同一个 AFR，1 万盘日和 1,000 万盘日的可信程度差两个数量级。

### 1.1 AFR = 失效数 ÷ 盘年

Backblaze 自 2013 年起每天给机群里每一块在役盘拍一张快照，每块盘每天一行，包含盘的基本信息（型号、序列号、容量、当天是否失效）和 SMART 统计，按季度公开 [[22]](https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data)。年化失效率的公式在 2016 年第三季度的报告里写得很直接：AFR =（失效数 ÷（盘日 ÷ 365））× 100 [[1]](https://www.backblaze.com/blog/hard-drive-failure-rates-q3-2016/)。

$$\text{AFR} = \frac{F}{D / 365}$$

其中 $`F`$ 是统计期内失效的盘数，$`D`$ 是盘日，即每块盘在统计期内在役的天数之和。$`D/365`$ 是以盘年计的暴露量。用 2026 年第二季度的汇总行复算：

```text
$ python3 calc/13.py
== 1. AFR = failures / (drive days / 365)  [Backblaze Q2 2026]
  quarter: 1,498 failures / (31,553,350 / 365 = 86,447.5 drive-years) = 1.73%
  lifetime: 21,609 / (558,148,607 / 365 = 1,529,174.3 drive-years) = 1.41%
  average drives in service = 31,553,350 / 91 = 346,740 (vs 354,415 analyzed at quarter end)
  failures per day in Q2 = 1,498 / 91 = 16.5
  illustrative: 1,000 drives join with 31 days left, 2 fail: by count 0.2% (x4 = 0.8%), by drive-years 2.35%
```

两个数字和报告一致：季度 1.73%，终身 1.41% [[2]](https://www.backblaze.com/blog/backblaze-drive-stats-for-q2-2026/)。第三行说明了为什么不用盘数作分母：季末分析的是 354,415 块盘，按 91 天平均下来在役的只有 346,740 块，季度中途有盘上架、有盘退役。最后一行是示意：1,000 块盘在季度第 61 天上架，只在役 31 天，坏了 2 块；按盘数算这个季度是 0.2%，乘以 4 年化成 0.8%；按盘年算是 2.35%，差约 3 倍。新型号大批上架的季度，按盘数算的失效率会系统性偏低。

### 1.2 分子：谁来判定一块盘坏了

分母定下来以后，分子的口径差别更大。Backblaze 2016 年的报告列出了三条判定一块盘失效的条件：盘不能上电或不能被操作系统识别；盘不能同步进 RAID 阵列或纠删码组，或同步后掉出；所用的 SMART 统计值超过阈值 [[11]](https://www.backblaze.com/blog/hard-drive-reliability-stats-q1-2016/)。第三条意味着有些盘还能读写，就按预测性策略被判了失效。

其他研究的分子各不相同：

- **更换率（ARR）**：FAST 2007 的 Schroeder 与 Gibson 用的是现场更换记录，一块盘被换下就算一次，不论厂商事后检测是否合格 [[3]](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)；NetApp 的 SSD 研究把 ARR 定义为失效设备数除以设备年 [[6]](https://www.usenix.org/conference/fast20/presentation/maneas)。
- **出错率**：Meta 的 SSD 研究把至少报告过一次不可纠正错误的盘算作失效，各平台的比例在 4.2% 到 34.1% 之间 [[12]](https://doi.org/10.1145/2745844.2745848)；这个分子数的是报过错的盘，不等于被换下的盘。
- **发生率与 FIT**：DRAM 研究常用一年里至少出现一次 CE 的机器比例，或者每十亿器件小时、每 Mbit 的错误次数（FIT/Mbit）[[7]](https://doi.org/10.1145/1555349.1555372)。前者数的是机器，后者数的是错误事件，一台机器一年可以贡献几万次。

![AFR 的分母是盘日，不是盘数](assets/13-hardware-failure-rates/fig-03.svg)

Backblaze 的 3TB 硬盘分析里还有一个中间状态：一个存储节点里有盘失效时，同节点的其他盘被一起拔下送测，标为 removed，不计入 failed；送测的这批盘里约 75% 没通过两项台架测试中的一项 [[10]](https://www.backblaze.com/blog/3tb-hard-drive-failure/)。如果只数 failed，这一型号的失效率被低估；如果把 removed 全算进去，又会把通过测试的约四分之一好盘也算成坏盘。看任何一份故障率报告，先找它的失效定义。

### 1.3 样本量：1 万盘日能说明什么

Backblaze 的季度表只收录在役超过 100 块且累计超过 10,000 盘日的型号，年表要求超过 250 块、50,000 盘日，终身表要求超过 500 块、100,000 盘日 [[2]](https://www.backblaze.com/blog/backblaze-drive-stats-for-q2-2026/)。门槛之下的型号仍在原始数据里，只是不进表。门槛能挡住极端噪声，挡不住小样本的宽区间。

失效率恒定时，失效数服从泊松分布，NIST/SEMATECH 的工程统计手册给出了定时截尾数据的卡方区间：MTBF 落在 $`2T/\chi^2_{1-\alpha/2,\,2(r+1)}`$ 到 $`2T/\chi^2_{\alpha/2,\,2r}`$ 之间，$`T`$ 是总运行时间，$`r`$ 是失效数；零失效时只有单侧下界 $`T/(-\ln\alpha)`$ [[13]](https://www.itl.nist.gov/div898/handbook/apr/section4/apr451.htm)。取倒数就是失效率的区间。

```text
== 2. 95% confidence intervals (chi-square, NIST e-Handbook 8.4.5.1)
  quarterly threshold, 1 failure: 10,000 drive days, AFR 3.65%, 95% CI [0.09%, 20.34%], width x220.1
  120 drives x 91 days, 3 failures (illustrative): 10,920 drive days, AFR 10.03%, 95% CI [2.07%, 29.30%], width x14.2
  120 drives x 91 days, 1 failure (illustrative): 10,920 drive days, AFR 3.34%, 95% CI [0.08%, 18.62%], width x220.1
  Q2 2026 all drives: 31,553,350 drive days, AFR 1.73%, 95% CI [1.65%, 1.82%], width x1.1
  same observed AFR 3.65% (1 failure per 10,000 drive days) at growing exposure:
        10,000 drive days,     1 failures: [0.09%, 20.34%]
        50,000 drive days,     5 failures: [1.19%, 8.52%]
       100,000 drive days,    10 failures: [1.75%, 6.71%]
     1,000,000 drive days,   100 failures: [2.97%, 4.44%]
    10,000,000 drive days, 1,000 failures: [3.43%, 3.88%]
  ST10000NM0086 Q2 2026: 22 failures in 86,092 drive days -> AFR 9.33%, 95% CI [5.85%, 14.12%]
  zero failures in 50,000 drive days: one-sided 95% upper AFR = 2.19%
  zero failures in 10,000 drive days: one-sided 95% upper AFR = 10.93%
```

刚好过季度门槛的型号，1 万盘日坏 1 块，点估计 3.65%，95% 区间是 0.09% 到 20.34%，上下界差 220 倍；同一个 3.65% 积累到 100 万盘日，区间收窄到 2.97%–4.44%。全机群一个季度 3,155 万盘日，区间只有 1.65%–1.82%。零失效同样有上界：1 万盘日一块没坏，95% 单侧上界是 10.93%；5 万盘日一块没坏，上界是 2.19%，仍高于全机群的 1.73%。

![1 万盘日坏 1 块，95% 区间从 0.09% 到 20.34%](assets/13-hardware-failure-rates/fig-04.svg)

2026 年第二季度 AFR 最高的型号是 Seagate ST10000NM0086，9.33%，该型号在役 965 块，季度内坏了 22 块 [[2]](https://www.backblaze.com/blog/backblaze-drive-stats-for-q2-2026/)。报告列出它的盘日是 86,092，95% 区间是 5.85%–14.12%。下界仍是全机群的 3 倍多，这个型号偏高可以确认；季度表里两个只差一两个百分点的型号，多数时候排不出先后。

### 1.4 一个机群每天坏几块

AFR 换成每天的期望失效数只差一步：

$$\lambda_{\text{day}} = \frac{N \times \text{AFR}}{365}$$

Backblaze 第二季度 91 天坏了 1,498 块，平均每天 16.5 块；按季末 354,415 块、AFR 1.73% 代入公式，每天 16.8 块，两者的差来自季末盘数高于季度平均在役数。失效相互独立时，每天的失效数服从均值为 $`\lambda_{\text{day}}`$ 的泊松分布，可以据此算出「正常的坏日子」有多坏：

```text
== 4. Expected failures per day in a fleet (Poisson)
  illustrative fleet 100,000 drives, AFR 1.5%: 4.11 per day, 28.8 per week
    P(>= 8 in one day) = 5.79% -> 21.1 days a year
    P(>= 10 in one day) = 0.97% -> 3.5 days a year
    99th percentile per day = 9, per week = 42
  Backblaze scale 354,415 drives at 1.73%: 16.8 per day
```

一个 10 万块盘、AFR 1.5% 的机群（示意参数），平均每天坏 4.11 块、每周 28.8 块；一天坏 8 块以上的概率是 5.79%，一年里约有 21.1 天；一天坏 10 块以上的概率是 0.97%，一年约 3.5 天；每天的 99% 分位是 9 块，每周是 42 块。这些数可以直接用来排换盘人力和备件，备件池的完整算法见 [FAC-15](./15-repair-rma-spares.md)。

泊松模型的前提是独立。第 3.4 节会看到换盘间隔有聚集，第 5 章会看到同批次、同固件的盘一起坏，现场的尾部比泊松更重。一天的失效数超过 99% 分位时，先按型号、批次、机柜和固件版本拆开当天的失效，看它们是不是集中在一处。

## 第 2 章 · MTBF 标称值与现场 AFR

数据手册上的 MTBF 是一批盘在约定工况下的总体失效速率的倒数。把它当成单块盘的寿命，或者当成机群的年失效率上限，都会读错。

### 2.1 MTBF 是总体参数

Western Digital Ultrastar DC HC550 的数据手册写着 MTBF 250 万小时（2.5M h）、AFR 0.35%，两者都标注为预测值（projected）。脚注说明，最终指标基于样本总体，用统计测量和加速算法在典型工况下估计，典型工况是每年 220 TB 工作负载、40℃；超出这些参数会降额，最高到每年写入 550 TB、环境 60℃（器件 65℃）；MTBF 和 AFR 不预测单块盘的可靠性，也不构成质保 [[4]](https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/product/data-center-drives/ultrastar-dc-hc500-series/data-sheet-ultrastar-dc-hc550.pdf)。

250 万小时约等于 285.4 年。它的含义是：在约定工况下，一大批盘每运行 250 万盘小时平均坏一块。恒定失效率下两者的换算是：

$$\text{AFR} = 1 - e^{-8760/\text{MTBF}} \approx \frac{8760}{\text{MTBF}}$$

```text
== 3. Datasheet MTBF vs field rates
  MTBF 1,000,000 h -> AFR ~ 8760/MTBF = 0.88% (exponential 0.87%); 114.2 years
  MTBF 1,500,000 h -> AFR ~ 8760/MTBF = 0.58% (exponential 0.58%); 171.2 years
  MTBF 2,500,000 h -> AFR ~ 8760/MTBF = 0.35% (exponential 0.35%); 285.4 years
  Schroeder & Gibson weighted ARR 3.01% / 0.88% = 3.4x; without COM3 2.86% / 0.88% = 3.3x
  Backblaze lifetime 1.41% / 0.35% = 4.0x; field-equivalent MTBF = 8760 / 1.41% = 621,277 h
```

250 万小时折算 0.35%，和数据手册一致。这个换算只在失效率恒定时成立，第 3 章会看到现场的失效率随盘龄变化，换算出的 0.35% 只能理解为整个设计寿命内的平均。

### 2.2 现场比标称高几倍

FAST 2007 的论文标题就是一个问题：MTTF 100 万小时对你意味着什么。作者收集了几个高性能计算站点和互联网服务站点约 10 万块盘的更换记录，覆盖 SCSI、FC 和 SATA 盘，部分数据跨越完整的 5 年寿命；这些盘的数据手册 MTTF 在 100 万到 150 万小时（1M–1.5M h）之间，对应年失效率最多 0.88% [[3]](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)。现场结果：

- 年更换率通常超过 1%，2%–4% 常见，个别系统达到 13% [[3]](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)；论文正文给出的各数据集观测值在 0.5% 到 13.5% 之间，比手册值最多高 15 倍。
- 按盘数加权，所有数据集的平均年更换率是 3.01%，是 0.88% 的 3.4 倍；去掉更换率最高的一个数据集，平均仍为 2.86%，是 3.3 倍。
- 系统使用 5–8 年时，手册值低估更换率最多 30 倍；即使在磨损还不该显现的前 3 年，差距也可达 6 倍。
- SCSI、FC 盘的更换率与 SATA 盘没有明显差别，作者认为这可能说明工况等与盘型无关的因素影响更大。

![标称 AFR 不到 0.9%，现场更换率加权平均 3.01%](assets/13-hardware-failure-rates/fig-02.svg)

Backblaze 的终身 AFR 是 1.41% [[2]](https://www.backblaze.com/blog/backblaze-drive-stats-for-q2-2026/)，是 0.35% 的 4.0 倍，等效 MTBF 约 62.1 万小时。这个比较只能看量级：Backblaze 的机群混合了多代型号，其中很多型号的标称值并不是 0.35%，失效判定也包含了 SMART 预测。

### 2.3 差距从哪里来

FAST 2007 讨论了几种来源 [[3]](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)。第一是失效定义：用户按自己的健康检查换盘，厂商按自己的测试判定退回的盘是否故障，两者不一致；论文估算，即使把现场更换率按退回厂商后确认故障的比例折到 57%，大多数情况下仍比手册值高 2 倍以上。第二是试验工况：手册值来自加速应力试验，假设温度一直低于阈值、负载与通电模式符合约定、机房搬运流程合规，现场未必满足。HC550 脚注里的 220 TB/年与 40℃ 就是这种假设的具体写法 [[4]](https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/product/data-center-drives/ultrastar-dc-hc500-series/data-sheet-ultrastar-dc-hc550.pdf)。

第三是时间。MTBF 是寿命内的平均，现场统计往往落在寿命的某一段。Google 的 Pinheiro 等人在同年的 FAST 论文里，分析了 10 万块以上的串行与并行 ATA 消费级盘，第一年的 AFR 为 1.7%，3 年龄组超过 8.6%，约为前者的 5.1 倍；作者特别说明，3 年和 4 年龄组的高失效率主要反映那一批型号本身的可靠性，而不是盘龄 [[14]](https://www.usenix.org/conference/fast-07/failure-trends-large-disk-drive-population)。这提醒了另一件事：按盘龄分组的曲线里混着型号和批次，读成老化曲线之前要先按型号拆开。

## 第 3 章 · 浴缸曲线在现场是否成立

浴缸曲线是可靠性教材里最常见的一张图；拿机群数据去对照，三段式的形状往往只剩一两段。

### 3.1 教科书里的三段

NIST/SEMATECH 手册对浴缸曲线的描述是：早期失效期（也称婴儿死亡期）失效率高但下降很快，通常持续几周到几个月；随后进入本征失效期，失效率大致恒定，多数系统一生的大部分时间处在这段平底上；最后是磨损期，材料老化，退化性失效以越来越快的速率出现 [[15]](https://www.itl.nist.gov/div898/handbook/apr/section1/apr124.htm)。

平底的那一段对应恒定失效率，也就是指数分布，这是第 1 章卡方区间和第 2 章 MTBF 换算共同的前提。如果现场没有平底，这两种算法给出的就只是平均数。

### 3.2 磁盘：早期失效弱，磨损来得早

FAST 2007 的两篇论文给出了不同侧面。Schroeder 与 Gibson 的数据里，没有显著的早期失效：一个高性能计算站点的文件系统节点前 12 个月一块盘都没换，计算节点的早期失效只出现在第一个月，而且不高于手册的稳态值；更换率从第一年起持续上升，在一个数据集里从第 1 年到第 2 年、第 2 年到第 3 年几乎各翻一番 [[3]](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)。作者据此建议在新的可靠性标准里加入磨损，因为提前出现的磨损对寿命内更换率的影响大于早期失效。

Pinheiro 等人的数据则看得到早期失效：3 个月、6 个月和 1 年三个点显示，1 年 AFR 比前 3 个月显著下降 [[14]](https://www.usenix.org/conference/fast-07/failure-trends-large-disk-drive-population)。两组数据的差别从何而来，两篇论文都没有给出解释。

Backblaze 三次按盘龄重算了自己的数据。2013 年的数据最接近教科书：0–18 个月 AFR 5.1%，18 个月到 3 年降到 1.4%，3–4 年升到 11.8%；按 2013 年的数据推算，盘活到六年的预期概率是 50%，2021 年重算时是 88% [[16]](https://www.backblaze.com/blog/drive-failure-over-time-the-bathtub-curve-is-leaking/)。2025 年的重算覆盖约 317,230 块盘，13 年连续数据，按季度分桶的盘龄计算 AFR：0–1 年约 1.30%，此后大部分寿命里失效率相当平稳，接近寿命末端才陡升 [[5]](https://www.backblaze.com/blog/are-hard-drives-getting-better-lets-revisit-the-bathtub-curve/)。

```text
== 6. Bathtub figures from Backblaze (2013 / 2021 / 2025 runs)
  2013 phases: 0-18 months 5.1%, 18 months-3 years 1.4%, 3-4 years 11.8%
  peaks: 2013 13.73% @ 3y3m, 2021 14.24% @ 7y9m, 2025 4.25% @ 10y3m; 2013 peak / 2025 peak = 3.2x
  Pinheiro: 1.7% (first year) -> 8.6% (3-year-old population) = 5.1x
```

![失效率峰值从 3 年 3 个月推迟到 10 年 3 个月](assets/13-hardware-failure-rates/fig-05.svg)

峰值从 2013 年数据的 13.73%（3 年 3 个月）推迟到 2021 年的 14.24%（7 年 9 个月），再到 2025 年的 4.25%（10 年 3 个月），2025 年的峰值约为 2013 年的三分之一 [[5]](https://www.backblaze.com/blog/are-hard-drives-getting-better-lets-revisit-the-bathtub-curve/)。Backblaze 自己列出了三条限制：整批采购让同龄的盘往往是同一型号；盘在坏之前就退役，分母变小而失效数不变；采购标准逐年变化 [[5]](https://www.backblaze.com/blog/are-hard-drives-getting-better-lets-revisit-the-bathtub-curve/)。第一条和 Pinheiro 的提醒是同一件事：一条按盘龄画的曲线，很大程度上是一条按采购批次画的曲线。

### 3.3 SSD：早期失效期长达一年以上

SSD 没有机械部件，失效曲线的形状和磁盘不同，三项研究的结论也不完全一致。

Meta 的 Meza 等人按写入闪存的数据量画失效率，看到的是先升、后降、再升：写入量很少时失效率低，随后上升（作者称为早期检测期），再下降（早期失效期），最后在可用期和磨损期里缓慢上升 [[12]](https://doi.org/10.1145/2745844.2745848)。作者的解释是两池模型：一部分弱单元很快产生不可纠正错误并被控制器淘汰，弱单元耗尽后错误率下降，直到强单元开始磨损。720 GB 与 1.2 TB 的盘，早期检测期在写入约 3 TB 后结束；3.2 TB 的盘约在 10 TB 后结束。

NetApp 的 Maneas 等人分析了约 140 万块企业级 SSD、30 个月的遥测：全体平均 ARR 为 0.22%，各型号从 0.07% 到接近 1.2%，相差约 17 倍；3D-TLC 和 eMLC 盘的失效率先持续上升 12–15 个月，再缓慢下降 6–12 个月才稳定，按 5 年寿命计，20%–40% 的时间处在早期失效期，峰值是后期的 2–3 倍，寿命末端没有看到上升 [[6]](https://www.usenix.org/conference/fast20/presentation/maneas)。作者提醒，同一 RAID 组里同时上线的盘，早期失效带来的相关失效比磨损更值得担心。

Google 的 Schroeder、Lagisetty 与 Merchant 在 FAST 2016 发表了 6 年、数百万盘日的 SSD 数据：最常见的非透明错误是重试后仍无法完成的读错误，按型号有 20%–63% 的盘至少出过一次，每 1,000 个盘日中有 2–6 个盘日受影响；多数型号 4 年内约 5% 的盘被永久换下，最差的型号约 10% [[17]](https://www.usenix.org/conference/fast16/technical-sessions/presentation/schroeder)。读错误的次数与读操作的数量没有相关性，常用的 UBER 指标因此意义不大。论文的比较是：SSD 的更换率低于磁盘，不可纠正错误的比例高于磁盘，4 年内超过 20% 的盘出现不可纠正错误，30%–80% 出现坏块。

```text
== 7. SSD field statistics
  10,000 SSDs x 2-6 per 1,000 drive days with final read errors = 20-60 drives per day; 0.73-2.19 days per drive-year
  4-10% replaced within 4 years -> annualized 1.02%-2.60%
  NetApp ARR by model 0.07%-1.2%: spread 17x; infant mortality 20-40% of 60 months = 12-24 months
```

![SSD 换得少，不可纠正错误却更常见](assets/13-hardware-failure-rates/fig-06.svg)

按 Google 的比例换算，一个 1 万块 SSD 的机群，平均每天有 20–60 块盘出现读错误；4 年 4%–10% 的更换比例折成年率是 1.02%–2.60%。两组数字说的是两件事：前者是存储软件每天要处理的读失败，靠副本或纠删码兜住（重建算术见 [DATA-18](https://zyaochen.github.io/sre-data/18-object-storage-ec-cache/)）；后者是备件和换盘人力。SSD 的看板只放更换率，会把前一件事藏起来。

### 3.4 故障间隔不服从指数分布

FAST 2007 还检验了两次换盘之间的间隔。它不服从指数分布，有显著的自相关和长程相关，最佳拟合是 Weibull 或 Gamma 分布，形状参数都小于 1（HPC1 数据上 Weibull 为 0.71–0.76，Gamma 为 0.59–0.65），小于 1 意味着失效率递减 [[3]](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)。放在机群里的含义是：刚换完一块盘，短时间内再换一块的概率高于指数模型的预期；隔了很久没换，下一次反而更远。

```text
== 5. Weibull time between replacements (Schroeder & Gibson fits: Weibull shape 0.71-0.76, Gamma 0.59-0.65; 0.7 and 0.8 below are two illustrative values)
  P(next within 0.05 x mean): exponential 4.9%, shape 0.8 9.6% (2.0x), shape 0.7 13.5% (2.8x)
  P(next within 0.10 x mean): exponential 9.5%, shape 0.8 16.1% (1.7x), shape 0.7 21.0% (2.2x)
  P(next within 0.25 x mean): exponential 22.1%, shape 0.8 30.5% (1.4x), shape 0.7 36.0% (1.6x)
  P(next within 0.50 x mean): exponential 39.3%, shape 0.8 47.0% (1.2x), shape 0.7 51.6% (1.3x)
  P(next within 1.00 x mean): exponential 63.2%, shape 0.8 66.9% (1.1x), shape 0.7 69.3% (1.1x)
```

![形状参数 0.7 时，刚换完盘最容易再换一块](assets/13-hardware-failure-rates/fig-07.svg)

均值相同时，形状参数 0.7 下，下一次更换落在 0.1 个平均间隔以内的概率是 21.0%，指数分布是 9.5%，约 2.2 倍；落在 0.05 个平均间隔以内是 13.5% 对 4.9%，约 2.8 倍；到 1 个平均间隔时两者接近，69.3% 对 63.2%。推断到冗余组：第一块盘坏掉后的重建窗口，可能正落在下一块盘更容易接着坏的时段（论文统计的是整个集群的换盘间隔，不是同一冗余组内）。RAID 和纠删码的数据丢失概率如果按独立指数模型估算，会偏乐观；具体的重建时间与丢失概率接 [DATA-05](https://zyaochen.github.io/sre-data/05-corruption-backup-pitr/)。

## 第 4 章 · DRAM 错误：CE、UE 与集中度

内存错误的统计口径比磁盘更容易混：同一份数据，按机器数、按内存条数、按错误次数，可以得到 32.2%、8.2% 和每条每年几千次三种完全不同的数字。

### 4.1 CE 与 UE 的定义

Linux 内核文档把错误分成几类（另有一类是 UE 落在未使用部件上的非致命错误），与本章相关的是三类：可纠正错误（CE），错误检测机制发现并纠正了它，通常不致命；不可纠正错误（UE），错误数超过纠错能力，系统无法自动纠正；致命错误，UE 落在系统关键部件上，例如内核的一部分被破坏，避免数据损坏唯一可靠的办法是挂起或重启机器 [[18]](https://docs.kernel.org/admin-guide/RAS/main.html)。EDAC 子系统按内存控制器和内存条暴露计数器，路径是 `/sys/devices/system/edac/mc/mc*/ce_count` 与 `mc*/dimm*/dimm_ce_count`、`dimm_ue_count`；文档同时写明，CE 可以、但不一定是未来 UE 的预兆 [[18]](https://docs.kernel.org/admin-guide/RAS/main.html)。单机上 MCE 与 EDAC 的检测机制见 [SYS-01](https://zyaochen.github.io/sre-system/01-cpu-cache-hw/)，本章只讲机群层面的统计。

Google 的 Schroeder、Pinheiro、Weber 在 SIGMETRICS 2009 分析了 2.5 年、数百万 DIMM 日的数据 [[7]](https://doi.org/10.1145/1555349.1555372)：

- 约三分之一的机器、超过 8% 的内存条每年至少出现一次 CE；按机器统计 CE 发生率 32.2%，按内存条 8.2%；
- 每 Mbit 每十亿器件小时 25,000–70,000 次错误，远高于此前实验室研究报告的 200–5,000 FIT/Mbit；
- UE 的年发生率是每台机器 1.3%、每条内存 0.22%；chipkill 类纠错码比 SECDED 把 UE 率降低了 4–10 倍。

Meta 的 Meza 等人在 DSN 2015 分析了全机群 14 个月、数十亿器件日的 DDR3 内存，12 个月里约 9.62% 的服务器出现过 CE，低于 2009 年的 32.2% [[8]](https://doi.org/10.1109/DSN.2015.57)。两篇的分母都是机器，但时代、纠错码、内存代际都不同，这个下降只能看方向。

### 4.2 平均值被少数机器拉高

FIT/Mbit 是一个平均值。如果错误均匀分布，一条 2 GB（16,384 Mbit）的内存条按 25,000–70,000 FIT/Mbit 计，每年应有 3,588–10,047 次 CE。2009 年论文的 Table 1 给出的实际情况是：每条内存每年平均 3,751 次 CE，而有过 CE 的内存条，中位数只有 64 次；按机器算，平均 22,696 次，有过 CE 的机器中位数是 277 次 [[7]](https://doi.org/10.1145/1555349.1555372)。

```text
== 8. DRAM errors
  2 GB DIMM = 16,384 Mbit; 25,000-70,000 FIT/Mbit -> 3,588-10,047 CE per DIMM-year if errors were spread evenly
  per-DIMM mean/median = 3,751 / 64 = 58.6x; per-machine 22,696 / 277 = 81.9x
  10,000 machines x 1.3% UE per machine-year = 130 per year, 0.36 per day
  replace 100 DIMMs on first CE: 0.1-2.3 would see a UE next month; >= 97.7 replaced without one
```

均值是中位数的 58.6 倍（内存条）和 81.9 倍（机器）。论文写明，所有平台上，有错误的机器里错误最多的 20% 贡献了 90% 以上的错误 [[7]](https://doi.org/10.1145/1555349.1555372)。Meta 的数据更极端：CE 最多的 1% 服务器占全部 CE 的 97.8% 以上，每台服务器的错误数服从 Pareto 分布，均值约为中位数的 55 倍 [[8]](https://doi.org/10.1109/DSN.2015.57)。Meta 的 SSD 也一样，各平台不可纠正错误最多的 10% 盘占该平台全部此类错误的 80% 以上 [[12]](https://doi.org/10.1145/2745844.2745848)。

![1% 的服务器占了 97.8% 的可纠正错误](assets/13-hardware-failure-rates/fig-08.svg)

对告警阈值的含义是：按平均值定阈值，例如每天 CE 超过机群均值的 3 倍，阈值会被少数坏机器拉得很高，刚开始出错的机器长期低于阈值；而一台进入 Pareto 尾部的机器，CE 处理本身就可能吃掉可观的 CPU。Meza 等人观察到，内存控制器和内存通道这类非 DRAM 故障贡献了多数错误，处理这些错误的软硬件开销在部分服务器上形成了类似拒绝服务的效果 [[8]](https://doi.org/10.1109/DSN.2015.57)。按分位数或按单机历史定阈值，比按全机群均值更合适。

### 4.3 CE 预示 UE，但绝对概率不高

2009 年论文的第二条结论是错误强相关：一条内存某月出现 CE，同月再出现 CE 的概率是无错内存条的 13–228 倍，相关性持续到 7 个月；70%–80% 的 UE 之前一个月或同月出现过 CE，CE 让 UE 的概率升高 9–400 倍 [[7]](https://doi.org/10.1145/1555349.1555372)。同一条结论接着写：CE 之后出现 UE 的绝对概率仍然只有每月 0.1%–2.3%，只凭 CE 换内存条，只有在停机代价足以抵消大量误换时才划算。

上面输出的最后一行是这个结论的算术：按第一次 CE 就换掉 100 条内存，下个月本会出 UE 的只有 0.1–2.3 条，至少 97.7 条是在没有 UE 风险兑现的情况下换下的。Meta 的数据给出了另一条路：页面下线，即操作系统把出过错的物理页从可分配集合里拿掉，在 12,276 台服务器上部署后，内存错误率降低了 67% [[8]](https://doi.org/10.1109/DSN.2015.57)。Hwang 等人在 ASPLOS 2012 的研究覆盖近 300 TB·年的内存，发现现场的 DRAM 错误中很大一部分是硬错误，简单的页面淘汰策略可能只牺牲极小一部分内存，就能屏蔽大量错误 [[19]](https://doi.org/10.1145/2150976.2150989)。

把两条放在一起，现场的处置次序可以是：CE 出现后先做页面下线，只对 CE 持续增长、或已经出过 UE 的内存条安排更换。

### 4.4 年龄、温度与内存代际

2009 年论文的另外几条结论：CE 发生率随年龄上升，在现场 10–18 个月后就开始增加；UE 发生率随年龄下降，原因很可能是出过 UE 的内存条被换掉了；在机群的温度范围内，温度的影响很小；没有证据表明新一代内存条错误更多 [[7]](https://doi.org/10.1145/1555349.1555372)。

最后一条在 2015 年被修正。Meta 的数据第一次给出证据，更新的 DRAM 工艺（以芯片密度衡量）失效率明显更高，比上一代高 1.8 倍；每条内存芯片更少、传输位宽更低的 DIMM 错误率最低；CPU 和内存利用率与失效率没有明显关系，不同工作负载之间失效率相差可达 6.5 倍 [[8]](https://doi.org/10.1109/DSN.2015.57)。

UE 的机群期望值可以用第 1 章的方法估算。按 2009 年的 1.3%/机器·年，1 万台机器一年 130 次 UE、平均每天 0.36 次；这只是用一篇老论文的速率做量级估计，自己的机群要用自己的 EDAC 计数重算。

## 第 5 章 · 典型故障与公开事故：同批次与同固件

冗余算术把部件失效当成相互独立的事件：每块盘 AFR 1%，三块盘恰好在同一天都坏的期望次数是每年 7.6e-12 次（示意，见下方输出）。下面一起公开事件和一份厂商公告里，这个乘法都不成立。

```text
== 9. Correlated failures
  32,768 power-on hours = 1,365.3 days = 3 y 270 d 8 h
  40,000 power-on hours = 1,666.7 days = 4 y 206 d 16 h
  32,768 = 2^15: True
  independent, AFR 1%: p_day = 2.753e-05; 3 drives on the same day = 7.6e-12 per year
  Backblaze ST3000DM001: 1,423 / 4,829 = 29.5% failed by 2015-03-31; July 2014 189 failures / 31 days = 6.1 per day
  2014 share of drives failed 47.2% (by drive count, not AFR) vs 2013 5.4% = 8.7x
```

### 5.1 【公开事故】Backblaze Seagate ST3000DM001，2012–2015：一个型号的年失效率到 47.2%

Backblaze 在 2015 年发布的分析里记录 [[10]](https://www.backblaze.com/blog/3tb-hard-drive-failure/)：从 2012 年 1 月开始，共部署了 4,829 块 Seagate 3TB 硬盘（型号 ST3000DM001）；到 2015 年 3 月 31 日，其中 1,423 块失效，占 29.5%。按年计，2012 年失效 2.7%，2013 年 5.4%，2014 年 47.2%。2012 年部署的 4,190 块里，到 2015 年 3 月 31 日只有 251 块仍在服役。2014 年 7 月一个月就有 189 块失效，另有 273 块被拔下。

这批盘的失效判定有两种状态。failed 指在运行中或重建过程中失效；removed 指所在的存储节点里有盘失效，同节点的盘被一起拔下送测；送测的 removed 盘约 75% 没通过两项台架测试中的一项，只有两项都通过的盘才能重新格式化再用，不过文中写明，removed 盘里通过测试的约 25% 实际也没有再装回 [[10]](https://www.backblaze.com/blog/3tb-hard-drive-failure/)。有三个节点反复出现失效后，Backblaze 决定把这三个节点的盘全部下线、不再部署；2014 年春天起，任何出现 Seagate 3TB 失效的节点都先迁走数据，再把整节点的盘拔下测试。

原因方面，Backblaze 只给出了排除项和推测：同一环境里的其他 3TB 盘表现更好；同代存储节点里的 HGST 盘到 2015 年 3 月 31 日只有 4.1% 失效；从外置硬盘盒里拆出的盘和直接采购的盘失效率都偏高；泰国洪灾是否影响了这一型号，文中明确写作推测 [[10]](https://www.backblaze.com/blog/3tb-hard-drive-failure/)。本篇不补充根因。

![同批次、同固件让独立失效的假设不再成立](assets/13-hardware-failure-rates/fig-09.svg)

从统计口径看，这起事件有三点值得记下。第一，年失效率 2.7%、5.4%、47.2% 的序列里，前两年的年度数字不高，但 Backblaze 记下的第一个信号在 2013 年 5 月（当月 27 块失效，约占当时在役这批盘的 0.5%），第三年是前一年的 8.7 倍；按机群终身平均做的容量规划，到第三年会严重低估这一型号的换盘量。第二，2014 年 7 月平均每天坏 6.1 块，加上被拔下的 273 块，换盘和数据迁移的工作量远大于失效数本身。第三，failed 与 removed 分开统计，让 AFR 只反映了一部分损失，读这类报告要把两者一起看。批次问题在上线前能拦住多少，接 [FAC-14](./14-burn-in-acceptance.md)。

### 5.2 【厂商公告】HPE SAS SSD 固件，2019-11 与 2020-03：公告预计通电满 32,768 小时的盘将几乎同时失效

HPE 在 2019 年 11 月 22 日发布客户公告 a00092491，严重级别为高 [[9]](https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us)：一家 SSD 制造商通知 HPE，部分 HPE SAS SSD 型号的固件存在缺陷，固件版本早于 HPD8 的盘会在通电满 32,768 小时（即 3 年 270 天 8 小时）时失效；失效后盘和数据都无法恢复；同时投入使用的盘很可能几乎同时失效。公告列出受影响的产品线包括 ProLiant、Synergy、Apollo 服务器和若干存储产品，强烈建议立即升级到 HPD8 固件，并提供查询通电小时数和检测固件的脚本。公告还写明，在没有容错的 RAID 0 里会丢数据，在有容错的 RAID 里，同时失效的盘数超过容错能力时同样需要从备份恢复。

2020 年 3 月 20 日，HPE 发布了另一份公告 a00097382：另一批 SAS SSD 型号在固件 HPD7 之前的版本上，会在通电满 40,000 小时（4 年 206 天 16 小时）时失效，同样不可恢复，同样提示同时投入使用的盘会几乎同时失效；公告说明，按出货时间推算，这批盘最早在 2020 年 10 月进入风险期，SimpliVity OmniCube 除外（公告称其当时已有风险）[[20]](https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us)。

32,768 是 2 的 15 次方；公告没有披露缺陷的技术细节，本篇不推测其机制。对机群统计的意义在于：这类失效在到点之前完全不出现在 AFR 里。一个季度一个季度地看，受影响型号的 AFR 可能一直很低；到点那一天，同一批上架的盘一起失效，第 3.4 节的 Weibull 聚集还只是倍数关系，这里是同一时刻。

能提前发现它的不是故障率看板，而是两张清单：按固件版本统计的盘数分布，以及按上架日期统计的通电小时数分布。一个 RAID 组或副本组里，如果所有盘的型号、固件版本相同、通电小时数相差不到一天，它在冗余意义上更接近一块盘。固件分批升级和版本分布的治理接 [FAC-16](./16-firmware-bmc-fleet.md)。

### 5.3 【示意】看板上的小样本新型号

以下为按机制构造的示意场景，数字为算例。

某存储团队季度评审时比较两个型号：老型号 A 在役 5,000 块，一个季度 AFR 1.8%；新型号 B 上季度末上架 120 块，本季度 91 天里坏了 3 块，看板显示 AFR 10.03%，标红。团队据此暂停 B 的采购。按第 1.3 节的方法，B 的 10,920 盘日、3 次失效，95% 区间是 2.07%–29.30%，下界已经高于 A 的点估计，暂停有统计依据；但如果 B 只坏了 1 块，点估计 3.34%，区间是 0.08%–18.62%，与 A 无法区分。反过来，一个上架 1 万盘日零失效的型号，95% 上界是 10.93%，同样说明不了它比 A 好。

更隐蔽的是第 1.1 节的分母问题：若看板按季末在役盘数作分母，B 在季度中途追加上架的 400 块会让失效率被摊薄。场景里有用的做法是：看板上每个型号的 AFR 旁边同时显示盘日和 95% 区间，区间上界与下界之比超过 3 的型号不参与排序，只看它的下界是否高于对照型号或机群均值。

## 第 6 章 · Runbook：机群硬件故障率的检查项

以下 12 项按口径、采集、阈值、相关性的顺序排列，阈值可用 `python3 calc/13.py` 按本机群参数复算。

- [ ] **AFR 用盘日作分母**：核对看板公式是否为 失效数 ÷（盘日 ÷ 365）；按季末盘数计算的结果与按盘日计算的差超过 10% 时，改用盘日。
- [ ] **写明失效判定**：在看板说明里列出失效的判定条件（不能识别、掉出阵列、SMART 预测、人工换下），并把预测性换下和送测后合格的盘单独计数；两者合计超过失效数的 20% 时，在报告里分列。
- [ ] **每个型号附 95% 区间**：用卡方法计算区间，区间上界与下界之比超过 3 的型号不参与排序，只看下界是否高于机群均值；零失效型号报告单侧上界，例如 1 万盘日零失效的上界是 10.93%。
- [ ] **按日估计换盘量**：每日期望失效数 = 在役数 × AFR ÷ 365；用泊松分位数定备件与人力，例如 10 万块盘、AFR 1.5% 时日均 4.11 块，99% 分位为每天 9 块、每周 42 块。单日超过 99% 分位时，按型号、批次、机柜拆分当天的失效，查是否集中。
- [ ] **按型号与上架批次拆 AFR**：同型号不同采购批次的 AFR 相差 2 倍以上、且 95% 区间不重叠时，按批次单独跟踪，暂停该批次的新上架。
- [ ] **SMART 五项计数**：`smartctl -A /dev/sdX` 读 5（Reallocated_Sector_Ct）、187、188、197、198 与 9（Power_On_Hours）；Backblaze 的统计里，76.7% 的失效盘至少有一项大于 0，在役盘只有 4.2% [[21]](https://www.backblaze.com/blog/what-smart-stats-indicate-hard-drive-failures/)。任一项从 0 变为非 0 时，列入观察；扫描错误出现后，Google 的数据里 60 天内失效概率是无此错误盘的 39 倍 [[14]](https://www.usenix.org/conference/fast-07/failure-trends-large-disk-drive-population)。
- [ ] **不只靠 SMART**：Google 的失效盘里超过 56% 在四项强信号上全为 0，加入其他 SMART 参数后仍有超过 36% 没有任何信号 [[14]](https://www.usenix.org/conference/fast-07/failure-trends-large-disk-drive-population)；SMART 告警只用于提前换盘，不用来证明没告警的盘是健康的，冗余度按不预警的失效来设计。
- [ ] **SSD 看两类指标**：`nvme smart-log /dev/nvmeX` 读 `percentage_used`、`media_errors` 与 `power_on_hours`；机群看板同时放更换率和每千盘日中出现最终读错误（重试后仍失败的读）的盘日数，后者在 Google 的数据里是 2–6 [[17]](https://www.usenix.org/conference/fast16/technical-sessions/presentation/schroeder)，自己的值超过这一区间时先查型号与固件。
- [ ] **新 SSD 的早期失效期按一年以上计**：上线后 12–15 个月内失效率可能持续上升 [[6]](https://www.usenix.org/conference/fast20/presentation/maneas)；同一 RAID 组或副本组里避免全部使用同一天上架的同型号新盘，上架日期至少错开到不同周。
- [ ] **EDAC 计数按单机历史告警**：`grep -H . /sys/devices/system/edac/mc/mc*/dimm*/dimm_ce_count` 采集每条内存的 CE；告警阈值用单条内存自身的日增量或机群分位数，不用机群均值；单条内存当月 CE 比上月增长 10 倍以上时，先做页面下线，再排期更换。
- [ ] **UE 之后换条，CE 之后先下线页面**：出现 UE 的内存条安排更换；只有 CE 时先做页面下线，Meta 的部署数据里页面下线使内存错误率降低 67% [[8]](https://doi.org/10.1109/DSN.2015.57)。按 CE 直接换条的策略，按每月 0.1%–2.3% 的 UE 条件概率估算误换比例，超过 95% 时只在停机代价高的机器上执行。
- [ ] **盘点固件版本与通电小时数分布**：按型号统计固件版本和通电小时数；同一冗余组内所有盘的固件版本相同、通电小时数相差小于 24 小时时，标记为相关风险组；对照厂商公告检查是否接近 32,768、40,000 这类通电小时数阈值，距阈值不足 90 天的盘优先升级固件或替换。

## 延伸阅读

- 📎 [FAC-14｜硬件机群｜上线前老化与验收测试：早期失效、压力测试矩阵与批次问题拦截](./14-burn-in-acceptance.md)：早期失效与问题批次怎样在上线前拦截。
- 📎 [FAC-15｜硬件机群｜维修闭环：故障判定、RMA、备件池容量与修复时间](./15-repair-rma-spares.md)：用本篇的每日期望失效数决定备件池与修复时间。
- 📎 [FAC-16｜硬件机群｜固件与 BMC 机群管理：Redfish 与 IPMI、固件分批升级、固件缺陷与带外管理安全](./16-firmware-bmc-fleet.md)：固件版本分布与分批升级，对应第 5.2 节。
- 📎 [FAC-18｜AI 设施｜GPU 机群硬件故障统计：公开训练报告中的中断来源、故障率与备机比例](./18-gpu-fleet-hardware-failures.md)：GPU 机群的故障率统计与本篇口径方法相同。
- 📎 [FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障](./11-physical-fault-domains.md)：空间上的共享设施，与本篇部件层面的共享互为补充。
- 📎 [FAC-04｜供电｜设施等级与可用性算术：Tier I–IV、并行维护与容错、单路径负载与组合可用性](./04-tier-availability-math.md)：MTBF、MTTR 与组合可用性的基础算术。
- 📎 [DATA-05｜存储引擎｜静默损坏、逻辑误删与 PITR 恢复：端到端校验和、物理快照、日志回放速度与恢复演练算术](https://zyaochen.github.io/sre-data/05-corruption-backup-pitr/)：静默损坏与校验和，本篇只讲物理失效率。
- 📎 [DATA-18｜AI 数据底座｜超大规模对象存储与缓存加速：纠删码重建带宽、强一致元数据、前缀限流与 JuiceFS/Alluxio 预热](https://zyaochen.github.io/sre-data/18-object-storage-ec-cache/)：纠删码重建带宽与重建窗口。
- 📎 [SYS-01｜内核｜CPU 微架构与硬件异常：流水线、IPC、Cache 一致性与 MCE/EDAC](https://zyaochen.github.io/sre-system/01-cpu-cache-hw/)：单机上 MCE 与 EDAC 的检测机制。
- 📎 [SYS-04｜内核｜文件系统与存储 I/O：VFS、脏页回写、io_uring、blk-mq 与 NVMe 尾延迟](https://zyaochen.github.io/sre-system/04-vfs-block-nvme/)：NVMe 设备在单机 I/O 栈里的表现。
- 📎 [SRE-03｜地基｜可用性的乘法、冗余的加法：故障域、相关故障与爆炸半径](https://zyaochen.github.io/sre-runbook/03-failure-domains/)：相关故障与共因的通用方法。
- 📎 [SRE-17｜韧性｜可靠性度量：目标、现状、差距，口径与粒度](https://zyaochen.github.io/sre-runbook/17-reliability-metrics/)：度量口径与粒度的通用讨论。

## 参考文献

[1] Andy Klein. Backblaze Drive Stats for Q3 2016: Hard Drive Failure Rates (Backblaze Blog, 2016) [https://www.backblaze.com/blog/hard-drive-failure-rates-q3-2016/](https://www.backblaze.com/blog/hard-drive-failure-rates-q3-2016/)

[2] Backblaze. Backblaze Drive Stats for Q2 2026 (Backblaze Blog, 2026) [https://www.backblaze.com/blog/backblaze-drive-stats-for-q2-2026/](https://www.backblaze.com/blog/backblaze-drive-stats-for-q2-2026/)

[3] Bianca Schroeder, Garth A. Gibson. Disk Failures in the Real World: What Does an MTTF of 1,000,000 Hours Mean to You? (USENIX FAST, 2007) [https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)

[4] Western Digital. Ultrastar DC HC550 Data Sheet [https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/product/data-center-drives/ultrastar-dc-hc500-series/data-sheet-ultrastar-dc-hc550.pdf](https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/product/data-center-drives/ultrastar-dc-hc500-series/data-sheet-ultrastar-dc-hc550.pdf)

[5] Backblaze Drive Stats Team. Are Hard Drives Getting Better? Let's Revisit the Bathtub Curve (Backblaze Blog, 2025) [https://www.backblaze.com/blog/are-hard-drives-getting-better-lets-revisit-the-bathtub-curve/](https://www.backblaze.com/blog/are-hard-drives-getting-better-lets-revisit-the-bathtub-curve/)

[6] Stathis Maneas, Kaveh Mahdaviani, Tim Emami, Bianca Schroeder. A Study of SSD Reliability in Large Scale Enterprise Storage Deployments (USENIX FAST, 2020) [https://www.usenix.org/conference/fast20/presentation/maneas](https://www.usenix.org/conference/fast20/presentation/maneas)

[7] Bianca Schroeder, Eduardo Pinheiro, Wolf-Dietrich Weber. DRAM Errors in the Wild: A Large-Scale Field Study (ACM SIGMETRICS, 2009) [https://doi.org/10.1145/1555349.1555372](https://doi.org/10.1145/1555349.1555372)

[8] Justin Meza, Qiang Wu, Sanjeev Kumar, Onur Mutlu. Revisiting Memory Errors in Large-Scale Production Data Centers: Analysis and Modeling of New Trends from the Field (IEEE/IFIP DSN, 2015) [https://doi.org/10.1109/DSN.2015.57](https://doi.org/10.1109/DSN.2015.57)

[9] Hewlett Packard Enterprise. Customer Bulletin a00092491en_us: HPE SAS Solid State Drives - Critical Firmware Upgrade Required for Certain HPE SAS Solid State Drive Models to Prevent Drive Failure at 32,768 Hours of Operation (2019, rev. 2024) [https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us](https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us)

[10] Backblaze. Understanding 3TB Hard Drive Failure: Key Insights from Our Storage Pod Data (Backblaze Blog, 2015) [https://www.backblaze.com/blog/3tb-hard-drive-failure/](https://www.backblaze.com/blog/3tb-hard-drive-failure/)

[11] Andy Klein. What We've Learned from Running 61,590 Hard Drives in Our Data Center, Q1 2016 Drive Stats (Backblaze Blog, 2016) [https://www.backblaze.com/blog/hard-drive-reliability-stats-q1-2016/](https://www.backblaze.com/blog/hard-drive-reliability-stats-q1-2016/)

[12] Justin Meza, Qiang Wu, Sanjeev Kumar, Onur Mutlu. A Large-Scale Study of Flash Memory Failures in the Field (ACM SIGMETRICS, 2015) [https://doi.org/10.1145/2745844.2745848](https://doi.org/10.1145/2745844.2745848)

[13] NIST/SEMATECH. e-Handbook of Statistical Methods, 8.4.5.1 Constant repair rate (HPP/exponential) model [https://www.itl.nist.gov/div898/handbook/apr/section4/apr451.htm](https://www.itl.nist.gov/div898/handbook/apr/section4/apr451.htm)

[14] Eduardo Pinheiro, Wolf-Dietrich Weber, Luiz André Barroso. Failure Trends in a Large Disk Drive Population (USENIX FAST, 2007) [https://www.usenix.org/conference/fast-07/failure-trends-large-disk-drive-population](https://www.usenix.org/conference/fast-07/failure-trends-large-disk-drive-population)

[15] NIST/SEMATECH. e-Handbook of Statistical Methods, 8.1.2.4 "Bathtub" curve [https://www.itl.nist.gov/div898/handbook/apr/section1/apr124.htm](https://www.itl.nist.gov/div898/handbook/apr/section1/apr124.htm)

[16] Andy Klein. Drive Failure Over Time: The Bathtub Curve Is Leaking (Backblaze Blog, 2021) [https://www.backblaze.com/blog/drive-failure-over-time-the-bathtub-curve-is-leaking/](https://www.backblaze.com/blog/drive-failure-over-time-the-bathtub-curve-is-leaking/)

[17] Bianca Schroeder, Raghav Lagisetty, Arif Merchant. Flash Reliability in Production: The Expected and the Unexpected (USENIX FAST, 2016) [https://www.usenix.org/conference/fast16/technical-sessions/presentation/schroeder](https://www.usenix.org/conference/fast16/technical-sessions/presentation/schroeder)

[18] The Linux Kernel documentation. Reliability, Availability and Serviceability (RAS) [https://docs.kernel.org/admin-guide/RAS/main.html](https://docs.kernel.org/admin-guide/RAS/main.html)

[19] Andy A. Hwang, Ioan Stefanovici, Bianca Schroeder. Cosmic Rays Don't Strike Twice: Understanding the Nature of DRAM Errors and the Implications for System Design (ACM ASPLOS, 2012) [https://doi.org/10.1145/2150976.2150989](https://doi.org/10.1145/2150976.2150989)

[20] Hewlett Packard Enterprise. Customer Bulletin a00097382en_us: HPE SAS Solid State Drives - Critical Firmware Upgrade Required for Certain HPE SAS Solid State Drive Models to Prevent Drive Failure at 40,000 Hours of Operation (2020, rev. 2021) [https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us](https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us)

[21] Andy Klein. What S.M.A.R.T. Hard Drive Errors Actually Tell Us About Failures (Backblaze Blog, 2016) [https://www.backblaze.com/blog/what-smart-stats-indicate-hard-drive-failures/](https://www.backblaze.com/blog/what-smart-stats-indicate-hard-drive-failures/)

[22] Backblaze. Hard Drive Reliability & Test Data [https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data](https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data)

---

上一篇：[FAC-12｜灾害与故障域｜设施运维与人为失误：MOP 与 SOP、维护窗口、单路检修期间的风险暴露](./12-facility-ops-human-error.md) · [目录](./README.md) · 下一篇：[FAC-14｜硬件机群｜上线前老化与验收测试：早期失效、压力测试矩阵与批次问题拦截](./14-burn-in-acceptance.md)
