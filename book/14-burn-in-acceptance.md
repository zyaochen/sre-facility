# FAC-14｜硬件机群｜上线前老化与验收测试：早期失效、压力测试矩阵与批次问题拦截

> **一句话**：上架前的老化和验收只拦得住时间常数比测试时长短的问题：开箱即坏、运输损伤、装配错误、满载几小时内就暴露的弱件。要一年以上才走完的 SSD 早期失效期、按通电小时数到点发作的固件缺陷、只在特定数据和温度下算错的 CPU 核，分别要靠批次放量、固件基线核对和贯穿整个寿命的机群筛查来拦。
>
> 🎯 **这篇文档解决什么问题**：线上常见四个反直觉现象。第一，一批服务器 72 小时老化全部通过，上线后头几个月的故障率依然偏高：NetApp 的企业级 SSD 数据里，失效率要先上升 12–15 个月。第二，抽检 100 台没发现问题的批次，若缺陷率是 0.1%，有 90.5% 的概率根本抽不到坏件。第三，按厂商公告，同一型号、同一时间上架的 SSD 会在通电满 32,768 或 40,000 小时时几乎同时失效，老化测试对这类缺陷没有任何作用。第四，CPU 可以在不留任何日志的情况下把 `Int(1.1^53)` 算成 0，这类缺陷有一部分要上线几个月后才出现。
>
> 使用方式：第 1 章讲早期失效与老化测试能筛掉什么、筛不掉什么，以及升温加速和老化代价的算术；第 2 章给出 CPU、内存、磁盘、网卡、加速卡的压力测试矩阵和判定信号；第 3 章讲批次问题：抽检样本量、金丝雀机柜能看出什么、通电小时类固件缺陷怎样在验收时拦下；第 4 章讲静默数据损坏（SDC）从入场到退役的机群筛查流程；第 5 章复盘 Meta 的 SDC 案例与 Hacker News 2022 年的停机，另有一个 GPU 节点验收的示意场景。值班排障可直接翻到第 6 章。文中公开资料核对于 2026 年 12 月，算例由 `calc/14.py` 复算。

## 导读 · 先给结论

- **老化只覆盖早期失效期的开头**：NIST 对浴缸曲线的描述是，早期失效期的失效率高而下降快，通常持续几周到几个月 [[1]](https://www.itl.nist.gov/div898/handbook/apr/section1/apr124.htm)；NetApp 约 140 万块企业级 SSD 的现场数据里，3D-TLC 与 eMLC 盘的失效率先上升 12–15 个月，再缓慢下降 6–12 个月才稳定 [[2]](https://www.usenix.org/conference/fast20/presentation/maneas)。72 小时老化只占 12 个月的 0.82%。按本篇的两总体示意模型，72 小时能筛掉平均寿命 12 小时那类弱件的 99.8%，平均寿命 720 小时那类只筛掉 9.5%。
- **每颗芯片上线前只测几小时到几天**：Meta 2022 年写道，一台服务器或一颗 CPU 在厂商处测几个小时，在集成商处最好的情况下测几天，另有抽样测试 [[3]](https://engineering.fb.com/2022/03/17/production-engineering/silent-errors/)；入场老化测试（infrastructure burn-in）通常跑几个小时到两天 [[4]](https://arxiv.org/abs/2203.08989)。
- **抽检拦得住整批的问题，拦不住稀有缺陷**：抽样验收回答的是这一批能不能接收，不负责估计批次质量 [[5]](https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc21.htm)。要有 95% 的把握至少抽到一个坏件，缺陷率 1% 要抽 299 台，0.1% 要抽 2,995 台。HPE 的两份公告写明，部分 SAS SSD 在通电满 32,768 小时或 40,000 小时时失效且数据不可恢复，同时投入使用的盘很可能几乎同时失效 [[6]](https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us)[[7]](https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us)；Cisco 把 40,000 小时这一缺陷称为全行业的固件索引缺陷 [[8]](https://www.cisco.com/c/en/us/support/docs/field-notices/705/fn70545.html)。这类缺陷靠固件版本核对拦截，与老化时长无关。
- **静默数据损坏要筛一辈子**：Google 观察到每几千台机器里有几个会悄悄算错的「水银核心」（mercurial core）[[9]](https://sigops.org/s/conferences/hotos/2021/papers/hotos21-s01-hochschild.pdf)；Meta 观察到的发生率约为千分之一的芯片 [[4]](https://arxiv.org/abs/2203.08989)。Meta 的停机筛查平均每 180 天轮到一台机器一次，在线筛查 15 天就能找出其中 70% 的缺陷 [[3]](https://engineering.fb.com/2022/03/17/production-engineering/silent-errors/)。
- **加速卡验收按诊断级别分层**：NVIDIA DCGM 诊断的 r1 到 r4 四级，在 8 卡 Hopper 系统上的耗时分别少于 2.5 秒、10.5 分钟、35 分钟和 2.25 小时；DCGM 内置的 NCCL 测试只覆盖单机，多机集合通信要另跑 nccl-tests [[10]](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/dcgm-diagnostics.html)。

本篇落在全书的硬件可靠性维度。[FAC-13](./13-hardware-failure-rates.md) 回答部件按什么速率坏，并检验了浴缸曲线在现场是否成立；本篇只引用它的结论，回答上线前能把哪一部分挡在门外。挡不住的部分进入机群之后，由 [FAC-15](./15-repair-rma-spares.md) 的维修闭环和备件池接手；固件版本分布与分批升级的纪律放在 [FAC-16](./16-firmware-bmc-fleet.md)；GPU 机群的故障统计放在 [FAC-18](./18-gpu-fleet-hardware-failures.md)。物理故障域维度里，[FAC-11](./11-physical-fault-domains.md) 讲空间上的共享设施，本篇第 3 章讲时间上的共享：同一批次、同一版固件、同一天上电。单机上 MCE、EDAC 与 SDC 的检测机制见 [SYS-01](https://zyaochen.github.io/sre-system/01-cpu-cache-hw/)，GPU 节点的 Xid 与自愈见 [SYS-20](https://zyaochen.github.io/sre-system/20-gpu-cluster-sre/)。

![四类上线前问题各有拦截点，老化只拦得住其中一类](assets/14-burn-in-acceptance/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 · 早期失效与老化 | 老化跑多久，能筛掉多少，代价是什么 | 两总体混合模型、Arrhenius 加速、Little 定律 | `calc/14.py`、老化工位规划 |
| 第 2 章 · 压力测试矩阵 | 每类部件用什么负载，看哪个计数器判定 | 结果比对、错误计数器前后差值、诊断级别 | stressapptest、OpenDCDiag、`smartctl`、`fio`、DCGM、nccl-tests |
| 第 3 章 · 批次问题 | 抽检多少台，金丝雀能看出什么，固件缺陷怎么拦 | 抽样检出概率、泊松计数、通电小时阈值 | 固件与通电小时清单、厂商公告 |
| 第 4 章 · 静默数据损坏 | 为什么上线前筛不干净，机群里怎样持续筛 | 测试漏斗、停机筛查与在线筛查、隔离 | Fleetscanner 与 Ripple 的公开数据 |
| 第 5 章 · 公开事故 | 筛查失守时发生了什么 | 单核算错、同批 SSD 在通电小时阈值附近相继失效 | Meta 论文、HN 运营方在讨论串里的说明 |
| 第 6 章 · Runbook | 入场验收逐项核对什么 | 12 项可量化检查 | 验收清单、`calc/14.py` |

## 第 1 章 · 早期失效与老化：能筛掉什么，筛不掉什么

老化测试的收益取决于缺陷的时间常数：比老化时长短得多的缺陷几乎全被筛掉，比它长得多的缺陷几乎原样进入机群。

### 1.1 早期失效期在现场有多长

NIST/SEMATECH 统计手册这样描述浴缸曲线：从用户开始使用产品起，失效率先高后快速下降，这一段叫早期失效期，也叫婴儿死亡期（infant mortality），通常持续几周到几个月；随后进入失效率大致恒定的本征失效期，最后是磨损期 [[1]](https://www.itl.nist.gov/div898/handbook/apr/section1/apr124.htm)。老化测试（burn-in）的理由就建立在第一段上：让产品在交给用户之前先把这段高失效率的时间过掉。

[FAC-13](./13-hardware-failure-rates.md) 第 3 章用现场数据检验过这条曲线，结论有两点与本篇有关。磁盘的早期失效在两组 FAST 2007 数据里一组不显著、一组可见；SSD 的早期失效期比教科书长得多。NetApp 的 Maneas 等人分析了约 140 万块企业级 SSD，3D-TLC 和 eMLC 盘的失效率先持续上升 12–15 个月，再缓慢下降 6–12 个月才稳定；按 5 年寿命计，盘有 20%–40% 的时间处在早期失效期，峰值失效率是后期的 2–3 倍 [[2]](https://www.usenix.org/conference/fast20/presentation/maneas)。

CPU 也有类似的情形。Meta 2021 年的论文把芯片缺陷分成四类，其中早期失效一类的描述是：一部分器件足够健康，能通过制造测试，却在现场承担负载之后才表现出故障；视晶体管电气弱点的类型，故障可能在头几周、头几个月，或者寿命结束前的任何时间出现 [[11]](https://arxiv.org/abs/2102.11245)。

把这几个时间尺度放在一起：72 小时的老化只占 SSD 早期失效上升段的 0.82%（按 12 个月计）或 0.66%（按 15 个月计）。老化能做的，是把时间常数在小时到天量级的缺陷提前暴露；整段早期失效期，它过不完。

### 1.2 两总体模型：老化时长与筛出比例

用一个最简单的混合模型说明时间常数的作用（示意）。一批产品里混有两类弱件，各自的寿命服从指数分布：短命弱件的平均寿命 $`\theta_s = 12`$ h，代表开箱即坏、装配不良、满载就暴露的那类缺陷；长命弱件的平均寿命 $`\theta_l = 720`$ h，约一个月，对应 NIST 所说的几周到几个月。老化 $`t_b`$ 小时内被筛出的比例为：

$$F(t_b) = 1 - e^{-t_b / \theta}$$

运行 `calc/14.py` 第 1 节：

```text
$ python3 calc/14.py
== 1. Burn-in screening, two-population model (illustrative)
  burn-in  24 h: short-weak (12 h) caught 86.5%, long-weak (720 h) caught 3.3%
  burn-in  48 h: short-weak (12 h) caught 98.2%, long-weak (720 h) caught 6.4%
  burn-in  72 h: short-weak (12 h) caught 99.8%, long-weak (720 h) caught 9.5%
  burn-in 168 h: short-weak (12 h) caught 100.0%, long-weak (720 h) caught 20.8%
  burn-in 336 h: short-weak (12 h) caught 100.0%, long-weak (720 h) caught 37.3%
  burn-in 720 h: short-weak (12 h) caught 100.0%, long-weak (720 h) caught 63.2%
  10,000 units: 50 short-weak, 100 long-weak; 72 h caught 49.88 + 9.52 = 59.4; strong units failing during burn-in 0.81; weak escaped 90.6
  72 h -> 168 h adds 11.3 percentage points on the long-weak group
  72 h vs SSD infant-mortality rise of 12 / 15 months: 0.82% / 0.66%
```

![72 小时老化筛掉 99.8% 短命缺陷，一月期缺陷只筛 9.5%](assets/14-burn-in-acceptance/fig-02.svg)

24 小时已经筛掉短命弱件的 86.5%，48 小时 98.2%，72 小时 99.8%；同样 72 小时，长命弱件只筛掉 9.5%。把老化从 72 小时延长到 168 小时，长命弱件多筛 11.3 个百分点，到 20.8%；要筛到 63.2%，得老化整整 720 小时，也就是一个月。

换成一批 10,000 台的入场（示意：短命弱件 0.5%，长命弱件 1%，其余健康件 AFR 1%/年）：72 小时老化拦下 49.88 台短命弱件和 9.52 台长命弱件，共 59.4 台；健康件在老化期间按随机失效率坏掉 0.81 台；仍有 90.6 台弱件进入机群，几乎全是长命的那一类。模型的参数是示意值，结论的方向不依赖具体数值：老化时长决定了截断在哪个时间常数上，而截断之后的那部分只能靠机群里的故障率监控（[FAC-13](./13-hardware-failure-rates.md)）和维修闭环（[FAC-15](./15-repair-rma-spares.md)）来消化。

### 1.3 升温能把老化加速多少

缩短老化时间的常用办法是提高应力。NIST 手册给出温度加速的 Arrhenius 模型 [[12]](https://www.itl.nist.gov/div898/handbook/apr/section1/apr151.htm)：

$$AF = \exp\left[\Delta H \cdot 11605 \cdot \left(\frac{1}{T_1 + 273.16} - \frac{1}{T_2 + 273.16}\right)\right]$$

其中 $`\Delta H`$ 是激活能（eV），取决于失效机理和材料，典型值从 0.3 或 0.4 到 1.5 甚至更高；手册的例子是 25 ℃ 到 125 ℃，$`\Delta H = 0.5`$ 时加速因子为 133，$`\Delta H = 1.0`$ 时为 17,597。手册同时说明，这个模型适用于依赖化学反应、扩散或迁移过程的失效机理。

器件级老化可以在 125 ℃ 这类温度下做，那是芯片和硬盘厂商的工序。整机上架后的老化受机房进风温度约束，ASHRAE 的推荐与允许区间见 [FAC-05](./05-air-cooling-airflow.md)。设整机老化区把进风从 25 ℃ 提高到 35 ℃（示意）：

```text
== 2. Arrhenius acceleration (NIST 8.1.5.1)
  check NIST example 25->125 C: dH 0.5 -> 133, dH 1.0 -> 17,597
  25->35 C, dH 0.3: AF 1.46; 48 h ~ 70 h at 25 C
  25->35 C, dH 0.7: AF 2.42; 48 h ~ 116 h at 25 C
  25->35 C, dH 1.0: AF 3.54; 48 h ~ 170 h at 25 C
```

![进风从 25 ℃ 升到 35 ℃，老化只加速 1.46 到 3.54 倍](assets/14-burn-in-acceptance/fig-03.svg)

加速因子在 1.46 到 3.54 之间：48 小时的高温老化相当于 25 ℃ 下的 70 到 170 小时。这里把进风温度直接代入公式是简化，NIST 公式里的温度指失效过程发生处的温度，器件温度远高于进风；若器件温度同样升高 10 ℃、从 70 ℃ 到 80 ℃（示意），ΔH 取 0.3、0.7、1.0 时加速因子只有 1.33、1.95、2.61，实际加速比上面更小。这个量级说明，整机层面提高进风温度只能把老化时间压缩到原来的几分之一，压不到原来的百分之一；把 CPU、GPU、磁盘拉到满载，让器件自身的温度和功耗走到工作区间的上沿，往往比调高进风更直接。另外两类缺陷不能靠升温来换时间：通电小时计数到点的固件缺陷（第 3.3 节）只认时间；数据相关的 CPU 算错（第 4 章）要碰到特定的指令和数据才出现，温度只是它的加速因素之一（第 4.3 节）。

### 1.4 老化的代价：工位、寿命与通电小时

老化占用三样东西。

第一是工位。按 Little 定律，工位数等于到货速率乘以每台在老化区停留的时间。每周到货 1,000 台（示意），每小时 5.95 台，老化 48 小时加上下架、布线、复测 24 小时，共 72 小时，同时在老化区的机器为 428.6 台，要准备 429 个带电、带网、能按满载散热的工位。老化区的配电与制冷要按满载功率设计，接近铭牌功率的负载怎样分配到机柜，见 [FAC-03](./03-rack-power-budget.md)。

```text
== 3. Burn-in costs (illustrative)
  1,000 units/week = 5.95/h x 72 h in burn-in = 428.6 slots -> 429
  48 h at 1 GB/s = 172.8 TB written; 3.84 TB x 1 DWPD x 5 y = 7,008 TB TBW; share 2.47%
  72 h burn-in vs 40,000 power-on hours: 0.18%
```

第二是 SSD 的写入寿命。按每秒 1 GB 连续写 48 小时（示意），写入 172.8 TB；一块 3.84 TB、每天全盘写 1 次（1 DWPD）、5 年保修的盘，总写入量约 7,008 TB，老化用掉 2.47%。Maneas 等人的数据给了另一面：现场 99% 的盘连 1% 的编程擦除次数上限都没有用到，作者据此认为，部署前做更长、更高读写强度的老化，牺牲一部分编程擦除次数是有余地的 [[2]](https://www.usenix.org/conference/fast20/presentation/maneas)。

第三是通电小时。72 小时老化只占 40,000 小时的 0.18%，既不会让固件计数缺陷明显提前，也不会让它暴露出来。

## 第 2 章 · 压力测试矩阵：每类部件用什么负载、看什么信号

压力测试的判定依据是计数器的前后差值和结果比对；机器跑完没有宕机，只说明它没有以停机的方式坏掉。

### 2.1 CPU 与内存：随机流量与结果校验

stressapptest 是 Google 开源的内存接口测试，README 写明它尽量从处理器和 I/O 两侧向内存制造随机流量，以模拟真实的高负载场景来测试计算机中的硬件，在 Google 内部使用过一段时间后以 Apache 2.0 许可证开源 [[13]](https://github.com/stressapptest/stressapptest)。它的常用参数覆盖了整机：`-M` 指定测试的内存量，`-s` 指定运行秒数，`-m` 指定内存复制线程数，`-W` 使用更消耗 CPU 的复制方式，`-n` 增加一个连到指定 IP 的网络线程，`-f` 增加一个写临时文件的磁盘线程；默认对每次传输做结果校验，`-F` 会关掉校验改用 libc 的 memcpy [[13]](https://github.com/stressapptest/stressapptest)。

```text
$ ./stressapptest -s 20 -M 256 -m 8 -C 8 -W   # README 示例：256 MB，8 个复制线程、8 个 CPU 负载线程，20 秒
```

入场老化通常把 `-s` 放到小时量级、`-M` 放到接近全部内存，再挂上网络和磁盘线程。OpenDCDiag 是另一类工具，项目说明是一套围绕 CPU 测试框架构建的测试，用来发现 CPU 的缺陷和错误，主要面向数据中心 CPU [[14]](https://github.com/opendcdiag/opendcdiag)。前者靠大量随机流量把内存通路上的弱点逼出来，后者用已知结果的计算检验运算单元，两者可以叠加。

判定看三处：工具自己报告的比对错误数；EDAC 计数器在测试前后的差值，路径与阈值见 [FAC-13](./13-hardware-failure-rates.md) 第 4 章；内核日志里的 MCE。前两者都为 0 才算通过；只看工具退出码，会漏掉被 ECC 纠正、没有影响测试结果的可纠正错误。

### 2.2 磁盘与 SSD：自检、全盘写读与校验

`smartctl` 的手册列出了几种自检 [[15]](https://manpages.debian.org/bookworm/smartmontools/smartctl.8.en.html)：`short` 通常在十分钟以内；`long`（扩展自检）从几十分钟到几个小时；`conveyance` 只对 ATA 盘有效，用来发现运输过程中造成的损伤，几分钟完成。入场验收恰好是运输之后的第一次上电，`conveyance` 自检正对这一类问题。NVMe 盘用 `nvme device-self-test`，`-s 1` 启动短自检，`-s 2` 启动扩展自检 [[16]](https://manpages.debian.org/bookworm/nvme-cli/nvme-device-self-test.1.en.html)。

自检之外，用 `fio` 做一次全盘写入再读回校验。`fio` 的 `verify` 选项会在写入时给每个块计算校验和（如 `crc32c`，可用硬件加速）并写进块头，块头还带有偏移、块号、写入时间戳等元信息，读回时逐块比对 [[17]](https://fio.readthedocs.io/en/latest/fio_doc.html)：

```text
$ fio --name=burnin --filename=/dev/nvme0n1 --direct=1 --ioengine=libaio --iodepth=32 \
      --rw=write --bs=128k --size=100% --verify=crc32c
```

块头里的偏移和块号能发现写到了错误位置的数据，这类错误在 SMART 计数器里看不到。判定条件：自检结果为通过；校验错误为 0；SMART 里重映射扇区、待处理扇区、NVMe 的介质错误等计数在测试前后没有增加，计数项的选取见 [FAC-13](./13-hardware-failure-rates.md) 第 6 章。

### 2.3 网卡与线缆：先看计数器，再看速率

Linux 内核文档把网络接口统计分成三类：基于 `struct rtnl_link_stats64` 的标准统计、协议相关统计、驱动自定义统计；标准统计可以用 `ip -s -s link show dev <if>` 读，也可以从 `/sys/class/net/<if>/statistics/` 下的文件读，其中 `rx_crc_errors` 是收到的 CRC 错误包数 [[18]](https://docs.kernel.org/networking/statistics.html)。`ethtool -S <if> --groups eth-phy eth-mac eth-ctrl rmon` 可以读到 PHY 与 MAC 层的标准计数，例如 `eth-phy-SymbolErrorDuringCarrier` [[18]](https://docs.kernel.org/networking/statistics.html)。

网卡的验收在负载下读这些计数：用 stressapptest 的网络线程或其他流量工具把链路跑满，前后各读一次 `rx_crc_errors` 和 PHY 层符号错误；差值大于 0 时，先查线缆、光模块和端口，再查网卡本身。另外核对协商速率与双工是否等于设计值，一根降速协商的线缆通常不会报错，只会让这台机器在集合通信里成为慢节点。光模块闪断的现场排查见 [NET-20](https://zyaochen.github.io/sre-network/20-gpu-fabric-sre/)。

![压力测试矩阵：每类部件一种负载、一组判定信号](assets/14-burn-in-acceptance/fig-04.svg)

### 2.4 加速卡与互联：DCGM 的四个级别与 nccl-tests

NVIDIA DCGM 诊断（前身为 NVVS）的设计目标之一，是在生产环境里于作业部署前评估集群的就绪程度；文档建议 Level 1 用作就绪指标，Level 2 用作作业失败后的收尾检查，Level 3 和 Level 4 由管理员在事后分析时运行 [[10]](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/dcgm-diagnostics.html)。各级在 Hopper 系统上测得的耗时与包含的测试如下，高级别包含低级别的全部测试：

| 级别 | 4 卡系统 | 8 卡系统 | 新增的测试 |
|---|---|---|---|
| r1（Short） | < 2.5 秒 | < 2.5 秒 | software：驱动、库、权限与冲突检查 |
| r2（Medium） | < 2.5 分钟 | < 10.5 分钟 | pcie（PCIe 与 NVLink）、memory、memory_bandwidth |
| r3（Long） | < 10 分钟 | < 35 分钟 | diagnostic、targeted_stress、targeted_power、nvbandwidth、nccl_tests |
| r4（Extra Long） | < 45 分钟 | < 2.25 小时（135 分钟） | memtest、pulse |

![8 卡机上 DCGM r3 少于 35 分钟，r4 少于 2.25 小时](assets/14-burn-in-acceptance/fig-05.svg)

几个插件与验收直接相关 [[10]](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/dcgm-diagnostics.html)：diagnostic 插件做大矩阵乘并遍历显存读写，期间监控 Xid、温度越限、不可纠正显存错误；targeted_power 把 GPU 推向 TDP 并维持，检验它能否在功率负载下工作；PCIe 插件在每卡 PCIe 重放次数超过 `max_pcie_replays`（默认 80）时判失败，targeted_stress 测试里同名参数默认 160；memtest 从 DCGM 2.4.0 起作为 Level 4 测试加入。DCGM 文档也写明了自己的边界：它不打算提供全面的硬件诊断，不替代现场诊断工具，也不负责 RMA 流程。

常规 dcgmi diag 覆盖不到多机互联：NCCL Tests 插件只运行单机测试，不支持多机；DCGM 4.3.0 起另有多节点诊断（dcgmi mndiag），但只支持 GB200 NVL 和 GB300 NVL [[10]](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/dcgm-diagnostics.html)。多机用 nccl-tests 本身，例如 README 里的示例：8 个节点、每节点 8 卡共 64 个 MPI 进程跑 all-reduce，消息从 8 字节翻倍扫到 8 GiB [[19]](https://github.com/NVIDIA/nccl-tests)：

```text
$ mpirun -np 64 -N 8 ./build/all_reduce_perf -b 8 -e 8G -f 2 -g 1
```

nccl-tests 报告算法带宽 algbw 与总线带宽 busbw。all-reduce 的 $`\text{busbw} = \text{algbw} \times 2(n-1)/n`$，这个修正让结果与 rank 数无关，可以直接和 NVLink、PCIe 或网络的硬件峰值比 [[20]](https://github.com/NVIDIA/nccl-tests/blob/master/doc/PERFORMANCE.md)。8 卡时系数为 1.750，128 卡时为 1.984；单机 8 卡测到 algbw 100 GB/s，busbw 就是 175 GB/s。验收时按同型号节点的 busbw 分布找离群点，比套一个绝对阈值更稳。

```text
== 8. GPU acceptance budget (DCGM on 8-GPU Hopper)
  128 nodes: r1 0.1 node-hours, r2 22.4 node-hours, r3 74.7 node-hours, r4 288.0 node-hours
  all_reduce busbw factor n=8: 1.750
  all_reduce busbw factor n=128: 1.984
  algbw 100 GB/s on 8 GPUs -> busbw 175 GB/s
  halving search among 64 nodes: 6 rounds
```

时间预算：一批 128 台 8 卡节点，每台跑一次 r3 共 74.7 节点小时，跑一次 r4 共 288.0 节点小时；各节点并行时墙钟时间仍是 35 分钟或 2.25 小时。GPU 机群上线后的故障统计见 [FAC-18](./18-gpu-fleet-hardware-failures.md)，节点层面的遥测与自愈见 [SYS-20](https://zyaochen.github.io/sre-system/20-gpu-cluster-sre/)。

## 第 3 章 · 批次问题：抽检、金丝雀与固件基线

批次问题的共同点是同一个原因同时落在很多台机器上；拦截它，要把批次当作一个单位来检验和放量。

### 3.1 抽检的样本量

NIST 手册对抽样验收的定义是：从一批里随机抽样，根据样本的信息决定接收还是拒收这一批；它的主要目的是判断这一批是否可接受，不负责估计批次质量；适用于测试有破坏性、全检代价很高或全检耗时太长的场合 [[5]](https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc21.htm)。

最简单的情形是：只要样本里出现一个坏件就拒收。批次缺陷率为 $`p`$，抽 $`n`$ 台，至少抽到一个坏件的概率和达到置信度 95% 所需的样本量分别为：

$$P = 1 - (1 - p)^n, \qquad n_{95} = \left\lceil \frac{\ln 0.05}{\ln(1 - p)} \right\rceil$$

```text
== 4. Lot sampling: P(at least one defective in sample)
  p=5.0%: n=10: 40.1%, n=30: 78.5%, n=100: 99.4%, n=300: 100.0%, n=1000: 100.0%, n=3000: 100.0%; n for 95% = 59
  p=1.0%: n=10: 9.6%, n=30: 26.0%, n=100: 63.4%, n=300: 95.1%, n=1000: 100.0%, n=3000: 100.0%; n for 95% = 299
  p=0.1%: n=10: 1.0%, n=30: 3.0%, n=100: 9.5%, n=300: 25.9%, n=1000: 63.2%, n=3000: 95.0%; n for 95% = 2,995
```

![缺陷率 0.1% 时，抽检 2,995 台才有 95% 把握看到一台](assets/14-burn-in-acceptance/fig-06.svg)

缺陷率 5% 时抽 59 台就有 95% 的把握；1% 时要 299 台；0.1% 时要 2,995 台。抽 100 台，缺陷率 1% 时检出概率 63.4%，0.1% 时只有 9.5%。千分之一正好是 Meta 报告的 SDC 发生率（第 4 章），这类单件缺陷用抽检筛不出来，只能每台都测。

反过来，有一类批次问题抽一台就够：缺陷落在整批每一台上，例如同一版固件的缺陷、同一批线缆的错误规格、BIOS 的错误配置。前提是测试能触发它。按通电小时数到点的固件缺陷不满足这个前提，第 3.3 节单独讲。

### 3.2 金丝雀机柜能看出什么

另一种做法是新批次先上一两个机柜，在生产里跑一段时间再全量放开。它能看出多大的问题，可以用泊松分布估算：500 块盘跑 30 天，期望失效数为 $`\mu = N \cdot \text{AFR} \cdot T / 365`$。

```text
== 5. Canary rack: 500 drives x 30 days (Poisson)
  AFR 1.5%: expected 0.62 failures, P(0)=54.0%, P(>=1)=46.0%
  AFR 3.0%: expected 1.23 failures, P(0)=29.1%, P(>=1)=70.9%
  AFR 47.2%: expected 19.40 failures, P(0)=0.0%, P(>=1)=100.0%
```

正常批次 AFR 1.5% 时，30 天期望坏 0.62 块，有 54.0% 的概率一块不坏；问题批次 AFR 翻倍到 3.0%，期望 1.23 块，仍有 29.1% 的概率一块不坏。看到 0 块、1 块还是 2 块，分不出这两批。金丝雀能拦下的是量级上的异常：Backblaze 2012 年起部署的 4,829 块 Seagate 3TB 盘，2014 年当年失效 47.2% [[21]](https://www.backblaze.com/blog/3tb-hard-drive-failure/)，同样 500 块盘 30 天期望坏 19.40 块。这起事件的完整经过在 [FAC-13](./13-hardware-failure-rates.md) 第 5.1 节；按批次比较 AFR 时怎样加置信区间，见同篇第 1.3 节。

金丝雀的另一个用处在统计之外：它让同一批次的机器先经历一次真实负载、真实温度和真实的运维动作（重启、固件升级、换盘），这些是老化区模拟不全的。代价是放量节奏变慢，同批次的其余机器在库房里等待。

### 3.3 通电小时类固件缺陷：老化碰不到，验收拦得住

2019 年 11 月 22 日，HPE 发布客户公告 a00092491：一家 SSD 制造商通知 HPE，部分 SAS SSD 的固件在通电满 32,768 小时时失效，固件版本早于 HPD8 的盘受影响 [[6]](https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us)。两份公告的内容在 [FAC-13](./13-hardware-failure-rates.md) 第 5.2 节，这里只看它们对验收的含义。

2020 年 3 月 20 日的第二份公告 a00097382 是另一个固件问题，阈值是通电满 40,000 小时（4 年 206 天 16 小时），HPD7 之前的固件受影响，按出货日期推算最早在 2020 年 10 月进入风险期，SimpliVity OmniCube 除外（公告称其当时已有风险） [[7]](https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us)。

```text
== 6. Firmware power-on-hour thresholds
  32,768 h = 1,365.3 days = 3 y 270 d 8 h
  40,000 h = 1,666.7 days = 4 y 206 d 16 h
  drive at 35,000 POH has 208.3 days before 40,000 h
  HN estimate 39,984-40,032 h: window 48 h
  HN primary died ~23:00 PST, standby ~06:00: 7 h apart
  Maneas RAID: 9.39% / 0.0504% = 186x
```

这类缺陷有三个特点。第一，到点之前完全不出现在任何故障率统计里，老化 72 小时只占 40,000 小时的 0.18%，碰不到它。第二，同一批上电的盘在同一天到点，冗余组里的盘一起失效。第三，到点之前的预防手段只有固件升级，到点之后只能换盘：Cisco 的现场通告 FN70545 写明，这个问题不提供主动更换，要靠升级固件解决 [[8]](https://www.cisco.com/c/en/us/support/docs/field-notices/705/fn70545.html)。

同一类缺陷在不同厂商那里对应不同的修复版本号。Cisco 2020 年 4 月 23 日首发的 FN70545 把 40,000 小时问题称为全行业的固件索引缺陷，症状是盘报告剩余可用空间为 0 GB，随后离线；修复固件为 C405，通告让管理员按 LT0400MO 和 LT1600MO 两个型号字符串查找受影响的盘 [[8]](https://www.cisco.com/c/en/us/support/docs/field-notices/705/fn70545.html)。Dell 更早，2020 年 2 月 13 日就为 LT0200MO、LT0400MO、LT0800MO、LT1600MO 等 9 个型号的 SanDisk SAS SSD 发布 D417 固件，重要性标为紧急，修复说明是循环缓冲区索引的 Assert 检查本该以 N 为上限、实际查的是 N−1，页面没有写通电小时数 [[22]](https://www.dell.com/support/home/EN-US/drivers/driversdetails?driverid=8H6HJ)。两份文件列出相同的型号字符串，它们与 HPE 的 HPD7 指向同一缺陷是本篇的推断；对验收的含义是，固件基线要按每家厂商自己的型号与版本号（HPD7、C405、D417）分别对照，不能拿一个版本号查全机群。

![通电小时缺陷的公告先于到点，升级窗口以月计](assets/14-burn-in-acceptance/fig-09.svg)

所以对这类缺陷，验收能做的是核对。HPE 3 月发公告时按出货日期推算，最早的盘到 2020 年 10 月才到点（5 月的修订版加入 SimpliVity OmniCube，称其当时已有风险），中间有六到七个月，这段时间里起作用的只有一件事：知道机群和库存里每块盘的型号、固件和通电小时。入场时为每块盘记录这三项，把型号与固件版本和厂商公告逐条比对，落在受影响范围内的，上线前先升级；对已经在机群里的盘，按 $`(\text{阈值} - \text{当前通电小时}) / 24`$ 计算剩余天数，通电 35,000 小时的盘距 40,000 小时还剩 208.3 天。最容易漏的是三类盘：备件库里的盘（在库期间不通电，上线后带着旧固件开始计时）、从其他集群调拨来的旧机器、厂商返修换回来的盘，它们和新采购的批次一样要过一遍固件基线核对。Cisco 的通告提醒了一个读数细节：用 smartmontools 读通电小时数之前，要先对目标盘跑一次短自检，再从自检日志第一行读 Lifetime 小时数 [[8]](https://www.cisco.com/c/en/us/support/docs/field-notices/705/fn70545.html)。

固件版本对故障率的影响不止于这类定时缺陷。Maneas 等人的 SSD 数据里，较早的固件版本可能与明显更高的更换率相关，作者据此强调固件更新的重要性 [[2]](https://www.usenix.org/conference/fast20/presentation/maneas)。验收时的固件基线就是这条结论的落地：新到的批次统一升到基线版本，再进入老化；固件分批升级的纪律见 [FAC-16](./16-firmware-bmc-fleet.md)。

### 3.4 冗余组里的批次多样性

HPE 的两份公告都提醒同时投入使用的盘会几乎同时失效 [[6]](https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us)[[7]](https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us)。一般的 SSD 更换里也看得到这种相关性。Maneas 等人统计了同一 RAID 组里的相继更换：随机一周里一个 RAID 组出现换盘的概率是 0.0504%，而在一次换盘之后的一周内再换一块的概率是 9.39%，高出 180 倍以上（按两数相除为 186 倍）；46% 的相继更换发生在前一次更换后的一天之内 [[2]](https://www.usenix.org/conference/fast20/presentation/maneas)。

验收和上架阶段能做的有两件事。一是在冗余组内混用不同采购批次的盘，或至少错开上电时间；错开只有在间隔大于换盘加重建所需时间时才有意义，同一天上电的盘在定时缺陷面前间隔是零。二是把型号、批次、固件版本、上架日期写进资产记录，让副本放置系统能看到这些属性，在放置时避开同批同固件。副本放置与故障域的通用方法见 [SRE-03](https://zyaochen.github.io/sre-runbook/03-failure-domains/)。

## 第 4 章 · 静默数据损坏：从入场筛查到全寿命筛查

静默数据损坏改变了验收的终点：过去测试到入场老化为止，现在要延伸到机器退役。

### 4.1 什么是 SDC，有多常见

Google 2021 年在 HotOS 发表的《Cores that don't count》描述了一类硬件缺陷：某些处理器核在通过制造测试、按规格运行的情况下，会在特定指令上给出错误结果，这类故障往往是静默的，唯一的症状是算错；作者把这样的核叫作水银核心，把这类错误叫作静默的错误执行（CEE）[[9]](https://sigops.org/s/conferences/hotos/2021/papers/hotos21-s01-hochschild.pdf)。论文没有公布确切比例，只写了观察到的量级：每几千台机器有几个水银核心，与 Facebook 报告的比率相近；这些缺陷可能在安装很久以后才出现，通常只影响多核 CPU 上的特定核，不波及整颗芯片 [[9]](https://sigops.org/s/conferences/hotos/2021/papers/hotos21-s01-hochschild.pdf)。

Meta 的两篇论文给出了另一组口径。2021 年的论文写道，在数十万台机器上运行了大量静默错误测试场景，检出了数百颗有这类错误的 CPU，说明 SDC 是跨代际的系统性问题 [[11]](https://arxiv.org/abs/2102.11245)；2022 年的论文把发生率概括为约千分之一的芯片，并指出这反映了芯片本身的问题，而不限于宇宙射线一类的粒子效应 [[4]](https://arxiv.org/abs/2203.08989)。Wang 等人 2023 年在 SOSP 发表的研究覆盖了一个超过一百万颗处理器的生产 CPU 群体，提出用优先级测试检测可复现性高的 SDC，用温度控制缓解可复现性低的 SDC，并与阿里云在用的基线方案做了对比 [[23]](https://doi.org/10.1145/3600006.3613149)。

单机上 SDC 与 MCE、EDAC 的关系，以及发现可疑核后怎样下线，见 [SYS-01](https://zyaochen.github.io/sre-system/01-cpu-cache-hw/) 第 4.3 节。本章只讲机群层面的筛查流程。

### 4.2 测试漏斗：每颗芯片在上线前测了多久

Meta 2022 年的论文把一颗芯片进入机群之前的测试画成一个漏斗，并比较了每一级的测试量、测试时长和在这一级发现缺陷的代价 [[4]](https://arxiv.org/abs/2203.08989)：

- 设计与验证：在模型、仿真和仿真器上测试，持续数月到一两年；
- 流片后验证：有了实物样片，持续几周到几个月，这时发现缺陷通常意味着重新流片；
- 制造测试：量产时每一颗器件都经过自动测试图样并分档，测试时间直接影响产能；
- 集成商测试：多种器件装成整机和机柜后一起测，通常持续几天到一周；
- 入场测试：机柜接入数据中心网络后运行测试程序，即入场老化，持续几小时到两天；
- 机群测试：机器已经承担生产负载，测试要和排空、回切协调。

论文写道，过去测试在入场老化就结束了，此后靠 RAS 特性和健康指标发现故障；SDC 没有任何症状，不跑专门的测试图样几乎不可能保护应用 [[4]](https://arxiv.org/abs/2203.08989)。论文的结果一节还写道，过去每颗 CPU 只在入场老化中经历几个小时的测试，此后的测试通常靠抽样 [[4]](https://arxiv.org/abs/2203.08989)。

![每颗 CPU 上线前只测几小时到几天，SDC 筛查要贯穿寿命](assets/14-burn-in-acceptance/fig-07.svg)

### 4.3 为什么上线前筛不干净

Meta 基于约 3 年的测试数据，总结了四类让 SDC 难以一次筛净的因素 [[4]](https://arxiv.org/abs/2203.08989)：

- 数据相关：一颗有缺陷的 CPU 大部分计算正确，只有特定位模式下的少数计算总是出错，不专门验证那组输入就无法确认；
- 电气条件：频率、电压、电流的变化会加速缺陷的出现，一组工作点下正确的结果换一组工作点就不一定；
- 环境：温度和湿度影响器件的电压与频率特性，机房里的热点和季节变化让同一计算在一个机房正确、在另一个机房出错；
- 寿命：同一组计算每天在一台机器上重复，连续 6 个月后这台机器开始出错，说明它随时间退化。

Google 的论文从另一个角度说明了同一件事：一部分核要使用相当长一段时间后才变成有缺陷的；新的测试会在发现新的缺陷模式之后才开发出来，Google 的机群测试仍在每年扩展几次，覆盖新类型的 CEE [[9]](https://sigops.org/s/conferences/hotos/2021/papers/hotos21-s01-hochschild.pdf)。两条合起来，入场筛查即使覆盖了当时所有已知的测试图样，也只能筛掉当时已经出现、当时已经知道怎么测的那部分。

用一个示意算例看规模：入场 10,000 台双路服务器，20,000 颗 CPU，按千分之一的发生率，期望有 20 颗有缺陷；假设入场筛查能检出其中一半（示意），有 10 颗进入机群。之后若停机筛查严格每 180 天轮到一台机器一次，一个在随机时刻出现的缺陷平均要等 90 天才被测到；Meta 的 180 天是维护事件凑出来的平均值，间隔并不固定，间隔越不均匀等得越久，若间隔近似随机（指数分布），平均等待就是整整 180 天。

```text
== 7. SDC screening (Meta 2022, Table 1)
  Fleetscanner 59 s per test, lifetime 127 machine-years
  Ripple 40 ms per test, 38.6 machines busy all month
  Ripple total coverage 77%, Fleetscanner + Ripple unique = 100%
  20,000 CPUs x 1/1000 = 20 defective; intake coverage 50% -> 10 escape; 180-day cadence -> mean wait 90 days if strictly periodic, 180 days if random
  sample 100 of a lot at p=0.1%: detect 9.5%, miss 90.5%
```

### 4.4 机群筛查：停机筛查、在线筛查与隔离

Meta 公开了两套机群筛查的设计和 3 年的数据 [[4]](https://arxiv.org/abs/2203.08989)[[3]](https://engineering.fb.com/2022/03/17/production-engineering/silent-errors/)。

停机筛查（Fleetscanner）搭在已有的维护流程上：固件升级、内核升级、装机与重新装机、维修，这些动作前都要把负载迁走，Fleetscanner 识别进入和退出维护状态的机器，按可用时间和机型运行优化过的测试，单次测试以分钟计；失败的机器进入隔离池做进一步调查。Meta 观察到一台机器平均每 180 天经历一次这样的测试，敏感的服务层级可以配置得更频繁；代价是大多数维护动作都被拉长了一次测试的时间 [[3]](https://engineering.fb.com/2022/03/17/production-engineering/silent-errors/)。

在线筛查（Ripple）与生产负载共存，每次只执行毫秒级的测试指令，测试的规模按配置动态调整；它擅长发现要对同一组输入重复几千次才出现的缺陷，以及正在退化的器件。新发现的缺陷特征可以在几周内推到整个机群 [[4]](https://arxiv.org/abs/2203.08989)。

| 指标 | Fleetscanner（停机） | Ripple（在线） |
|---|---|---|
| 测试次数 | 约 6,800 万次（累计） | 约 25 亿次（每月） |
| 测试时长 | 约 40 亿机器秒（累计） | 约 1 亿机器秒（每月） |
| 是否感知业务性能 | 否 | 是 |
| 独有覆盖 | 23% | 7% |
| 达到同样 70% 覆盖所需时间 | 约 6 个月 | 约 15 天 |

表中数据取自 Meta 2022 年论文的表 1，针对其中一个 CPU 缺陷家族 [[4]](https://arxiv.org/abs/2203.08989)。按表里的数字折算：Fleetscanner 平均每个测试迭代约 59 秒，累计约 127 机器年；Ripple 平均每次约 40 毫秒，每月的测试量相当于 38.6 台机器整月满跑。Fleetscanner 覆盖了已检出 SDC 的 93%，Ripple 合计覆盖 77%，其中 7% 是 Fleetscanner 测不到的；两者合起来覆盖全部已检出的缺陷。

![在线筛查 15 天覆盖的，停机筛查要 6 个月](assets/14-burn-in-acceptance/fig-08.svg)

检出之后是隔离。Google 的论文描述了几种自动信号：用户进程和内核的崩溃、机器检查日志、代码检查工具（如 AddressSanitizer）报告的内存破坏；同一个核反复出现信号，会提高它是水银核心的置信度。Google 有一个简单的 RPC 服务，让应用上报可疑的核或 CPU；上报均匀分布在各个核上的大概不是 CEE，多个应用的上报集中在少数几个核上的，就可以作为隔离这些核的依据，再做更仔细的检查。人工在事故排查中指认的可疑核，大约一半经过进一步测试被证实，另一半是误判或难以复现 [[9]](https://sigops.org/s/conferences/hotos/2021/papers/hotos21-s01-hochschild.pdf)。

把这些串起来，一条机群筛查流程有五个环节：入场时跑当时已知的全部测试图样；维护窗口里搭车做停机筛查；生产中常驻轻量的在线筛查；应用和事故排查上报可疑核，按核聚合；检出后把机器或核移入隔离池，复现后把新的测试图样回灌给入场筛查和停机筛查。最后一步让入场筛查的覆盖面随时间增长；第 5.1 节的案例里，复现程序的经验被纳入了机群检测机制。

## 第 5 章 · 典型故障与公开事故：单核算错、同批 SSD 与 GPU 节点验收

两起公开事故分别对应第 4 章的 SDC 筛查，以及第 3.3、3.4 节的通电小时类固件缺陷与同批相关失效；第 5.3 节是一个 GPU 节点验收的示意场景。

### 5.1 【公开事故】Meta 查询基础设施，2021 年披露：一个核把 Int(1.1^53) 算成 0

Meta（当时的 Facebook）在 2021 年 2 月的论文里完整记录了一起 SDC 的排查 [[11]](https://arxiv.org/abs/2102.11245)。应用是查询基础设施中的一条 Spark 解压流水线：文件解压前先检查文件大小是否大于 0。某次计算中，一个大小有效的文件进入流水线，Scala 库的幂函数却返回 0，文件因此没有写入解压后的数据库。同样的计算每天执行数百万次，于是数据库里随机缺了一些文件，依赖它的应用发现压缩过的文件无法恢复，查询基础设施最终报告严重的数据丢失。问题只是偶尔出现，同一个负载调度到一组机器上，复现模式不确定。

排查经过：多个团队在所有工作机的每一步都打开日志，缩小到一台主机；这台主机的系统事件日志和内核日志都是干净的，健康监控看不出任何故障迹象。把多机复现缩到单机后，故障依然随机；把多线程负载改成单线程后，故障在机器的某一个核上对特定输入稳定复现：在第 59 号核上计算 `Int(1.1^53)` 总是得到 0，而 `Int(1.1^52)` 正确地得到 142。论文给出的 3 次迭代里，`1.1^53`、`1.1^68`、`1.1^78` 三个输入分别得到 0、0、1692，前两个每次都错。工程师从 Scala 一路下钻到 JIT 生成的汇编，把 43 万行汇编缩成 60 行的复现程序，定位到出错的指令。论文还列出这颗 CPU 上其他算错的值，例如 `Int[(1.1)^3]` 得到 0（应为 1），`Int[(1.1)^107]` 得到 32809（应为 26854）。

对筛查流程来说，这起事故有三点值得记下。第一，缺陷只在一颗 CPU 的一个核、一类指令、一部分输入上出现，通用的老化负载碰到它的概率很低。第二，从应用症状到定位硬件，靠的是逐层缩小：多机、单机、单线程、单核、单条指令。第三，论文写道，有了针对性的复现程序之后，又在机群里找出了更多有同样问题的机器，并把复现程序的经验纳入机群检测机制 [[11]](https://arxiv.org/abs/2102.11245)，这就是第 4.4 节流程的最后一步。

### 5.2 【公开事故】Hacker News，2022-07-08：两台服务器的 SSD 相隔数小时失效

2022 年 7 月 8 日，Hacker News 停机约 8 小时。本节的来源是运营方在 HN 帖子里的说明，不是正式复盘：运营方没有发布单独的复盘文档，管理员 dang 在讨论串里说复盘内容散落在几个讨论串中，并指明了位置。以下只写运营方和托管商在这些讨论串里明确说过的内容 [[24]](https://news.ycombinator.com/item?id=32026571)[[25]](https://news.ycombinator.com/item?id=32030400)。

经过：主服务器在前一天晚上约 11 点（太平洋时间）宕机，切到备用服务器；备用服务器在早上约 6 点也宕机，没有第三台。预案是两台同时坏时在 AWS 上把站点拉起来，运营方事先演练过，知道需要几个小时 [[25]](https://news.ycombinator.com/item?id=32030400)。停机前最后一条帖子在 12:46:04 UTC，恢复后的第一条在 20:30:55 UTC，停机 7 小时 45 分钟；由于备份在 HN 搜索的 API 更新之后，而 API 每 30 秒更新一次，dang 推断丢失的数据不超过 30 秒 [[24]](https://news.ycombinator.com/item?id=32026571)。

dang 的说法是：两台服务器各自的 SSD 都失效了，都在 RAID 中，都无法从阵列重建；两台服务器物理上分开、互不连接，他认为盘的品牌和型号相近 [[25]](https://news.ycombinator.com/item?id=32030400)。托管商 M5 的工程师补充：两组镜像分别在两台服务器里，服务器在同一排的不同机柜，接在来自不同配电盘的不同电路上；盘是 SanDisk Optimus Lightning II，在服务器里用了 4.5 年，按资产记录估算通电时间在 39,984 到 40,032 小时之间，因为是按录入和交付时间推算，无法精确 [[24]](https://news.ycombinator.com/item?id=32026571)。dang 认为这个解释说得通：主服务器写入多、备用服务器写入少，两块盘磨损程度不应相近，磨损解释不了几小时内相继失效；而两台服务器同时装机，两块盘有可能同期生产，几小时内先后到达 40,000 小时完全说得通 [[24]](https://news.ycombinator.com/item?id=32026571)。dang 后来也说明，不确定四块盘是否都因同一原因失效 [[25]](https://news.ycombinator.com/item?id=32030400)。40,000 小时是运营方认同的假说，讨论串里没有厂商确认，本篇不把它写成已证实的根因。

这起事故把第 3.4 节的问题摆得很清楚：物理故障域分得很开，不同机柜、不同电路、不同配电盘，冗余依然在几小时内全部失去。两台服务器先后在晚上约 11 点和早上约 6 点宕机，相隔约 7 小时，比托管商估算通电时间时的 48 小时误差区间（39,984 到 40,032 小时）还窄；若 40,000 小时的假说成立，两台服务器的盘是在同一个到点窗口里先后失效，共享的那个东西是上电的时间。能拦住它的是第 3.3 节的固件基线核对和第 3.4 节的批次多样性。有评论者指出冗余组应分散厂商和型号，dang 回复说这类知识通常掌握在有经验的基础设施老手手里，8 小时的停机作为学到这一课的代价并非不合理 [[25]](https://news.ycombinator.com/item?id=32030400)。

### 5.3 【示意】一批 GPU 节点的上架验收：r1 全过，r3 和多机 all-reduce 各拦下一台

以下为按机制构造的示意场景，数字为算例。

一批 64 台 8 卡节点到货上架。装机脚本在每台上跑 DCGM r1，全部在几秒内通过：驱动、库、权限都没有问题。验收流程接着要求每台跑一次 r3，单台不到 35 分钟，64 台并行。一台节点在 PCIe 插件里有一张卡的重放次数超过默认上限 80 次，判失败；重新插拔这块卡的转接线后复测通过，记入维修记录。

全部单机通过后，用 nccl-tests 跑 64 台的 all-reduce。busbw 明显低于同型号节点按单机结果推算的水平，但没有任何节点报错。按二分法排查：把 64 台分成两半各跑一次，较慢的一半再对半分，6 轮定位到一台节点；这台节点的一个网口协商速率低于设计值，`rx_crc_errors` 在负载下持续增加，更换光模块后恢复。

这个场景里起作用的是分层：r1 只回答这台机器能不能被调度；r3 在单机内把 GPU、显存、PCIe 推到满载；单机全部通过不代表多机通信正常，多机 all-reduce 测的是整个互联。降速协商不报错，只在集合通信的带宽上表现出来，这是第 2.3 节要求核对协商速率的原因。

## 第 6 章 · Runbook：入场验收的检查项

以下 12 项按「到货、老化、批次、SDC、加速卡」排列，阈值可用 `python3 calc/14.py` 按本机群参数复算。

- [ ] **到货先核对固件与通电小时**：逐台读取型号、固件版本与通电小时数（`smartctl -i`、`smartctl -A`、`nvme smart-log`），与厂商公告逐条比对；落在公告范围内的数量大于 0 时，上线前统一升级到基线版本，并按（阈值 − 当前通电小时）÷ 24 计算剩余天数，不足 90 天的优先处理。
- [ ] **备件、调拨机与返修件同样过基线**：库存备件、其他集群调拨的机器、厂商返修换回的部件，入场时执行同一份固件与通电小时核对；未核对的数量大于 0 时，不允许进入生产资源池。
- [ ] **运输后先跑短自检**：ATA（含 SATA）盘跑 `smartctl -t conveyance`，SAS 盘跑 `smartctl -t short`，NVMe 盘跑 `nvme device-self-test -s 1`；任一失败直接退回，不进入老化。
- [ ] **按缺陷时间常数定老化时长**：老化时长覆盖要筛的那类缺陷的数倍平均寿命；按示意模型，48 小时筛掉 12 小时类缺陷的 98.2%，72 小时 99.8%；把老化延长到 168 小时只给一月期缺陷多筛 11.3 个百分点，延长前先算工位与周期的代价。
- [ ] **老化区工位按 Little 定律准备**：工位数 = 每小时到货台数 × 每台停留小时数；每周 1,000 台、停留 72 小时需要 429 个工位，配电与制冷按满载功率核算。
- [ ] **CPU 与内存以计数器判定**：stressapptest 跑到小时量级并挂上网络和磁盘线程，OpenDCDiag 跑全套；判定条件为比对错误数 0、EDAC 的 CE 与 UE 计数前后差值为 0、内核日志无 MCE，任一不满足即进入隔离复测。
- [ ] **磁盘全盘写读校验**：`fio --verify=crc32c` 全盘写入并读回；校验错误大于 0、重映射或待处理扇区计数增加、NVMe `media_errors` 增加，任一发生即退回；SSD 的老化写入量控制在总写入寿命（TBW）的 3% 以内（48 小时 1 GB/s 约为 2.47%）。
- [ ] **网卡在满载下读错误计数**：负载前后读 `/sys/class/net/<if>/statistics/rx_crc_errors` 与 `ethtool -S <if> --groups eth-phy`；差值大于 0 时先换线缆和光模块；协商速率与设计值不一致的端口数大于 0 时不验收。
- [ ] **批次抽检按目标缺陷率定样本量**：样本量 $`n_{95} = \lceil \ln 0.05 / \ln(1-p) \rceil`$；缺陷率 1% 需 299 台，0.1% 需 2,995 台；目标缺陷率低于千分之一的项目改为全检，不做抽检。
- [ ] **新批次先上金丝雀机柜**：至少 30 天并与老批次同负载；金丝雀只用于发现量级异常（例如期望失效数超过老批次的 5 倍），AFR 的细粒度比较按 FAC-13 的置信区间方法做；冗余组内同一上电日、同一固件的盘数大于冗余度时，调整放置。
- [ ] **SDC 筛查贯穿寿命**：入场跑当时已知的全部测试图样；维护窗口搭车做停机筛查，记录每台机器距上次筛查的天数，超过 180 天的机器优先排入；应用上报的可疑核按核聚合，同一核出现两次以上信号即隔离复测，复现后的测试图样回灌给入场与停机筛查。
- [ ] **加速卡按级别验收**：上架后每台跑 DCGM r3（8 卡机少于 35 分钟），抽检或可疑节点跑 r4（少于 2.25 小时）；单机全部通过后，用 nccl-tests 跑多机 all-reduce，busbw 低于同型号节点中位数 10% 以上的节点按二分法定位（64 台需 6 轮）。

## 延伸阅读

- 📎 [FAC-13｜硬件机群｜硬件故障率：磁盘 AFR、DRAM 错误、浴缸曲线与故障率统计口径](./13-hardware-failure-rates.md)：浴缸曲线在现场是否成立、AFR 的置信区间，以及 Backblaze 3TB 与 HPE 32,768 小时两起事件的完整经过。
- 📎 [FAC-15｜硬件机群｜维修闭环：故障判定、RMA、备件池容量与修复时间](./15-repair-rma-spares.md)：老化挡不住的那部分失效进入机群后，怎样判定、返修和备件。
- 📎 [FAC-16｜硬件机群｜固件与 BMC 机群管理：Redfish 与 IPMI、固件分批升级、固件缺陷与带外管理安全](./16-firmware-bmc-fleet.md)：固件基线与分批升级的纪律。
- 📎 [FAC-18｜AI 设施｜GPU 机群硬件故障统计：公开训练报告中的中断来源、故障率与备机比例](./18-gpu-fleet-hardware-failures.md)：GPU 节点上线后的故障统计。
- 📎 [FAC-03｜供电｜机柜配电与功率预算：三相平衡、断路器跳闸曲线、铭牌功率与超额订阅](./03-rack-power-budget.md)：老化区满载运行时的配电预算。
- 📎 [FAC-11｜灾害与故障域｜物理故障域：机房、楼、园区与可用区的距离、共享基础设施与相关故障](./11-physical-fault-domains.md)：空间上的共享设施，与本篇时间上的共享互为补充。
- 📎 [SYS-01｜内核｜CPU 微架构与硬件异常：流水线、IPC、Cache 一致性与 MCE/EDAC](https://zyaochen.github.io/sre-system/01-cpu-cache-hw/)：单机上 MCE、EDAC 与 SDC 的检测与核下线。
- 📎 [SYS-20｜AI 系统｜异构调度与万卡节点 SRE：DRA/MIG、DCGM 遥测、Xid/ECC 自愈、降频与静默损坏](https://zyaochen.github.io/sre-system/20-gpu-cluster-sre/)：GPU 节点的遥测、Xid 与自愈。
- 📎 [NET-20｜AI 基础设施｜万卡集群网络演进与运维：包喷洒、UEC、PD 分离 KV 网络、光模块闪断与慢节点定位](https://zyaochen.github.io/sre-network/20-gpu-fabric-sre/)：光模块闪断与慢节点定位。
- 📎 [DATA-05｜存储引擎｜静默损坏、逻辑误删与 PITR 恢复：端到端校验和、物理快照、日志回放速度与恢复演练算术](https://zyaochen.github.io/sre-data/05-corruption-backup-pitr/)：存储层用端到端校验和兜住静默损坏。
- 📎 [SRE-03｜地基｜可用性的乘法、冗余的加法：故障域、相关故障与爆炸半径](https://zyaochen.github.io/sre-runbook/03-failure-domains/)：相关故障与共因的通用方法。
- 📎 [CTL-15｜变更控制｜金丝雀的统计判定：样本量与功效、SPRT 与 mSPRT 序贯检验、多重比较与偷看问题](https://zyaochen.github.io/sre-control/15-canary-sequential-testing/)：金丝雀样本量与功效的统计方法，可与第 3.2 节对照。

## 参考文献

[1] NIST/SEMATECH. e-Handbook of Statistical Methods, 8.1.2.4 "Bathtub" curve [https://www.itl.nist.gov/div898/handbook/apr/section1/apr124.htm](https://www.itl.nist.gov/div898/handbook/apr/section1/apr124.htm)

[2] Stathis Maneas, Kaveh Mahdaviani, Tim Emami, Bianca Schroeder. A Study of SSD Reliability in Large Scale Enterprise Storage Deployments (USENIX FAST, 2020) [https://www.usenix.org/conference/fast20/presentation/maneas](https://www.usenix.org/conference/fast20/presentation/maneas)

[3] Harish Dattatraya Dixit. Detecting silent errors in the wild: Combining two novel approaches to quickly detect silent data corruptions at scale (Engineering at Meta, 2022) [https://engineering.fb.com/2022/03/17/production-engineering/silent-errors/](https://engineering.fb.com/2022/03/17/production-engineering/silent-errors/)

[4] Harish Dattatraya Dixit, Laura Boyle, Gautham Vunnam, Sneha Pendharkar, Matt Beadon, Sriram Sankar. Detecting Silent Data Corruptions in the Wild (arXiv:2203.08989, 2022) [https://arxiv.org/abs/2203.08989](https://arxiv.org/abs/2203.08989)

[5] NIST/SEMATECH. e-Handbook of Statistical Methods, 6.2.1 What is Acceptance Sampling? [https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc21.htm](https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc21.htm)

[6] Hewlett Packard Enterprise. Customer Bulletin a00092491en_us: HPE SAS Solid State Drives - Critical Firmware Upgrade Required for Certain HPE SAS Solid State Drive Models to Prevent Drive Failure at 32,768 Hours of Operation (2019, rev. 2024) [https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us](https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us)

[7] Hewlett Packard Enterprise. Customer Bulletin a00097382en_us: HPE SAS Solid State Drives - Critical Firmware Upgrade Required for Certain HPE SAS Solid State Drive Models to Prevent Drive Failure at 40,000 Hours of Operation (2020, rev. 2021) [https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us](https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us)

[8] Cisco. Field Notice FN70545: SSD Will Fail at 40,000 Power-On Hours - BIOS/Firmware Upgrade Recommended (2020, rev. 2023) [https://www.cisco.com/c/en/us/support/docs/field-notices/705/fn70545.html](https://www.cisco.com/c/en/us/support/docs/field-notices/705/fn70545.html)

[9] Peter H. Hochschild, Paul Turner, Jeffrey C. Mogul, Rama Govindaraju, Parthasarathy Ranganathan, David E. Culler, Amin Vahdat. Cores that don't count (HotOS, 2021) [https://sigops.org/s/conferences/hotos/2021/papers/hotos21-s01-hochschild.pdf](https://sigops.org/s/conferences/hotos/2021/papers/hotos21-s01-hochschild.pdf)

[10] NVIDIA. DCGM Diagnostics, NVIDIA DCGM Documentation [https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/dcgm-diagnostics.html](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/dcgm-diagnostics.html)

[11] Harish Dattatraya Dixit, Sneha Pendharkar, Matt Beadon, Chris Mason, Tejasvi Chakravarthy, Bharath Muthiah, Sriram Sankar. Silent Data Corruptions at Scale (arXiv:2102.11245, 2021) [https://arxiv.org/abs/2102.11245](https://arxiv.org/abs/2102.11245)

[12] NIST/SEMATECH. e-Handbook of Statistical Methods, 8.1.5.1 Arrhenius [https://www.itl.nist.gov/div898/handbook/apr/section1/apr151.htm](https://www.itl.nist.gov/div898/handbook/apr/section1/apr151.htm)

[13] stressapptest. Stressful Application Test README (GitHub) [https://github.com/stressapptest/stressapptest](https://github.com/stressapptest/stressapptest)

[14] OpenDCDiag. OpenDCDiag README (GitHub) [https://github.com/opendcdiag/opendcdiag](https://github.com/opendcdiag/opendcdiag)

[15] smartmontools. smartctl(8) manual page (Debian bookworm) [https://manpages.debian.org/bookworm/smartmontools/smartctl.8.en.html](https://manpages.debian.org/bookworm/smartmontools/smartctl.8.en.html)

[16] nvme-cli. nvme-device-self-test(1) manual page (Debian bookworm) [https://manpages.debian.org/bookworm/nvme-cli/nvme-device-self-test.1.en.html](https://manpages.debian.org/bookworm/nvme-cli/nvme-device-self-test.1.en.html)

[17] Jens Axboe et al. fio - Flexible I/O tester documentation [https://fio.readthedocs.io/en/latest/fio_doc.html](https://fio.readthedocs.io/en/latest/fio_doc.html)

[18] The Linux Kernel documentation. Interface statistics [https://docs.kernel.org/networking/statistics.html](https://docs.kernel.org/networking/statistics.html)

[19] NVIDIA. nccl-tests README (GitHub) [https://github.com/NVIDIA/nccl-tests](https://github.com/NVIDIA/nccl-tests)

[20] NVIDIA. nccl-tests: Performance reported by NCCL tests (PERFORMANCE.md, GitHub) [https://github.com/NVIDIA/nccl-tests/blob/master/doc/PERFORMANCE.md](https://github.com/NVIDIA/nccl-tests/blob/master/doc/PERFORMANCE.md)

[21] Andy Klein. CSI: Backblaze—Dissecting 3TB Drive Failure (Backblaze Blog, 2015-04-15) [https://www.backblaze.com/blog/3tb-hard-drive-failure/](https://www.backblaze.com/blog/3tb-hard-drive-failure/)

[22] Dell Technologies. SanDisk D417 for model number(s) LT0200MO, LT0400MO, LT0800MO, LT1600MO, LT0200WM, LT0400WM, LT0800WM, LT0800RO and LT1600RO, driver details (2020) [https://www.dell.com/support/home/EN-US/drivers/driversdetails?driverid=8H6HJ](https://www.dell.com/support/home/EN-US/drivers/driversdetails?driverid=8H6HJ)

[23] Shaobu Wang, Guangyan Zhang, Junyu Wei, Yang Wang, Jiesheng Wu, Qingchao Luo. Understanding Silent Data Corruptions in a Large Production CPU Population (ACM SOSP, 2023) [https://doi.org/10.1145/3600006.3613149](https://doi.org/10.1145/3600006.3613149)

[24] Hacker News. HN is up again, discussion thread with comments by the site moderators and the hosting provider (2022) [https://news.ycombinator.com/item?id=32026571](https://news.ycombinator.com/item?id=32026571)

[25] Hacker News. Tell HN: HN Moved from M5 to AWS, discussion thread with comments by the site moderators (2022) [https://news.ycombinator.com/item?id=32030400](https://news.ycombinator.com/item?id=32030400)

---

上一篇：[FAC-13｜硬件机群｜硬件故障率：磁盘 AFR、DRAM 错误、浴缸曲线与故障率统计口径](./13-hardware-failure-rates.md) · [目录](./README.md) · 下一篇：[FAC-15｜硬件机群｜维修闭环：故障判定、RMA、备件池容量与修复时间](./15-repair-rma-spares.md)
